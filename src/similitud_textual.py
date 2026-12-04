"""Normalización, vectorización TF-IDF de caracteres y similitud coseno.

Implementa el método aprobado D5: TF-IDF de caracteres con n-gramas de 3 a 5
(``analyzer="char_wb"``, ``ngram_range=(3, 5)``) y similitud coseno, para
**detectar posibles casi duplicados como ayuda a la revisión humana**.

Límites metodológicos:

- La similitud coseno es una medida de semejanza textual, **no** una
  confirmación de duplicación. Este módulo **no** fija el umbral ``u`` ni
  asigna etiquetas ``duplicado`` / ``no_duplicado`` / ``ambiguo``.
- Las variantes de ``record_family`` no son duplicados reales.
- Los pares de familias distintas no se consideran automáticamente negativos.

Normalización aplicada por :func:`normalizar` (documentada y reproducible):

1. ``str()`` sobre el valor recibido.
2. ``.lower()`` — minúsculas.
3. Colapso de espacios en blanco consecutivos a uno solo (``\\s+`` → ``" "``).
4. ``.strip()``.

No elimina dígitos, puntuación ni caracteres especiales: conservan poder
discriminatorio entre incidentes (URLs, identificadores, números). La
variante :func:`normalizar_sin_digitos` enmascara dígitos a ``"0"`` y existe
solo como análisis auxiliar.

Textos vacíos o sin contenido válido producen **vectores cero**: su
similitud con cualquier texto (incluido consigo mismos) es ``0.0`` según
:func:`similitud_coseno`. Nunca se descartan: la correspondencia fila ↔
registro es estrictamente posicional.
"""

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ANALIZADOR = "char_wb"
RANGO_NGRAMAS = (3, 5)


def normalizar(texto):
    """Minúsculas + colapso de espacios + strip. Ver docstring del módulo."""
    return re.sub(r"\s+", " ", str(texto).lower()).strip()


def normalizar_sin_digitos(texto):
    """Variante auxiliar: enmascara cada dígito a ``"0"`` tras :func:`normalizar`."""
    return re.sub(r"\d+", "0", normalizar(texto))


def vectorizar(textos):
    """Ajusta el vectorizador TF-IDF D5 sobre ``textos`` y transforma.

    Devuelve ``(X, vectorizador)`` donde ``X`` es una matriz dispersa
    ``(n_textos, n_features)`` con filas normalizadas a norma 1 — el orden de
    las filas coincide con el de ``textos``. Un texto vacío produce una fila
    cero. Si **todos** los textos están vacíos, scikit-learn lanza
    ``ValueError`` (vocabulario vacío): se deja propagar, es un caso
    estructural, no un dato sucio.
    """
    vect = TfidfVectorizer(analyzer=ANALIZADOR, ngram_range=RANGO_NGRAMAS)
    return vect.fit_transform(textos), vect


def similitud_coseno(a, b):
    """Similitud coseno entre dos vectores (filas dispersas o densas 1×n).

    Devuelve ``0.0`` si alguno de los dos vectores es cero — incluido el caso
    de un texto vacío comparado consigo mismo — en lugar de ``nan``.
    """
    a = np.asarray(a.todense()).ravel() if hasattr(a, "todense") else np.asarray(a).ravel()
    b = np.asarray(b.todense()).ravel() if hasattr(b, "todense") else np.asarray(b).ravel()
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(a @ b / (na * nb))


def vecino_mas_cercano(X, bloque=500):
    """Para cada fila de ``X`` calcula la mayor similitud coseno con otra fila.

    Devuelve ``(mejor_sim, mejor_idx)`` — arrays de largo ``n`` con la
    similitud del vecino más cercano y su índice posicional. La diagonal se
    fija a ``-1`` para excluir la autosimilitud. Las filas cero quedan con
    similitud ``0.0`` frente a cualquier otra (``mejor_idx`` es arbitrario).
    """
    n = X.shape[0]
    mejor_sim = np.zeros(n)
    mejor_idx = np.zeros(n, dtype=int)
    for ini in range(0, n, bloque):
        S = (X[ini:ini + bloque] @ X.T).toarray()
        for k in range(S.shape[0]):
            S[k, ini + k] = -1.0
        mejor_idx[ini:ini + bloque] = S.argmax(axis=1)
        mejor_sim[ini:ini + bloque] = S.max(axis=1)
    return mejor_sim, mejor_idx


def max_similitud(textos, bloque=500):
    """Atajo: :func:`vectorizar` + :func:`vecino_mas_cercano` sobre ``textos``."""
    X, _ = vectorizar(textos)
    return vecino_mas_cercano(X, bloque=bloque)
