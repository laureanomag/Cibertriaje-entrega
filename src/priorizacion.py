"""Priorización por impacto y urgencia — regla de ``docs/02`` §9.

Implementa exactamente la regla de priorización especificada en
``docs/02_taxonomia_y_reglas_de_etiquetado.md``, sección 9.  **No
modifica** ese documento ni inventa información.

Fundamento científico (referido por ``docs/02`` §9):
- Factores de priorización inspirados en la Guía de la Disposición
  3/2023 [G]: criticidad del activo (§5.1.1, p. 7), impacto
  (§5.1.2, p. 9) y urgencia (§5.1, p. 6).
- **[G] no prescribe esta regla**: es propia del proyecto, con
  ponderaciones iguales (AF + EX + C) verificadas analíticamente en
  §9.4.

Fundamento técnico:
- Python 3.12.15, sin dependencias externas.
- Enumeración exhaustiva de completaciones para valores desconocidos
  (§9.3), con 324 entradas posibles (48 completas).

Limitaciones documentadas:
- La categoría del incidente **no** es una entrada de la priorización.
- El campo ``activo_critico`` depende de listas de activos críticos por
  sector que **no existen** (pendiente T7b de ``docs/02`` §11).  Sin
  ellas, ``activo_critico`` vale ``desconocido`` en la práctica: nunca se
  infiere un valor.
- ``individual`` y ``varios`` producen siempre el mismo impacto en esta
  versión; solo ``organización`` lo modifica.
- La regla no valida la utilidad operativa de la matriz (§9.5).
"""

from __future__ import annotations

from itertools import product
from typing import NamedTuple

# ---------------------------------------------------------------------------
# Valores admitidos (§9.1)
# ---------------------------------------------------------------------------

#: Valores conocidos de cada campo, en el orden de la especificación.
VALORES = {
    "activo_critico":               ("no", "sí"),
    "servicio_afectado":            ("no", "sí"),
    "datos_o_dinero_comprometidos": ("no", "sí"),
    "alcance":                      ("individual", "varios", "organización"),
    "en_curso":                     ("no", "sí"),
}

#: Valor especial que indica información faltante.
DESCONOCIDO = "desconocido"

#: Todos los valores admitidos para cada campo (conocidos + desconocido).
VALORES_CON_DESCONOCIDO = {
    campo: vals + (DESCONOCIDO,) for campo, vals in VALORES.items()
}

# ---------------------------------------------------------------------------
# Niveles de impacto, urgencia y prioridad (§9.2)
# ---------------------------------------------------------------------------

IMPACTO = ("Bajo", "Medio", "Alto")
URGENCIA = ("Normal", "Alta")
PRIORIDAD = ("Baja", "Media", "Alta", "Crítica")

#: Índice numérico de cada nivel de prioridad (Baja=0 … Crítica=3).
_IDX_PRIORIDAD = {p: i for i, p in enumerate(PRIORIDAD)}

# ---------------------------------------------------------------------------
# Funciones de cálculo (§9.2)
# ---------------------------------------------------------------------------


class ResultadoPrioridad(NamedTuple):
    """Resultado completo del cálculo de priorización.

    Attributes
    ----------
    prioridad_min : str
        Nivel de prioridad mínimo posible (``P_min``).
    prioridad_max : str
        Nivel de prioridad máximo posible (``P_max``).
    impacto_min : str
        Nivel de impacto mínimo posible.
    impacto_max : str
        Nivel de impacto máximo posible.
    urgencia_min : str
        Nivel de urgencia mínimo posible.
    urgencia_max : str
        Nivel de urgencia máximo posible.
    determinada : bool
        ``True`` si ``P_min == P_max`` (la prioridad está determinada
        pese a los datos faltantes).
    campos_faltantes : tuple[str, ...]
        Nombres de los campos con valor ``desconocido``.
    """
    prioridad_min: str
    prioridad_max: str
    impacto_min: str
    impacto_max: str
    urgencia_min: str
    urgencia_max: str
    determinada: bool
    campos_faltantes: tuple[str, ...]


