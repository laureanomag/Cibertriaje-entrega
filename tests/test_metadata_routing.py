"""Verificación del enrutado de metadatos (groups) en scikit-learn 1.9.1.

Evidencia reproducible para la metodología de evaluación (docs/04 §4.2):
con ``enable_metadata_routing=True``, los ``groups`` pasados a ``fit`` llegan
al splitter interno de ``CalibratedClassifierCV`` y a ``cross_val_predict``.

Sin datos del proyecto: solo se comprueba el comportamiento de la API.
"""

import numpy as np
import pytest
from sklearn import set_config
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline

pytestmark = pytest.mark.filterwarnings("ignore::sklearn.exceptions.ConvergenceWarning")


def _juguete():
    rng = np.random.RandomState(0)
    vocab = np.array(["fraude", "correo", "cuenta", "pago", "malware",
                      "datos", "servicio", "alerta", "acceso", "virus"])
    x = np.array([" ".join(rng.choice(vocab, 6)) for _ in range(60)])
    y = rng.randint(0, 2, 60)
    g = np.repeat(np.arange(20), 3)  # 20 grupos de 3 registros
    return x, y, g


@pytest.fixture(autouse=True)
def routing_on():
    set_config(enable_metadata_routing=True)
    yield
    set_config(enable_metadata_routing=False)


def test_groups_llegan_al_splitter_del_calibrador():
    """Con routing activo, el cv interno de CalibratedClassifierCV recibe groups."""
    x, y, g = _juguete()
    recibidos = {}

    class Espia(StratifiedGroupKFold):
        def split(self, X, y=None, groups=None):
            recibidos["groups"] = groups
            return super().split(X, y, groups)

    vec = TfidfVectorizer().fit_transform(x)
    ccc = CalibratedClassifierCV(LogisticRegression(max_iter=300), cv=Espia(3))
    ccc.fit(vec, y, groups=g)
    assert recibidos["groups"] is not None
    assert len(np.unique(recibidos["groups"])) == 20


def test_sin_routing_el_splitter_no_recibe_groups():
    """Sin metadata routing, el splitter interno recibe un dict vacío: los
    grupos NO se propagan (motivo por el que el experimento exige routing)."""
    set_config(enable_metadata_routing=False)
    x, y, g = _juguete()
    recibidos = {}

    class Espia(StratifiedGroupKFold):
        def split(self, X, y=None, groups=None):
            recibidos["groups"] = groups
            return super().split(X, y, groups)

    vec = TfidfVectorizer().fit_transform(x)
    ccc = CalibratedClassifierCV(LogisticRegression(max_iter=300), cv=Espia(3))
    try:
        ccc.fit(vec, y, groups=g)
    except ValueError as e:
        # En 1.9.1 el splitter recibe groups=None y falla porque «ve» 1 grupo.
        assert "greater than the number of groups" in str(e)
    else:
        assert recibidos["groups"] is None  # los grupos no se propagaron


def test_pipeline_con_calibrador_y_groups_en_fit():
    """El pipeline completo (TF-IDF dentro del calibrador) acepta groups en fit."""
    x, y, g = _juguete()
    pipe = Pipeline([
        ("cal", CalibratedClassifierCV(
            Pipeline([("tfidf", TfidfVectorizer()),
                      ("lr", LogisticRegression(max_iter=300))]),
            cv=StratifiedGroupKFold(3))),
    ])
    pipe.fit(x, y, groups=g)
    assert pipe.predict_proba(x).shape == (60, 2)


def test_sin_solapamiento_de_grupos_en_cv_externa_e_interna():
    """Prueba estructural de ausencia de solapamiento: en cada pliegue, los
    grupos del entrenamiento y los de la validación son disjuntos — tanto en
    la CV externa como en los pliegues internos del calibrador (espía)."""
    x, y, g = _juguete()

    # CV externa: solapamiento de grupos entre train y validation
    for tr, te in StratifiedGroupKFold(4).split(x, y, groups=g):
        assert set(np.unique(g[tr])) & set(np.unique(g[te])) == set()

    # Pliegues internos del calibrador: misma prueba dentro de fit
    pares = []

    class EspiaFolds(StratifiedGroupKFold):
        def split(self, X, y=None, groups=None):
            for tr, te in super().split(X, y, groups):
                pares.append((groups[tr], groups[te]))
                yield tr, te

    vec = TfidfVectorizer().fit_transform(x)
    ccc = CalibratedClassifierCV(LogisticRegression(max_iter=300),
                                 cv=EspiaFolds(3))
    ccc.fit(vec, y, groups=g)
    assert pares, "el espía no observó ningún pliegue interno"
    for g_tr, g_te in pares:
        assert set(np.unique(g_tr)) & set(np.unique(g_te)) == set()
