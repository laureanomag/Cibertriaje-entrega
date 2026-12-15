"""Baseline definitivo v2 — con fusión E2 (u = 0,70, autorizada por la autora).

Diferencias respecto de baseline_v1 (conservado intacto en
``models/baseline_v1/``):

1. **E2 ejecutada**: fusión por componentes conexas (transitiva) de
   escenarios con coseno TF-IDF ``char_wb`` 3–5 ≥ u=0,70 entre textos
   representativos (variante 1). El ``grupo_particion`` de los
   escenarios fusionados pasa a ser la raíz de la componente (menor
   ``escenario_id``). Los escenarios afectados y la nueva composición
   de grupos se registran en ``e2_grupos.json``.
2. **Nueva partición** 60/20/20 con la misma semilla (20261204) sobre
   los 1.897 grupos resultantes — el sorteo cambia porque cambió el
   conjunto de grupos; queda documentado.
3. **Calibración**: sigmoid ya ratificada por Brier OOF
   (`auditoria_baseline/brier_oof_pool_sel.json`); no se repite la
   comparación — se aplica directamente (decisión autorizada).
4. **τ* recalculado** en el nuevo ``val_sub`` por el estadístico de
   orden (docs/04 §4.1) + IC95 por bootstrap de conglomerados
   (B=1.000).
5. **Evaluación única** en el nuevo ``test`` solo del modelo
   seleccionado + cobertura con τ\* del modelo final calibrado.

Uso: ``python notebooks/03_entrenamientos/entrenar_baseline_v2.py``
Semilla: ``SEMILLA = 20261204`` (idéntica a v1; el conjunto de grupos
cambió por E2 → la partición cambia, documentado).
"""

import hashlib
import json
import sys
import importlib.util
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import sklearn
import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.svm import LinearSVC

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

spec = importlib.util.spec_from_file_location(
    "baseline_v1", RAIZ / "notebooks/03_entrenamientos/entrenar_baseline.py")
bl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bl)

from clasificacion import (CONSTRUCTORES, ANALIZADOR, RANGO_NGRAMAS,
                           construir_pipeline, metricas_por_clase,
                           ranking_oof)
from particion_agrupada import particionar_grupos, asignar_particion
from fusion_grupos import representantes, pares_similares, \
    componentes_conexas

SEMILLA = bl.SEMILLA              # 20261204
U_E2 = 0.70                       # autorizado por la autora
C_ESTRELLA = bl.C_ESTRELLA        # 0.80 — parámetro operativo docs/04
N_SPLITS_OOF = 5
B_BOOT = 1000
TAMANOS = bl.TAMANOS              # {"pool_sel":60,"val_sub":20,"test":20}
SALIDA = RAIZ / "models" / "baseline_v2"


def fusion_e2(registros):
    """Aplica E2 con u autorizado; devuelve {escenario_id: grupo_id} y
    el registro de componentes fusionadas."""
    reps = representantes(registros)
    pares, ids, S = pares_similares(reps, umbral_min=U_E2)
    comps = componentes_conexas(pares, U_E2)
    mapa_grupo = {}
    registro = []
    for comp in comps:
        miembros = sorted(comp)
        raiz_g = miembros[0]
        registro.append({"grupo": raiz_g, "miembros": miembros,
                         "n": len(miembros)})
        for m in miembros:
            mapa_grupo[m] = raiz_g
    return mapa_grupo, registro