def _af(s: str, d: str) -> int:
    """Afectación confirmada (§9.2): ``(S = sí) ∨ (D = sí)``."""
    return 1 if s == "sí" or d == "sí" else 0


def _ex(a: str, l: str) -> int:
    """Exposición (§9.2): ``(A = sí) ∨ (L = organización)``."""
    return 1 if a == "sí" or l == "organización" else 0


def _impacto(af: int, ex: int) -> str:
    """Impacto (§9.2): Bajo si ninguna, Medio si una, Alto si ambas."""
    return IMPACTO[af + ex]


def _urgencia(c: str) -> str:
    """Urgencia (§9.2): Alta si ``en_curso = sí``; Normal si no."""
    return "Alta" if c == "sí" else "Normal"


#: Matriz de prioridad indexada por (impacto, urgencia) — §9.2.
_MATRIZ: dict[tuple[str, str], str] = {
    ("Bajo",  "Normal"): "Baja",
    ("Bajo",  "Alta"):   "Media",
    ("Medio", "Normal"): "Media",
    ("Medio", "Alta"):   "Alta",
    ("Alto",  "Normal"): "Alta",
    ("Alto",  "Alta"):   "Crítica",
}


def _prioridad_completa(a: str, s: str, d: str, l: str, c: str) -> tuple[str, str, str]:
    """Calcula (prioridad, impacto, urgencia) para una entrada completa."""
    af = _af(s, d)
    ex = _ex(a, l)
    imp = _impacto(af, ex)
    urg = _urgencia(c)
    return _MATRIZ[(imp, urg)], imp, urg


def _completaciones(entrada: dict[str, str]) -> list[dict[str, str]]:
    """Genera ``Comp(x)`` (§9.3): todas las completaciones de los
    campos desconocidos con sus valores conocidos.

    Cada ``desconocido`` se reemplaza por **todos** sus valores
    conocidos.  Si no hay desconocidos, devuelve la entrada tal cual.
    """
    campos_desc = [c for c, v in entrada.items() if v == DESCONOCIDO]
    if not campos_desc:
        return [dict(entrada)]
    opciones = [VALORES[c] for c in campos_desc]
    resultado = []
    for combinacion in product(*opciones):
        copia = dict(entrada)
        for campo, valor in zip(campos_desc, combinacion):
            copia[campo] = valor
        resultado.append(copia)
    return resultado


def _validar_entrada(entrada: dict[str, str]) -> None:
    """Valida que la entrada tenga los 5 campos con valores admitidos."""
    if not isinstance(entrada, dict):
        raise TypeError(
            f"la entrada debe ser un dict, se recibió {type(entrada).__name__}")
    campos_requeridos = set(VALORES)
    campos_presentes = set(entrada)
    faltantes = campos_requeridos - campos_presentes
    if faltantes:
        raise ValueError(
            f"campos faltantes en la entrada: {', '.join(sorted(faltantes))}")
    extras = campos_presentes - campos_requeridos
    if extras:
        raise ValueError(
            f"campos no reconocidos: {', '.join(sorted(extras))}")
    for campo, valor in entrada.items():
        admitidos = VALORES_CON_DESCONOCIDO[campo]
        if valor not in admitidos:
            raise ValueError(
                f"valor {valor!r} no admitido para {campo!r}; "
                f"admitidos: {admitidos}")


