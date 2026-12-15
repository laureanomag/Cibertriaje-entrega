"""Baseline definitivo v3 — incorporación de L5.01 (6 lotes, 4.449 registros).

Réplica del flujo verificado de ``entrenar_baseline_v2.py`` sobre el dataset
y la partición preparados en ``models/baseline_v3/`` (Opción A, autorizada
por la autora). **No modifica** ``entrenar_baseline.py`` ni
``entrenar_baseline_v2.py``: la lista de lotes vive en
``preparar_dataset_v3.py`` — una ejecución futura de v2 sigue cargando los
5 lotes históricos.

Diferencias respecto de baseline_v2 (conservado intacto en
``models/baseline_v2/``):

1. **Dataset:** 6 lotes (L1, L2, L3, L4.01, L4.02, L5.01) — 4.449
   registros, 2.200 escenarios, 2.197 grupos post-E2.
2. **Partición consumida:** ``particion_v3.json`` (claveada por
   ``escenario_id``); se re-deriva E2 y la partición y se **verifican**
   contra los artefactos preparados antes de usarla.
3. **Pruebas de atajo §6.5** ejecutadas sobre ``pool_sel`` antes de la
   evaluación (clasificador solo-longitud, solo-campos, distribución de
   longitud por clase) — pendiente E-4 de `docs/06`.
4. **Control de ejecución en dos fases** (autorización §7):
   ``--fase pre`` ejecuta todo lo que no requiere ``test`` y congela
   {elegido, τ*}; ``--fase test`` re-verifica el pipeline congelado y los
   artefactos antes de la **evaluación única** en test.

Uso: ``python notebooks/03_entrenamientos/entrenar_baseline_v3.py --fase pre``
     ``python notebooks/03_entrenamientos/entrenar_baseline_v3.py --fase test``
Semilla: ``SEMILLA = 20261204`` — idéntica a v2 (conjunto de grupos nuevo
por L5.01 → partición nueva, documentada en el manifiesto).
"""

import argparse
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
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

spec = importlib.util.spec_from_file_location(
    "preparar_dataset_v3",
    RAIZ / "notebooks/03_entrenamientos/preparar_dataset_v3.py")
prep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)

from clasificacion import (CONSTRUCTORES, ANALIZADOR, RANGO_NGRAMAS,
                           construir_pipeline, metricas_por_clase,
                           ranking_oof)
from fusion_grupos import representantes, pares_similares, \
    componentes_conexas
from particion_agrupada import particionar_grupos, asignar_particion
from similitud_textual import vectorizar

SEMILLA = 20261204
U_E2 = 0.70                       # autorizado por la autora (sin cambios)
C_ESTRELLA = 0.80                 # parámetro operativo docs/04 §4.1
N_SPLITS_OOF = 5
B_BOOT = 1000
TAMANOS = {"pool_sel": 60, "val_sub": 20, "test": 20}
SALIDA = RAIZ / "models" / "baseline_v3"
ATAJO_UMBRAL_ALERTA = 0.35        # docs/04 §6.5: «superar el azar de forma
                                  # relevante» — azar macro-F1 ≈ 1/6; si una
                                  # prueba lo supera, se detiene y reporta


def _len_feat(X):
    return np.array([[float(len(str(t)))] for t in X])


def _constructor_longitud():
    return Pipeline([
        ("lon", FunctionTransformer(_len_feat, validate=False)),
        ("clf", LinearSVC(random_state=SEMILLA))])


def _constructor_campos():
    return Pipeline([
        ("dv", DictVectorizer(sparse=False)),
        ("clf", LinearSVC(random_state=SEMILLA))])


