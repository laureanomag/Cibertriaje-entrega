"""Pruebas del módulo de inferencia del clasificador (``src/inferencia.py``).

Contratos verificados sobre los artefactos operativos de
``models/baseline_v3/`` (sin reentrenar, solo lectura):

- Los tres artefactos cargan y τ* es el valor fijado en
  ``tau_estrella_v3.json``.
- El directorio operativo es ``models/baseline_v3`` y los nombres de
  artefacto son los ``*_v3``: baseline_v2 no es un fallback.
- Un reporte del dominio sintético ES produce ``clasificado`` con
  categoría R1–R6 y ``confianza ≥ τ*``.
- La confianza es la probabilidad calibrada máxima y la categoría es el
  argmax del mismo vector (categoría y confianza nunca divergen).
- Un texto fuera de dominio produce ``derivada_baja_confianza`` con
  ``categoria=None`` — la abstención no afirma una categoría.
- Artefactos faltantes → ``FileNotFoundError``; entrada no ``str`` →
  ``TypeError``.

Se saltan si falta el stack de ML o los artefactos — el servicio degrada
a ``pendiente_clasificador`` en ese caso (verificado en test_triaje).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

pytest.importorskip("joblib")
pytest.importorskip("sklearn")

import inferencia  # noqa: E402

pytestmark = pytest.mark.skipif(
    not inferencia.artefactos_disponibles(),
    reason="artefactos de models/baseline_v3 no disponibles")

# Texto del dominio sintético (reporte de phishing, ES): clasifica con
# confianza alta (verificado: p_max ≈ 0,98 sobre baseline_v3).
TEXTO_DOMINIO = ("Recibimos un correo que pedía las credenciales del "
                 "usuario.")
# Texto fuera de dominio: confianza calibrada ≈ 0,34 < τ* — abstención
# holgada, no depende del margen.
TEXTO_OOD = "Lorem ipsum dolor sit amet, consectetur adipiscing elit."

CATEGORIAS = {f"R{i}" for i in range(1, 7)}
TAU_FIJADO = 0.7454419550511542  # tau_estrella_v3.json (artefacto fijado)


# ---------------------------------------------------------------------------
# Carga de artefactos
# ---------------------------------------------------------------------------

def test_artefactos_cargan_y_tau_es_el_fijado():
    pipe, cal, tau = inferencia._cargar(str(inferencia.DIRECTORIO_MODELO))
    assert tau == pytest.approx(TAU_FIJADO)
    assert set(cal.classes_) == CATEGORIAS
    # el conjunto aprobado incluye el pipeline sin calibrar
    assert set(pipe.classes_) == CATEGORIAS


def test_carga_cacheada_misma_instancia():
    a = inferencia._cargar(str(inferencia.DIRECTORIO_MODELO))
    b = inferencia._cargar(str(inferencia.DIRECTORIO_MODELO))
    assert a is b  # lru_cache: una sola deserialización por directorio


def test_directorio_sin_artefactos_rechazado(tmp_path):
    with pytest.raises(FileNotFoundError, match="artefacto"):
        inferencia.clasificar(TEXTO_DOMINIO, directorio=tmp_path)


def test_artefactos_disponibles_detecta_faltantes(tmp_path):
    assert not inferencia.artefactos_disponibles(tmp_path)
    assert inferencia.artefactos_disponibles()


def test_modelo_operativo_es_baseline_v3():
    """El directorio por defecto y los artefactos esperados son los v3."""
    assert inferencia.DIRECTORIO_MODELO.name == "baseline_v3"
    for nombre in (inferencia.ARCHIVO_MODELO, inferencia.ARCHIVO_CALIBRADO,
                   inferencia.ARCHIVO_TAU):
        assert nombre.endswith("_v3.joblib") or nombre.endswith(
            "_v3.json"), nombre


def test_baseline_v2_no_es_fallback():
    """Un directorio con artefactos v2 (nombres sin ``_v3``) no se carga
    como sustituto: exige los artefactos v3 o degrada a error."""
    ruta_v2 = inferencia.RAIZ / "models" / "baseline_v2"
    if not ruta_v2.is_dir():
        pytest.skip("models/baseline_v2 no existe en este entorno")
    with pytest.raises(FileNotFoundError, match="artefacto"):
        inferencia.clasificar(TEXTO_DOMINIO, directorio=ruta_v2)


# ---------------------------------------------------------------------------
# Clasificación sobre el dominio del modelo
# ---------------------------------------------------------------------------

def test_reporte_del_dominio_se_clasifica():
    r = inferencia.clasificar(TEXTO_DOMINIO)
    assert r["estado"] == inferencia.ESTADO_CLASIFICADO
    assert r["categoria"] in CATEGORIAS
    assert r["modelo"] == inferencia.MODELO_NOMBRE


def test_confianza_es_la_probabilidad_calibrada_maxima():
    r = inferencia.clasificar(TEXTO_DOMINIO)
    assert 0.0 <= r["confianza"] <= 1.0
    assert r["confianza"] >= r["umbral_tau"]
    assert r["umbral_tau"] == pytest.approx(TAU_FIJADO)


def test_categoria_es_el_argmax_del_vector_calibrado():
    """La categoría afirmada y la confianza salen del mismo vector."""
    _, cal, _ = inferencia._cargar(str(inferencia.DIRECTORIO_MODELO))
    proba = cal.predict_proba([TEXTO_DOMINIO])[0]
    esperada = str(cal.classes_[int(proba.argmax())])
    r = inferencia.clasificar(TEXTO_DOMINIO)
    assert r["categoria"] == esperada
    assert r["confianza"] == pytest.approx(float(proba.max()))


# ---------------------------------------------------------------------------
# Abstención por baja confianza (τ*)
# ---------------------------------------------------------------------------

def test_baja_confianza_deriva_sin_categoria():
    r = inferencia.clasificar(TEXTO_OOD)
    assert r["estado"] == inferencia.ESTADO_DERIVADA
    assert r["categoria"] is None           # no se afirma una categoría
    assert r["confianza"] < r["umbral_tau"]
    assert "revisión humana" in r["motivo"]


def test_limite_del_umbral_respetado():
    """La regla es exactamente p_max ≥ τ*: verificación sobre varios textos."""
    _, cal, tau = inferencia._cargar(str(inferencia.DIRECTORIO_MODELO))
    textos = [TEXTO_DOMINIO, TEXTO_OOD,
              "El servidor no responde y los equipos quedaron cifrados."]
    for t in textos:
        p_max = float(cal.predict_proba([t])[0].max())
        r = inferencia.clasificar(t)
        if p_max >= tau:
            assert r["estado"] == inferencia.ESTADO_CLASIFICADO
            assert r["categoria"] in CATEGORIAS
        else:
            assert r["estado"] == inferencia.ESTADO_DERIVADA
            assert r["categoria"] is None


# ---------------------------------------------------------------------------
# Validación de entrada
# ---------------------------------------------------------------------------

def test_texto_no_str_rechazado():
    with pytest.raises(TypeError):
        inferencia.clasificar(123)
