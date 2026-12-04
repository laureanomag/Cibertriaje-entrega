"""Pipeline de clasificación: TF-IDF char 3–5 + clasificadores base.

Qué exige el anteproyecto: comparar **al menos dos algoritmos** sobre el
texto del reporte — los previstos son **Naive Bayes** y **SVM lineal**
(anteproyecto; E6 de docs/04 §8.2 admite el conjunto {regresión
logística, NB multinomial, SVM lineal}; la comparación principal usa los
dos del anteproyecto: ``MultinomialNB`` + ``LinearSVC``).

Decisiones fijadas por el diseño (no opciones de este módulo):

- **Solo vectoriza ``texto``** (docs/04 §1.2, C6): los campos de diseño
  (`escenario_id`, `grupo_particion`, `canal_recepcion`, `sector`, …)
  nunca entran al vectorizador — anti-fuga.
- **TF-IDF ``char_wb`` 3–5** (D5): misma representación que
  ``similitud_textual`` (una sola representación vigente en el repo).
- **Evaluación agrupada**: los pliegues se construyen con
  ``StratifiedGroupKFold`` sobre ``grupo_particion`` (docs/04 §1.2-2);
  las variantes de un escenario nunca se reparten entre train y
  evaluación (Roberts et al. 2017 — la dependencia entre observaciones
  infla la estimación si se ignora la estructura).
- **Selección por macro-F1 OOF** (docs/04 §7, tabla de decisiones):
  este módulo devuelve las métricas; la selección del clasificador del
  informe queda para E6/pool_sel.

Estado metodológico: **ningún entrenamiento sobre el lote sintético es
posible todavía** (generación bloqueada por G1/G3/G5). Este módulo es la
maquinaria lista para ejecutarse cuando exista el lote aprobado; sus
pruebas usan fixtures sintéticos de test, no datos del estudio.
"""

from __future__ import annotations