def main():
    registros, traz = bl.cargar_registros()
    print(f"registros: {len(registros)}")

    # --- E2: fusión de grupos -----------------------------------------
    mapa_e2, comps = fusion_e2(registros)
    for r in registros:
        r["grupo_particion"] = mapa_e2.get(
            r["escenario_id"], r["escenario_id"])
    esc_part = {r["escenario_id"]: r["grupo_particion"]
                for r in registros}
    print(f"E2 u={U_E2}: {len(comps)} componentes, "
          f"{sum(c['n'] for c in comps)} escenarios afectados")

    # --- partición 60/20/20 sobre los grupos fusionados ----------------
    grupos_clases = {}
    for r in registros:
        grupos_clases.setdefault(r["grupo_particion"], set()).add(
            r["categoria_intencionada"])
    print(f"grupos totales: {len(grupos_clases)}")
    part = particionar_grupos(grupos_clases, TAMANOS, semilla=SEMILLA)
    mapa = asignar_particion(part)   # verificar_sin_solape interno
    por_part = defaultdict(list)
    for r in registros:
        por_part[mapa[r["grupo_particion"]]].append(r)

    resumen_part = {}
    for nombre in ("pool_sel", "val_sub", "test"):
        resumen_part[nombre] = {
            "n_grupos": len(part[nombre]),
            "n_registros": len(por_part[nombre]),
            "dist_grupos": dict(sorted(Counter(
                "+".join(sorted(grupos_clases[g]))
                for g in part[nombre]).items())),
            "dist_registros": dict(sorted(Counter(
                r["categoria_intencionada"]
                for r in por_part[nombre]).items()))}
        print(nombre, resumen_part[nombre])

    # donde cayó cada componente E2 (deben ser atómicas)
    e2_destino = {}
    for c in comps:
        destinos = {mapa[g] for g in
                    {esc_part[m] for m in c["miembros"]}}
        assert len(destinos) == 1, "componente E2 dividida!"
        e2_destino[c["grupo"]] = {"miembros": c["miembros"],
                                  "particion": next(iter(destinos))}
        print("E2", c["miembros"], "→", next(iter(destinos)))

    # --- selección por macro-F1 OOF en pool_sel ------------------------
    tr = por_part["pool_sel"]
    ranking = ranking_oof(
        [r["texto"] for r in tr],
        [r["categoria_intencionada"] for r in tr],
        [r["grupo_particion"] for r in tr],
        constructores=CONSTRUCTORES, n_splits=N_SPLITS_OOF,
        semilla=SEMILLA)
    elegido = ranking["ranking"][0]
    print("ranking OOF:",
          {n: round(ranking["resultados"][n]["macro_f1"], 4)
           for n in ranking["ranking"]}, "→", elegido)

    # --- τ* en val_sub (calibración sigmoid ratificada, cv agrupada) ---
    vs = por_part["val_sub"]
    inner = StratifiedGroupKFold(n_splits=3, shuffle=True,
                               random_state=SEMILLA)
    Xtr = [r["texto"] for r in tr]
    ytr = np.array([r["categoria_intencionada"] for r in tr])
    gtr = np.array([r["grupo_particion"] for r in tr])
    pipe_cal = construir_pipeline(CalibratedClassifierCV(
        LinearSVC(random_state=SEMILLA), method="sigmoid",
        cv=list(inner.split(Xtr, ytr, gtr))))
    pipe_cal.fit(Xtr, ytr)
    pmax_vs = np.max(pipe_cal.predict_proba(
        [r["texto"] for r in vs]), axis=1)
    yvs = np.array([r["categoria_intencionada"] for r in vs])
    yhat_vs = pipe_cal.predict([r["texto"] for r in vs])
    gvs = np.array([r["grupo_particion"] for r in vs])
    n = len(pmax_vs)
    tau = float(np.sort(pmax_vs)[n - int(np.ceil(C_ESTRELLA * n))])
    acept_vs = pmax_vs >= tau
    print(f"τ*={tau:.4f} | cobertura val_sub {acept_vs.mean():.4f} | "
          f"acc aceptados {(yhat_vs[acept_vs]==yvs[acept_vs]).mean():.4f}")

    # bootstrap de conglomerados del IC de τ*
    rng = np.random.default_rng(SEMILLA)
    grupos_vs = np.unique(gvs)
    taus = []
    for _ in range(B_BOOT):
        sel = rng.choice(grupos_vs, size=len(grupos_vs), replace=True)
        idx = np.concatenate([np.where(gvs == g)[0] for g in sel])
        p = np.sort(pmax_vs[idx])
        taus.append(float(p[len(p) - int(np.ceil(C_ESTRELLA * len(p)))]))
    taus = np.array(taus)
    ic95 = [float(v) for v in np.percentile(taus, [2.5, 97.5])]
    print(f"IC95 τ*: {ic95} | media {taus.mean():.4f} sd {taus.std():.4f}")

    # --- reentrenamiento final y evaluación única en test --------------
    train_all = tr + vs
    te = por_part["test"]
    yte = [r["categoria_intencionada"] for r in te]
    pipe = CONSTRUCTORES[elegido]()
    pipe.fit([r["texto"] for r in train_all],
             [r["categoria_intencionada"] for r in train_all])
    yhat = list(pipe.predict([r["texto"] for r in te]))
    m = metricas_por_clase(yte, yhat)
    m["weighted_f1"] = float(f1_score(
        yte, yhat, average="weighted", zero_division=0))

    # cobertura en test: p̂ del modelo final calibrado (train_all)
    inner2 = StratifiedGroupKFold(n_splits=3, shuffle=True,
                                random_state=SEMILLA)
    Xta = [r["texto"] for r in train_all]
    yta = np.array([r["categoria_intencionada"] for r in train_all])
    gta = np.array([r["grupo_particion"] for r in train_all])
    pipe_cal_f = construir_pipeline(CalibratedClassifierCV(
        LinearSVC(random_state=SEMILLA), method="sigmoid",
        cv=list(inner2.split(Xta, yta, gta))))
    pipe_cal_f.fit(Xta, yta)
    pmax_te = np.max(pipe_cal_f.predict_proba(
        [r["texto"] for r in te]), axis=1)
    yhat_te = pipe_cal_f.predict([r["texto"] for r in te])
    yte_np = np.array(yte)
    acept = pmax_te >= tau
    cobertura = {"tau_aplicado": tau,
                 "cobertura": float(acept.mean()),
                 "n_aceptados": int(acept.sum()),
                 "n_abstenciones": int((~acept).sum()),
                 "acc_aceptados": float(
                     (yhat_te[acept] == yte_np[acept]).mean()),
                 "acc_abstenciones": float(
                     (yhat_te[~acept] == yte_np[~acept]).mean()),
                 "recall_aceptados": {
                     c: float((yhat_te[(yte_np == c) & acept] == c).mean())
                     if ((yte_np == c) & acept).sum() else None
                     for c in sorted(set(yte))}}
    print("cobertura test:", cobertura["cobertura"],
          "| acc aceptados:", cobertura["acc_aceptados"])

    # análisis de errores
    errores = [{"id": r["id"], "escenario": r["escenario_id"],
                "real": yt, "predicha": yp, "texto": r["texto"]}
               for r, yt, yp in zip(te, yte, yhat) if yt != yp]
    pares_err = Counter((e["real"], e["predicha"]) for e in errores)
    analisis = {"n_errores": len(errores),
                "confusiones_frecuentes": [
                    {"real": a, "predicha": b, "n": c}
                    for (a, b), c in pares_err.most_common()],
                "ejemplos": errores[:40]}

    # --- artefactos -----------------------------------------------------
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "config.json").write_text(json.dumps({
        "version": "baseline_v2",
        "cambios_vs_v1": ["E2 aplicada u=0.70 (autorizada)",
                          "calibración interna agrupada (SGKF)",
                          "τ* recalculado + IC bootstrap",
                          "test evaluado una vez, solo modelo elegido"],
        "u_e2": U_E2, "semilla": SEMILLA,
        "n_splits_oof": N_SPLITS_OOF, "b_bootstrap": B_BOOT,
        "tamanos_particion_grupos": TAMANOS,
        "criterio_particion": ("grupo_particion post-E2 — componentes "
                               "conexas atómicas; pool_sel/val_sub/test "
                               "60/20/20 de "
                               f"{len(grupos_clases)} grupos"),
        "campos_usados": {"entrada": ["texto"],
                          "objetivo": "categoria_intencionada",
                          "grupo": "grupo_particion"},
        "candidatos": list(CONSTRUCTORES),
        "vectorizador": f"TF-IDF analyzer={ANALIZADOR} "
                        f"ngram={RANGO_NGRAMAS}",
        "seleccion": "macro-F1 OOF en pool_sel; test intacto",
        "calibracion": "sigmoid (Platt/Lin) — ratificada por Brier OOF "
                       "(auditoría); cv interno agrupado 3×",
        "c_estrella": C_ESTRELLA,
        "lotes": traz,
        "versiones": {"python": sys.version.split()[0],
                      "sklearn": sklearn.__version__,
                      "numpy": np.__version__},
        "modelo_seleccionado": elegido},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "e2_grupos.json").write_text(json.dumps({
        "u": U_E2, "autorizacion": "Magalí",
        "n_componentes": len(comps),
        "n_escenarios_afectados": sum(c["n"] for c in comps),
        "componentes": comps, "destino_particion": e2_destino},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "particion.json").write_text(json.dumps(
        {"semilla": SEMILLA, "tamanos": TAMANOS,
         "n_grupos": len(grupos_clases), "resumen": resumen_part,
         "asignacion": {g: mapa[g] for g in sorted(mapa)}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "oof_metricas.json").write_text(json.dumps(
        {"n_splits": N_SPLITS_OOF, "resultados": ranking["resultados"],
         "ranking": ranking["ranking"]},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "tau_estrella.json").write_text(json.dumps(
        {"modelo": elegido, "c_estrella": C_ESTRELLA, "tau": tau,
         "n_val_sub": n,
         "cobertura_val_sub": float(acept_vs.mean()),
         "acc_aceptados_val_sub": float(
             (yhat_vs[acept_vs] == yvs[acept_vs]).mean()),
         "bootstrap": {"B": B_BOOT, "unidad": "escenario",
                       "media": float(taus.mean()),
                       "sd": float(taus.std()), "ic95": ic95,
                       "min": float(taus.min()),
                       "max": float(taus.max())},
         "interpretacion_ic": ("incertidumbre muestral de τ* por "
                               "remuestreo de escenarios de val_sub; "
                               "no incluye variación del modelo"),
         "nota": "c*=0,80 parámetro operativo docs/04 (sin fuente)"},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "test_metricas.json").write_text(json.dumps(
        {"modelo_seleccionado": elegido,
         "resultado": m, "cobertura_test": cobertura},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "matriz_confusion.json").write_text(json.dumps(
        {"modelo": elegido, "etiquetas": m["etiquetas"],
         "matriz": m["confusion"]}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (SALIDA / "errores_analisis.json").write_text(
        json.dumps(analisis, ensure_ascii=False, indent=1),
        encoding="utf-8")
    joblib.dump(pipe, SALIDA / f"modelo_{elegido}.joblib")
    joblib.dump(pipe_cal_f, SALIDA / f"modelo_{elegido}_cal.joblib")

    print("\n=== TEST v2 (", elegido, ") ===")
    print("accuracy:", round(m["accuracy"], 4),
          "| macro-F1:", round(m["macro_f1"], 4),
          "| weighted-F1:", round(m["weighted_f1"], 4))
    for lab, d in sorted(m["por_clase"].items()):
        print(f"  {lab}: P={d['precision']:.3f} R={d['recall']:.3f} "
              f"F1={d['f1']:.3f} n={d['soporte']}")
    print("artefactos en", SALIDA)


if __name__ == "__main__":
    main()