def calcular_prioridad(entrada: dict[str, str]) -> ResultadoPrioridad:
    """Calcula la prioridad de atención según ``docs/02`` §9.

    Parameters
    ----------
    entrada : dict[str, str]
        Diccionario con exactamente cinco campos:
        ``activo_critico``, ``servicio_afectado``,
        ``datos_o_dinero_comprometidos``, ``alcance``, ``en_curso``.
        Cada valor es uno de los valores conocidos del campo **o**
        ``"desconocido"``.

    Returns
    -------
    ResultadoPrioridad
        Tupla nombrada con ``prioridad_min``, ``prioridad_max``,
        ``impacto_min``, ``impacto_max``, ``urgencia_min``,
        ``urgencia_max``, ``determinada`` y ``campos_faltantes``.

    Raises
    ------
    ValueError
        Si la entrada tiene campos faltantes, campos extra o valores
        no admitidos.

    Notes
    -----
    **No se asume ningún valor por defecto** para los campos
    desconocidos (§9.3).  Se enumeran todas las completaciones posibles
    y se toman los extremos del rango.

    La función es **determinista** y no depende del orden de los
    campos en el diccionario.
    """
    _validar_entrada(entrada)

    campos_faltantes = tuple(
        c for c in VALORES if entrada[c] == DESCONOCIDO)

    comps = _completaciones(entrada)
    resultados = [
        _prioridad_completa(
            e["activo_critico"], e["servicio_afectado"],
            e["datos_o_dinero_comprometidos"], e["alcance"],
            e["en_curso"])
        for e in comps
    ]

    prioridades = [r[0] for r in resultados]
    impactos = [r[1] for r in resultados]
    urgencias = [r[2] for r in resultados]

    p_min = min(prioridades, key=lambda p: _IDX_PRIORIDAD[p])
    p_max = max(prioridades, key=lambda p: _IDX_PRIORIDAD[p])
    i_min = min(impactos, key=lambda i: IMPACTO.index(i))
    i_max = max(impactos, key=lambda i: IMPACTO.index(i))
    u_min = min(urgencias, key=lambda u: URGENCIA.index(u))
    u_max = max(urgencias, key=lambda u: URGENCIA.index(u))

    return ResultadoPrioridad(
        prioridad_min=p_min,
        prioridad_max=p_max,
        impacto_min=i_min,
        impacto_max=i_max,
        urgencia_min=u_min,
        urgencia_max=u_max,
        determinada=(p_min == p_max),
        campos_faltantes=campos_faltantes,
    )


def presentar(resultado: ResultadoPrioridad) -> str:
    """Formato de presentación ``D-B`` de ``docs/02`` §9.3.4.

    *\"Prioridad posible: P_min – P_max. Máximo posible: P_max (no
    confirmado). Falta: …\"*

    Si la prioridad está determinada, omite la marca de no confirmado.
    """
    if resultado.determinada:
        texto = f"Prioridad: {resultado.prioridad_min}."
    else:
        texto = (
            f"Prioridad posible: {resultado.prioridad_min} – "
            f"{resultado.prioridad_max}. "
            f"Máximo posible: {resultado.prioridad_max} (no confirmado)."
        )
    if resultado.campos_faltantes:
        texto += f" Falta: {', '.join(resultado.campos_faltantes)}."
    return texto


# ---------------------------------------------------------------------------
# Orden de la cola (§9.3.5)
# ---------------------------------------------------------------------------


def clave_orden(resultado: ResultadoPrioridad,
                fecha_ingreso: str = "",
                identificador: str = "") -> tuple:
    """Clave de ordenamiento para la cola de atención (§9.3.5).

    Orden: ``P_max`` (de mayor a menor), luego ``P_min`` (de mayor a
    menor), luego ``fecha_ingreso`` (ascendente), luego
    ``identificador`` (ascendente).

    La tupla está diseñada para ``sorted(..., key=clave_orden)`` con
    el criterio de que un valor **menor** de tupla indica **mayor**
    prioridad (va primero en la cola).
    """
    return (
        -_IDX_PRIORIDAD[resultado.prioridad_max],   # mayor P_max primero
        -_IDX_PRIORIDAD[resultado.prioridad_min],   # mayor P_min primero
        fecha_ingreso,                               # más antiguo primero
        identificador,                               # desempate estable
    )