def cargar_y_verificar():
    """Carga los 6 lotes; verifica hashes contra el manifiesto, re-deriva
    E2 y la partición y los contrasta con los artefactos preparados."""
    registros, traz = prep.cargar_registros()
    assert len(registros) == 4449, len(registros)

    man = json.loads((SALIDA / "manifiesto_dataset_v3.json").read_text(
        encoding="utf-8"))
    for lt, t in traz.items():
        esperado = man["lotes"].get(lt, {}).get("sha256")
        assert esperado == t["sha256"], (
            f"hash distinto al manifiesto para {lt}: "
            f"{t['sha256'][:16]}… != {str(esperado)[:16]}…")

    # --- E2 re-derivado y verificado contra e2_grupos_v3.json ----------
    reps = representantes(registros)
    pares_e2, ids_rep, _ = pares_similares(reps, umbral_min=U_E2)
    comps = componentes_conexas(pares_e2, U_E2)
    mapa_e2 = {}
    registro_comps = []
    for comp in comps:
        miembros = sorted(comp)
        registro_comps.append({"grupo": miembros[0],
                               "miembros": miembros, "n": len(miembros)})
        for m in miembros:
            mapa_e2[m] = miembros[0]
    e2_art = json.loads((SALIDA / "e2_grupos_v3.json").read_text(
        encoding="utf-8"))
    assert e2_art["componentes"] == registro_comps, (
        "componentes E2 re-derivadas difieren del artefacto preparado")
    for r in registros:
        r["grupo_particion"] = mapa_e2.get(
            r["escenario_id"], r["escenario_id"])

    # --- partición re-derivada y verificada contra particion_v3.json ---
    part_art = json.loads((SALIDA / "particion_v3.json").read_text(
        encoding="utf-8"))
    grupos_clases = {}
    for r in registros:
        grupos_clases.setdefault(r["grupo_particion"], set()).add(
            r["categoria_intencionada"])
    part = particionar_grupos(grupos_clases, TAMANOS, semilla=SEMILLA)
    mapa = asignar_particion(part)   # verificar_sin_solape interno
    for r in registros:
        esperado = part_art["asignacion"].get(r["escenario_id"])
        assert esperado == mapa[r["grupo_particion"]], (
            f"partición re-derivada difiere del artefacto en "
            f"{r['escenario_id']}")

    por_part = defaultdict(list)
    for r in registros:
        por_part[mapa[r["grupo_particion"]]].append(r)
    # atomicidad E2: cada componente en una sola partición
    for c in registro_comps:
        destinos = {part_art["asignacion"][m] for m in c["miembros"]}
        assert len(destinos) == 1, "componente E2 dividida"

    return registros, traz, por_part, grupos_clases


def pipeline_hasta_tau(por_part):
    """Selección en pool_sel + calibrador pool_sel + τ* en val_sub.
    NO toca test. Devuelve elegido, τ*, IC y métricas intermedias."""
    tr = por_part["pool_sel"]
    vs = por_part["val_sub"]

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
    return elegido, tau, ic95, ranking, {
        "cobertura_val_sub": float(acept_vs.mean()),
        "acc_aceptados_val_sub": float(
            (yhat_vs[acept_vs] == yvs[acept_vs]).mean()),
        "n_val_sub": int(n)}


