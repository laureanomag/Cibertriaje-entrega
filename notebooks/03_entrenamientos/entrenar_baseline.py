"""Baseline de clasificación Cibertriaje — ejecución reproducible.

Implementa el procedimiento aprobado de docs/04 §3.3-§4 y docs/05 §3.4:

1. Carga los 5 lotes cerrados (L1, L2, L3, L4.01, L4.02) — solo lectura.
2. Partición por ``grupo_particion`` (= escenario, sin fusión E2 aún):
   ``test`` ~20 % (evaluación única), ``val_sub`` ~20 % (τ*, apartado
   antes de selección), ``pool_sel`` ~60 % (CV agrupada de selección).
3. Selección del clasificador por **macro-F1 OOF** en ``pool_sel`` con
   ``StratifiedGroupKFold(5)`` — candidatos del anteproyecto:
   ``MultinomialNB`` y ``LinearSVC`` sobre TF-IDF ``char_wb`` 3-5.
4. τ* en ``val_sub`` (método estadístico de orden, docs/04 §4.1) para el
   modelo seleccionado — ``c* = 0,80`` es parámetro operativo sin fuente
   bibliográfica (aprobado el 30/11/2026, docs/04 §8.2 E1).
5. Reentrenamiento del modelo seleccionado con todo el train
   (``pool_sel`` + ``val_sub``) y **evaluación única** en ``test``.
6. Artefactos en ``models/baseline_v1/`` (gitignored): métricas,
   matriz de confusión, análisis de errores, configuración y
   trazabilidad (hashes de datos, semilla, versiones).

Uso: ``python notebooks/03_entrenamientos/entrenar_baseline.py``
Semilla: ``SEMILLA = 20261204`` — misma semilla → misma partición y
resultados (dentro de las condiciones técnicas de sklearn 1.9.1).
"""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import sklearn
import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import f1_score
from sklearn.svm import LinearSVC

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from clasificacion import (CONSTRUCTORES, ANALIZADOR, RANGO_NGRAMAS,
                           construir_pipeline, metricas_por_clase,
                           ranking_oof)
from particion_agrupada import particionar_grupos, asignar_particion

SEMILLA = 20261204
C_ESTRELLA = 0.80          # cobertura mínima propuesta (docs/04 §4.1, sin fuente)
N_SPLITS_OOF = 5
TAMANOS = {"pool_sel": 60, "val_sub": 20, "test": 20}  # proporción por grupos
LOTES = ["L1", "L2", "L3", "L4.01", "L4.02"]
SUFIJOS = {"L1": "l1", "L2": "l2", "L3": "l3",
           "L4.01": "l4_01", "L4.02": "l4_02"}
# Plan de cada lote: fuente de la firma (categoria_intencionada) y del
# grupo_particion para los artefactos L1/L2, que conservan solo los
# campos del depósito (la versión enriquecida empieza en L3).
PLANES = {"L1": "plan_l1_candidato_v3.json",
          "L2": "plan_l2_candidato.json",
          "L3": "plan_l3_candidato.json",
          "L4.01": "plan_l4_01.json",
          "L4.02": "plan_l4_02.json"}
SALIDA = RAIZ / "models" / "baseline_v1"


def cargar_registros():
    """Lee los lotes cerrados; devuelve registros + trazabilidad de hashes.

    Campos usados: ``texto`` (en L1/L2 = ``texto_generado``),
    ``categoria_intencionada`` y ``grupo_particion`` — los dos últimos
    se toman del plan cuando el artefacto no los declara (L1/L2)."""
    registros, traz = [], {}
    for lt in LOTES:
        ruta = RAIZ / "data" / "lotes" / lt / f"lote_{SUFIJOS[lt]}_registros.json"
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        traz[lt] = {"archivo": str(ruta.relative_to(RAIZ)),
                    "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest(),
                    "n_registros": datos["n_registros"]}
        plan = json.loads(
            (RAIZ / "data" / "lotes" / lt / PLANES[lt]).read_text(
                encoding="utf-8"))
        esc = {e["escenario_id"]: e for e in plan["escenarios"]}
        for r in datos["registros"]:
            e = esc[r["escenario_id"]]
            r = dict(r)
            r.setdefault("texto", r["texto_generado"])
            r.setdefault("categoria_intencionada",
                         e["firma"]["categoria"])
            r.setdefault("grupo_particion",
                         e.get("grupo_particion", r["escenario_id"]))
            registros.append(r)
    return registros, traz


