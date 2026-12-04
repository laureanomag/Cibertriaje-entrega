"""Pruebas de las herramientas de calibración E2 (`src/fusion_grupos.py`).

Verifican el análisis parametrizado por `u` — ninguna prueba fija ni
aplica un umbral de fusión a datos del proyecto.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from fusion_grupos import (censo_componentes, componentes_conexas,
                           escribir_auditoria_pares, pares_similares,
                           representantes, sensibilidad_u,
                           sim_max_por_escenario, solitarios)
from particion_agrupada import (particion_de_registros,
                                verificar_sin_solape)


def _regs():
    """Cuatro escenarios artificiales: A~B casi iguales, B~C parecido,
    D distinto. Cada uno con dos variantes (la 1 es la representante)."""
    base = "Recibo un correo que pide mis credenciales del banco urgente"
    return [
        {"id": "SIN-000001", "escenario_id": "ESC-000001", "variante": 1,
         "texto": base + " ahora mismo.", "categoria_intencionada": "R4"},
        {"id": "SIN-000002", "escenario_id": "ESC-000001", "variante": 2,
         "texto": "Variante dos con otra redacción completamente distinta.",
         "categoria_intencionada": "R4"},
        {"id": "SIN-000003", "escenario_id": "ESC-000002", "variante": 1,
         "texto": base + " por favor.", "categoria_intencionada": "R4"},
        {"id": "SIN-000004", "escenario_id": "ESC-000002", "variante": 2,
         "texto": "Otra variante distinta del mismo escenario dos.",
         "categoria_intencionada": "R4"},
        {"id": "SIN-000005", "escenario_id": "ESC-000003", "variante": 1,
         "texto": base, "categoria_intencionada": "R3"},
        {"id": "SIN-000006", "escenario_id": "ESC-000004", "variante": 1,
         "texto": "El servidor no responde desde el lunes por la mañana.",
         "categoria_intencionada": "R5"},
    ]


def test_representantes_variante_1_y_fallback():
    reps = representantes(_regs())
    assert reps["ESC-000001"].endswith("ahora mismo.")
    assert reps["ESC-000002"].endswith("por favor.")
    # ESC-000004 solo tiene variante 1; un escenario sin variante 1 usa
    # la de menor número
    regs = _regs() + [{"id": "SIN-9", "escenario_id": "ESC-000009",
                       "variante": 3, "texto": "solo v3",
                       "categoria_intencionada": "R1"}]
    assert representantes(regs)["ESC-000009"] == "solo v3"


def test_pares_sin_autopares_ni_duplicados_ordenados():
    pares, ids, S = pares_similares(representantes(_regs()), umbral_min=0.0)
    assert all(a < b for a, b, _ in pares)
    assert len(pares) == len({(a, b) for a, b, _ in pares})
    n = len(ids)
    assert len(pares) == n * (n - 1) // 2
    # el par cercano está y el distante también (piso 0.0 = exploración)
    pares60, _, _ = pares_similares(representantes(_regs()), umbral_min=0.6)
    assert len(pares60) <= len(pares)


def test_sim_max_y_determinismo():
    reps = representantes(_regs())
    m1 = sim_max_por_escenario(reps)
    m2 = sim_max_por_escenario(reps)
    assert m1 == m2
    assert set(m1) == set(reps)
    assert m1["ESC-000004"] < m1["ESC-000001"]   # D es el más alejado


def test_componentes_transitividad_y_raiz_menor_id():
    pares, ids, _ = pares_similares(representantes(_regs()),
                                  umbral_min=0.0)
    # buscar el u donde A–B y B–C superan pero el componente se forma
    sims = {(a, b): s for a, b, s in pares}
    u_bajo = min(sims[("ESC-000001", "ESC-000002")],
                 sims[("ESC-000001", "ESC-000003")],
                 sims.get(("ESC-000002", "ESC-000003"), 1.0)) - 1e-9
    comps = componentes_conexas(pares, u_bajo)
    grande = max(comps, key=len)
    assert {"ESC-000001", "ESC-000002", "ESC-000003"} <= grande
    assert "ESC-000004" in solitarios(ids, comps)
    # u = 1.0: ninguna fusión
    assert componentes_conexas(pares, 1.0) == []
    # u fuera de rango
    with pytest.raises(ValueError):
        componentes_conexas(pares, 1.5)


def test_componentes_multiclase_y_diametro():
    pares, ids, S = pares_similares(representantes(_regs()),
                                    umbral_min=0.0)
    clases = {r["escenario_id"]: r["categoria_intencionada"]
              for r in _regs()}
    comps = componentes_conexas(pares, 0.5)
    censo = censo_componentes(comps, ids, S, clases)
    if comps:
        grande = censo[0]
        assert grande["multiclase"] is True      # R4 + R3 en un componente
        assert grande["sim_min_interna"] <= 1.0
        assert grande["tamano"] == len(grande["miembros"])


def test_sensibilidad_devuelve_todos_los_u():
    pares, ids, S = pares_similares(representantes(_regs()),
                                  umbral_min=0.0)
    clases = {r["escenario_id"]: r["categoria_intencionada"]
              for r in _regs()}
    out = sensibilidad_u(pares, ids, S, [0.5, 0.9], clases)
    assert set(out) == {0.5, 0.9}
    assert out[0.9]["n_componentes_fusionadas"] <= \
        out[0.5]["n_componentes_fusionadas"]
    assert out[0.9]["n_solitarios"] + sum(
        c["tamano"] for c in out[0.9]["componentes"]) == len(ids)


def test_auditoria_csv(tmp_path):
    pares, _, _ = pares_similares(representantes(_regs()), umbral_min=0.3)
    clases = {r["escenario_id"]: r["categoria_intencionada"]
              for r in _regs()}
    ruta = tmp_path / "auditoria.csv"
    escribir_auditoria_pares(pares, ruta, clases)
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert lineas[0].startswith("escenario_a,escenario_b,similitud")
    assert len(lineas) == len(pares) + 1
    # ordenado por similitud descendente
    sims = [float(l.split(",")[2]) for l in lineas[1:]]
    assert sims == sorted(sims, reverse=True)


def test_particion_no_solapa_grupos_fusionados():
    """Un componente fusionado comparte ``grupo_particion`` → las
    particiones jamás reparten escenarios relacionados.

    El componente {1,2,3} es multiclase (R4+R3) — ``particion_de_registros``
    lo admite como grupo atómico con multi-conjunto de etiquetas
    (docs/04 §3.2)."""
    regs = _regs()
    pares, ids, _ = pares_similares(representantes(regs), umbral_min=0.0)
    comps = componentes_conexas(pares, 0.5)
    raiz = {e: min(c) for c in comps for e in c}
    for r in regs:
        r["grupo_particion"] = raiz.get(r["escenario_id"],
                                      r["escenario_id"])
    # más grupos para que el reparto sea no trivial
    extra = [{"id": f"SIN-{10+i:06d}", "escenario_id": f"ESC-00{i+5:04d}",
              "variante": 1, "texto": f"texto distinto {i}",
              "categoria_intencionada": "R5",
              "grupo_particion": f"ESC-00{i+5:04d}"}
             for i in range(4)]
    part = particion_de_registros(
        regs + extra, {"a": 3, "b": 3}, semilla=3)
    verificar_sin_solape(part)
    # ningún escenario relacionado quedó repartido: todo el componente
    # está en una única partición
    for c in comps:
        donde = {n for n, gs in part.items() if min(c) in gs}
        assert len(donde) == 1
