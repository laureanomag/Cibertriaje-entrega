"""Auditoría metodológica del baseline — E2, calibración Brier OOF, τ*.

Reproduce los tres análisis del cierre de auditoría metodológica
(informe: ``informe_auditoria_baseline_v1.md``). **Solo lectura** sobre
datos y test; escribe artefactos nuevos en ``models/auditoria_baseline/``
sin tocar los de ``models/baseline_v1/``.

- **A) E2**: censo de componentes conexas parametrizado por ``u`` sobre
  textos representativos (variante 1), coseno TF-IDF ``char_wb`` 3-5,
  con inspección de pares ≥0,60 — ``e2_sensibilidad.json``.
- **B) Brier OOF**: comparación sigmoid / isotonic / softmax T=1 en
  ``pool_sel`` con CV agrupada externa 5× y calibración interna
  agrupada 3× — ``brier_oof_pool_sel.json``.
- **C) τ\***: bootstrap de conglomerados (escenarios) sobre ``val_sub``,
  B=1000, percentil 2,5-97,5 — ``tau_bootstrap.json``.

Uso: ``python notebooks/04_evaluacion_modelos/auditoria_baseline_v1.py``
Semillas: todas derivadas de ``SEMILLA = 20261204`` del baseline.
"""

import sys, json, importlib.util
from pathlib import Path
from collections import Counter, defaultdict

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

spec = importlib.util.spec_from_file_location(
    "baseline", RAIZ / "notebooks/03_entrenamientos/entrenar_baseline.py")
bl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bl)

from fusion_grupos import representantes, pares_similares, \
    componentes_conexas, censo_componentes, solitarios
from particion_agrupada import particionar_grupos, asignar_particion
from clasificacion import construir_pipeline
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import log_loss
from scipy.special import softmax

SALIDA = RAIZ / "models" / "auditoria_baseline"


