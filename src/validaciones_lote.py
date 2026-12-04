"""Validaciones del lote sintético (docs/04 §6) — verificación estructural.

Verifica un lote de ``Registro`` (o dicts equivalentes) **antes** de
particionar o entrenar. No genera ni modifica datos: es solo lectura
sobre el lote recibido.

Comprobaciones implementadas (docs/04 §6, ítems aplicables sin la
herramienta generativa):

- **Firma única (B4):** dos ``escenario_id`` distintos no pueden tener la
  misma combinación de hechos — la firma es la unidad de unicidad del
  escenario. Componentes según la tupla documental de docs/04 §1.1:
  categoría, estado, vector, causa, efectos, roles, accion_solicitada.
- **Coherencia de variante (P-D):** todos los registros de un
  ``escenario_id`` comparten los hechos de la firma y el
  ``grupo_particion``; una variante nunca cambia hechos.
- **Dedup exacto:** ningún texto normalizado se repite en escenarios
  distintos (la fusión por similitud ≥ ``u`` queda para E2 — pendiente
  del dato generado).
- **Trazabilidad (Art. 10):** ``semilla``, ``config_generacion`` e
  ``id`` presentes y bien formados en cada registro.
- **Marcadores (D10):** ningún correo, URL ni dominio real — toda
  entidad de red usa el marcador ``.invalid``.
- **Anti-delación (B2, solo señal):** distribución de cada atributo del
  reporte por categoría; un valor que aparece **solo** en una categoría
  se informa como advertencia (señal estadística para revisión humana,
  no prueba de fuga — limitación declarada).

Devuelve un informe dict con ``valido``, ``errores``, ``advertencias`` y
conteos — pensado para adjuntarse a la revisión de muestra (P-E).
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict

# Formatos opacos del diseño (docs/04 §1.1): ESC-000001 / SIN-000001.
_RE_ESCENARIO = re.compile(r"^ESC-\d{6}$")
_RE_REGISTRO = re.compile(r"^SIN-\d{6}$")

# Entidades de red: dominio tras '@' o en URL. Todo lo que no termine en
# '.invalid' es una entidad potencialmente real (D10 exige marcadores).
_RE_EMAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
_RE_URL = re.compile(r"https?://([\w-]+(?:\.[\w-]+)+)")
_RE_DOMINIO = re.compile(r"\bwww\.([\w-]+(?:\.[\w-]+)+)")

# Campos de diseño que no deben delatar la categoría (B2, docs/04 §2).
CAMPOS_ANTIDELACION = ("canal_recepcion", "sector", "perfil_redactor",
                       "usuarios_afectados", "horario_reporte")

# Campos obligatorios no vacíos del Registro (trazabilidad completa).
CAMPOS_OBLIGATORIOS = (
    "id", "texto", "escenario_id", "grupo_particion",
    "categoria_intencionada", "estado_hecho_intencionado",
    "config_generacion",
)


def _get(reg, campo, default=""):
    """Acceso uniforme: acepta dataclass/objeto o dict."""
    if isinstance(reg, dict):
        return reg.get(campo, default)
    return getattr(reg, campo, default)


def _norm(texto) -> str:
    """Normalización mínima para dedup: minúsculas + espacios colapsados
    (mismo criterio que ``similitud_textual.normalizar``, replicado aquí
    para no acoplar el validador al vectorizador)."""
    return re.sub(r"\s+", " ", str(texto).lower()).strip()


def _clave_firma(reg) -> tuple:
    """Tupla de hechos del registro — equivalente estructural de la firma
    (multivalores ordenados, misma semántica que ``Firma._canon``).

    Componentes según la tupla documental de unicidad (docs/04 §1.1):
    categoría, estado, vector, causa, efectos, roles, accion_solicitada
    — la clave es la tupla completa.
    """
    def tup(campo):
        val = _get(reg, campo, ())
        return tuple(sorted(val)) if val else ()
    return (
        _get(reg, "categoria_intencionada"),
        _get(reg, "estado_hecho_intencionado"),
        tup("vector_intencionado"),
        tup("causa"),
        tup("efectos"),
        tuple(sorted(tuple(r) for r in _get(reg, "roles", ()))),
        tup("accion_solicitada"),
    )


def _entidades_reales(texto: str) -> list:
    """Dominios de red del texto que no usan el marcador .invalid."""
    hallados = []
    for rex in (_RE_EMAIL, _RE_URL, _RE_DOMINIO):
        for dominio in rex.findall(texto):
            if not dominio.lower().endswith(".invalid"):
                hallados.append(dominio)
    return hallados


def validar_lote(registros) -> dict:
    """Valida el lote y devuelve el informe para revisión (P-E).

    ``errores`` = violaciones estructurales del diseño (bloquean).
    ``advertencias`` = señales estadísticas o de estilo que requieren
    revisión humana sin ser necesariamente defectos.
    """
    registros = list(registros)
    errores, advertencias = [], []
    por_categoria = Counter()
    ids, escenarios = set(), defaultdict(list)
    firma_por_escenario, escenario_por_firma = {}, {}
    texto_por_registro = {}
    delacion = defaultdict(lambda: defaultdict(set))  # campo→valor→cats

    for i, reg in enumerate(registros):
        donde = _get(reg, "id") or f"registro[{i}]"

        # -- campos obligatorios -------------------------------------
        for campo in CAMPOS_OBLIGATORIOS:
            valor = _get(reg, campo)
            if valor in (None, "", ()):
                errores.append(f"{donde}: campo obligatorio vacío {campo!r}")
        if _get(reg, "semilla") is None:
            errores.append(f"{donde}: semilla ausente (trazabilidad)")
        variante = _get(reg, "variante")
        if not isinstance(variante, int) or not (1 <= variante <= 3):
            errores.append(f"{donde}: variante fuera de [1,3]: {variante!r}")

        # -- formatos opacos (trazabilidad) ----------------------------
        rid, esc = _get(reg, "id"), _get(reg, "escenario_id")
        if rid and not _RE_REGISTRO.match(str(rid)):
            errores.append(f"{donde}: id no opaco {rid!r} (esperado SIN-######)")
        if esc and not _RE_ESCENARIO.match(str(esc)):
            errores.append(f"{donde}: escenario_id no opaco {esc!r}")
        if rid in ids:
            errores.append(f"{donde}: id de registro duplicado")
        ids.add(rid)
        escenarios[esc].append(reg)
        por_categoria[_get(reg, "categoria_intencionada")] += 1

        # -- firma única (B4) ----------------------------------------
        firma = _clave_firma(reg)
        if esc in firma_por_escenario:
            if firma_por_escenario[esc] != firma:
                errores.append(
                    f"{donde}: variante cambia hechos de la firma (P-D)")
        else:
            firma_por_escenario[esc] = firma
        if firma in escenario_por_firma and escenario_por_firma[firma] != esc:
            errores.append(
                f"{donde}: firma duplicada con {escenario_por_firma[firma]}")
        else:
            escenario_por_firma[firma] = esc

        # -- dedup exacto cross-escenario ----------------------------
        texto = str(_get(reg, "texto") or "")
        texto_por_registro[donde] = _norm(texto)

        # -- marcadores D10 -------------------------------------------
        for dominio in _entidades_reales(texto):
            errores.append(
                f"{donde}: entidad de red sin marcador .invalid: {dominio}")

        # -- anti-delación: distribuciones ---------------------------
        cat = _get(reg, "categoria_intencionada")
        for campo in CAMPOS_ANTIDELACION:
            valor = _get(reg, campo)
            if valor:
                delacion[campo][valor].add(cat)

    # dedup exacto: mismo texto normalizado en escenarios distintos
    dueños = defaultdict(set)
    for reg in registros:
        dueños[_norm(str(_get(reg, "texto") or ""))].add(
            _get(reg, "escenario_id"))
    for texto, escs in dueños.items():
        if texto and len(escs) > 1:
            errores.append(
                f"texto duplicado exacto en escenarios {sorted(escs)}")

    # grupo_particion coherente dentro del escenario
    for esc, regs in escenarios.items():
        grupos = {_get(r, "grupo_particion") for r in regs}
        if len(grupos) > 1:
            errores.append(
                f"{esc}: registros con grupo_particion distinto "
                f"{sorted(grupos)}")

    # anti-delación: valor exclusivo de una sola categoría (señal B2)
    for campo, valores in delacion.items():
        for valor, cats in valores.items():
            if len(cats) == 1:
                advertencias.append(
                    f"posible delación: {campo}={valor!r} solo aparece en "
                    f"{sorted(cats)}")

    return {
        "total": len(registros),
        "escenarios": len(escenarios),
        "grupos": len({_get(r, "grupo_particion") for r in registros}),
        "por_categoria": dict(por_categoria),
        "valido": not errores,
        "errores": errores,
        "advertencias": advertencias,
    }
