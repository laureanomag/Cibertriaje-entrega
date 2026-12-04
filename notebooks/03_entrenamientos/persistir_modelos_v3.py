"""Persiste los pipelines finales de baseline_v3 (pipe y pipe_cal_f).

Re-deriva dataset + particion con las mismas verificaciones del script
principal y ajusta los dos estimadores finales sobre train_all =
pool_sel + val_sub, de forma determinista (misma semilla 20261204) —
identicos a los evaluados en la fase test. NO accede a la particion
test (uso unico ya consumido).
"""
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import LinearSVC

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "notebooks" / "03_entrenamientos"))
sys.path.insert(0, str(RAIZ / "src"))

import entrenar_baseline_v3 as ev3  # noqa: E402
from clasificacion import CONSTRUCTORES, construir_pipeline  # noqa: E402

registros, traz, por_part, _ = ev3.cargar_y_verificar()
ck = joblib.load(ev3.SALIDA / "checkpoint_v3.joblib")
elegido = ck["elegido"]
train_all = por_part["pool_sel"] + por_part["val_sub"]
Xta = [r["texto"] for r in train_all]
yta = np.array([r["categoria_intencionada"] for r in train_all])
gta = np.array([r["grupo_particion"] for r in train_all])

pipe = CONSTRUCTORES[elegido]()
pipe.fit(Xta, yta)
joblib.dump(pipe, ev3.SALIDA / f"modelo_{elegido}_v3.joblib")

inner2 = StratifiedGroupKFold(n_splits=3, shuffle=True,
                              random_state=ev3.SEMILLA)
pipe_cal_f = construir_pipeline(CalibratedClassifierCV(
    LinearSVC(random_state=ev3.SEMILLA), method="sigmoid",
    cv=list(inner2.split(Xta, yta, gta))))
pipe_cal_f.fit(Xta, yta)
joblib.dump(pipe_cal_f, ev3.SALIDA / f"modelo_{elegido}_cal_v3.joblib")

print(f"modelos persistidos: modelo_{elegido}_v3.joblib, "
      f"modelo_{elegido}_cal_v3.joblib (train_all={len(train_all)})")
