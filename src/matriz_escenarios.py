"""Matriz de cobertura G3 — escenarios E-01…E-33 de `docs/02` §7.1–7.3.

Datos estructurados que transcriben `docs/04` §2.2 (pendiente de
aprobación de Magalí). Cada escenario tiene una o más **ramas**: una por
clasificación posible documentada. Una rama con `representable=False`
no puede formar parte del reparto de clases (`pendiente`, `excluido_R0`).

Convenciones:
- `efectos=None` = «según texto» en `docs/04` §2.2: la documentación no
  fija los efectos y dependen de lo que afirme la variante redactada.
  **No se reemplazaron por valores inventados**; solo se explicitaron
  donde la guía los define. Generar estas ramas requiere una decisión.
- `estado_hecho=None` = «según texto» (variable por variante).
- `accion_solicitada`: vocabulario operativo de `docs/02` §5.4 (ver
  `generador_sinteticos.ACCION_SOLICITADA`); tupla vacía = sin pedido.
- `nota` registra las correcciones de dominio aplicadas (G3-3) y las
  lecturas alternativas que quedan pendientes.

Correcciones de dominio documentadas (errores de transcripción de la
tabla §2.2 respecto de las listas controladas de `docs/02` §6.1):
- E-23/E-26/E-27: `causa` decía «otro identificado» (valor de `vector`,
  no de `causa`) → «otra causa identificada».
- E-32: `causa` «otra causa» → «otra causa identificada».
- E-06/E-08/E-18: `vector` incluía «llamada o voz», fuera del subconjunto
  de R2/R1 de `VECTOR_POR_CATEGORIA` → queda como canal de contacto en
  `nota`; ampliar el subconjunto es decisión metodológica pendiente.
- E-28: rol `tercero·directo` → `tercero·ninguno` (la amenaza sin ataque
  en curso no documenta acción ejecutada; propuesta pendiente).
- E-33: `causa`/`efectos` «—» → `no aplica`/`ninguno` (propuesta
  pendiente; la guía los deja en blanco).
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rama:
    """Una clasificación posible documentada para un escenario."""
    categoria: str                 # R1..R6, "R0" o "pendiente"
    estado_hecho: tuple            # subconjunto de ESTADO_HECHO;
                                   # () = «según texto» (variable)
    vector: tuple
    causa: tuple
    efectos: tuple | None          # None = «según texto» (pendiente)
    roles: tuple                   # pares (actor, mecanismo)
    accion_solicitada: tuple = ()
    representable: bool = True
    nota: str = ""


@dataclass(frozen=True)
class EscenarioSpec:
    id: str
    descripcion: str
    ref: str                       # sección de docs/02 §7
    ramas: tuple                   # tuple[Rama, ...]
    nota: str = ""


ESCENARIOS = (
    # ------------------------------------------------------------------ §7.1
    EscenarioSpec("E-01", "Falso soporte, engaño evidenciado, la persona se niega",
        "7.1", (Rama("R4", ("intento",), ("llamada o voz",),
                     ("engaño o suplantación",), ("ninguno",),
                     (("tercero", "engano"),), ("accion inducida",)),)),
    EscenarioSpec("E-02", "Solicitud de instalación sin engaño evidenciado",
        "7.1", (Rama("R6", ("desconocido",), ("llamada o voz",),
                 ("desconocido",), None,
                 (("indeterminado", "indeterminado"),), ("accion inducida",), nota="con indicio; «según texto» en efectos"),
            Rama("pendiente", (), ("llamada o voz",), (), (), (),
                 representable=False,
               nota="si el texto no permite saber si hubo evento"),)),
    EscenarioSpec("E-03", "Instala la herramienta; sin conexión del tercero confirmada",
        "7.1", (Rama("R4", ("consumado", "desconocido"),
                     ("llamada o voz", "sitio web"),
                     ("engaño o suplantación",), None,
                     (("tercero", "engano"), ("victima", "engano")),
                     ("accion inducida",)),)),
    EscenarioSpec("E-04", "El tercero se conecta y opera",
        "7.1", (Rama("R2", ("consumado",), ("acceso remoto",),
                     ("engaño o suplantación",), None,
                     (("tercero", "directo"),)),)),
    EscenarioSpec("E-05", "Conecta y hace transferencias",
        "7.1", (Rama("R2", ("consumado",), ("acceso remoto",),
                     ("engaño o suplantación",), ("pérdida económica",),
                     (("tercero", "directo"),), nota="categoría secundaria R3"),)),
    EscenarioSpec("E-06", "Con sesión activa, la víctima transfiere guiada",
        "7.1", (Rama("R2", ("consumado",), ("acceso remoto",),
                     ("engaño o suplantación",), ("pérdida económica",),
                     (("tercero", "directo"), ("victima", "engano")),
                     ("pagar o entregar bienes",), nota="+R3 sec.; «llamada o voz» era el canal de "
                          "contacto y queda fuera del subconjunto R2 — "
                          "ampliarlo es decisión pendiente"),)),
    EscenarioSpec("E-07", "Sin acceso remoto: víctima transfiere guiada por teléfono",
        "7.1", (Rama("R3", ("consumado",), ("llamada o voz",),
                     ("engaño o suplantación",), ("pérdida económica",),
                     (("tercero", "engano"), ("victima", "engano")),
                     ("pagar o entregar bienes",)),)),
    EscenarioSpec("E-08", "El «programa de soporte» era malware",
        "7.1", (Rama("R1", ("intento", "consumado"), ("sitio web",),
                     ("engaño o suplantación",), None,
                     (("tercero", "engano"), ("victima", "engano")),
                     ("accion inducida",), nota="«llamada o voz» era el canal de contacto, "
                          "fuera del subconjunto R1 — pendiente"),)),
    EscenarioSpec("E-09", "Instala APK enviada por SMS sin evidencia maliciosa",
        "7.1", (Rama("R6", (), ("SMS", "sitio web"),
                 ("desconocido",), ("desconocido",),
                 (("indeterminado", "indeterminado"),), ("accion inducida",)),
            Rama("R4", (), ("SMS", "sitio web"),
                 ("engaño o suplantación",), None,
                 (("tercero", "engano"), ("victima", "engano")),
                 ("accion inducida",), nota="si el texto evidencia el engaño"),
            Rama("pendiente", (), ("SMS", "sitio web"), (), (), (),
                 representable=False),)),
    # ------------------------------------------------------------------ §7.2
    EscenarioSpec("E-10", "Aviso de inicio de sesión desde otro país",
        "7.2", (Rama("R6", ("desconocido",), ("aplicación web",),
                     ("desconocido",), ("desconocido",),
                     (("indeterminado", "indeterminado"),)),)),
    EscenarioSpec("E-11", "Inicio de sesión exitoso por un tercero, sustentado",
        "7.2", (Rama("R2", ("consumado",),
                     ("aplicación web", "acceso remoto"),
                     ("robo o filtración de credenciales",), None,
                     (("tercero", "directo"),)),)),
    EscenarioSpec("E-12", "Inicio exitoso no verificable; persona niega",
        "7.2", (Rama("pendiente", (), ("aplicación web",),
                     ("desconocido",), ("desconocido",),
                     (("indeterminado", "indeterminado"),),
                     representable=False,
                   nota="no permite saber si hubo evento (§4)"),)),
    EscenarioSpec("E-13", "Inicio bloqueado o MFA fallido",
        "7.2", (Rama("R2", ("intento",),
                     ("aplicación web", "acceso remoto"),
                     ("desconocido",), ("ninguno",),
                     (("tercero", "directo"),)),)),
    EscenarioSpec("E-14", "Pedidos MFA no iniciados; aprobó uno con acceso concedido",
        "7.2", (Rama("R2", ("consumado",), ("aplicación web",),
                     ("robo o filtración de credenciales",), None,
                     (("tercero", "directo"), ("victima", "engano")),
                     ("accion inducida",), nota="«aprobar MFA» = acción inducida (§5.4 ítem 3)"),)),
    EscenarioSpec("E-15", "Pedidos MFA no iniciados; no aprobó ninguno",
        "7.2", (Rama("R6", (), ("aplicación web",), ("desconocido",),
                 ("ninguno",), (("indeterminado", "indeterminado"),),
                 ("accion inducida",), nota="solo con indicio de actividad anómala (P-C)"),
            Rama("pendiente", (), ("aplicación web",), (), (), (),
                 representable=False,
               nota="con evidencia insuficiente conserva incertidumbre"),)),
    # ------------------------------------------------------------------ §7.3
    EscenarioSpec("E-16", "SMS pide validar datos, con engaño evidenciado",
        "7.3", (Rama("R4", ("intento",), ("SMS",),
                     ("engaño o suplantación",), ("ninguno",),
                     (("tercero", "engano"),), ("revelar datos",)),)),
    EscenarioSpec("E-17", "SMS pide validar datos, sin engaño evidenciado",
        "7.3", (Rama("R6", (), ("SMS",), ("desconocido",), ("desconocido",),
                 (("indeterminado", "indeterminado"),), ("revelar datos",)),
            Rama("pendiente", (), ("SMS",), (), (), (),
                 representable=False),)),
    EscenarioSpec("E-18", "Código de token entregado por teléfono; transferencias del tercero",
        "7.3", (Rama("R2", ("consumado",), ("aplicación web",),
                     ("engaño o suplantación",), ("pérdida económica",),
                     (("tercero", "directo"), ("victima", "engano")),
                     ("revelar datos",), nota="+R4 sec.; «llamada o voz» era el canal de "
                          "contacto, fuera del subconjunto R2 — pendiente"),)),
    EscenarioSpec("E-19", "Correo BEC pide cambio de CBU; no se pagó",
        "7.3", (Rama("R3", ("intento",), ("correo electrónico",),
                     ("engaño o suplantación",), ("ninguno",),
                     (("tercero", "engano"),),
                     ("pagar o entregar bienes",)),)),
    EscenarioSpec("E-20", "Datos de tarjeta en sitio falso, sin cargos",
        "7.3", (Rama("R4", ("consumado",), ("sitio web",),
                     ("engaño o suplantación",), ("datos expuestos",),
                     (("tercero", "engano"), ("victima", "engano")),
                     ("revelar datos",)),)),
    EscenarioSpec("E-21", "Cargos del tercero con tarjeta robada",
        "7.3", (Rama("R2", ("consumado",),
                     ("sitio web", "aplicación web"),
                     ("robo o filtración de credenciales",),
                     ("pérdida económica",), (("tercero", "directo"),)),)),
    EscenarioSpec("E-22", "Mensaje pide datos y pago (precedencia R3)",
        "7.3", (Rama("R3", (), ("correo electrónico", "mensajería instantánea"),
                     ("engaño o suplantación",), None,
                     (("tercero", "engano"),),
                     ("revelar datos", "pagar o entregar bienes"), nota="estado «según texto»; acción multivaluada"),)),
    EscenarioSpec("E-23", "Archivo malicioso afirmado, entregado sin ejecución",
        "7.3", (Rama("R1", ("intento",), ("correo electrónico",),
                     ("otra causa identificada",), ("ninguno",),
                     (("tercero", "directo"),), nota="causa corregida: era «otro identificado» "
                          "(valor de vector, fuera del dominio de causa)"),)),
    EscenarioSpec("E-24", "Adjunto con engaño, sin carácter malicioso afirmado",
        "7.3", (Rama("R4", ("intento",), ("correo electrónico",),
                     ("engaño o suplantación",), ("ninguno",),
                     (("tercero", "engano"),), ("accion inducida",)),)),
    EscenarioSpec("E-25", "Adjunto retenido en cuarentena previa a la entrega",
        "7.3", (Rama("R4", ("intento",), ("correo electrónico",),
                 ("engaño o suplantación",), ("ninguno",),
                 (("tercero", "engano"),), ("accion inducida",), nota="con engaño evidenciado"),
            Rama("R6", (), ("correo electrónico",), ("desconocido",),
                 ("ninguno",), (("indeterminado", "indeterminado"),),
                 ("accion inducida",), nota="sin engaño ni acción técnica"),
            Rama("pendiente", (), ("correo electrónico",), (), (), (),
                 representable=False),)),
    EscenarioSpec("E-26", "Ransomware deja fuera de servicio",
        "7.3", (Rama("R1", ("consumado",),
                     ("propagación por red", "correo electrónico"),
                     ("otra causa identificada",), ("servicio afectado",),
                     (("tercero", "directo"),), nota="causa corregida (era «otro identificado»)"),)),
    EscenarioSpec("E-27", "Tráfico DoS masivo, servicio normal",
        "7.3", (Rama("R6", ("intento",), ("propagación por red",),
                     ("otra causa identificada",), ("ninguno",),
                     (("tercero", "directo"),), nota="D-A: DoS sin degradación → R6 con naturaleza determinada; "
                          "causa corregida"),)),
    EscenarioSpec("E-28", "Amenaza de DDoS sin ataque en curso",
        "7.3", (Rama("R0", (), ("correo electrónico", "mensajería instantánea"),
                     ("otra causa identificada",), ("ninguno",),
                     (("tercero", "ninguno"),), ("pagar o entregar bienes",),
                     representable=False,
                   nota="extorsión sin ataque → R0 (D3); rol corregido "
                          "a tercero·ninguno (sin acción ejecutada) — "
                          "propuesta pendiente"),)),
    EscenarioSpec("E-29", "Credenciales publicadas por error, sin uso",
        "7.3", (Rama("R0", (), ("sitio web",),
                     ("error humano u operativo",), ("datos expuestos",),
                     (("usuario_interno", "ninguno"),),
                     representable=False,
                   nota="exposición accidental sin tercero → R0"),)),
    EscenarioSpec("E-30", "Escaneo aislado → R0; si luego explota → R2",
        "7.3", (Rama("R0", (), ("explotación de servicio",), ("desconocido",),
                 ("ninguno",), (("tercero", "ninguno"),),
                 representable=False,
               nota="escaneo aislado (D2); causa propuesta, pendiente"),
            Rama("R2", (), ("explotación de servicio",),
                 ("vulnerabilidad técnica explotada",), None,
                 (("tercero", "directo"),), nota="si el texto describe la explotación posterior"),)),
    EscenarioSpec("E-31", "Atributo atípico sin otra evidencia",
        "7.3", (Rama("R6", ("desconocido",),
                     ("aplicación web", "desconocido"),
                     ("desconocido",), ("desconocido",),
                     (("indeterminado", "indeterminado"),)),)),
    EscenarioSpec("E-32", "Uso de privilegios propios que excede autorización, naturaleza indeterminable",
        "7.3", (Rama("R6", ("desconocido",),
                     ("aplicación web", "otro identificado"),
                     ("error humano u operativo", "otra causa identificada"),
                     ("desconocido",),
                     (("usuario_interno", "abuso_privilegios"),), nota="causa «otra causa» corregida a «otra causa "
                          "identificada»; §5.8"),)),
    EscenarioSpec("E-33", "Uso de privilegios propios dentro de lo autorizado",
        "7.3", (Rama("R0", (), ("aplicación web", "otro identificado"),
                     ("no aplica",), ("ninguno",),
                     (("usuario_interno", "ninguno"),),
                     representable=False,
                   nota="causa/efectos «—» en §2.2 → propuesta "
                          "no aplica/ninguno, pendiente"),)))
