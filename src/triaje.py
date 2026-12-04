"""Servicio de triaje de reportes de ciberseguridad.

Conecta el ingreso de un reporte con el procesamiento disponible y
produce la **ficha técnica de triaje** del anteproyecto: identificador,
categoría, prioridad, campos de entrada, fecha y estado de revisión.

Alcance honesto (sin inventar predicciones):

- **Clasificación:** ``clasificar_texto`` delega en ``inferencia`` el
  baseline_v3 operativo (``models/baseline_v3/`` — SVM lineal calibrado
  sigmoide + τ*). Con ``p_max ≥ τ*`` la ficha lleva la categoría R1–R6
  estimada con su confianza; con ``p_max < τ*`` el estado es
  ``derivada_baja_confianza`` y **no se afirma categoría** — el caso va
  a revisión humana. Si el stack de ML o los artefactos no están
  disponibles en el entorno, el estado es ``pendiente_clasificador``
  con el motivo explícito (degradación honesta, nunca una predicción
  simulada).
- **Priorización:** regla completa de ``docs/02`` §9 vía
  :func:`priorizacion.calcular_prioridad`. Los cinco campos se completan
  **solo con lo que afirma el texto o el formulario** (§9.1); lo que el
  reporte no dice queda ``desconocido`` — nunca se infiere. La
  categoría estimada **no** es una entrada de la priorización.
- **Revisión humana:** toda ficha nace ``pendiente de revisión humana``.
  El sistema asiste al analista; no decide por él.

Solo depende de ``priorizacion`` (stdlib) en importación directa: el
stack de ML se importa de forma opcional y, si falta, el servicio sigue
importable y usable con el estado ``pendiente_clasificador``.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from priorizacion import (DESCONOCIDO, VALORES, VALORES_CON_DESCONOCIDO,
                          calcular_prioridad, clave_orden, presentar)
from relaciones import analizar_reporte, resumen_incidente

try:
    import inferencia as _inferencia
except ImportError:  # sin stack de ML en este entorno
    _inferencia = None

# ---------------------------------------------------------------------------
# Estados y constantes del servicio
# ---------------------------------------------------------------------------

#: Estado de revisión de toda ficha nueva (anteproyecto: apoyo al
#: análisis humano — la revisión no es opcional).
ESTADO_REVISION_PENDIENTE = "pendiente de revisión humana"

#: Los cinco campos de entrada de la priorización (``docs/02`` §9.1).
CAMPOS_ENTRADA = tuple(VALORES.keys())

#: Estado de la clasificación cuando el modelo no está disponible en
#: el entorno (sin stack de ML o sin los artefactos de baseline_v3).
ESTADO_CLASIFICADOR_PENDIENTE = "pendiente_clasificador"

#: Campos descriptivos del reporte que prevé el anteproyecto (p. 5):
#: ``canal``, ``sector``, ``sistema_afectado``, ``impacto``,
#: ``usuarios_afectados``. Se capturan y se muestran en la ficha pero
#: **no** alimentan la priorización (docs/02 §9.1 la define solo con
#: sus cinco campos). Los vocabularios controlados quedan pendientes de
#: la matriz G3.
CAMPOS_REPORTE = ("canal", "sector", "sistema_afectado", "impacto",
                  "usuarios_afectados")


def campos_vacios() -> dict[str, str]:
    """Los cinco campos de §9.1 en ``desconocido`` (nada afirmado)."""
    return {c: DESCONOCIDO for c in CAMPOS_ENTRADA}


def _validar_campos(campos: dict) -> dict[str, str]:
    """Completa los campos faltantes con ``desconocido`` y valida valores.

    Un campo ausente significa «el formulario no lo afirmó» (§9.1), no
    un error. Un campo extra o un valor fuera de la lista controlada sí
    es error, porque rompe la trazabilidad con la especificación.
    """
    if not isinstance(campos, dict):
        raise TypeError(
            f"campos_prioridad debe ser un dict, se recibió "
            f"{type(campos).__name__}")
    extras = set(campos) - set(CAMPOS_ENTRADA)
    if extras:
        raise ValueError(
            f"campos no reconocidos: {', '.join(sorted(extras))}; "
            f"admitidos: {', '.join(CAMPOS_ENTRADA)}")
    for campo, valor in campos.items():
        if not isinstance(valor, str):
            raise TypeError(
                f"valor de {campo!r} debe ser str, se recibió "
                f"{type(valor).__name__}")
        if valor not in VALORES_CON_DESCONOCIDO[campo]:
            raise ValueError(
                f"valor {valor!r} no admitido para {campo!r}; "
                f"admitidos: {VALORES_CON_DESCONOCIDO[campo]}")
    completo = campos_vacios()
    completo.update(campos)
    return completo


def _resultado_sin_clasificador(motivo: str) -> dict:
    """Resultado honesto cuando el clasificador no está disponible.

    ``categoria=None`` con estado ``pendiente_clasificador``: la ficha
    comunica que no hubo inferencia y por qué — nunca una predicción
    simulada.
    """
    return {
        "categoria": None,
        "estado": ESTADO_CLASIFICADOR_PENDIENTE,
        "confianza": None,
        "umbral_tau": None,
        "modelo": None,
        "motivo": motivo,
    }


def clasificar_texto(texto: str) -> dict:
    """Clasifica el texto con el baseline_v3 operativo si está disponible.

    Delega en :func:`inferencia.clasificar`: ``p_max ≥ τ*`` devuelve la
    categoría R1–R6 con ``estado=clasificado``; ``p_max < τ*`` devuelve
    ``categoria=None`` con ``estado=derivada_baja_confianza`` (el sistema
    no afirma una categoría). Si el stack de ML o los artefactos del
    modelo no existen en el entorno, devuelve
    ``estado=pendiente_clasificador`` con el motivo explícito — el
    servicio degrada honestamente en lugar de simular una predicción.
    Errores distintos de dependencias o artefactos faltantes se propagan:
    son fallos reales del modelo, no estados operativos.
    """
    if _inferencia is None:
        return _resultado_sin_clasificador(
            "clasificador no disponible en este entorno: falta el stack "
            "de ML (joblib/scikit-learn)")
    try:
        return _inferencia.clasificar(texto)
    except FileNotFoundError as exc:
        return _resultado_sin_clasificador(str(exc))


def _id_reporte(texto: str, fecha_iso: str) -> str:
    """Identificador determinístico ``REP-<sha256[:12]>`` de texto+fecha."""
    huella = hashlib.sha256(f"{texto}¦{fecha_iso}".encode("utf-8"))
    return f"REP-{huella.hexdigest()[:12]}"


def _parsear_fecha(fecha) -> datetime:
    """Valida ``fecha_ingreso`` y la normaliza a UTC.

    Acepta ``str`` ISO 8601 o ``datetime``; exige zona horaria explícita
    — un instante sin huso es ambiguo y rompería el orden de la cola
    (§9.3.5 ordena por fecha de ingreso). Las cadenas se normalizan a
    UTC para que el orden por antigüedad compare instantes reales, no
    representaciones locales.
    """
    if isinstance(fecha, datetime):
        dt = fecha
    elif isinstance(fecha, str):
        try:
            dt = datetime.fromisoformat(fecha)
        except ValueError:
            raise ValueError(
                f"fecha_ingreso inválida: {fecha!r} — se espera ISO 8601 "
                f"con zona horaria (p. ej. '2026-11-28T18:00:00+00:00')")
    else:
        raise TypeError(
            f"fecha debe ser str ISO 8601 o datetime, se recibió "
            f"{type(fecha).__name__}")
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(
            f"fecha_ingreso sin zona horaria: {fecha!r} — el instante "
            f"sería ambiguo para el orden de la cola")
    return dt.astimezone(timezone.utc)


def _campo_descriptivo(nombre: str, valor) -> str | None:
    """Valida un campo descriptivo del reporte (str o ``None``)."""
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise TypeError(
            f"{nombre} debe ser str o None, se recibió "
            f"{type(valor).__name__}")
    return valor


def procesar_reporte(texto: str, campos: dict | None = None,
                     reporte_id: str | None = None,
                     fecha: str | datetime | None = None,
                     origen: str = "ingreso manual",
                     canal: str | None = None,
                     sector: str | None = None,
                     sistema_afectado: str | None = None,
                     impacto: str | None = None,
                     usuarios_afectados: str | None = None) -> dict:
    """Ingresa un reporte y devuelve su ficha técnica de triaje.

    Parameters
    ----------
    texto : str
        Texto del reporte (obligatorio, no vacío). Se conserva tal cual;
        la ficha registra lo afirmado, no lo inferido.
    campos : dict | None
        Subconjunto de los cinco campos de §9.1 con valores admitidos.
        Los ausentes quedan ``desconocido``. ``None`` = nada afirmado.
    reporte_id : str | None
        Identificador externo; si falta se genera ``REP-…``
        determinístico a partir de ``texto`` + ``fecha``.
    fecha : str | datetime | None
        Fecha de ingreso: ISO 8601 **con zona horaria** o ``datetime``
        con ``tzinfo``; se normaliza a UTC (ver :func:`_parsear_fecha`).
        Si falta, ``datetime.now(UTC)``.
    origen : str
        Procedencia del reporte (manual, formulario, fuente externa).
    canal, sector, sistema_afectado, impacto, usuarios_afectados : str | None
        Campos descriptivos del reporte (anteproyecto p. 5). Se
        registran y se muestran; **no** alimentan la priorización
        (``alcance`` es la entrada de §9.1 que aproxima escala).

    Returns
    -------
    dict
        Ficha JSON-serializable con las claves del anteproyecto:
        ``id``, ``fecha_ingreso``, ``categoria``, ``prioridad``,
        ``campos_entrada``, ``estado_revision``; más ``texto``
        (descripción), ``canal``, ``sector``, ``sistema_afectado``,
        ``impacto``, ``usuarios_afectados``, ``clasificacion``,
        ``origen``, ``requiere_revision_humana`` y ``avisos``.
    """
    if not isinstance(texto, str):
        raise TypeError(
            f"texto debe ser str, se recibió {type(texto).__name__}")
    if not texto.strip():
        raise ValueError("el reporte no tiene texto: nada que triar")
    dt = _parsear_fecha(
        fecha if fecha is not None else datetime.now(timezone.utc))
    fecha_iso = dt.isoformat()
    if reporte_id is None:
        reporte_id = _id_reporte(texto, fecha_iso)

    campos_completos = _validar_campos(campos or {})
    resultado = calcular_prioridad(campos_completos)
    clasificacion = clasificar_texto(texto)
    analisis = analizar_reporte(texto)

    avisos = []
    if clasificacion["categoria"] is None:
        avisos.append(f"categoría no asignada: {clasificacion['motivo']}")
    else:
        avisos.append(clasificacion["motivo"])
    if resultado.campos_faltantes:
        avisos.append(
            "campos de prioridad sin información afirmada: "
            + ", ".join(resultado.campos_faltantes))

    return {
        "id": reporte_id,
        "fecha_ingreso": fecha_iso,
        "origen": origen,
        "texto": texto,
        "canal": _campo_descriptivo("canal", canal),
        "sector": _campo_descriptivo("sector", sector),
        "sistema_afectado": _campo_descriptivo(
            "sistema_afectado", sistema_afectado),
        "impacto": _campo_descriptivo("impacto", impacto),
        "usuarios_afectados": _campo_descriptivo(
            "usuarios_afectados", usuarios_afectados),
        "categoria": clasificacion["categoria"],
        "resumen": resumen_incidente(
            clasificacion["categoria"], clasificacion["estado"],
            sistema_afectado, canal),
        "clasificacion": {
            "estado": clasificacion["estado"],
            "confianza": clasificacion["confianza"],
            "umbral_tau": clasificacion["umbral_tau"],
            "modelo": clasificacion["modelo"],
            "alternativas": clasificacion.get("alternativas", []),
            "motivo": clasificacion["motivo"],
        },
        # Análisis textual determinista (src/relaciones.py) — NO es la
        # predicción del modelo: cada vínculo lleva origen
        # "analisis_textual" (o "revision_humana" si la agrega la
        # analista) y la evidencia que lo justificó.
        "categorias_relacionadas": analisis["categorias_relacionadas"],
        "phishing": analisis["phishing"],
        "indicadores": analisis["indicadores"],
        "seniales": analisis["seniales"],
        "observaciones_analista": None,
        "campos_entrada": campos_completos,
        "prioridad": {
            "min": resultado.prioridad_min,
            "max": resultado.prioridad_max,
            "impacto_min": resultado.impacto_min,
            "impacto_max": resultado.impacto_max,
            "urgencia_min": resultado.urgencia_min,
            "urgencia_max": resultado.urgencia_max,
            "determinada": resultado.determinada,
            "campos_faltantes": list(resultado.campos_faltantes),
            "presentacion": presentar(resultado),
        },
        "estado_revision": ESTADO_REVISION_PENDIENTE,
        "requiere_revision_humana": True,
        "avisos": avisos,
    }


def ordenar_fichas(fichas: list[dict]) -> list[dict]:
    """Ordena la cola de atención según ``docs/02`` §9.3.5.

    ``P_max`` descendente, luego ``P_min`` descendente, luego fecha de
    ingreso ascendente, luego identificador. Recalcula el resultado de
    prioridad desde ``campos_entrada`` (determinista) — la ficha guarda
    la presentación, no el objeto.

    La fecha se compara como **instante real** (``datetime`` en UTC),
    no como cadena: dos fichas con huso distinto pero mismo instante
    quedan en el orden correcto. Una ficha con ``fecha_ingreso``
    inválida o sin huso lanza ``ValueError`` — el orden de la cola no
    puede depender de un instante ambiguo.
    """
    def clave(ficha):
        resultado = calcular_prioridad(ficha["campos_entrada"])
        pref = clave_orden(resultado)  # (-idx_P_max, -idx_P_min, "", "")
        return (pref[0], pref[1],
                _parsear_fecha(ficha["fecha_ingreso"]), ficha["id"])
    return sorted(fichas, key=clave)


def ficha_a_json(ficha: dict) -> str:
    """Serialización estable de la ficha (UTF-8, claves ordenadas)."""
    return json.dumps(ficha, ensure_ascii=False, sort_keys=True)
