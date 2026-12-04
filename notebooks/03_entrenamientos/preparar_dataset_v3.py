"""Dataset + partición baseline_v3 — incorporación de L5.01 (Opción A aprobada).

Repartición completa 60/20/20 sobre todos los grupos post-E2, semilla
20261204, u*=0,70 — mismo procedimiento que entrenar_baseline_v2.py pero
como preparación aislada: **no modifica** LOTES de entrenar_baseline.py,
por lo que una ejecución futura de baseline_v2 sigue cargando solo los
5 lotes históricos. Sin entrenamiento ni evaluación.

Salida: models/baseline_v3/{particion_v3, e2_grupos_v3,
manifiesto_dataset_v3}.json + auditoria_incorporacion_v3.md
"""
import hashlib, json, sys, random
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
from fusion_grupos import representantes, pares_similares, componentes_conexas
from particion_agrupada import particionar_grupos, asignar_particion, verificar_sin_solape
from similitud_textual import vectorizar

SEMILLA = 20261204
U_E2 = 0.70
TAMANOS = {"pool_sel": 60, "val_sub": 20, "test": 20}
SALIDA = RAIZ / "models" / "baseline_v3"

# Lista propia de v3 — entrenar_baseline.py queda intacto con 5 lotes.
LOTES = ["L1", "L2", "L3", "L4.01", "L4.02", "L5.01"]
SUFIJOS = {"L1": "l1", "L2": "l2", "L3": "l3",
           "L4.01": "l4_01", "L4.02": "l4_02", "L5.01": "l5_01"}
PLANES = {"L1": "plan_l1_candidato_v3.json", "L2": "plan_l2_candidato.json",
          "L3": "plan_l3_candidato.json", "L4.01": "plan_l4_01.json",
          "L4.02": "plan_l4_02.json", "L5.01": "plan_l5_01.json"}


def cargar_registros():
    """Réplica de entrenar_baseline.cargar_registros con la lista v3."""
    registros, traz = [], {}
    for lt in LOTES:
        ruta = RAIZ / "data" / "lotes" / lt / f"lote_{SUFIJOS[lt]}_registros.json"
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        traz[lt] = {"archivo": str(ruta.relative_to(RAIZ)),
                    "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest(),
                    "n_registros": datos["n_registros"]}
        plan = json.loads((RAIZ / "data" / "lotes" / lt / PLANES[lt]).read_text(encoding="utf-8"))
        esc = {e["escenario_id"]: e for e in plan["escenarios"]}
        for r in datos["registros"]:
            e = esc[r["escenario_id"]]
            r = dict(r)
            r.setdefault("texto", r["texto_generado"])
            r.setdefault("categoria_intencionada", e["firma"]["categoria"])
            r.setdefault("grupo_particion", e.get("grupo_particion", r["escenario_id"]))
            r["_lote"] = lt
            registros.append(r)
    return registros, traz


