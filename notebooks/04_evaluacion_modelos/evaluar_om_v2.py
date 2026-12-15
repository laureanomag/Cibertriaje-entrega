"""Evaluación externa del baseline v2 sobre Open-MalSec `cierta`.

Protocolo docs/04 §5.1-5.3: conjunto elegible congelado
(`data/processed/om_evaluacion_elegibles_v1.csv`, 343 registros,
4 clases, 91 grupos — reclasificación `resource_exhaustion`→incierta
**pendiente de confirmación de la autora**, declarada). OM solo se
**transforma**: vectorizador y modelo son los de `baseline_v2`
(entrenados solo con sintéticos ES); texto canónico por
`extraccion_openmalsec` (plano→Input; estructurado→subject+message).

Métricas (docs/04 §5.3): matriz, P/R/F1 por clase, **macro-F1 sobre
las 4 clases presentes** (principal), weighted-F1 referencia,
cobertura y derivaciones bajo τ*, riesgo selectivo, IC95 de macro-F1
por bootstrap de grupos `(subconjunto, record_family)` — informe
**separado**, nunca promediado con el sintético; sin afirmar
superioridad (limitación C5: inglés, plantillas ~20 palabras,
etiqueta derivada — separabilidad de tipos equivalenciados, no
desempeño real).

Uso: ``python notebooks/04_evaluacion_modelos/evaluar_om_v2.py``
"""

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import joblib
from sklearn.metrics import (accuracy_score, precision_score,
                             recall_score, f1_score,
                             matthews_corrcoef, confusion_matrix)

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
from extraccion_openmalsec import cargar_registros

REVISION = "df0418369096daa255a172f591a32927b1fcfb90"
ELEGIBLES = RAIZ / "data/processed/om_evaluacion_elegibles_v1.csv"
SALIDA = RAIZ / "models" / "evaluacion_om_v2"
MAP_R = {"Malware y ransomware": "R1",
         "Accesos no autorizados": "R2",
         "Fraude y estafa en línea": "R3",
         "Phishing": "R4",
         "Indisponibilidad del servicio": "R5",
         "Actividad anómala sin clasificar": "R6"}
SEMILLA = 20261204
B_BOOT = 1000