def dist(regs, clave="categoria_intencionada"):
    return dict(sorted(Counter(r[clave] for r in regs).items()))


def dist_grupos(part, grupos_clases):
    """Distribución de grupos por multi-conjunto de clases (estrato)."""
    return dict(sorted(
        Counter("+".join(sorted(grupos_clases[g])) for g in part).items()))


def main():
    registros, traz = cargar_registros()
    print(f"registros: {len(registros)} de {len(LOTES)} lotes")

    # --- partición por grupos (escenario = unidad; sin fusión E2) --------
    grupos_clases = {}
    for r in registros:
        grupos_clases.setdefault(r["grupo_particion"], set()).add(
            r["categoria_intencionada"])
    part = particionar_grupos(grupos_clases, TAMANOS, semilla=SEMILLA)
    mapa = asignar_particion(part)
    por_part = defaultdict(list)
    for r in registros:
        por_part[mapa[r["grupo_particion"]]].append(r)

    resumen_part = {}
    for nombre in ("pool_sel", "val_sub", "test"):
        resumen_part[nombre] = {
            "n_grupos": len(part[nombre]),
            "n_registros": len(por_part[nombre]),
            "dist_grupos": dist_grupos(part[nombre], grupos_clases),
            "dist_registros": dist(por_part[nombre]),
        }
        print(nombre, resumen_part[nombre])

    # --- selección por macro-F1 OOF en pool_sel ---------------------------
    tr = por_part["pool_sel"]
    ranking = ranking_oof(
        [r["texto"] for r in tr],
        [r["categoria_intencionada"] for r in tr],
        [r["grupo_particion"] for r in tr],
        constructores=CONSTRUCTORES, n_splits=N_SPLITS_OOF, semilla=SEMILLA)
    elegido = ranking["ranking"][0]
    print("ranking OOF (macro-F1):",
          {n: round(ranking["resultados"][n]["macro_f1"], 4)
           for n in ranking["ranking"]}, "→", elegido)

    # --- τ* en val_sub con modelo entrenado en pool_sel ------------------
    vs = por_part["val_sub"]
    if elegido == "svm_lineal":
        # D-9 (docs/04 §7, resuelto el 30/11/2026): LinearSVC no expone
        # probabilidades — para estimar τ* se calibra con sigmoide (cv=3
        # dentro de pool_sel, sin tocar val_sub ni test).
        pipe_cal = construir_pipeline(CalibratedClassifierCV(
            LinearSVC(random_state=SEMILLA), method="sigmoid", cv=3))
    else:
        pipe_cal = CONSTRUCTORES[elegido]()
    pipe_cal.fit([r["texto"] for r in tr],
                 [r["categoria_intencionada"] for r in tr])
    p_max = np.max(pipe_cal.predict_proba([r["texto"] for r in vs]), axis=1)
    n = len(p_max)
    tau = float(np.sort(p_max)[n - int(np.ceil(C_ESTRELLA * n))])
    acept = p_max >= tau
    yvs = np.array([r["categoria_intencionada"] for r in vs])
    yhat_vs = pipe_cal.predict([r["texto"] for r in vs])
    print(f"τ*={tau:.4f} (c*={C_ESTRELLA}) | cobertura val_sub "
          f"{acept.mean():.3f} | acc aceptados "
          f"{(yhat_vs[acept] == yvs[acept]).mean():.3f}")

    # --- reentrenamiento en todo el train y evaluación única en test -----
    train_all = tr + vs
    te = por_part["test"]
    yte = [r["categoria_intencionada"] for r in te]
    resultados_test, pipes, preds = {}, {}, {}
    for nombre, ctorf in CONSTRUCTORES.items():
        pipe = ctorf()
        pipe.fit([r["texto"] for r in train_all],
                 [r["categoria_intencionada"] for r in train_all])
        yhat = list(pipe.predict([r["texto"] for r in te]))
        m = metricas_por_clase(yte, yhat)
        m["weighted_f1"] = float(
            f1_score(yte, yhat, average="weighted", zero_division=0))
        resultados_test[nombre] = m
        pipes[nombre], preds[nombre] = pipe, yhat

    # --- análisis de errores del modelo seleccionado ---------------------
    errores = [{"id": r["id"], "escenario": r["escenario_id"],
                "real": yt, "predicha": yp, "texto": r["texto"]}
               for r, yt, yp in zip(te, yte, preds[elegido]) if yt != yp]
    pares = Counter((e["real"], e["predicha"]) for e in errores)
    analisis = {"n_errores": len(errores),
                "confusiones_frecuentes": [
                    {"real": a, "predicha": b, "n": c}
                    for (a, b), c in pares.most_common()],
                "ejemplos": errores[:40]}

    # --- artefactos --------------------------------------------------------
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "config.json").write_text(json.dumps({
        "semilla": SEMILLA, "n_splits_oof": N_SPLITS_OOF,
        "tamanos_particion_grupos": TAMANOS,
        "criterio_particion": ("grupo_particion (= escenario; fusión E2 "
                               "pendiente) — pool_sel/val_sub/test 60/20/20 "
                               "de 1.900 grupos, resto mayor por estrato"),
        "campos_usados": {"entrada": ["texto"],
                          "objetivo": "categoria_intencionada",
                          "grupo": "grupo_particion"},
        "candidatos": list(CONSTRUCTORES),
        "vectorizador": f"TF-IDF analyzer={ANALIZADOR} ngram={RANGO_NGRAMAS}",
        "seleccion": "macro-F1 OOF en pool_sel (docs/04 §7); test intacto",
        "c_estrella": C_ESTRELLA,
        "lotes": traz,
        "versiones": {"python": sys.version.split()[0],
                      "sklearn": sklearn.__version__,
                      "numpy": np.__version__},
        "modelo_seleccionado": elegido},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "particion.json").write_text(json.dumps(
        {"semilla": SEMILLA, "tamanos": TAMANOS, "resumen": resumen_part,
         "asignacion": {g: mapa[g] for g in sorted(mapa)}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "oof_metricas.json").write_text(json.dumps(
        {"n_splits": N_SPLITS_OOF, "resultados": ranking["resultados"],
         "ranking": ranking["ranking"]},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "tau_estrella.json").write_text(json.dumps(
        {"modelo": elegido, "c_estrella": C_ESTRELLA, "tau": tau,
         "n_val_sub": n, "cobertura_val_sub": float(acept.mean()),
         "accuracy_aceptados_val_sub": float(
             (yhat_vs[acept] == yvs[acept]).mean()),
         "nota": "c*=0,80: parámetro operativo sin fuente bibliográfica "
                 "(E1, docs/04 §8.2); calibración sigmoide (D-9, docs/04 §7)"},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "test_metricas.json").write_text(json.dumps(
        {"modelo_seleccionado": elegido, "resultados": resultados_test},
        ensure_ascii=False, indent=1), encoding="utf-8")
    m = resultados_test[elegido]
    (SALIDA / "matriz_confusion.json").write_text(json.dumps(
        {"modelo": elegido, "etiquetas": m["etiquetas"],
         "matriz": m["confusion"]}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (SALIDA / "errores_analisis.json").write_text(
        json.dumps(analisis, ensure_ascii=False, indent=1), encoding="utf-8")
    joblib.dump(pipes[elegido], SALIDA / f"modelo_{elegido}.joblib")

    print("\n=== TEST (modelo seleccionado:", elegido, ") ===")
    print("accuracy:", round(m["accuracy"], 4),
          "| macro-F1:", round(m["macro_f1"], 4),
          "| weighted-F1:", round(m["weighted_f1"], 4))
    for lab, d in sorted(m["por_clase"].items()):
        print(f"  {lab}: P={d['precision']:.3f} R={d['recall']:.3f} "
              f"F1={d['f1']:.3f} n={d['soporte']}")
    print("confusiones:", analisis["confusiones_frecuentes"][:6])
    print("artefactos en", SALIDA)


if __name__ == "__main__":
    main()
