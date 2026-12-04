import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import similitud_textual as st
from extraccion_openmalsec import texto_canonico

REG_A = {"id": "a1", "input": {"subject": "Su contraseña vence hoy",
                               "message": "Ingrese en https://a.example.org"}}
REG_B = {"id": "a2", "input": {"subject": "Su contraseña vence hoy",
                               "message": "Ingrese en https://b.example.org"}}
REG_C = {"id": "c1", "input": {"subject": "Corte total del ERP",
                               "message": "El sistema no responde desde las 9."}}


def test_configuracion_tfidf():
    _, vect = st.vectorizar(["abcde", "fghij"])
    assert vect.analyzer == "char_wb"
    assert vect.ngram_range == (3, 5)


def test_reproducibilidad():
    textos = ["alpha beta gamma", "alpha beta delta", "zzz"]
    X1, v1 = st.vectorizar(textos)
    X2, v2 = st.vectorizar(textos)
    assert v1.vocabulary_ == v2.vocabulary_
    assert (X1 != X2).nnz == 0


def test_similitud_coseno_valor():
    a = np.array([1.0, 0.0])
    b = np.array([1.0, 1.0])
    assert st.similitud_coseno(a, b) == pytest.approx(1.0 / np.sqrt(2))


def test_similitud_consiguiente_mismo():
    X, _ = st.vectorizar(["texto cualquiera con contenido"])
    assert st.similitud_coseno(X[0], X[0]) == pytest.approx(1.0)


def test_texto_vacio():
    X, _ = st.vectorizar(["", "algo de contenido real"])
    # vector cero: similitud 0.0 con cualquier texto, incluso consigo mismo
    assert st.similitud_coseno(X[0], X[0]) == 0.0
    assert st.similitud_coseno(X[0], X[1]) == 0.0
    # el registro vacío no se descarta: la matriz conserva las dos filas
    assert X.shape[0] == 2


def test_correspondencia_filas_identificadores():
    regs = [REG_A, REG_B, REG_C]
    textos = [texto_canonico(r) for r in regs]
    sim, idx = st.max_similitud(textos)
    assert len(sim) == len(idx) == 3
    # correspondencia posicional: el índice del vecino refiere al registro
    for i, j in enumerate(idx):
        assert j != i and 0 <= j < len(regs)
    # a1 y a2 (plantilla casi idéntica) son mutuamente vecinos más cercanos
    assert idx[0] == 1 and idx[1] == 0


def test_contenido_muy_diferente():
    sim, _ = st.max_similitud([texto_canonico(REG_C), "zzzz qqqq xxxx wwww"])
    assert sim[0] < 0.5


def test_sin_etiquetas_ni_umbral():
    sim, idx = st.max_similitud([texto_canonico(r) for r in (REG_A, REG_B, REG_C)])
    # la salida es numérica y posicional; ninguna etiqueta ni veredicto
    assert sim.dtype.kind == "f" and idx.dtype.kind in "iu"
    assert not hasattr(st, "umbral") and not hasattr(st, "etiqueta")


def test_integracion_extraccion():
    fila = {"id": "int-1", "Input": "Subject: Aviso Body: renueve ya"}
    texto = texto_canonico(fila)
    X, _ = st.vectorizar([st.normalizar(texto)])
    assert X.shape[0] == 1 and X[0].nnz > 0
