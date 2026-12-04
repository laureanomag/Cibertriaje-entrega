"""Pruebas del pipeline TF-IDF + clasificadores base (maquinaria, no estudio).

Los datos son **fixtures de test** construidos en el propio test — no
provienen del lote sintético (bloqueado por G1/G3/G5) ni de OM; existen
solo para verificar que la maquinaria funciona.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import clasificacion as clf


# Tres clases con vocabularios disjuntos → char n-grams separan
# trivialmente; cada "grupo" tiene variantes (reexpresiones).
_SEMILLAS = {
    "R4": ["phishing correo falso verifique credenciales",
           "mensaje enganoso solicita contrasena bancaria"],
    "R2": ["acceso remoto no autorizado sesion iniciada",
           "intruso conecto escritorio remoto transferencias"],
    "R5": ["servicio caido portal fuera de linea indisponible",
           "sistema caido pagina inaccesible corte total"],
}
_N_GRUPOS = 6


def _fixture():
    """(textos, etiquetas, grupos): 3 clases × 6 grupos × 2 variantes."""
    textos, etiquetas, grupos = [], [], []
    for clase, semillas in _SEMILLAS.items():
        for g in range(_N_GRUPOS):
            for v in range(2):
                base = semillas[v % len(semillas)]
                textos.append(f"{base} reporte {g} variante {v}")
                etiquetas.append(clase)
                grupos.append(f"{clase}-G{g}")
    return textos, etiquetas, grupos


def test_metricas_por_clase_estructura():
    m = clf.metricas_por_clase(["A", "B", "A"], ["A", "A", "A"])
    assert set(m["por_clase"]) == {"A", "B"}
    assert m["por_clase"]["A"]["soporte"] == 2
    assert 0.0 <= m["macro_f1"] <= 1.0
    assert len(m["confusion"]) == 2


def test_metricas_clase_sin_predicciones():
    """zero_division=0: la clase no desaparece del informe."""
    m = clf.metricas_por_clase(["A", "B"], ["A", "A"])
    assert m["por_clase"]["B"]["precision"] == 0.0
    assert m["por_clase"]["B"]["soporte"] == 1


@pytest.mark.parametrize("ctor", list(clf.CONSTRUCTORES.values()))
def test_pipeline_aprende_datos_separables(ctor):
    textos, y, grupos = _fixture()
    pipe = ctor()
    pipe.fit(textos, y)
    pred = pipe.predict(textos)
    # clases trivialmente separables → train accuracy muy alto
    assert (pred == y).mean() > 0.9
    # el modelo solo vectoriza texto (C6): un solo paso tfidf
    assert list(pipe.named_steps) == ["tfidf", "clf"]


@pytest.mark.parametrize("nombre", list(clf.CONSTRUCTORES))
def test_oof_agrupado_sin_fuga(nombre):
    textos, y, grupos = _fixture()
    m = clf.evaluar_oof(textos, y, grupos, clf.CONSTRUCTORES[nombre],
                        n_splits=3, semilla=0)
    assert m["n"] == len(textos) == 3 * _N_GRUPOS * 2
    assert set(m["por_clase"]) == set(_SEMILLAS)
    # separable → macro-F1 OOF alto (sanity, no es resultado del estudio)
    assert m["macro_f1"] > 0.9


def test_oof_grupos_insuficientes():
    """Una clase con menos grupos que pliegues no puede repartirse."""
    textos = ["phishing falso credenciales"] * 4 + \
             ["acceso remoto intruso"] * 4
    y = ["R4"] * 4 + ["R2"] * 4
    grupos = ["a1", "a2", "a3", "a4", "b1", "b1", "b2", "b2"]  # R2: 2 grupos
    with pytest.raises(ValueError, match="menos de"):
        clf.predecir_oof(textos, y, grupos, clf.pipeline_nb, n_splits=3)


def test_oof_requiere_misma_longitud():
    with pytest.raises(ValueError, match="misma longitud"):
        clf.predecir_oof(["a"], ["A", "B"], ["g"], clf.pipeline_nb)


def test_ranking_oof_cubre_ambos_candidatos():
    textos, y, grupos = _fixture()
    r = clf.ranking_oof(textos, y, grupos, n_splits=3, semilla=0)
    assert set(r["resultados"]) == set(clf.CONSTRUCTORES)
    assert len(r["ranking"]) == 2
    # ranking ordenado por macro_f1 descendente
    f1s = [r["resultados"][n]["macro_f1"] for n in r["ranking"]]
    assert f1s == sorted(f1s, reverse=True)


def test_evaluar_holdout():
    textos, y, grupos = _fixture()
    # train = grupos 0-4 de cada clase; test = grupo 5 (sin solape)
    tr = [i for i, g in enumerate(grupos) if not g.endswith("G5")]
    te = [i for i, g in enumerate(grupos) if g.endswith("G5")]
    m = clf.evaluar_holdout(clf.pipeline_svm(),
                            [textos[i] for i in tr], [y[i] for i in tr],
                            [textos[i] for i in te], [y[i] for i in te])
    assert m["n"] == 3 * 2
    assert m["macro_f1"] > 0.9


def test_char_wb_3_5_es_la_representacion_vigente():
    """Coincide con similitud_textual (una sola representación D5)."""
    from similitud_textual import ANALIZADOR, RANGO_NGRAMAS
    assert clf.ANALIZADOR == ANALIZADOR == "char_wb"
    assert clf.RANGO_NGRAMAS == RANGO_NGRAMAS == (3, 5)