import numpy as np
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (accuracy_score, confusion_matrix,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

# Representación vigente (D5) — idéntica a similitud_textual.
ANALIZADOR = "char_wb"
RANGO_NGRAMAS = (3, 5)


def construir_pipeline(clasificador) -> Pipeline:
    """Pipeline texto→TF-IDF→clasificador. El vectorizador va **dentro**
    del pipeline: el IDF se ajusta solo con el train de cada pliegue
    (sin fuga de IDF, corrección C6 de docs/04 §5)."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer=ANALIZADOR,
                                  ngram_range=RANGO_NGRAMAS)),
        ("clf", clasificador),
    ])


def pipeline_nb() -> Pipeline:
    """Naive Bayes multinomial — baseline clásico de texto sobre conteos/
    TF-IDF (McCallum & Nigam 1998); referencia de baja varianza del
    informe comparativo."""
    return construir_pipeline(MultinomialNB())


def pipeline_svm(semilla: int = 0) -> Pipeline:
    """SVM lineal (``LinearSVC``) — segundo clasificador del anteproyecto.

    Margen máximo lineal sobre TF-IDF char n-grams, adecuado para texto
    de alta dimensionalidad y disperso. ``random_state`` fijado:
    resultado reproducible. Para probabilidades se envuelve con
    ``CalibratedClassifierCV(method='sigmoid')`` (D-9) — por eso el
    pipeline no necesita ``predict_proba`` nativo."""
    return construir_pipeline(
        LinearSVC(random_state=semilla))


# Candidatos del informe comparativo (anteproyecto: NB + SVM lineal).
CONSTRUCTORES = {
    "nb_multinomial": pipeline_nb,
    "svm_lineal": pipeline_svm,
}


def metricas_por_clase(y_true, y_pred, etiquetas=None) -> dict:
    """Métricas por clase + agregados (evaluación experimental pedida).

    ``zero_division=0``: una clase sin predicciones reporta 0 en vez de
    lanzar — la clase sigue visible en el informe con su soporte."""
    etiquetas = list(etiquetas) if etiquetas is not None else \
        sorted(set(y_true) | set(y_pred))
    p, r, f1, s = precision_recall_fscore_support(
        y_true, y_pred, labels=etiquetas, zero_division=0)
    por_clase = {
        lab: {"precision": float(pi), "recall": float(ri),
              "f1": float(fi), "soporte": int(si)}
        for lab, pi, ri, fi, si in zip(etiquetas, p, r, f1, s)
    }
    return {
        "por_clase": por_clase,
        "macro_f1": float(np.mean(list(f1))) if len(f1) else 0.0,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "confusion": confusion_matrix(y_true, y_pred,
                                      labels=etiquetas).tolist(),
        "etiquetas": etiquetas,
        "n": int(len(y_true)),
    }


def predecir_oof(textos, etiquetas, grupos, constructor,
                 n_splits: int = 5, semilla: int = 0) -> np.ndarray:
    """Predicciones out-of-fold con CV agrupada estratificada.

    Bucle explícito de ``StratifiedGroupKFold`` en lugar de
    ``cross_val_predict``: (a) cada pliegue ajusta un pipeline nuevo
    (``clone``) así el IDF nunca ve los datos de evaluación; (b) no
    depende del metadata-routing de sklearn para propagar ``groups`` —
    el splitter recibe los grupos directamente (artefacto E3 ya
    verificado en ``test_metadata_routing``).

    Devuelve un array de predicciones alineado con ``textos`` (una por
    fila, proveniente del pliegue donde la fila fue evaluación).
    Lanza ``ValueError`` si alguna clase tiene menos grupos que
    ``n_splits`` (un pliegue quedaría sin esa clase).
    """
    textos, etiquetas, grupos = list(textos), list(etiquetas), list(grupos)
    if not (len(textos) == len(etiquetas) == len(grupos)):
        raise ValueError("textos, etiquetas y grupos deben tener la "
                         "misma longitud")
    grupos_unicos = {}
    for g, e in zip(grupos, etiquetas):
        grupos_unicos.setdefault(g, e)
    por_clase = {}
    for e in grupos_unicos.values():
        por_clase[e] = por_clase.get(e, 0) + 1
    insuficiente = {c: n for c, n in por_clase.items() if n < n_splits}
    if insuficiente:
        raise ValueError(
            f"clases con menos de {n_splits} grupos: {insuficiente} — "
            "la CV agrupada no puede repartirlas")

    X = np.asarray(textos, dtype=object)
    y = np.asarray(etiquetas)
    g = np.asarray(grupos)
    oof = np.empty(len(textos), dtype=object)
    cv = StratifiedGroupKFold(n_splits=n_splits, shuffle=True,
                              random_state=semilla)
    for idx_tr, idx_ev in cv.split(X, y, g):
        pipe = clone(constructor())
        pipe.fit(X[idx_tr].tolist(), y[idx_tr])
        oof[idx_ev] = pipe.predict(X[idx_ev].tolist())
    return oof


def evaluar_oof(textos, etiquetas, grupos, constructor,
                n_splits: int = 5, semilla: int = 0) -> dict:
    """Métricas OOF de un candidato (macro-F1 OOF = criterio de
    comparación, docs/04 §7)."""
    oof = predecir_oof(textos, etiquetas, grupos, constructor,
                       n_splits, semilla)
    m = metricas_por_clase(list(etiquetas), list(oof))
    m["n_splits"] = n_splits
    return m


def ranking_oof(textos, etiquetas, grupos, constructores=None,
                n_splits: int = 5, semilla: int = 0) -> dict:
    """Evalúa todos los candidatos y los ordena por macro-F1 OOF.

    Devuelve ``{nombre: metricas}`` más ``ranking`` (lista ordenada
    desc) — la selección formal del clasificador del informe es
    decisión E6/pool_sel; aquí solo se reporta el orden observado."""
    constructores = CONSTRUCTORES if constructores is None else constructores
    resultados = {
        nombre: evaluar_oof(textos, etiquetas, grupos, ctor,
                            n_splits, semilla)
        for nombre, ctor in constructores.items()
    }
    ranking = sorted(resultados,
                     key=lambda n: resultados[n]["macro_f1"],
                     reverse=True)
    return {"resultados": resultados, "ranking": ranking}


def evaluar_holdout(pipeline, textos_train, y_train,
                    textos_test, y_test) -> dict:
    """Ajusta ``pipeline`` en train y reporta métricas por clase en test.

    Pensado para la partición final pool_sel→test; la unidad de
    partición sigue siendo ``grupo_particion`` (quien llama debe
    garantizar que train y test no comparten grupos —
    ``particion_agrupada`` lo verifica)."""
    pipe = clone(pipeline)
    pipe.fit(list(textos_train), list(y_train))
    return metricas_por_clase(list(y_test), list(pipe.predict(
        list(textos_test))))