def main():
    registros, traz = cargar_registros()
    assert len(registros) == 4449, len(registros)
    ids = [r["id"] for r in registros]
    assert len(set(ids)) == 4449 and all(ids)
    textos = Counter(r["texto"] for r in registros)
    dup_exactos = [t for t, n in textos.items() if n > 1]
    escenarios = {r["escenario_id"] for r in registros}
    assert len(escenarios) == 2200

    # --- E2 global ----------------------------------------------------
    reps = representantes(registros)
    pares_e2, ids_rep, S = pares_similares(reps, umbral_min=U_E2)
    comps = componentes_conexas(pares_e2, U_E2)
    mapa_e2, registro_comps = {}, []
    for comp in comps:
        miembros = sorted(comp); raiz = miembros[0]
        registro_comps.append({"grupo": raiz, "miembros": miembros, "n": len(miembros)})
        for m in miembros:
            mapa_e2[m] = raiz
    for r in registros:
        r["grupo_particion"] = mapa_e2.get(r["escenario_id"], r["escenario_id"])

    # --- partición 60/20/20 (dos corridas: reproducibilidad) -----------
    grupos_clases = {}
    for r in registros:
        grupos_clases.setdefault(r["grupo_particion"], set()).add(r["categoria_intencionada"])
    p1 = particionar_grupos(grupos_clases, TAMANOS, semilla=SEMILLA)
    p2 = particionar_grupos(grupos_clases, TAMANOS, semilla=SEMILLA)
    assert p1 == p2, "partición no reproducible"
    mapa = asignar_particion(p1)
    verificar_sin_solape(p1)

    por_part = defaultdict(list)
    for r in registros:
        por_part[mapa[r["grupo_particion"]]].append(r)

    resumen = {}
    for nombre, regs in por_part.items():
        gs = {r["grupo_particion"] for r in regs}
        resumen[nombre] = {
            "n_grupos": len(gs), "n_registros": len(regs),
            "dist_grupos": dict(sorted(Counter(
                "+".join(sorted(grupos_clases[g])) for g in gs).items())),
            "dist_registros": dict(sorted(Counter(
                r["categoria_intencionada"] for r in regs).items()))}

    # --- vecinos cross-partición (representantes) ---------------------
    esc_part = {r["escenario_id"]: mapa[r["grupo_particion"]] for r in registros}
    idx = {e: i for i, e in enumerate(ids_rep)}
    cross = []
    for a in ids_rep:
        for b in ids_rep:
            if a < b and esc_part[a] != esc_part[b]:
                s = float(S[idx[a], idx[b]])
                if s >= 0.50:
                    cross.append((a, b, s, esc_part[a], esc_part[b]))
    cross.sort(key=lambda x: -x[2])

    # banda [0.60,0.70) intra-L5.01 documentada
    banda = [(a, b, s, esc_part[a], esc_part[b]) for a, b, s, pa, pb in cross
             if a >= "ESC-001901" and b >= "ESC-001901" and 0.60 <= s < 0.70]

    SALIDA.mkdir(exist_ok=True)
    e2 = {"u": U_E2, "autorizacion": "Magalí", "n_componentes": len(registro_comps),
          "n_escenarios_afectados": sum(c["n"] for c in registro_comps),
          "componentes": registro_comps,
          "destino_particion": {c["grupo"]: {"miembros": c["miembros"],
              "particion": mapa[c["grupo"]]} for c in registro_comps}}
    (SALIDA / "e2_grupos_v3.json").write_text(
        json.dumps(e2, ensure_ascii=False, indent=1), encoding="utf-8")

    part = {"semilla": SEMILLA, "tamanos": TAMANOS, "n_grupos": len(grupos_clases),
            "resumen": resumen, "asignacion": esc_part}
    (SALIDA / "particion_v3.json").write_text(
        json.dumps(part, ensure_ascii=False, indent=1), encoding="utf-8")

    man = {"dataset": "baseline_v3", "procedimiento": "Opción A — repartición completa "
           "(misma semilla, mismo u*, nuevo conjunto de grupos; precedente v1→v2)",
           "semilla": SEMILLA, "u_fusion": U_E2, "tamanos_grupos": TAMANOS,
           "lotes": traz,
           "n_registros": len(registros), "n_escenarios": len(escenarios),
           "n_grupos": len(grupos_clases),
           "aislamiento": "entrenar_baseline.py y entrenar_baseline_v2.py sin "
           "modificar — LOTES permanece en 5 lotes; v3 usa lista propia en "
           "preparar_dataset_v3.py",
           "sin_entrenamiento": True,
           "pares_banda_060_070_cross": [{"a": a, "b": b, "sim": round(s, 6),
              "part_a": pa, "part_b": pb} for a, b, s, pa, pb in banda],
           "top_cross_particion": [{"a": a, "b": b, "sim": round(s, 6),
              "part_a": pa, "part_b": pb} for a, b, s, pa, pb in cross[:25]]}
    (SALIDA / "manifiesto_dataset_v3.json").write_text(
        json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")

    print("registros:", len(registros), "| escenarios:", len(escenarios),
          "| grupos:", len(grupos_clases))
    print("E2 componentes:", len(registro_comps), "afectados:",
          sum(c["n"] for c in registro_comps))
    print("dup exactos:", len(dup_exactos))
    for n, rr in resumen.items():
        print(f"  {n}: {rr['n_grupos']} grupos, {rr['n_registros']} regs",
              rr["dist_registros"])
    print("cross-part >=0.50:", len(cross), "| top:", [f"{a}~{b}:{s:.3f}" for a,b,s,_,_ in cross[:8]])
    print("banda 060-070 cross-part:", len(banda))
    for a,b,s,pa,pb in banda[:50]:
        print(f"   {a}~{b} {s:.4f}  {pa}/{pb}")


if __name__ == "__main__":
    main()