def pruebas_atajo(por_part):
    """§6.5 de docs/04 / E-4 de docs/06 — diagnósticos sobre pool_sel.
    No usa test; no retroactivamente modifica dataset ni partición."""
    tr = por_part["pool_sel"]
    y = [r["categoria_intencionada"] for r in tr]
    g = [r["grupo_particion"] for r in tr]

    # (a) clasificador solo-longitud ------------------------------------
    from clasificacion import evaluar_oof
    m_lon = evaluar_oof([r["texto"] for r in tr], y, g,
                        _constructor_longitud, N_SPLITS_OOF, SEMILLA)

    # (b) clasificador solo-campos de diseño ----------------------------
    # atributos del reporte por escenario (de los planes cargados)
    atr = {}
    for lt in prep.LOTES:
        plan = json.loads((RAIZ / "data" / "lotes" / lt /
                           prep.PLANES[lt]).read_text(encoding="utf-8"))
        for e in plan["escenarios"]:
            atr[e["escenario_id"]] = dict(e.get("atributos", {}))
    campos = [{"canal": atr.get(r["escenario_id"], {}).get(
                   "canal_recepcion", "NA"),
               "sector": atr.get(r["escenario_id"], {}).get(
                   "sector", "NA"),
               "perfil": atr.get(r["escenario_id"], {}).get(
                   "perfil_redactor", "NA"),
               "horario": atr.get(r["escenario_id"], {}).get(
                   "horario_reporte", "NA"),
               "usuarios": atr.get(r["escenario_id"], {}).get(
                   "usuarios_afectados", "NA")}
              for r in tr]
    m_cam = evaluar_oof(campos, y, g, _constructor_campos,
                        N_SPLITS_OOF, SEMILLA)

    # (c) distribución de longitud por clase -----------------------------
    lon = defaultdict(list)
    for r in tr:
        lon[r["categoria_intencionada"]].append(len(r["texto"]))
    dist_lon = {c: {"n": len(v), "media": float(np.mean(v)),
                    "mediana": float(np.median(v)),
                    "p10": float(np.percentile(v, 10)),
                    "p90": float(np.percentile(v, 90)),
                    "min": int(min(v)), "max": int(max(v))}
                for c, v in sorted(lon.items())}
    alerta = m_lon["macro_f1"] > ATAJO_UMBRAL_ALERTA or \
        m_cam["macro_f1"] > ATAJO_UMBRAL_ALERTA
    return {"solo_longitud": m_lon, "solo_campos": m_cam,
            "dist_longitud_por_clase": dist_lon,
            "umbral_alerta_macro_f1": ATAJO_UMBRAL_ALERTA,
            "azar_macro_f1_aprox": 1 / 6, "alerta": alerta}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fase", choices=["pre", "test"], required=True)
    args = ap.parse_args()

    registros, traz, por_part, grupos_clases = cargar_y_verificar()
    print(f"registros: {len(registros)} | grupos: {len(grupos_clases)}")
    for n in ("pool_sel", "val_sub", "test"):
        print(f"  {n}: {len(por_part[n])} registros")

    elegido, tau, ic95, ranking, vs_m = pipeline_hasta_tau(por_part)

    atajo = pruebas_atajo(por_part)
    print(f"atajo solo-longitud macro-F1 OOF: {atajo['solo_longitud']['macro_f1']:.4f}")
    print(f"atajo solo-campos   macro-F1 OOF: {atajo['solo_campos']['macro_f1']:.4f}")

    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "oof_metricas_v3.json").write_text(json.dumps(
        {"n_splits": N_SPLITS_OOF, "resultados": ranking["resultados"],
         "ranking": ranking["ranking"]}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (SALIDA / "tau_estrella_v3.json").write_text(json.dumps(
        {"modelo": elegido, "c_estrella": C_ESTRELLA, "tau": tau,
         "n_val_sub": vs_m["n_val_sub"],
         "cobertura_val_sub": vs_m["cobertura_val_sub"],
         "acc_aceptados_val_sub": vs_m["acc_aceptados_val_sub"],
         "ic95_bootstrap_grupos": ic95, "b_bootstrap": B_BOOT,
         "estimador_tau": "pipe_cal — CalibratedClassifierCV(sigmoid) "
                          "ajustado solo en pool_sel",
         "desplazamiento": "docs/04 §4.1 — τ* se calcula con el modelo "
                           "de pool_sel; el final se reentrena con todo "
                           "el train: la cobertura en test no será "
                           "necesariamente c* (declarado)"},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "atajo_6_5_v3.json").write_text(json.dumps(
        atajo, ensure_ascii=False, indent=1), encoding="utf-8")
    joblib.dump({"elegido": elegido, "tau": tau, "ic95": ic95},
                SALIDA / "checkpoint_v3.joblib")

    if args.fase == "pre":
        if atajo["alerta"]:
            raise SystemExit(
                "ALERTA §6.5: una prueba de atajo superó el umbral "
                f"{ATAJO_UMBRAL_ALERTA} — detenido antes de test; "
                "revisar atajo_6_5_v3.json")
        print("FASE PRE completa — pipeline congelado "
              f"({elegido}, τ*={tau:.4f}). Test intacto.")
        return

    # --- fase test: re-verificar pipeline congelado --------------------
    ck = joblib.load(SALIDA / "checkpoint_v3.joblib")
    assert ck["elegido"] == elegido and abs(ck["tau"] - tau) < 1e-12, (
        "pipeline re-derivado difiere del checkpoint congelado")
    if atajo["alerta"]:
        raise SystemExit("ALERTA §6.5 vigente — evaluación de test "
                         "bloqueada; revisar atajo_6_5_v3.json")

    tr, vs, te = (por_part["pool_sel"], por_part["val_sub"],
                  por_part["test"])
    train_all = tr + vs
    yte = [r["categoria_intencionada"] for r in te]

    # modelo final SIN calibrar (métricas de clasificación por clase)
    pipe = CONSTRUCTORES[elegido]()
    pipe.fit([r["texto"] for r in train_all],
             [r["categoria_intencionada"] for r in train_all])
    yhat = list(pipe.predict([r["texto"] for r in te]))
    m = metricas_por_clase(yte, yhat)
    m["weighted_f1"] = float(f1_score(
        yte, yhat, average="weighted", zero_division=0))
    m["estimador"] = ("pipe — pipeline TF-IDF + clasificador elegido, "
                      "sin calibrar, entrenado en train_all")

    # modelo final CALIBRADO (cobertura/abstención con τ* transferido)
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
                 "estimador_cobertura": "pipe_cal_f — calibrador "
                                        "ajustado en train_all",
                 "estimador_tau": "pipe_cal — calibrador ajustado en "
                                  "pool_sel (desplazamiento declarado, "
                                  "docs/04 §4.1)",
                 "c_estrella": C_ESTRELLA,
                 "cobertura": float(acept.mean()),
                 "dif_cobertura_vs_c": float(acept.mean()) - C_ESTRELLA,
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

    errores = [{"id": r["id"], "escenario": r["escenario_id"],
                "real": yt, "predicha": yp, "texto": r["texto"]}
               for r, yt, yp in zip(te, yte, yhat) if yt != yp]
    pares_err = Counter((e["real"], e["predicha"]) for e in errores)
    analisis = {"n_errores": len(errores),
                "confusiones_frecuentes": [
                    {"real": a, "predicha": b, "n": c}
                    for (a, b), c in pares_err.most_common()],
                "ejemplos": errores[:40]}

    (SALIDA / "test_metricas_v3.json").write_text(json.dumps(
        m, ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "matriz_confusion_v3.json").write_text(json.dumps(
        {"etiquetas": m["etiquetas"], "confusion": m["confusion"]},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "cobertura_v3.json").write_text(json.dumps(
        cobertura, ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "errores_analisis_v3.json").write_text(json.dumps(
        analisis, ensure_ascii=False, indent=1), encoding="utf-8")
    (SALIDA / "config_v3.json").write_text(json.dumps({
        "version": "baseline_v3",
        "cambios_vs_v2": ["L5.01 incorporado (6 lotes, 4.449 registros)",
                          "partición re-sorteo completo 20261204",
                          "pruebas de atajo §6.5 ejecutadas (E-4)"],
        "u_e2": U_E2, "semilla": SEMILLA,
        "n_splits_oof": N_SPLITS_OOF, "b_bootstrap": B_BOOT,
        "tamanos_particion_grupos": TAMANOS,
        "criterio_particion": ("grupo_particion post-E2 — componentes "
                               "conexas atómicas; pool_sel/val_sub/test "
                               f"60/20/20 de {len(grupos_clases)} grupos"),
        "campos_usados": {"entrada": ["texto"],
                          "objetivo": "categoria_intencionada",
                          "grupo": "grupo_particion"},
        "candidatos": list(CONSTRUCTORES),
        "vectorizador": f"TF-IDF analyzer={ANALIZADOR} "
                        f"ngram={RANGO_NGRAMAS}",
        "seleccion": "macro-F1 OOF en pool_sel; test intacto",
        "calibracion": ("sigmoid — ratificada por Brier OOF (v2); "
                        "pipe_cal solo en pool_sel para τ*; pipe_cal_f "
                        "en train_all para cobertura"),
        "c_estrella": C_ESTRELLA,
        "lotes": traz,
        "versiones": {"python": sys.version.split()[0],
                      "sklearn": sklearn.__version__,
                      "numpy": np.__version__},
        "modelo_seleccionado": elegido,
        "advertencias": [
            "fuga residual de scaffold: 21/42 pares <u*=0.70 "
            "cross-partición (auditoria_incorporacion_v3.md)",
            "desplazamiento de cobertura al reentrenar — docs/04 §4.1",
            "etiquetas por construcción auditadas por muestra (P-E)",
            "v3 es un experimento nuevo: test distinto al de v2 — "
            "métricas no comparables test-a-test"]},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print("artefactos escritos en", SALIDA)


if __name__ == "__main__":
    main()
