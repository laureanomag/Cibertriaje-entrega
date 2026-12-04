"""Inferencia del clasificador operativo (baseline_v3) para el triaje.

Carga los artefactos fijados de ``models/baseline_v3/`` — los únicos
autorizados para la clasificación del prototipo. baseline_v2 queda
conservado en ``models/baseline_v2/`` como antecedente histórico y
**no** es un fallback: si faltan los artefactos v3 el estado es
``pendiente_clasificador``, nunca una carga silenciosa de v2.

- ``modelo_svm_lineal_v3.joblib`` — pipeline TF-IDF ``char_wb`` 3–5 +
  ``LinearSVC`` ajustado sobre ``pool_sel`` + ``val_sub`` (selección por
  macro-F1 OOF: 0,9245 vs NB 0,5890; test único: macro-F1 0,9615).
- ``modelo_svm_lineal_cal_v3.joblib`` — ``CalibratedClassifierCV``
  sigmoide con CV interna agrupada (D-9 ratificada por Brier OOF en v2)
  sobre el mismo conjunto: produce ``predict_proba`` y la categoría por
  argmax.
- ``tau_estrella_v3.json`` — τ* = 0,7454 estimado en ``val_sub`` para
  ``c* = 0,80`` (parámetro operativo D-1, IC95 bootstrap
  [0,712; 0,773]).

Regla operativa (``docs/04`` §4.1, D-1):

- ``p_max ≥ τ*`` → estado ``clasificado`` con la categoría R1–R6 del
  argmax de las probabilidades calibradas (la misma fuente que ``p_max``,
  así categoría y confianza nunca divergen).
- ``p_max < τ*`` → estado ``derivada_baja_confianza``: el sistema **no
  afirma** una categoría (``categoria=None``) y deriva a revisión humana.
  La abstención es también el detector de fuera de dominio verificado en
  la evaluación OM (92,4 % de abstención sobre texto inglés).

La categoría estimada **no** alimenta la priorización (``docs/02`` §9 la
define solo con sus cinco campos) ni sustituye la revisión humana, que
sigue siendo obligatoria para toda ficha.

El texto se pasa **sin normalización adicional**: el modelo fue
entrenado y evaluado sobre el texto crudo del reporte y el
``TfidfVectorizer`` del pipeline aplica su propio preprocesado — alterar
la entrada desviaría la inferencia de lo medido.

Este módulo es el único punto del servicio que importa el stack de ML:
``triaje`` lo invoca de forma diferida y degrada a
``pendiente_clasificador`` si faltan las dependencias o los artefactos.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib

RAIZ = Path(__file__).resolve().parent.parent

#: Directorio por defecto de los artefactos aprobados (modelo operativo).
DIRECTORIO_MODELO = RAIZ / "models" / "baseline_v3"

ARCHIVO_MODELO = "modelo_svm_lineal_v3.joblib"
ARCHIVO_CALIBRADO = "modelo_svm_lineal_cal_v3.joblib"
ARCHIVO_TAU = "tau_estrella_v3.json"

#: Estados de clasificación que produce la inferencia.
ESTADO_CLASIFICADO = "clasificado"
ESTADO_DERIVADA = "derivada_baja_confianza"

#: Nombre del modelo seleccionado en baseline_v3 (trazabilidad).
MODELO_NOMBRE = "svm_lineal"


def artefactos_disponibles(
        directorio: Path | str = DIRECTORIO_MODELO) -> bool:
    """``True`` si los tres artefactos del modelo existen en ``directorio``."""
    d = Path(directorio)
    return all((d / a).is_file()
               for a in (ARCHIVO_MODELO, ARCHIVO_CALIBRADO, ARCHIVO_TAU))


@lru_cache(maxsize=4)
def _cargar(directorio: str):
    """Carga (una sola vez por directorio) los tres artefactos fijados.

    Devuelve ``(pipe, calibrado, tau)``. La inferencia usa ``calibrado``
    porque categoría y confianza salen del mismo vector de probabilidad
    — es el comportamiento selectivo evaluado en test; ``pipe`` (modelo
    sin calibrar de las métricas globales) queda cargado como parte del
    conjunto aprobado. Lanza ``FileNotFoundError`` si falta algún
    artefacto — el servicio la traduce al estado
    ``pendiente_clasificador`` con motivo explícito.
    """
    d = Path(directorio)
    rutas = {a: d / a
             for a in (ARCHIVO_MODELO, ARCHIVO_CALIBRADO, ARCHIVO_TAU)}
    for nombre, ruta in rutas.items():
        if not ruta.is_file():
            raise FileNotFoundError(
                f"artefacto del clasificador no encontrado: {ruta} "
                f"(esperado {nombre} en {d})")
    pipe = joblib.load(rutas[ARCHIVO_MODELO])
    calibrado = joblib.load(rutas[ARCHIVO_CALIBRADO])
    tau = float(json.loads(rutas[ARCHIVO_TAU].read_text(
        encoding="utf-8"))["tau"])
    return pipe, calibrado, tau


def clasificar(texto: str,
               directorio: Path | str = DIRECTORIO_MODELO) -> dict:
    """Clasifica el texto del reporte con el baseline_v3 operativo.

    Parameters
    ----------
    texto : str
        Texto del reporte (no vacío; ``triaje`` ya lo valida).
    directorio : Path | str
        Directorio de artefactos (por defecto ``models/baseline_v3``).

    Returns
    -------
    dict
        ``categoria`` (R1–R6 o ``None``), ``estado``
        (``clasificado``/``derivada_baja_confianza``), ``confianza``
        (p_max calibrada), ``umbral_tau``, ``modelo`` y ``motivo``.

    Raises
    ------
    TypeError
        Si ``texto`` no es ``str``.
    FileNotFoundError
        Si falta algún artefacto del modelo.
    """
    if not isinstance(texto, str):
        raise TypeError(
            f"texto debe ser str, se recibió {type(texto).__name__}")
    _, calibrado, tau = _cargar(str(Path(directorio)))
    version = Path(directorio).name  # trazabilidad honesta del origen

    proba = calibrado.predict_proba([texto])[0]
    i_max = int(proba.argmax())
    p_max = float(proba[i_max])
    predicha = str(calibrado.classes_[i_max])

    # Distribución calibrada completa — salida del modelo, trazable.
    # La ficha la muestra como «alternativas del modelo»: probabilidad,
    # no relación semántica (las relaciones viven en `relaciones.py`).
    alternativas = [
        {"categoria": str(calibrated_class), "probabilidad": float(p)}
        for calibrated_class, p in sorted(
            zip(calibrado.classes_, proba), key=lambda t: -t[1])[:3]
    ]

    if p_max >= tau:
        return {
            "categoria": predicha,
            "estado": ESTADO_CLASIFICADO,
            "confianza": p_max,
            "umbral_tau": tau,
            "modelo": MODELO_NOMBRE,
            "alternativas": alternativas,
            "motivo": (
                f"categoría estimada por {MODELO_NOMBRE} ({version}) "
                f"con confianza calibrada {p_max:.3f} ≥ τ* {tau:.4f} — "
                "estimación sujeta a revisión humana"),
        }
    return {
        "categoria": None,
        "estado": ESTADO_DERIVADA,
        "confianza": p_max,
        "umbral_tau": tau,
        "modelo": MODELO_NOMBRE,
        "alternativas": alternativas,
        "motivo": (
            f"confianza calibrada máxima {p_max:.3f} < τ* {tau:.4f}: "
            "el sistema no afirma una categoría y deriva el reporte a "
            "revisión humana"),
    }