def main():
    registros, traz = bl.cargar_registros()
    grupos_clases = {}
    for r in registros:
        grupos_clases.setdefault(r["grupo_particion"], set()).add(
            r["categoria_intencionada"])
    part = particionar_grupos(grupos_clases, bl.TAMANOS, semilla=bl.SEMILLA)
    mapa = asignar_particion(part)
    por_part = defaultdict(list)
    for r in registros:
        por_part[mapa[r["grupo_particion"]]].append(r)
    tr, vs = por_part["pool_sel"], por_part["val_sub"]
    clases_esc = {r["escenario_id"]: r["categoria_intencionada"]
                  for r in registros}
    textos_esc = representantes(registros)

    # ================= A) E2 ==========================================
    reps = representantes(registros)
    pares, ids, S = pares_similares(reps, umbral_min=0.50)
    sens = {}
    for u in [0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55, 0.50]:
        comps = componentes_conexas(pares, u)
        censo = censo_componentes(comps, ids, S, clases_esc)
        cross = [c for c in censo
                 if len({mapa[m] for m in c["miembros"]}) > 1]
        sens[str(u)] = {
            "n_pares_ge": sum(1 for _, _, s in pares if s >= u),
            "n_componentes": len(comps),
            "n_multiclase": sum(
                c.get("multiclase", False) for c in censo),
            "n_escenarios_fusionados": sum(len(c) for c in comps),
            "n_comp_cross_particion": len(cross),
            "censo": censo}
        print(f"u={u}: pares={sens[str(u)]['n_pares_ge']} "
              f"comp={len(comps)} crossPart={len(cross)}")

    inspeccion = []
    for a, b, s in sorted(pares, key=lambda p: -p[2]):
        if s < 0.60:
            break
        inspeccion.append({
            "sim": round(s, 4), "a": a, "b": b,
            "clase_a": clases_esc[a], "clase_b": clases_esc[b],
            "part_a": mapa[a], "part_b": mapa[b],
            "texto_a": textos_esc[a], "texto_b": textos_esc[b]})
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "e2_sensibilidad.json").write_text(json.dumps(
        {"umbral_exploracion": 0.50, "representante": "variante_1",
         "sensibilidad": sens, "pares_inspeccion": inspeccion},
        ensure_ascii=False, indent=1), encoding="utf-8")

    # ================= B) Brier OOF ===================================
    Xtr = [r["texto"] for r in tr]
    ytr = np.array([r["categoria_intencionada"] for r in tr])
    gtr = np.array([r["grupo_particion"] for r in tr])
    CLASES = np.array(sorted(set(ytr)))

    def brier_multi(y, P, clases):
        Y = (y[:, None] == clases[None, :]).astype(float)
        return float(np.mean(np.sum((P - Y) ** 2, axis=1)))

    oof = StratifiedGroupKFold(n_splits=5, shuffle=True,
                               random_state=bl.SEMILLA)
    P_sig = np.zeros((len(ytr), len(CLASES)))
    P_iso = np.zeros_like(P_sig)
    P_soft = np.zeros_like(P_sig)
    for itr, iva in oof.split(Xtr, ytr, gtr):
        Xf = [Xtr[i] for i in itr]
        yf, gf = ytr[itr], gtr[itr]
        Xv = [Xtr[i] for i in iva]
        inner = StratifiedGroupKFold(n_splits=3, shuffle=True,
                                   random_state=bl.SEMILLA)
        splits = list(inner.split(Xf, yf, gf))
        for met, P in (("sigmoid", P_sig), ("isotonic", P_iso)):
            cal = construir_pipeline(CalibratedClassifierCV(
                LinearSVC(random_state=bl.SEMILLA), method=met,
                cv=splits))
            cal.fit(Xf, yf)
            P[iva] = cal.predict_proba(Xv)
        raw = construir_pipeline(LinearSVC(random_state=bl.SEMILLA))
        raw.fit(Xf, yf)
        P_soft[iva] = softmax(raw.decision_function(Xv), axis=1)

    res_brier = {}
    for met, P in (("sigmoid", P_sig), ("isotonic", P_iso),
                   ("softmax_T1", P_soft)):
        res_brier[met] = {
            "brier": brier_multi(ytr, P, CLASES),
            "log_loss": float(log_loss(ytr, P, labels=CLASES)),
            "brier_por_clase": {
                c: float(np.mean(
                    (P[:, k] - (ytr == c).astype(float)) ** 2))
                for k, c in enumerate(CLASES)}}
        conf = P.max(axis=1)
        ok = CLASES[P.argmax(axis=1)] == ytr
        bins = {}
        for lo in np.arange(0, 1, 0.1):
            m = (conf >= lo) & (conf < lo + 0.1)
            if m.sum():
                bins[f"{lo:.1f}"] = {"n": int(m.sum()),
                                     "conf_media": float(conf[m].mean()),
                                     "acc": float(ok[m].mean())}
        res_brier[met]["fiabilidad_top"] = bins
        print(met, {k: round(v, 4) for k, v in res_brier[met].items()
                    if isinstance(v, float)})
    (SALIDA / "brier_oof_pool_sel.json").write_text(json.dumps(
        {"criterio": "docs/04 §4.2 — comparar OOF Brier en pool_sel, "
                     "CV agrupada 5x externa; calibracion interna "
                     "cv=3 agrupada",
         "metodos": {
             "sigmoid": "Platt (CalibratedClassifierCV)",
             "isotonic": "isotonic (CalibratedClassifierCV)",
             "softmax_T1": "softmax(decision_function) T=1 — "
                           "referencia sin calibrar"},
         "resultados": res_brier},
        ensure_ascii=False, indent=1), encoding="utf-8")

    # ================= C) tau* bootstrap ==============================
    inner = StratifiedGroupKFold(n_splits=3, shuffle=True,
                                 random_state=bl.SEMILLA)
    cal = construir_pipeline(CalibratedClassifierCV(
        LinearSVC(random_state=bl.SEMILLA), method="sigmoid",
        cv=list(inner.split(Xtr, ytr, gtr))))
    cal.fit(Xtr, ytr)
    pmax_vs = np.max(cal.predict_proba([r["texto"] for r in vs]), axis=1)
    yvs = np.array([r["categoria_intencionada"] for r in vs])
    yhat_vs = cal.predict([r["texto"] for r in vs])
    gvs = np.array([r["grupo_particion"] for r in vs])

    def tau_orden(p, c):
        n = len(p)
        return float(np.sort(p)[n - int(np.ceil(c * n))])

    rng = np.random.default_rng(bl.SEMILLA)
    B = 1000
    grupos = np.unique(gvs)
    taus, covs, accs = [], [], []
    for _ in range(B):
        sel = rng.choice(grupos, size=len(grupos), replace=True)
        idx = np.concatenate([np.where(gvs == g)[0] for g in sel])
        t = tau_orden(pmax_vs[idx], bl.C_ESTRELLA)
        taus.append(t)
        acept = pmax_vs[idx] >= t
        covs.append(float(acept.mean()))
        accs.append(float(
            (yhat_vs[idx][acept] == yvs[idx][acept]).mean()))
    taus = np.array(taus)
    ic = np.percentile(taus, [2.5, 97.5])
    res_tau = {
        "unidad": "grupo_particion=escenario (variantes juntas)",
        "B": B, "semilla": bl.SEMILLA, "c_estrella": bl.C_ESTRELLA,
        "n_grupos_val_sub": len(grupos),
        "n_registros_val_sub": len(yvs),
        "tau_puntual": tau_orden(pmax_vs, bl.C_ESTRELLA),
        "media": float(taus.mean()),
        "mediana": float(np.median(taus)),
        "sd": float(taus.std()),
        "ic95_percentil": [float(ic[0]), float(ic[1])],
        "min": float(taus.min()), "max": float(taus.max()),
        "cobertura_replicas_media": float(np.mean(covs)),
        "acc_aceptados_replicas_media": float(np.mean(accs)),
        "metodo": "bootstrap de conglomerados, percentil 2.5-97.5",
        "referencias": [
            "Efron & Tibshirani 1986 doi:10.1214/ss/1177013815",
            "Davison & Hinkley 1997 §3.8, §5.4",
            "Cameron & Miller 2015 doi:10.3368/jhr.50.2.317",
            "El-Yaniv & Wiener 2010 JMLR 11(53):1605-1641"]}
    print("TAU:", res_tau["tau_puntual"], "IC95:",
          res_tau["ic95_percentil"])
    (SALIDA / "tau_bootstrap.json").write_text(json.dumps(
        res_tau, ensure_ascii=False, indent=1), encoding="utf-8")
    print("artefactos en", SALIDA)


if __name__ == "__main__":
    main()
