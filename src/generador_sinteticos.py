"""Generador de reportes sintéticos en español — ESQUELETO NO EJECUTABLE.

Estado: preparación técnica pendiente de aprobación (docs/04 §6, G1/G3/G5).
Nada de este módulo se ejecutó ni generó datos. ``main()`` lanza
``NotImplementedError`` hasta que Magalí apruebe las decisiones de
generación y la herramienta (D4, Art. 10 del Reglamento — tutor).

Diseño (docs/04 v3):
- Escenario = firma de hechos única con vocabulario controlado (§1.1).
- Variante = reexpresión superficial; nunca cambia hechos de la firma.
- Atributos del reporte desde la matriz de plausibilidad compartida (§2.1).
- ``grupo_particion`` opaco; fusión por similitud ≥ u antes de particionar.
- Toda la salida se registra con semilla y configuración por registro.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import random
import re
import shutil
import tempfile
import unicodedata
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Vocabularios controlados (propuestas pendientes de aprobación)
# ---------------------------------------------------------------------------

CATEGORIAS = {
    # código: (nombre de la categoría, proporción objetivo anteproyecto p.5)
    "R4": ("Phishing", 0.25),
    "R2": ("Accesos no autorizados", 0.20),
    "R1": ("Malware y ransomware", 0.20),
    "R3": ("Fraude y estafa en línea", 0.15),
    "R5": ("Indisponibilidad del servicio", 0.10),
    "R6": ("Actividad anómala sin clasificar", 0.10),
}

ESTADO_HECHO = ["intento", "consumado", "desconocido"]

# Lista controlada completa de `vector` (docs/02 §6.1); multivaluada
VECTOR_CONTROLADO = [
    "correo electrónico", "SMS", "mensajería instantánea", "llamada o voz",
    "sitio web", "aplicación web", "acceso remoto", "explotación de servicio",
    "medio extraíble", "propagación por red", "contacto presencial",
    "acceso físico", "otro identificado", "desconocido", "no aplica",
]

# Subconjuntos admitidos por categoría (docs/04 §2.1, G3 reformulada);
# cada firma conserva UNO O VARIOS de estos valores. R6 sin restricción.
VECTOR_POR_CATEGORIA = {
    "R4": ["correo electrónico", "SMS", "mensajería instantánea",
           "llamada o voz", "sitio web", "aplicación web",
           "contacto presencial", "otro identificado"],
    "R2": ["acceso remoto", "explotación de servicio", "aplicación web",
           "sitio web", "acceso físico", "otro identificado"],
    "R1": ["correo electrónico", "sitio web", "mensajería instantánea",
           "medio extraíble", "propagación por red", "acceso físico",
           "otro identificado"],
    "R3": ["sitio web", "aplicación web", "mensajería instantánea",
           "correo electrónico", "llamada o voz", "SMS", "otro identificado"],
    "R5": ["propagación por red", "acceso remoto", "explotación de servicio",
           "otro identificado", "desconocido", "no aplica"],
    "R6": VECTOR_CONTROLADO,  # sin restricción artificial
    # R0 no forma el reparto de clases; solo controles negativos (§2.2)
    "R0": VECTOR_CONTROLADO,
}

# Roles del incidente (G6 reformulado, modelo completo 28/11/2026):
# actor y mecanismo son ejes separados; la firma registra un CONJUNTO de
# pares (actor, mecanismo) — uno por agente con acción afirmada.
ACTOR = ["tercero", "victima", "usuario_interno", "proveedor",
         "proceso_interno", "indeterminado"]
MECANISMO = ["directo", "engano", "abuso_privilegios", "ninguno",
             "indeterminado"]

# Pares (actor, mecanismo) válidos por categoría (docs/04 §1.1);
# un escenario puede llevar varios si hay varios agentes con acción.
ROLES_POR_CATEGORIA = {
    "R4": [("tercero", "engano"), ("victima", "engano")],
    "R2": [("tercero", "directo"), ("victima", "engano")],
    "R1": [("tercero", "directo"), ("tercero", "engano"),
           ("victima", "engano")],
    "R3": [("tercero", "engano"), ("victima", "engano")],
    "R5": [("proceso_interno", "ninguno"), ("tercero", "directo")],
    "R6": [("indeterminado", "indeterminado"), ("tercero", "directo"),
           ("usuario_interno", "abuso_privilegios")],
    # R0 fuera del reparto de clases: solo para controles negativos
    "R0": [("usuario_interno", "ninguno"), ("proveedor", "ninguno"),
           ("proceso_interno", "ninguno"), ("tercero", "ninguno")],
}

# Conjuntos de roles ADMITIDOS por categoría (tabla docs/07 §5.4 —
# modelo G6 aprobado): no es un pool de pares combinables, es la lista
# cerrada de conjuntos válidos. La víctima «solo aparece si ejecuta»
# (§5.4): `victima·engano` afirma que ejecutó la acción inducida →
# exige estado consumado; y un engaño consumado afirma que la víctima
# ejecutó → `tercero·engano` con `consumado` exige `victima·engano`.
CONJUNTOS_ROLES_POR_CATEGORIA = {
    "R4": [(("tercero", "engano"),),
           (("tercero", "engano"), ("victima", "engano"))],
    "R3": [(("tercero", "engano"),),
           (("tercero", "engano"), ("victima", "engano"))],
    "R2": [(("tercero", "directo"),),
           (("tercero", "directo"), ("victima", "engano"))],
    "R1": [(("tercero", "directo"),),
           (("tercero", "directo"), ("victima", "engano")),
           (("tercero", "engano"),),
           (("tercero", "engano"), ("victima", "engano"))],
    "R5": [(("proceso_interno", "ninguno"),),
           (("tercero", "directo"),)],
    "R6": [(("indeterminado", "indeterminado"),),
           (("tercero", "directo"),),
           (("usuario_interno", "abuso_privilegios"),)],
    # R0 fuera del reparto de clases: solo para controles negativos
    "R0": [(("usuario_interno", "ninguno"),),
           (("proveedor", "ninguno"),),
           (("proceso_interno", "ninguno"),),
           (("tercero", "ninguno"),)],
}

# ---------------------------------------------------------------------------
# Propuestas de implementación G6-2/G6-3/G6-4 (auditoría sobre Firma).
# Estado: OPCIONES preparadas — las combinaciones semánticas discutidas en
# la auditoría NO se decidieron; quedan para Magalí. La regla vigente está
# implementada en Firma.__post_init__ y es la opción (a) de cada ítem.
# ---------------------------------------------------------------------------
PROPUESTAS_G6 = {
    "G6-2": {
        "tema": "proveedor en categorías distintas de R0",
        "contexto": "escenarios con actor externo no malicioso que actúa "
                    "en su rol (aviso E-10, cuarentena E-25): hoy "
                    "`proveedor·ninguno` solo existe en la tabla R0.",
        "opciones": {
            "a (vigente)": "proveedor solo en R0; su acción se registra "
                           "en `nota`/evidencia, no como rol de la firma",
            "b": "admitir `proveedor·ninguno` como rol adicional en las "
                 "categorías donde el texto lo documenta (añadirlo a "
                 "ROLES_POR_CATEGORIA por categoría, con prueba de "
                 "combinaciones actualizada)",
        },
        "decision": "pendiente — Magalí",
    },
    "G6-3": {
        "tema": "actor indeterminado mezclado con roles determinados",
        "contexto": "la regla vigente rechaza `indeterminado` junto a "
                    "roles determinados; la auditoría discute el caso de "
                    "acción documentada con actor no atribuible junto a "
                    "un agente sí atribuido.",
        "opciones": {
            "a (vigente)": "indeterminado solo en el rol único "
                           "(indeterminado·indeterminado) y nunca mezclado",
            "b": "permitir un rol indeterminado adicional cuando un "
                 "segundo agente tiene acción afirmada pero no "
                 "atribuible (requiere redefinir «un par por agente»)",
        },
        "decision": "pendiente — Magalí",
    },
    "G6-4": {
        "tema": "mecanismo indeterminado con actor determinado fuera de R6",
        "contexto": "la regla vigente solo admite `actor·indeterminado` "
                    "(actor ≠ indeterminado) en R6; la tabla R6 ya lista "
                    "`usuario_interno·indeterminado` y "
                    "`tercero·indeterminado`.",
        "opciones": {
            "a (vigente)": "`·indeterminado` con actor determinado solo "
                           "en R6 (la naturaleza indeterminada es el "
                           "rasgo de la categoría)",
            "b": "admitirlo en otras categorías cuando el actor es "
                 "atribuible pero el mecanismo no (p. ej., tercero que "
                 "actúa por vía no determinada)",
        },
        "decision": "pendiente — Magalí",
    },
}

# usuarios_afectados -> alcance (docs/02 §9.1, L)
ALCANCE_POR_USUARIOS = {
    "1 persona": "individual", "2-20 personas": "varios",
    "área/equipo": "varios", "organización": "organización",
}

# Listas controladas restantes de docs/02 §6.1
CAUSA_CONTROLADA = [
    "engaño o suplantación", "vulnerabilidad técnica explotada",
    "robo o filtración de credenciales", "error de configuración",
    "error humano u operativo", "falla técnica",
    "otra causa identificada", "desconocido", "no aplica",
]
EFECTOS_CONTROLADOS = ["pérdida económica", "datos expuestos",
                       "servicio afectado"]
EFECTOS_EXCLUYENTES = ["ninguno", "desconocido"]  # excluyentes entre sí y
                                                # de los concretos (§6.1)

EFECTOS = EFECTOS_CONTROLADOS + EFECTOS_EXCLUYENTES

# ---------------------------------------------------------------------------
# Compatibilidad semántica de la firma (docs/02 §6.1/§6.3, matriz de
# escenarios aprobada 28/11, docs/04 §3.2 — «causa/efectos/estado_hecho
# derivan de la firma; no se sortean libremente»).
# ---------------------------------------------------------------------------

# «desconocido»/«no aplica» en `causa` (docs/02 §6.1 reglas comunes):
# desconocido = el campo corresponde pero no alcanza la información;
# no aplica = el campo no corresponde — excluyentes de los valores
# concretos y entre sí (misma semántica que `efecto_observado`).
CAUSAS_EXCLUYENTES = ("desconocido", "no aplica")

# Causas admitidas por categoría (matriz aprobada 28/11 + docs/02 §5):
CAUSA_POR_CATEGORIA = {
    # R4/R3 exigen engaño evidenciado por definición (docs/02 §4)
    "R4": ["engaño o suplantación"],
    "R3": ["engaño o suplantación"],
    # matriz: E-08 engaño, E-26 «otro identificado»
    "R1": ["engaño o suplantación", "otra causa identificada"],
    # matriz: E-04..E-21 (engaño, robo de credenciales, vulnerabilidad,
    # desconocido en E-13)
    "R2": ["engaño o suplantación", "robo o filtración de credenciales",
           "vulnerabilidad técnica explotada", "desconocido"],
    # «degradación o caída observada, sin malware» (docs/02 §5): causa
    # técnica/operativa interna o ataque identificado; docs/04 §3.2
    # prohíbe explícitamente «R5 con causa=engaño»
    "R5": ["falla técnica", "error de configuración",
           "error humano u operativo", "otra causa identificada",
           "desconocido"],
    # matriz: desconocido (E-02/E-10), error humano u operativo (E-32),
    # otra causa identificada (E-27 DoS)
    "R6": ["desconocido", "error humano u operativo",
           "otra causa identificada"],
    # R0 solo controles negativos (no forma el reparto)
    "R0": ["error humano u operativo", "otra causa identificada",
           "desconocido"],
}

# Estado del hecho por categoría (tabla docs/02 §6.3):
ESTADO_POR_CATEGORIA = {
    "R1": ESTADO_HECHO, "R2": ESTADO_HECHO, "R3": ESTADO_HECHO,
    "R4": ESTADO_HECHO,
    "R5": ["consumado"],                    # §6.3: «siempre consumado»
    "R6": ["intento", "desconocido"],       # §6.3: consumado «—»
    "R0": ESTADO_HECHO,                     # solo controles
}

# Mecanismo pedido a la víctima — vocabulario operativo transcrito de
# docs/02 §5.4 (propuesta pendiente de aprobación, G3):
#   §5.4 ítem 1: «revelar credenciales, códigos o datos (incluido el
#     número de tarjeta)» → R4
#   §5.4 ítem 2: «ejecutar una transferencia o un pago, o entregar
#     bienes o activos» → R3
#   §5.4 ítem 3: «ejecutar una acción inducida por engaño (por ejemplo,
#     instalar o usar una herramienta)» → R4 con engaño evidenciado
# Tupla vacía = el texto no documenta ningún pedido a la víctima (caso
# normal en R2/R5). No se agregaron valores ajenos a §5.4; la decisión
# sobre granularidad adicional (p. ej., distinguir «aprobar MFA») queda
# pendiente para Magalí — ver FASE 4 de la bitácora.
ACCION_SOLICITADA = [
    "revelar datos",            # §5.4 ítem 1 → R4
    "pagar o entregar bienes",  # §5.4 ítem 2 → R3
    "accion inducida",          # §5.4 ítem 3 → R4 / evaluar indicios
]

# Atributos del reporte — matriz compartida (docs/04 §2.1, G3 propuesta)
ATRIBUTOS_COMPARTIDOS = {
    "canal_recepcion": {"correo": 0.40, "teléfono": 0.25, "web": 0.25, "ventanilla": 0.10},
    "sector": {"financiero": 0.20, "salud": 0.20, "educación": 0.20,
               "comercio": 0.20, "sector público": 0.20},
    "perfil_redactor": {"persona afectada": 0.50, "familiar/tercero": 0.15,
                        "empleado interno": 0.15, "soporte técnico": 0.15,
                        "proveedor": 0.05},
    "horario_reporte": {"laboral": 0.70, "fuera de horario": 0.30},
    "usuarios_afectados": {"1 persona": 0.60, "2-20 personas": 0.25,
                          "área/equipo": 0.10, "organización": 0.05},
}

MARCADORES = {"dominio": ".invalid", "cbu": "[CBU]", "telefono": "[TELÉFONO]"}


# ---------------------------------------------------------------------------
# Validación (F1/F5/F6)
# ---------------------------------------------------------------------------

def _v(obj, campo: str, valor, tipo):
    """Valida el tipo de un campo; lanza TypeError si no coincide."""
    if not isinstance(valor, tipo):
        raise TypeError(f"{campo} debe ser {tipo.__name__}; "
                        f"recibió {type(valor).__name__}")


def _norm_str(s: str) -> str:
    """Normalización Unicode **explícita** a NFC (F6).

    Las listas controladas están en NFC; se normalizan las entradas una
    sola vez en la validación para que cadenas canónicamente equivalentes
    (p. ej., «sí» NFC vs «sí» NFD) den la misma firma — decisión
    documentada, no alteración silenciosa."""
    return unicodedata.normalize("NFC", s)


def _norm_set(obj, campo: str) -> tuple:
    """Normaliza a NFC cada elemento de un campo tupla y lo fija."""
    nuevo = tuple(_norm_str(_v_str(x, campo)) for x in getattr(obj, campo))
    object.__setattr__(obj, campo, nuevo)
    return nuevo


def _v_str(x, campo: str) -> str:
    if not isinstance(x, str):
        raise TypeError(f"{campo} solo admite str; "
                        f"recibió {type(x).__name__}")
    return x


def _sin_dup(valores: tuple, campo: str):
    if len(set(map(str, valores))) != len(valores):
        raise ValueError(f"{campo} tiene valores duplicados")


@dataclass(frozen=True, eq=False)
class Firma:
    """Hechos que determinan la etiqueta — unidad de unicidad del escenario.

    Contrato de igualdad semántica: dos firmas son iguales si sus
    componentes coinciden **como conjuntos** — los multivalores solo
    pueden diferir en el orden. La representación canónica (`_canon`) es
    la base de `clave()`, `__eq__` y `__hash__`, que se mantienen
    mutuamente consistentes.

    Nota: `eq=False` porque la igualdad por tuplas del dataclass era
    sensible al orden de los multivalores y contradecía este contrato
    (dos firmas con los mismos valores en distinto orden tenían la misma
    `clave()` pero distinta igualdad). La corrección hace los tres
    coherentes con la semántica declarada."""
    categoria: str           # código R1..R6 (o R0 solo para controles)
    estado_hecho: str
    vector: tuple            # uno o varios de VECTOR_CONTROLADO
    causa: tuple
    efectos: tuple
    roles: tuple             # pares (actor, mecanismo)
    accion_solicitada: tuple = ()   # valores de ACCION_SOLICITADA (§5.4);
                                    # vacía = sin pedido a la víctima

    def __post_init__(self):
        """Validación estricta (F1/F5/F6): tipos, vocabularios
        controlados, combinaciones por categoría, sin duplicados.
        Normalización Unicode **explícita** (NFC) aplicada una sola vez
        aquí — las listas controladas están en NFC; se documenta, no se
        altera silenciosamente el dominio."""
        _v(self, "categoria", self.categoria, str)
        _v(self, "estado_hecho", self.estado_hecho, str)
        for campo in ("vector", "causa", "efectos", "roles",
                      "accion_solicitada"):
            _v(self, campo, getattr(self, campo), tuple)

        cat = _norm_str(self.categoria)
        object.__setattr__(self, "categoria", cat)
        if cat not in ROLES_POR_CATEGORIA:
            raise ValueError(f"categoría no admitida: {cat!r}")
        est = _norm_str(self.estado_hecho)
        object.__setattr__(self, "estado_hecho", est)
        if est not in ESTADO_HECHO:
            raise ValueError(f"estado_hecho no admitido: {est!r}")
        if est not in ESTADO_POR_CATEGORIA[cat]:
            raise ValueError(
                f"estado_hecho {est!r} no admitido para {cat} "
                f"(docs/02 §6.3: {sorted(ESTADO_POR_CATEGORIA[cat])})")

        vec = _norm_set(self, "vector")
        _sin_dup(vec, "vector")
        invalidos = set(vec) - set(VECTOR_POR_CATEGORIA[cat])
        if invalidos:
            raise ValueError(
                f"vector no admitido para {cat}: {sorted(invalidos)}")

        cau = _norm_set(self, "causa")
        _sin_dup(cau, "causa")
        invalidos = set(cau) - set(CAUSA_CONTROLADA)
        if invalidos:
            raise ValueError(f"causa no admitida: {sorted(invalidos)}")
        invalidos = set(cau) - set(CAUSA_POR_CATEGORIA[cat])
        if invalidos:
            raise ValueError(
                f"causa no admitida para {cat}: {sorted(invalidos)} "
                f"(matriz aprobada, docs/04 §3.2)")
        if set(cau) & set(CAUSAS_EXCLUYENTES) and len(cau) > 1:
            raise ValueError(
                "causa: «desconocido»/«no aplica» son excluyentes de los "
                "valores concretos y entre sí (docs/02 §6.1)")

        efe = _norm_set(self, "efectos")
        _sin_dup(efe, "efectos")
        invalidos = set(efe) - set(EFECTOS_CONTROLADOS) - set(EFECTOS_EXCLUYENTES)
        if invalidos:
            raise ValueError(f"efectos no admitidos: {sorted(invalidos)}")
        if set(efe) & set(EFECTOS_EXCLUYENTES) and len(efe) > 1:
            raise ValueError(
                "ninguno/desconocido son excluyentes de los efectos concretos")
        if est != "consumado" and set(efe) & set(EFECTOS_CONTROLADOS):
            raise ValueError(
                f"efectos concretos exigen estado consumado "
                f"(docs/02 §6.3): con {est!r} no hay resultado observable "
                "— «intento» excluye pérdida/datos/servicio y "
                "«desconocido» afirma que no puede determinarse si se "
                "alcanzó el resultado; un efecto observado lo contradice")

        acc = _norm_set(self, "accion_solicitada")
        _sin_dup(acc, "accion_solicitada")
        invalidos = set(acc) - set(ACCION_SOLICITADA)
        if invalidos:
            raise ValueError(
                f"accion_solicitada no admitida: {sorted(invalidos)} "
                f"(vocabulario docs/02 §5.4)")

        if not vec:
            raise ValueError("vector no puede estar vacío")
        if not cau:
            raise ValueError("causa no puede estar vacía")
        if not efe:
            raise ValueError("efectos no puede estar vacío")
        if not self.roles:
            raise ValueError("roles no puede estar vacío")
        roles_norm = []
        for rol in self.roles:
            if not (isinstance(rol, tuple) and len(rol) == 2):
                raise ValueError(f"rol mal formado: {rol!r}")
            roles_norm.append(tuple(_norm_str(_v_str(x, "roles"))
                                    for x in rol))
        roles_norm = tuple(roles_norm)
        object.__setattr__(self, "roles", roles_norm)
        _sin_dup(roles_norm, "roles")
        permitidos = set(ROLES_POR_CATEGORIA[cat])
        for rol in self.roles:
            if not (isinstance(rol, tuple) and len(rol) == 2):
                raise ValueError(f"rol mal formado: {rol!r}")
            actor, mecanismo = rol
            if actor == "indeterminado" and mecanismo != "indeterminado":
                raise ValueError(
                    "actor indeterminado solo admite mecanismo indeterminado")
            if actor != "indeterminado" and mecanismo == "indeterminado" \
                    and cat != "R6":
                raise ValueError(
                    "actor·mecanismo indeterminado solo es válido en R6")
            if rol not in permitidos:
                raise ValueError(
                    f"rol {rol!r} no admitido para {cat}: "
                    f"{sorted(permitidos)}")
        if any(a == "indeterminado" for a, _ in self.roles) \
                and len(self.roles) > 1:
            raise ValueError(
                "actor indeterminado no se mezcla con roles determinados")
        # conjunto exacto contra la tabla aprobada (docs/07 §5.4): la
        # combinación completa debe ser uno de los conjuntos admitidos
        admitidos = {frozenset(s)
                     for s in CONJUNTOS_ROLES_POR_CATEGORIA[cat]}
        if frozenset(roles_norm) not in admitidos:
            raise ValueError(
                f"conjunto de roles no admitido para {cat}: "
                f"{sorted(map(tuple, roles_norm))} "
                f"(admitidos: {sorted(sorted(s) for s in admitidos)})")
        # «la víctima solo aparece si ejecuta» (docs/07 §5.4): afirmar
        # `victima·engano` es afirmar que ejecutó la acción inducida —
        # con «intento» la definición la niega (docs/02 §6.3) y con
        # «desconocido» no puede afirmarse
        if ("victima", "engano") in roles_norm and est != "consumado":
            raise ValueError(
                f"victima·engano exige estado consumado (la víctima solo "
                f"aparece si ejecuta, docs/07 §5.4); con {est!r} el rol "
                "afirma una ejecución que el estado niega o no permite "
                "determinar")
        # engaño consumado: la víctima ejecutó lo inducido (§6.3: «la
        # víctima entregó información o realizó la acción inducida» /
        # «se concretó una operación como consecuencia del engaño»)
        if est == "consumado" and ("tercero", "engano") in roles_norm \
                and ("victima", "engano") not in roles_norm:
            raise ValueError(
                "tercero·engano consumado exige victima·engano: un "
                "engaño concretado afirma que la víctima ejecutó la "
                "acción inducida (docs/02 §6.3)")

        # R6 exige el indicio observable de P-A (docs/02 §4/§12): al menos
        # un elemento determinado en vector, causa o roles. Una firma
        # todo-indeterminada describe «sin evidencia de evento» → es
        # pendiente de determinación, no una clase generable.
        if cat == "R6":
            determinado = (
                any(v not in ("desconocido", "no aplica") for v in vec)
                or any(c not in CAUSAS_EXCLUYENTES for c in cau)
                or any(r != ("indeterminado", "indeterminado")
                       for r in roles_norm))
            if not determinado:
                raise ValueError(
                    "R6 exige al menos un elemento determinado (indicio "
                    "observable, P-A docs/02 §12): vector, causa o roles "
                    "concretos — todo-indeterminado sería pendiente")

        # R-CONS (docs/07 §6) — reglas incondicionales. «tercero·engano
        # ⇒ engaño en causa» (R-CONS-5) no entra aquí porque L1 conserva
        # una excepción aprobada (ESC-000190): se aplica en
        # `sortear_firma` y se informa en `verificar_rcons`.
        if cat == "R5" and "servicio afectado" not in efe:
            raise ValueError(
                "R-CONS-1: R5 exige «servicio afectado» en efectos — la "
                "definición de indisponibilidad lo hace inherente "
                "(docs/02 §5)")
        invalidas = set(acc) - acciones_admitidas(cat, roles_norm)
        if invalidas:
            raise ValueError(
                f"R-CONS-2: acción solicitada {sorted(invalidas)} no "
                f"admitida en {cat} (docs/02 §5.4; admitidas: "
                f"{sorted(acciones_admitidas(cat, roles_norm))} o vacía)")
        if "no aplica" in vec and len(vec) > 1:
            raise ValueError(
                "R-CONS-3: «no aplica» es excluyente en vector — "
                "afirma que el canal no corresponde, no que falta el "
                "dato («desconocido» sí puede convivir con concretos)")
        if "explotación de servicio" in vec and \
                frozenset(roles_norm) == \
                frozenset({("proceso_interno", "ninguno")}):
            raise ValueError(
                "R-CONS-4: «explotación de servicio» exige un agente "
                "que actúa — es inaplicable a "
                "proceso_interno·ninguno (falla interna)")

    def _canon(self) -> dict:
        """Estructura canónica: campos explícitos y multivalores ordenados.

        Inyectiva por construcción: los campos están separados
        explícitamente, así que ningún valor puede «desplazarse» de un
        campo a otro sin cambiar la clave. Determinista: `sorted` sobre
        los multivalores fija el orden independientemente del de entrada.
        """
        return {
            "categoria": self.categoria,
            "estado_hecho": self.estado_hecho,
            "vector": sorted(self.vector),
            "causa": sorted(self.causa),
            "efectos": sorted(self.efectos),
            "accion_solicitada": sorted(self.accion_solicitada),
            # roles como listas anidadas: ningún separador dentro del valor
            # puede confundirse con el delimitador estructural (colisión B4)
            "roles": sorted(list(r) for r in self.roles),
        }

    def clave(self) -> str:
        """Serialización estructurada e inyectiva de la firma (JSON).

        Las claves del diccionario separan los campos — no depende de
        ningún separador presente en los valores y no admite colisiones
        por desplazamiento de valores entre campos."""
        return json.dumps(self._canon(), ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"))

    def __eq__(self, other) -> bool:
        if not isinstance(other, Firma):
            return NotImplemented
        return self._canon() == other._canon()

    def __hash__(self) -> int:
        return hash(self.clave())


@dataclass
class Escenario:
    escenario_id: str        # ESC-000001 ... opaco
    grupo_particion: str     # = escenario_id salvo fusión por similitud
    firma: Firma
    n_variantes: int         # v en [1,3]
    atributos: dict = field(default_factory=dict)
    lote_id: str = ""        # lote de procedencia (trazabilidad multi-lote)


@dataclass
class Registro:
    id: str                  # SIN-000001 ...
    texto: str
    fecha_hora: str
    canal_recepcion: str
    sector: str
    sistema_afectado: str
    impacto: str
    usuarios_afectados: str
    escenario_id: str
    grupo_particion: str
    variante: int
    categoria_intencionada: str
    estado_hecho_intencionado: str
    vector_intencionado: tuple   # uno o varios de VECTOR_CONTROLADO (G3)
    roles: tuple
    perfil_redactor: str
    semilla: int
    config_generacion: str
    categoria_principal: str = ""
    estado_hecho: str = ""
    regla_aplicada: str = ""
    evidencia_textual: str = ""


# ---------------------------------------------------------------------------
# Flujo de generación (especificado; sin implementación ejecutable)
# ---------------------------------------------------------------------------

def sortear_atributos(rng: random.Random) -> dict:
    """Sortea atributos del reporte desde la matriz compartida.
    MISMA distribución para todas las categorías (anti-delación, B2)."""
    def pick(dist):
        return rng.choices(list(dist), weights=list(dist.values()), k=1)[0]
    return {campo: pick(dist) for campo, dist in ATRIBUTOS_COMPARTIDOS.items()}


def firmas_objetivo(n_escenarios: int = 300) -> dict:
    """Reparto proporcional por categoría (docs/04 §3.1-3.2, opción B):
    R4 75 · R2/R1 60 · R3 45 · R5/R6 30 = 300 escenarios."""
    return {c: round(n_escenarios * p) for c, (_, p) in CATEGORIAS.items()}


# Mapeo operativo de acción solicitada por categoría (heurística de la
# matriz propuesta — §5.4 de docs/02; pendiente de aprobación con G3):
# R5/R2 no documentan pedido a la víctima en el caso típico.
_ACCION_POR_CATEGORIA = {
    # R-CONS-2 (docs/07 §6): R3 nunca «revelar datos» (eso es R4); R4
    # nunca «pagar o entregar bienes»; R5/R0 solo (). «revelar datos»
    # en R3 era el origen de los 19 defectos F2 auditados en L1.
    "R4": [(), ("revelar datos",), ("accion inducida",)],
    "R3": [(), ("pagar o entregar bienes",)],
    "R1": [(), ("accion inducida",)],
    "R2": [(), ("accion inducida",)],
    "R5": [()],
    "R6": [(), ("revelar datos",), ("accion inducida",)],
    "R0": [()],
}

# R-CONS-2 — valores admitidos incondicionales por categoría:
ACCION_ADMITIDA_POR_CATEGORIA = {
    "R4": {"revelar datos", "accion inducida"},
    "R3": {"pagar o entregar bienes"},
    "R1": {"accion inducida"},
    "R2": {"accion inducida"},
    "R5": set(),
    "R6": {"revelar datos", "accion inducida"},
    "R0": set(),
}

# Opción B aprobada (docs/07 §6 R-CONS-2, 30/11/2026): en R2, «pagar o
# entregar bienes» y «revelar datos» son admisibles cuando la firma
# afirma que la víctima ejecutó lo inducido (`victima·engano` ∈ roles)
# — la acción registra el mecanismo de la categoría secundaria
# documentada (docs/02 §7.1 E-06: «se cumple R3»; §7.3 E-18: secundaria
# Phishing). Sin `victima·engano` la restricción base se mantiene.
_ACCION_SECUNDARIA_R2 = {"pagar o entregar bienes", "revelar datos"}


def acciones_admitidas(categoria: str, roles) -> set:
    """Conjunto de `accion_solicitada` admitidas para la firma.

    Devuelve los valores permitidos (la tupla vacía siempre es válida):
    la tabla base de R-CONS-2 más, solo en R2 con `victima·engano`, las
    acciones del mecanismo secundario (opción B, E-06/E-18)."""
    adm = set(ACCION_ADMITIDA_POR_CATEGORIA[categoria])
    if categoria == "R2" \
            and ("victima", "engano") in {tuple(r) for r in roles}:
        adm |= _ACCION_SECUNDARIA_R2
    return adm


def verificar_rcons(firma: Firma) -> list:
    """Informa las violaciones R-CONS de una firma (docs/07 §6).

    Complementa ``Firma.__post_init__``: las reglas **incondicionales**
    (R-CONS-1..4) ya se rechazan en el constructor. Esta función cubre
    además la regla con excepción documentada —``tercero·engano`` exige
    ``engaño o suplantación`` en causa— que no puede ser incondicional
    porque el lote L1 conserva un escenario aprobado como excepción
    (ESC-000190, R-CONS-6). ``sortear_firma`` la aplica al sorteo, así
    que un sorteo nuevo nunca produce esa violación.

    La restricción de R-CONS-5 se limita a ``tercero·engano`` (la
    extensión a ``victima·engano`` fue revertida: con ``causa``
    desconocida la víctima puede haber ejecutado sin que el factor
    causal sea determinable — E-14 admite ``victima·engano`` con causa
    concreta distinta de engaño).
    """
    v = []
    cau, efe, vec = set(firma.causa), set(firma.efectos), set(firma.vector)
    roles = frozenset(firma.roles)
    if firma.categoria == "R5" and "servicio afectado" not in efe:
        v.append("R-CONS-1: R5 sin «servicio afectado» en efectos")
    invalidas = set(firma.accion_solicitada) - \
        acciones_admitidas(firma.categoria, firma.roles)
    if invalidas:
        v.append(f"R-CONS-2: acción {sorted(invalidas)} no admitida "
                 f"en {firma.categoria}")
    if "no aplica" in vec and len(vec) > 1:
        v.append("R-CONS-3: «no aplica» no es excluyente en vector")
    if "desconocido" in vec and "no aplica" in vec:
        v.append("R-CONS-3: «desconocido»+«no aplica» en vector")
    if "explotación de servicio" in vec \
            and roles == frozenset({("proceso_interno", "ninguno")}):
        v.append("R-CONS-4: explotación de servicio sin agente")
    if ("tercero", "engano") in roles \
            and "engaño o suplantación" not in cau:
        v.append("R-CONS-5: tercero·engano sin causa «engaño» "
                 "(excepción documentada: ESC-000190 de L1)")
    return v


def sortear_firma(rng: random.Random, categoria: str) -> Firma:
    """Sortea una firma válida de ``categoria`` desde la matriz propuesta.

    Muestrea combinaciones de las listas controladas de `docs/02` §6.1 y
    los subconjuntos por categoría (G3 propuesta — **la matriz sigue
    pendiente de aprobación**; esta función existe para pruebas del
    pipeline y para la planificación del lote, no produce datos del
    estudio). La validación estricta de ``Firma`` es la última palabra:
    combinaciones rechazadas se reintentan (límite acotado).
    """
    if categoria not in VECTOR_POR_CATEGORIA:
        raise ValueError(f"categoría no admitida: {categoria!r}")
    for _ in range(50):
        estado = rng.choice(ESTADO_POR_CATEGORIA[categoria])
        pool_vec = VECTOR_POR_CATEGORIA[categoria]
        vector = tuple(rng.sample(pool_vec, rng.randint(1, min(2, len(pool_vec)))))
        pool_cau = CAUSA_POR_CATEGORIA[categoria]
        causa = rng.sample(pool_cau, rng.randint(1, min(2, len(pool_cau))))
        excl = [c for c in causa if c in CAUSAS_EXCLUYENTES]
        causa = tuple(excl[:1]) if excl else tuple(causa)
        if estado != "consumado" or rng.random() < 0.3:
            # efectos concretos exigen consumado (docs/02 §6.3)
            efectos = (rng.choice(EFECTOS_EXCLUYENTES),)
        else:
            efectos = tuple(rng.sample(EFECTOS_CONTROLADOS,
                                       rng.randint(1, 2)))
        # conjunto de roles admitido por la tabla (docs/07 §5.4),
        # filtrado por coherencia con el estado sorteado
        compatibles = []
        for conj in CONJUNTOS_ROLES_POR_CATEGORIA[categoria]:
            pares = set(conj)
            if ("victima", "engano") in pares and estado != "consumado":
                continue
            if (estado == "consumado"
                    and ("tercero", "engano") in pares
                    and ("victima", "engano") not in pares):
                continue
            compatibles.append(conj)
        roles = rng.choice(compatibles)
        if ("tercero", "engano") in roles \
                and "engaño o suplantación" not in causa:
            continue  # R-CONS-5: nunca sortear la excepción ESC-000190
        pool_acc = list(_ACCION_POR_CATEGORIA[categoria])
        if categoria == "R2" and ("victima", "engano") in roles:
            # opción B: acción del mecanismo secundario (E-06/E-18)
            pool_acc += [("pagar o entregar bienes",), ("revelar datos",)]
        accion = rng.choice(pool_acc)
        try:
            return Firma(categoria=categoria, estado_hecho=estado,
                         vector=vector, causa=causa, efectos=efectos,
                         roles=roles, accion_solicitada=accion)
        except ValueError:
            continue
    raise RuntimeError(
        f"no se pudo sortear una firma válida para {categoria} en 50 "
        "intentos — revisar las tablas por categoría")


def construir_escenarios(rng: random.Random, firmas: list[Firma],
                         inicio: int = 1, lote_id: str = "") -> list[Escenario]:
    """Numera escenarios con firma única verificada (B4):
    - dos firmas idénticas => un solo escenario;
    - v ∈ [1,3] variantes por escenario;
    - ids opacos secuenciales desde ``inicio`` (numeración global
      continua entre lotes: el lote k empieza en
      ``ultimo_escenario`` del índice + 1)."""
    escenarios, vistas = [], set()
    for firma in firmas:
        clave = firma.clave()
        if clave in vistas:
            continue
        vistas.add(clave)
        esc_id = f"ESC-{inicio + len(escenarios):06d}"
        escenarios.append(Escenario(
            escenario_id=esc_id,
            grupo_particion=esc_id,  # fusión por similitud ≥ u queda para E2
            firma=firma,
            n_variantes=rng.randint(1, 3),
            atributos=sortear_atributos(rng),
            lote_id=lote_id))
    return escenarios


# ---------------------------------------------------------------------------
# Índice de lotes — deduplicación de firmas e ids entre lotes
# ---------------------------------------------------------------------------
#
# Registro persistente (JSON) de todo lo emitido: qué firma salió en qué
# escenario y lote, qué rangos de ids usó cada lote y los contadores
# globales. Es la pieza que evita colisiones de ``escenario_id`` /
# ``registro_id`` y firmas duplicadas entre lotes (escalamiento
# 300 → 1.500 escenarios). La fusión por similitud ≥ ``u`` (E2) sigue
# pendiente: este índice solo registra lo emitido, no fusiona.
#
# Estructura del índice (dict JSON-able):
#   "version":    entero de formato
#   "firmas":     {clave_firma: {"lote": lote_id, "escenario": escenario_id}}
#   "lotes":      {lote_id: {"escenario_inicio", "escenario_fin",
#                            "n_escenarios",
#                            "n_registros_previstos" (estimación del plan),
#                            "n_registros" (confirmados, empieza en 0),
#                            "registro_inicio"/"registro_fin" (None hasta
#                            la primera confirmación)}}
#   "contadores": {"ultimo_escenario": int, "ultimo_registro": int}
#
# Los ids de registro (SIN-######) **no se reservan por adelantado**: el
# plan solo declara ``n_registros_previstos`` (Σ n_variantes); el rango
# definitivo se asigna con ``registrar_registros`` cuando los registros
# existen y fueron validados — previsto ≠ generado ≠ registrado.

INDICE_LOTES_VERSION = 1

_RE_ESCENARIO_ID = re.compile(r"^ESC-\d{6}$")


def indice_lotes_vacio() -> dict:
    """Índice nuevo, sin lotes registrados."""
    return {"version": INDICE_LOTES_VERSION,
            "firmas": {}, "lotes": {},
            "contadores": {"ultimo_escenario": 0, "ultimo_registro": 0}}


def cargar_indice_lotes(ruta: Path) -> dict:
    """Lee el índice JSON; si el archivo no existe devuelve índice vacío.

    Valida la estructura mínima además de la versión: un JSON sintácticamente
    válido pero incompleto o con tipos incorrectos se rechaza con
    ``ValueError`` claro (no con ``KeyError``/``TypeError`` posteriores)."""
    ruta = Path(ruta)
    if not ruta.exists():
        return indice_lotes_vacio()
    indice = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(indice, dict):
        raise ValueError("índice inválido: el JSON raíz no es un objeto")
    if indice.get("version") != INDICE_LOTES_VERSION:
        raise ValueError(
            f"versión de índice no admitida: {indice.get('version')!r}")
    for clave, tipo in (("firmas", dict), ("lotes", dict),
                        ("contadores", dict)):
        if not isinstance(indice.get(clave), tipo):
            raise ValueError(
                f"índice incompleto: {clave!r} ausente o no es {tipo.__name__}")
    for clave in ("ultimo_escenario", "ultimo_registro"):
        val = indice["contadores"].get(clave)
        if not isinstance(val, int) or isinstance(val, bool) or val < 0:
            raise ValueError(
                f"índice incompleto: contador {clave!r} inválido ({val!r})")
    for lote_id, info in indice["lotes"].items():
        if not isinstance(info, dict) or not all(
                isinstance(info.get(k), int) and not isinstance(
                    info.get(k), bool)
                for k in ("escenario_inicio", "escenario_fin",
                          "n_escenarios", "n_registros")):
            raise ValueError(
                f"índice incompleto: entrada de lote {lote_id!r} inválida")
    for clave, ref in indice["firmas"].items():
        if not (isinstance(ref, dict)
                and isinstance(ref.get("lote"), str)
                and isinstance(ref.get("escenario"), str)):
            raise ValueError(
                f"índice incompleto: entrada de firma inválida ({ref!r})")
    return indice


def guardar_indice_lotes(indice: dict, ruta: Path):
    """Persiste el índice con escritura atómica (tmp + ``os.replace``).

    Serializa antes de crear el temporal: si el índice no es JSON-able
    falla sin efectos laterales. El temporal vive en el mismo directorio
    del destino (mismo volumen → ``os.replace`` es atómico en Windows y
    POSIX). Si falla la escritura o el reemplazo, el archivo anterior
    queda intacto y el temporal se limpia."""
    ruta = Path(ruta)
    datos = json.dumps(indice, ensure_ascii=False, sort_keys=True,
                       indent=2) + "\n"
    _escribir_atomico(datos, ruta)


def _escribir_atomico(datos: str, ruta: Path):
    """Escribe ``datos`` en ``ruta`` vía tmp + ``os.replace``.

    El temporal vive en el mismo directorio del destino (mismo volumen →
    ``os.replace`` es atómico en Windows y POSIX). Si falla la escritura
    o el reemplazo, el archivo anterior queda intacto y el temporal se
    limpia. ``newline=""`` evita la traducción de fin de línea del modo
    texto: los bytes en disco son exactamente ``datos`` (hash
    verificable y determinista entre plataformas)."""
    fd, tmp = tempfile.mkstemp(dir=ruta.parent, prefix=ruta.name + ".",
                               suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(datos)
        os.replace(tmp, ruta)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def validar_indice_lotes(indice: dict) -> list:
    """Comprueba la consistencia interna del índice; devuelve errores.

    Rangos de escenarios/registros sin solapamiento ni huecos, contadores
    coherentes y cada firma apuntando a un lote registrado."""
    errores = []
    lotes, firmas = indice.get("lotes", {}), indice.get("firmas", {})
    fin_esc, fin_reg = 0, 0
    for lote_id, info in sorted(lotes.items(),
                                key=lambda kv: kv[1].get(
                                    "escenario_inicio", 0)):
        ini, fin = info.get("escenario_inicio"), info.get("escenario_fin")
        if ini is None or fin is None or ini > fin:
            errores.append(f"{lote_id}: rango de escenarios inválido "
                           f"{ini}..{fin}")
            continue
        if ini != fin_esc + 1:
            errores.append(f"{lote_id}: rango {ini}..{fin} no continúa "
                           f"el contador global ({fin_esc})")
        if info.get("n_escenarios") != fin - ini + 1:
            errores.append(f"{lote_id}: n_escenarios "
                           f"{info.get('n_escenarios')} ≠ rango")
        fin_esc = fin
        n_reg = info.get("n_registros", 0)
        if not isinstance(n_reg, int) or n_reg < 0:
            errores.append(f"{lote_id}: n_registros inválido {n_reg!r}")
        elif n_reg > 0:
            r_ini, r_fin = info.get("registro_inicio"), \
                info.get("registro_fin")
            if not (isinstance(r_ini, int) and isinstance(r_fin, int)
                    and r_ini <= r_fin):
                errores.append(f"{lote_id}: rango de registros inválido "
                               f"{r_ini}..{r_fin}")
            else:
                if n_reg != r_fin - r_ini + 1:
                    errores.append(f"{lote_id}: n_registros {n_reg} "
                                   "≠ rango")
                if r_ini != fin_reg + 1:
                    errores.append(f"{lote_id}: rango de registros "
                                   "no continúa el contador global")
                fin_reg = r_fin
    cont = indice.get("contadores", {})
    if cont.get("ultimo_escenario", 0) != fin_esc:
        errores.append("contador ultimo_escenario incoherente con rangos")
    if cont.get("ultimo_registro", 0) != fin_reg:
        errores.append("contador ultimo_registro incoherente con rangos")
    for clave, ref in firmas.items():
        if ref.get("lote") not in lotes:
            errores.append(f"firma {clave[:40]}… apunta a lote "
                           f"inexistente {ref.get('lote')!r}")
    return errores


def registrar_lote(indice: dict, escenarios: list[Escenario],
                   lote_id: str, n_registros_previstos: int = None) -> dict:
    """Inscribe un plan de escenarios en el índice (detecta colisiones).

    **Atómico en memoria:** primero valida todo el lote y solo después
    muta ``indice`` — si cualquier validación falla, el índice queda
    exactamente como estaba y el registro puede reintentarse.

    Errores bloqueantes: ``lote_id`` vacío o repetido, ``escenario_id``
    malformado, duplicado o fuera del rango esperado (hueco en la
    numeración global), firma ya emitida en otro lote o duplicada dentro
    del mismo lote, y ``n_registros_previstos`` negativo o no entero.

    ``n_registros_previstos`` es la estimación del plan (por defecto
    ``sum(n_variantes)``) — **no** reserva ids de registro: el rango
    SIN-###### se asigna con ``registrar_registros`` cuando los textos
    existen."""
    # --- fase 1: validación (el índice no se toca) --------------------
    if not lote_id:
        raise ValueError("lote_id obligatorio para registrar el lote")
    if not escenarios:
        raise ValueError("lote sin escenarios: nada que registrar")
    if lote_id in indice["lotes"]:
        raise ValueError(f"lote_id ya registrado: {lote_id!r}")
    if n_registros_previstos is None:
        n_registros_previstos = sum(e.n_variantes for e in escenarios)
    if (not isinstance(n_registros_previstos, int)
            or isinstance(n_registros_previstos, bool)
            or n_registros_previstos < 0):
        raise ValueError(
            f"n_registros_previstos inválido: {n_registros_previstos!r}")
    esperado = indice["contadores"]["ultimo_escenario"] + 1
    vistas = set()
    for esc in escenarios:
        if not _RE_ESCENARIO_ID.match(str(esc.escenario_id)):
            raise ValueError(
                f"escenario_id malformado: {esc.escenario_id!r} "
                "(esperado ESC-######)")
        if int(esc.escenario_id.split("-")[1]) != esperado:
            raise ValueError(
                f"{esc.escenario_id}: se esperaba "
                f"ESC-{esperado:06d} (hueco/colisión en numeración global)")
        esperado += 1
        if esc.lote_id and esc.lote_id != lote_id:
            raise ValueError(
                f"{esc.escenario_id}: lleva lote_id {esc.lote_id!r} "
                f"pero se registra como {lote_id!r}")
        clave = esc.firma.clave()
        if clave in vistas:
            raise ValueError(
                f"{esc.escenario_id}: firma duplicada dentro del lote")
        vistas.add(clave)
        if clave in indice["firmas"]:
            previa = indice["firmas"][clave]
            raise ValueError(
                f"{esc.escenario_id}: firma ya emitida en "
                f"{previa['escenario']} (lote {previa['lote']!r})")
    # --- fase 2: mutación (todas las validaciones pasaron) ------------
    n = len(escenarios)
    ini = indice["contadores"]["ultimo_escenario"] + 1
    for esc in escenarios:
        if not esc.lote_id:
            esc.lote_id = lote_id
        indice["firmas"][esc.firma.clave()] = {
            "lote": lote_id, "escenario": esc.escenario_id}
    indice["lotes"][lote_id] = {
        "escenario_inicio": ini, "escenario_fin": ini + n - 1,
        "n_escenarios": n,
        "n_registros_previstos": n_registros_previstos,
        "n_registros": 0,
        "registro_inicio": None, "registro_fin": None}
    indice["contadores"]["ultimo_escenario"] += n
    return indice


def clave_firma_desde_dict(d: dict) -> str:
    """Clave canónica de una firma serializada (dict del plan JSON).

    Replica ``Firma._canon`` sin construir ``Firma`` — permite verificar
    firmas de planes ya emitidos aunque el esquema de validación haya
    cambiado después (el índice solo necesita la clave, no la validez)."""
    canon = {
        "categoria": d["categoria"],
        "estado_hecho": d["estado_hecho"],
        "vector": sorted(d["vector"]),
        "causa": sorted(d["causa"]),
        "efectos": sorted(d["efectos"]),
        "accion_solicitada": sorted(d["accion_solicitada"]),
        "roles": sorted(list(r) for r in d["roles"]),
    }
    return json.dumps(canon, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def reemplazar_firmas_lote(indice: dict, lote_id: str,
                           escenarios: list[Escenario]) -> dict:
    """Reemplaza las firmas de ``lote_id`` conservando sus escenario_id.

    Uso previsto: regenerar el plan de un lote ya registrado cuando las
    firmas emitidas resultan inválidas (corrección del generador) — los
    ``escenario_id`` del lote **no** cambian, los contadores globales
    tampoco y el rango SIN-###### solo es válido si aún no se consumió.

    **Atómico en memoria:** valida todo antes de mutar; ante cualquier
    ``ValueError`` el índice queda exactamente como estaba.

    Rechaza (``ValueError``): lote inexistente; lote con registros ya
    confirmados (``n_registros > 0`` — reemplazar firmas con SIN asignados
    dejaría registros colgados de firmas inexistentes); escenario_id
    malformado, duplicado o fuera del rango registrado del lote; cantidad
    distinta de la registrada; firma duplicada dentro del candidato o ya
    emitida por **otro** lote; o firmas del lote que no mapean 1:1 con el
    rango (índice previo inconsistente).
    """
    # --- fase 1: validación (el índice no se toca) --------------------
    if lote_id not in indice["lotes"]:
        raise ValueError(f"lote no registrado: {lote_id!r}")
    info = indice["lotes"][lote_id]
    if info["n_registros"] > 0:
        raise ValueError(
            f"{lote_id}: tiene {info['n_registros']} registros "
            "confirmados — reemplazar firmas con SIN asignados rompería "
            "la trazabilidad; requiere procedimiento de anulación")
    ini, fin = info["escenario_inicio"], info["escenario_fin"]
    if len(escenarios) != info["n_escenarios"]:
        raise ValueError(
            f"{lote_id}: el candidato trae {len(escenarios)} escenarios "
            f"y el lote registra {info['n_escenarios']}")
    if not escenarios:
        raise ValueError("candidato vacío: nada que reemplazar")

    # pertenencia: las firmas registradas del lote mapean 1:1 con su rango
    propias = {ref["escenario"] for ref in indice["firmas"].values()
               if ref["lote"] == lote_id}
    esperadas = {f"ESC-{n:06d}" for n in range(ini, fin + 1)}
    if propias != esperadas:
        raise ValueError(
            f"{lote_id}: las firmas del índice no cubren el rango "
            f"{ini}..{fin} 1:1 (faltan {sorted(esperadas - propias)[:3]}, "
            f"sobran {sorted(propias - esperadas)[:3]}) — índice "
            "inconsistente, revisar antes de reemplazar")

    vistas = set()
    for i, esc in enumerate(escenarios):
        esperado = f"ESC-{ini + i:06d}"
        if not _RE_ESCENARIO_ID.match(str(esc.escenario_id)):
            raise ValueError(
                f"escenario_id malformado: {esc.escenario_id!r}")
        if esc.escenario_id != esperado:
            raise ValueError(
                f"{esc.escenario_id}: se esperaba {esperado} — el "
                "reemplazo conserva los ids del lote (sin renumerar)")
        if esc.lote_id and esc.lote_id != lote_id:
            raise ValueError(
                f"{esc.escenario_id}: lleva lote_id {esc.lote_id!r} "
                f"pero reemplaza {lote_id!r}")
        clave = esc.firma.clave()
        if clave in vistas:
            raise ValueError(
                f"{esc.escenario_id}: firma duplicada dentro del candidato")
        vistas.add(clave)
        previa = indice["firmas"].get(clave)
        if previa is not None and previa["lote"] != lote_id:
            raise ValueError(
                f"{esc.escenario_id}: firma ya emitida por el lote "
                f"{previa['lote']!r} ({previa['escenario']}) — colisión")
    # --- fase 2: mutación (todas las validaciones pasaron) ------------
    for clave in [k for k, r in indice["firmas"].items()
                  if r["lote"] == lote_id]:
        del indice["firmas"][clave]
    for esc in escenarios:
        if not esc.lote_id:
            esc.lote_id = lote_id
        indice["firmas"][esc.firma.clave()] = {
            "lote": lote_id, "escenario": esc.escenario_id}
    info["n_registros_previstos"] = sum(e.n_variantes
                                       for e in escenarios)
    return indice


def escenarios_desde_plan(plan: dict) -> list[Escenario]:
    """Reconstruye ``Escenario`` desde el dict del plan JSON.

    Instanciar ``Firma`` ejecuta ``__post_init__`` — un plan cuyas firmas
    violan las reglas vigentes se rechaza aquí (``ValueError``) antes de
    tocar índice o archivos."""
    escenarios = []
    for e in plan["escenarios"]:
        f = e["firma"]
        firma = Firma(
            categoria=f["categoria"], estado_hecho=f["estado_hecho"],
            vector=tuple(f["vector"]), causa=tuple(f["causa"]),
            efectos=tuple(f["efectos"]),
            roles=tuple(tuple(r) for r in f["roles"]),
            accion_solicitada=tuple(f["accion_solicitada"]))
        escenarios.append(Escenario(
            escenario_id=e["escenario_id"],
            grupo_particion=e.get("grupo_particion", e["escenario_id"]),
            firma=firma, n_variantes=e["n_variantes"],
            atributos=dict(e.get("atributos", {})),
            lote_id=e.get("lote_id", "")))
    return escenarios


# --- journal + bloqueo + recuperación del reemplazo de planes -----------
#
# La sustitución toca dos archivos (índice y plan); entre la escritura del
# primero y la del segundo un corte abrupto dejaría el sistema
# inconsistente. Para recuperarlo:
#
# * ``<indice>.journal`` — registro persistente de la transacción: hashes
#   sha256 originales y esperados de ambos archivos y el estado de cada
#   etapa (``en_curso`` → ``indice_escrito`` → ``plan_escrito`` →
#   ``completo``; ``abortado`` si se restauró). Se crea **antes** de
#   modificar nada y se actualiza con escritura atómica.
# * ``<indice>.lock`` — archivo de bloqueo creado con ``O_EXCL``:
#   impide dos ejecuciones simultáneas del reemplazo.
# * ``recuperar_transaccion_pendiente`` — al iniciar cualquier reemplazo:
#   si el journal marca una transacción incompleta, restaura índice y
#   plan desde ``.bak`` y verifica que recuperaron el hash original
#   antes de permitir otra operación.
#
# Recuperación manual (si el automático falla): copiar
# ``indice_lotes.json.bak`` → ``indice_lotes.json`` y
# ``plan_l1.json.bak`` → ``plan_l1.json``, borrar ``.journal`` y
# ``.lock``, y verificar ``validar_indice_lotes``.


def _sha256_archivo(ruta: Path) -> str:
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def _ruta_journal(ruta_indice: Path) -> Path:
    return Path(ruta_indice).with_name(ruta_indice.name + ".journal")


def _ruta_lock(ruta_indice: Path) -> Path:
    return Path(ruta_indice).with_name(ruta_indice.name + ".lock")


def _journal_guardar(journal: dict, ruta_journal: Path, estado: str = None):
    if estado:
        journal["estado"] = estado
    journal["actualizado"] = datetime.now(timezone.utc).isoformat()
    _escribir_atomico(
        json.dumps(journal, ensure_ascii=False, indent=2) + "\n",
        ruta_journal)


def _adquirir_lock(ruta_indice: Path):
    """Crea ``.lock`` de forma exclusiva; falla si ya existe.

    Un lock residual sin journal incompleto es ambiguo (podría ser una
    ejecución activa en la ventana mínima lock→journal): se rechaza con
    instrucción clara en vez de adivinar."""
    ruta_lock = _ruta_lock(ruta_indice)
    try:
        fd = os.open(str(ruta_lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise RuntimeError(
            f"existe {ruta_lock}: otra ejecución está en curso o quedó "
            "un lock residual. Si ningún proceso corre el reemplazo, "
            "ejecutar recuperar_transaccion_pendiente o borrar el .lock "
            "tras verificar el .journal")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(f"pid={os.getpid()} "
                f"{datetime.now(timezone.utc).isoformat()}\n")


def _liberar_lock(ruta_indice: Path):
    try:
        os.unlink(_ruta_lock(ruta_indice))
    except OSError:
        pass


def recuperar_transaccion_pendiente(ruta_indice: Path,
                                    ruta_plan: Path) -> dict | None:
    """Recupera una transacción de reemplazo interrumpida.

    Lee ``<indice>.journal``; si registra un estado incompleto compara
    primero los hashes actuales con los ``hash_original`` registrados:

    * Si **ambos** coinciden, la interrupción ocurrió antes de cualquier
      escritura (incluido antes de completar los backups): marca
      ``abortado`` y libera el lock **sin exigir backups**.
    * Si alguno difiere, exige que **ambos** ``.bak`` existan y verifiquen
      contra ``hash_original`` *antes de tocar nada*; recién entonces
      restaura ambos archivos y vuelve a verificar.

    Si el journal está ``completo`` o ``abortado`` solo limpia un lock
    residual. Sin journal no hace nada.

    Devuelve ``None`` si no había transacción, o un resumen
    ``{accion, estado_previo}`` con ``accion`` en ``sin_escrituras``,
    ``restaurado`` o ``limpieza_lock``. Lanza ``RuntimeError`` —sin
    sobrescribir nada y conservando journal y lock— si falta un backup
    o no verifica (recuperación manual requerida)."""
    ruta_indice, ruta_plan = Path(ruta_indice), Path(ruta_plan)
    ruta_journal = _ruta_journal(ruta_indice)
    if not ruta_journal.exists():
        return None
    journal = json.loads(ruta_journal.read_text(encoding="utf-8"))
    estado = journal.get("estado")
    if estado in ("completo", "abortado"):
        _liberar_lock(ruta_indice)            # lock residual post-corte
        return {"accion": "limpieza_lock", "estado_previo": estado}
    baks = journal["archivos"]
    archivos = (("indice", ruta_indice), ("plan", ruta_plan))
    intactos = all(
        ruta.exists()
        and _sha256_archivo(ruta) == baks[c]["hash_original"]
        for c, ruta in archivos)
    if intactos:
        _journal_guardar(journal, ruta_journal, estado="abortado")
        _liberar_lock(ruta_indice)
        return {"accion": "sin_escrituras", "estado_previo": estado}
    # hubo al menos una escritura: ambos backups deben verificar ANTES
    # de tocar los archivos (si no, detener sin sobrescribir nada)
    for clave, _ in archivos:
        meta = baks[clave]
        bak = Path(meta["backup"])
        if not bak.exists():
            raise RuntimeError(
                f"recuperación fallida: falta el backup {bak} "
                f"(journal {ruta_journal} marca {estado!r}) — restaurar "
                "manualmente antes de reintentar")
        if _sha256_archivo(bak) != meta["hash_original"]:
            raise RuntimeError(
                f"recuperación fallida: el backup {bak} no verifica "
                "contra el hash original del journal — no corresponde o "
                "quedó incompleto; revisar manualmente")
    for clave, ruta in archivos:
        shutil.copy2(baks[clave]["backup"], ruta)
        if _sha256_archivo(ruta) != baks[clave]["hash_original"]:
            raise RuntimeError(
                f"recuperación fallida: {ruta} no recuperó el hash "
                "original registrado en el journal — revisar "
                "manualmente")
    _journal_guardar(journal, ruta_journal, estado="abortado")
    _liberar_lock(ruta_indice)
    return {"accion": "restaurado", "estado_previo": estado}


def reemplazar_plan_lote(ruta_indice: Path, ruta_plan: Path,
                         ruta_plan_nuevo: Path) -> dict:
    """Sustituye el plan y las firmas de un lote registrado (transacción).

    Flujo: recupera cualquier transacción interrumpida previa; adquiere
    el ``.lock``; valida índice, plan vigente y plan nuevo; comprueba que
    cada firma del plan vigente está registrada en el índice bajo el
    mismo lote y ``escenario_id`` (pertenencia real); reconstruye las
    firmas del plan nuevo (``Firma.__post_init__`` aplica las reglas
    vigentes); ejecuta ``reemplazar_firmas_lote`` sobre una copia del
    índice; crea el ``.journal`` con hashes originales y esperados; y
    solo entonces escribe — backups ``.bak``, índice, plan — marcando
    cada etapa en el journal. Cierra verificando que ambos archivos
    quedaron con el hash esperado y que el índice es consistente.

    Ante cualquier ``ValueError`` o excepción **antes** de la primera
    escritura: ningún archivo se modifica. Ante una falla a mitad de
    escritura: restauración inmediata desde ``.bak``; y ante un corte
    abrupto del proceso: ``recuperar_transaccion_pendiente`` (ejecutada
    al inicio de la próxima llamada) restaura ambos archivos verificando
    hashes. ``.bak`` y ``.journal`` se conservan tras el éxito como
    evidencia de la transacción. Contadores y ``escenario_id`` del lote
    no cambian. Devuelve un resumen del reemplazo.
    """
    ruta_indice, ruta_plan, ruta_plan_nuevo = map(
        Path, (ruta_indice, ruta_plan, ruta_plan_nuevo))
    recuperar_transaccion_pendiente(ruta_indice, ruta_plan)
    _adquirir_lock(ruta_indice)
    ruta_journal = _ruta_journal(ruta_indice)
    try:
        indice = cargar_indice_lotes(ruta_indice)
        viejo = json.loads(ruta_plan.read_text(encoding="utf-8"))
        nuevo = json.loads(ruta_plan_nuevo.read_text(encoding="utf-8"))
        lote_id = viejo.get("lote_id")
        if lote_id != nuevo.get("lote_id"):
            raise ValueError(
                f"el plan nuevo trae lote_id {nuevo.get('lote_id')!r} "
                f"y el vigente {lote_id!r}")
        for e in viejo.get("escenarios", []):
            clave = clave_firma_desde_dict(e["firma"])
            ref = indice["firmas"].get(clave)
            if (ref is None or ref["lote"] != lote_id
                    or ref["escenario"] != e["escenario_id"]):
                raise ValueError(
                    f"{e.get('escenario_id')}: la firma del plan vigente "
                    "no coincide con el índice — el plan y el índice no "
                    "son el mismo lote; no se reemplaza")
        escenarios = escenarios_desde_plan(nuevo)
        idx2 = copy.deepcopy(indice)
        reemplazar_firmas_lote(idx2, lote_id, escenarios)
        errores = validar_indice_lotes(idx2)
        if errores:
            raise ValueError(
                f"el reemplazo dejaría el índice inconsistente: {errores}")

        bak_i = ruta_indice.with_name(ruta_indice.name + ".bak")
        bak_p = ruta_plan.with_name(ruta_plan.name + ".bak")
        datos_i = json.dumps(idx2, ensure_ascii=False, sort_keys=True,
                             indent=2) + "\n"
        datos_p = json.dumps(nuevo, ensure_ascii=False, indent=2) + "\n"
        journal = {
            "estado": "en_curso", "lote_id": lote_id,
            "inicio": datetime.now(timezone.utc).isoformat(),
            "archivos": {
                "indice": {
                    "ruta": str(ruta_indice), "backup": str(bak_i),
                    "hash_original": _sha256_archivo(ruta_indice),
                    "hash_esperado": hashlib.sha256(
                        datos_i.encode("utf-8")).hexdigest()},
                "plan": {
                    "ruta": str(ruta_plan), "backup": str(bak_p),
                    "hash_original": _sha256_archivo(ruta_plan),
                    "hash_esperado": hashlib.sha256(
                        datos_p.encode("utf-8")).hexdigest()}}}
        _journal_guardar(journal, ruta_journal)
        shutil.copy2(ruta_indice, bak_i)
        shutil.copy2(ruta_plan, bak_p)
        try:
            _escribir_atomico(datos_i, ruta_indice)
            _journal_guardar(journal, ruta_journal, "indice_escrito")
            _escribir_atomico(datos_p, ruta_plan)
            _journal_guardar(journal, ruta_journal, "plan_escrito")
        except BaseException:
            shutil.copy2(bak_i, ruta_indice)
            shutil.copy2(bak_p, ruta_plan)
            _journal_guardar(journal, ruta_journal, "abortado")
            raise

        # --- verificación final: índice y plan deben quedar consistentes
        if (_sha256_archivo(ruta_indice)
                != journal["archivos"]["indice"]["hash_esperado"]
                or _sha256_archivo(ruta_plan)
                != journal["archivos"]["plan"]["hash_esperado"]):
            raise RuntimeError(
                "verificación final: un archivo no quedó con el hash "
                "esperado — ejecutar recuperar_transaccion_pendiente")
        idx_final = cargar_indice_lotes(ruta_indice)
        errores = validar_indice_lotes(idx_final)
        if errores:
            raise RuntimeError(
                f"verificación final: índice inconsistente {errores} — "
                "ejecutar recuperar_transaccion_pendiente")
        plan_final = json.loads(ruta_plan.read_text(encoding="utf-8"))
        if plan_final.get("lote_id") != lote_id or len(
                plan_final.get("escenarios", [])) != len(escenarios):
            raise RuntimeError(
                "verificación final: el plan escrito no coincide con el "
                "candidato — ejecutar recuperar_transaccion_pendiente")
        _journal_guardar(journal, ruta_journal, "completo")
        return {
            "lote_id": lote_id,
            "firmas_reemplazadas": len(escenarios),
            "escenario_inicio":
                idx2["lotes"][lote_id]["escenario_inicio"],
            "escenario_fin": idx2["lotes"][lote_id]["escenario_fin"],
            "n_registros_previstos":
                idx2["lotes"][lote_id]["n_registros_previstos"],
            "backups": [str(bak_i), str(bak_p)],
            "journal": str(ruta_journal)}
    finally:
        _liberar_lock(ruta_indice)


def registrar_registros(indice: dict, lote_id: str, n: int) -> dict:
    """Confirma ``n`` registros emitidos y validados de un lote.

    Reserva el rango definitivo de ids SIN-###### **solo cuando los
    registros existen**: extiende ``registro_inicio/fin`` del lote y
    avanza ``ultimo_registro``. Puede llamarse varias veces por lote
    (generación por tandas); cada llamada añade ``n`` al confirmado.
    ``n_registros`` es lo efectivamente registrado y **nunca puede
    superar** ``n_registros_previstos``: un registro de más sería ajeno
    al plan (anomalía). El rechazo ocurre antes de cualquier mutación —
    el índice queda idéntico al estado previo."""
    if lote_id not in indice["lotes"]:
        raise ValueError(f"lote no registrado: {lote_id!r}")
    if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
        raise ValueError(f"n de registros inválido: {n!r}")
    info = indice["lotes"][lote_id]
    excedente = info["n_registros"] + n - info["n_registros_previstos"]
    if excedente > 0:
        raise ValueError(
            f"{lote_id}: confirmar {n} registros excede lo previsto "
            f"({info['n_registros']} + {n} > "
            f"{info['n_registros_previstos']}; sobran {excedente})")
    ini = indice["contadores"]["ultimo_registro"] + 1
    if info["registro_inicio"] is None:
        info["registro_inicio"] = ini
    info["registro_fin"] = ini + n - 1
    info["n_registros"] += n
    indice["contadores"]["ultimo_registro"] += n
    return indice


def planificar_lote(semilla: int, n_escenarios: int = 300,
                    lote_id: str = "", indice: dict = None) -> list[Escenario]:
    """Plan del lote: firmas únicas por categoría + escenarios numerados.

    Determinista: misma semilla → mismo plan (trazabilidad, Art. 10).
    Produce la **estructura** (firmas, ids opacos, atributos sorteados);
    los textos esperan la herramienta aprobada (G5). No escribe archivos.

    ``indice`` (opcional) es el índice de lotes previo: las firmas ya
    emitidas se excluyen del sorteo y la numeración de escenarios continúa
    el contador global — así dos lotes no colisionan ni repiten firmas."""
    rng = random.Random(semilla)
    previas = set(indice.get("firmas", {})) if indice else set()
    inicio = (indice["contadores"]["ultimo_escenario"] + 1
              if indice else 1)
    objetivo = firmas_objetivo(n_escenarios)
    firmas = []
    for categoria, cantidad in objetivo.items():
        unicas, intentos = set(), 0
        while len(unicas) < cantidad:
            intentos += 1
            if intentos > cantidad * 60:
                raise RuntimeError(
                    f"espacio de firmas insuficiente para {categoria}: "
                    f"{len(unicas)}/{cantidad} únicas")
            firma = sortear_firma(rng, categoria)
            clave = firma.clave()
            if clave in unicas or clave in previas:
                continue
            unicas.add(clave)
            firmas.append(firma)
    return construir_escenarios(rng, firmas, inicio=inicio,
                                lote_id=lote_id)


# ---------------------------------------------------------------------------
# PROMPT-01 (v1) — instanciación de la plantilla fija (docs/07 §9)
# ---------------------------------------------------------------------------

# Plantilla literal de docs/07 §9 — cualquier cambio crea PROMPT-01 v2 y
# exige actualizar `config_generacion` del lote (regla de versionado §9).
PROMPT01_V1 = (
    "Sos una persona que reporta un incidente de seguridad a un servicio de\n"
    "atención. Redactá **solo el texto del reporte**, en español, en primera\n"
    "persona, como `{perfil_redactor}`, para ser recibido por "
    "`{canal_recepcion}`.\n"
    "El reporte debe afirmar exactamente estos hechos y ningún otro:\n"
    "- vector: {vector}; causa: {causa}; efectos: {efectos}; "
    "estado: {estado_hecho}\n"
    "- actores y mecanismos: {roles}; pedido a la víctima: "
    "{accion_solicitada}\n"
    "- usuarios afectados declarados: {usuarios_afectados}; sector: "
    "{sector};\n"
    "  sistema afectado: {sistema_afectado}; fecha/hora del reporte: "
    "{fecha_hora}\n"
    "Si corresponde, usá los marcadores `.invalid`, `[CBU]`, `[TELÉFONO]`;\n"
    "nunca datos personales reales. No nombres la categoría ni uses jerga de\n"
    "clasificación. No agregues hechos que cambiarían la naturaleza del caso;\n"
    "no omitas los listados. {indicio_r6}")

# Decisión de instanciación documentada en data/lotes/L1/LEEME_generacion.md
# (docs/07 §5.2/§10.6: sin lista controlada vigente — la redacción elige
# valores coherentes con la firma; Devin los asienta desde el texto).
_SISTEMA_AFECTADO_AUTO = ("un sistema concreto coherente con el sector y el "
                        "vector declarados (lo elegís vos)")
_FECHA_HORA_AUTO = ("una fecha y hora coherentes con lo reportado "
                    "(las elegís vos)")
_INDICIO_R6 = ("el texto debe mostrar un indicio concreto cuya naturaleza "
               "no se puede determinar (P-A, docs/02 §12)")


def instanciar_prompt01(escenario: Escenario, variante: int,
                        sistema_afectado: str = _SISTEMA_AFECTADO_AUTO,
                        fecha_hora: str = _FECHA_HORA_AUTO) -> str:
    """Instancia PROMPT-01 v1 (docs/07 §9) para una variante del escenario.

    Rellenos fijos: multivalores separados por «; »; roles como
    «actor·mecanismo»; `accion_solicitada` vacía → «ninguna declarada»;
    `{indicio_r6}` vacío fuera de R6 y en R6 la instrucción P-A fija.
    ``sistema_afectado``/``fecha_hora`` siguen la decisión de
    instanciación vigente (la redacción los elige coherentes — §5.2).
    """
    f = escenario.firma
    return PROMPT01_V1.format(
        perfil_redactor=escenario.atributos["perfil_redactor"],
        canal_recepcion=escenario.atributos["canal_recepcion"],
        vector="; ".join(f.vector),
        causa="; ".join(f.causa),
        efectos="; ".join(f.efectos),
        estado_hecho=f.estado_hecho,
        roles="; ".join(f"{a}·{m}" for a, m in f.roles),
        accion_solicitada=("; ".join(f.accion_solicitada)
                           or "ninguna declarada"),
        usuarios_afectados=escenario.atributos["usuarios_afectados"],
        sector=escenario.atributos["sector"],
        sistema_afectado=sistema_afectado,
        fecha_hora=fecha_hora,
        indicio_r6=_INDICIO_R6 if f.categoria == "R6" else "")


def prompts_lote(escenarios: list[Escenario]) -> list[dict]:
    """Entradas `{escenario_id, variante, prompt}` para todo el lote —
    mismo formato que `prompts_prompt01.json` de L1."""
    return [{"escenario_id": e.escenario_id, "variante": v,
             "prompt": instanciar_prompt01(e, v)}
            for e in escenarios for v in range(1, e.n_variantes + 1)]


def sha256_prompt(prompt: str) -> str:
    """`sha256_prompt` del depósito: SHA-256 del texto del prompt UTF-8."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def redactar_texto(escenario: Escenario, variante: int,
                   rng: random.Random) -> str:
    """Genera el texto de la variante con la herramienta aprobada (G5).
    Debe afirmar exactamente los hechos de la firma (anti-contradicción, P-D)
    y usar marcadores .invalid/[CBU]/[TELÉFONO] (D10)."""
    raise NotImplementedError("pendiente de herramienta generativa (G5, tutor)")


def validar_lote(registros: list[Registro]) -> dict:
    """Validaciones del lote (docs/04 §6): firma única, anti-delación,
    dedup exacto + fusión por u, marcadores, trazabilidad completa.
    Devuelve el informe de validación para revisión de muestra (P-E)."""
    from validaciones_lote import validar_lote as _validar
    return _validar(registros)


def hash_lote(ruta: Path) -> str:
    """SHA-256 del archivo de lote para congelamiento y trazabilidad."""
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def main():
    raise NotImplementedError(
        "Generación bloqueada: requiere aprobación de G1, G3, G5 "
        "(tutor, Art. 10) — ver docs/04 §8.1")


if __name__ == "__main__":
    main()