def main():
    eleg = list(csv.DictReader(ELEGIBLES.open(encoding="utf-8")))
    raw = {(r["subconjunto"], r["id"]): r
           for r in cargar_registros(RAIZ / "data/raw/open-malsec" / REVISION)}
    faltan = [e["id"] for e in eleg
              if (e["subconjunto"], e["id"]) not in raw]
    regs = []
    for e in eleg:
        r = raw[(e["subconjunto"], e["id"])]
        regs.append({"id": e["id"], "subconjunto": e["subconjunto"],
                     "grupo": e["grupo"], "texto": r["texto"],
                     "real": MAP_R[e["categoria"]]})
    assert not faltan, faltan
    print(f"elegibles: {len(regs)} | vacios de texto: "
          f"{sum(not r['texto'] for r in regs)}")

    X = [r["texto"] for r in regs]
    y = np.array([r["real"] for r in regs])
    grupos = np.array([r["grupo"] for r in regs])
    PRES = sorted(set(y))
    print("clases presentes:", PRES, "| grupos:", len(set(grupos)))

    pipe = joblib.load(RAIZ / "models/baseline_v2/modelo_svm_lineal.joblib")
    cal = joblib.load(
        RAIZ / "models/baseline_v2/modelo_svm_lineal_cal.joblib")
    tau = json.loads((RAIZ / "models/baseline_v2/tau_estrella.json")
                     .read_text(encoding="utf-8"))["tau"]
    yh = np.array(pipe.predict(X))
    pmax = np.max(cal.predict_proba(X), axis=1)
    yh_c = cal.predict(X)

    # --- métricas globales (macro-F1 sobre las clases presentes) ------
    glob = {
        "n": len(y), "accuracy": accuracy_score(y, yh),
        "macro_f1_4clases": f1_score(y, yh, labels=PRES,
                                   average="macro", zero_division=0),
        "macro_precision": precision_score(y, yh, labels=PRES,
                                           average="macro",
                                           zero_division=0),
        "macro_recall": recall_score(y, yh, labels=PRES,
                                     average="macro", zero_division=0),
        "weighted_f1": f1_score(y, yh, labels=PRES,
                                average="weighted", zero_division=0),
        "mcc": matthews_corrcoef(y, yh),
    }
    por_clase = {}
    for c in PRES:
        m = y == c
        tp = int((yh[m] == c).sum()); fp = int((yh[~m] == c).sum())
        fn = int(m.sum() - tp)
        por_clase[c] = {
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / m.sum(),
            "f1": f1_score(y, yh, labels=[c], average="micro",
                           zero_division=0),
            "soporte": int(m.sum()), "tp": tp, "fp": fp, "fn": fn}
    labs = sorted(set(y) | set(yh))
    cm = confusion_matrix(y, yh, labels=labs)
    print(json.dumps({k: round(v, 4) for k, v in glob.items()}, indent=1))
    for c in PRES:
        d = por_clase[c]
        ps = f"{d['precision']:.3f}" if d["precision"] is not None else "—"
        print(f"  {c}: P={ps} R={d['recall']:.3f} "
              f"F1={d['f1']:.3f} n={d['soporte']}")

    # --- selectividad con tau* fijo -----------------------------------
    acept = pmax >= tau
    sel = {"tau": float(tau), "cobertura": float(acept.mean()),
           "n_aceptados": int(acept.sum()),
           "n_abstenciones": int((~acept).sum()),
           "acc_aceptados": float((yh_c[acept] == y[acept]).mean()),
           "riesgo_selectivo": float(
               1 - (yh_c[acept] == y[acept]).mean()),
           "acc_abstenciones": float(
               (yh_c[~acept] == y[~acept]).mean()) if (~acept).sum() else None,
           "abstencion_por_clase": {
               c: float(((y == c) & ~acept).sum() / (y == c).sum())
               for c in PRES}}
    print("selectiva:", {k: (round(v, 4) if isinstance(v, float) else v)
                         for k, v in sel.items()
                         if not isinstance(v, dict)})
    print("abst/clase:", {c: round(v, 3) for c, v in
                        sel["abstencion_por_clase"].items()})

    # --- IC95 de macro-F1 por bootstrap de grupos ----------------------
    rng = np.random.default_rng(SEMILLA)
    ug = np.unique(grupos)
    mf = []
    for _ in range(B_BOOT):
        sel_g = rng.choice(ug, size=len(ug), replace=True)
        idx = np.concatenate([np.where(grupos == g)[0] for g in sel_g])
        if set(y[idx]) < set(PRES):
            continue    # réplica sin alguna clase presente: se descarta
        mf.append(f1_score(y[idx], yh[idx], labels=PRES,
                           average="macro", zero_division=0))
    ic95 = [float(v) for v in np.percentile(mf, [2.5, 97.5])]
    print(f"IC95 macro-F1 (B={len(mf)} válidas): {ic95} "
          f"| media {np.mean(mf):.4f}")

    # --- errores por categoría ----------------------------------------
    errores = [{"id": r["id"], "subconjunto": r["subconjunto"],
                "real": yt, "predicha": yp, "texto": r["texto"][:200]}
               for r, yt, yp in zip(regs, y, yh) if yt != yp]
    conf_freq = Counter((e["real"], e["predicha"]) for e in errores)
    print(f"errores: {len(errores)} | top:",
          conf_freq.most_common(6))

    # --- artefactos -----------------------------------------------------
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "evaluacion_om.json").write_text(json.dumps({
        "conjunto": "Open-MalSec cierta elegible v1 (343 reg., 4 clases, "
                    "91 grupos)",
        "sha256_elegibles": hashlib.sha256(
            ELEGIBLES.read_bytes()).hexdigest(),
        "revision_om": REVISION,
        "modelo": "modelo_svm_lineal.joblib (baseline_v2)",
        "modelo_calibrado": "modelo_svm_lineal_cal.joblib",
        "nota_elegibilidad": ("variante con resource_exhaustion → "
                              "incierta; reclasificación pendiente de "
                              "confirmación de la autora"),
        "clases_presentes": PRES,
        "globales": {k: float(v) for k, v in glob.items()},
        "por_clase": por_clase,
        "confusion": {"etiquetas": labs, "matriz": cm.tolist()},
        "selectiva": sel,
        "ic95_macro_f1": ic95,
        "n_replicas_validas": len(mf),
        "errores": {"n": len(errores),
                    "frecuentes": [{"real": a, "predicha": b, "n": c}
                                   for (a, b), c in conf_freq.most_common()],
                    "ejemplos": errores[:40]},
        "versiones": {"sklearn": __import__("sklearn").__version__,
                      "numpy": np.__version__}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print("artefacto:", SALIDA / "evaluacion_om.json")


if __name__ == "__main__":
    main()
