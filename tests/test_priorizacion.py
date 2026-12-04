"""Pruebas automáticas T1–T9 de priorización según ``docs/02`` §9.5.

Verifica la implementación de ``src/priorizacion.py`` contra la
especificación de ``docs/02_taxonomia_y_reglas_de_etiquetado.md`` §9:
- T1: las 324 entradas posibles producen un resultado válido.
- T2: las 48 entradas completas coinciden con la tabla de verdad de §9.4
  transcrita a mano.
- T3: determinismo al repetir el cálculo y al cambiar el orden de campos.
- T4: los cuatro niveles de prioridad (Baja, Media, Alta, Crítica) son
  alcanzables (conteo exacto: 2, 12, 22, 12).
- T5: monotonía en entradas completas.
- T6: monotonía en rango (P_min y P_max) con igual conjunto de desconocidos.
- T7: monotonicidad de inclusión al completar campos desconocidos.
- T8: en toda entrada completa, P_min == P_max y determinada == True.
- T9: orden de la cola (§9.3.5) y estabilidad entre ejecuciones.
"""

from __future__ import annotations

import sys
from itertools import product
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import priorizacion as pr

# ---------------------------------------------------------------------------
# Órdenes parciales/totales de los campos (§9.1)
# ---------------------------------------------------------------------------

ORDEN_CAMPOS = {
    "activo_critico":               {"no": 0, "sí": 1},
    "servicio_afectado":            {"no": 0, "sí": 1},
    "datos_o_dinero_comprometidos": {"no": 0, "sí": 1},
    "alcance":                      {"individual": 0, "varios": 1, "organización": 2},
    "en_curso":                     {"no": 0, "sí": 1},
}

IDX_P = {p: i for i, p in enumerate(pr.PRIORIDAD)}
IDX_I = {imp: i for i, imp in enumerate(pr.IMPACTO)}
IDX_U = {u: i for i, u in enumerate(pr.URGENCIA)}


def _todas_entradas_324() -> list[dict[str, str]]:
    campos = list(pr.VALORES_CON_DESCONOCIDO.keys())
    return [
        dict(zip(campos, comb))
        for comb in product(*(pr.VALORES_CON_DESCONOCIDO[c] for c in campos))
    ]


def _todas_entradas_48() -> list[dict[str, str]]:
    campos = list(pr.VALORES.keys())
    return [
        dict(zip(campos, comb))
        for comb in product(*(pr.VALORES[c] for c in campos))
    ]


# ---------------------------------------------------------------------------
# Tabla de verdad de las 48 entradas completas transcrita a mano (§9.4)
# B = Baja · M = Media · Al = Alta · Cr = Crítica
# Columnas (S, D, C):
#   (no,no,no), (no,no,sí), (no,sí,no), (no,sí,sí),
#   (sí,no,no), (sí,no,sí), (sí,sí,no), (sí,sí,sí)
# ---------------------------------------------------------------------------

_ABREV = {"B": "Baja", "M": "Media", "Al": "Alta", "Cr": "Crítica"}

_COLS_SDC = [
    ("no", "no", "no"),
    ("no", "no", "sí"),
    ("no", "sí", "no"),
    ("no", "sí", "sí"),
    ("sí", "no", "no"),
    ("sí", "no", "sí"),
    ("sí", "sí", "no"),
    ("sí", "sí", "sí"),
]

_FILAS_AL = [
    ("no", "individual",   ["B", "M",  "M",  "Al", "M",  "Al", "M",  "Al"]),
    ("no", "varios",       ["B", "M",  "M",  "Al", "M",  "Al", "M",  "Al"]),
    ("no", "organización", ["M", "Al", "Al", "Cr", "Al", "Cr", "Al", "Cr"]),
    ("sí", "individual",   ["M", "Al", "Al", "Cr", "Al", "Cr", "Al", "Cr"]),
    ("sí", "varios",       ["M", "Al", "Al", "Cr", "Al", "Cr", "Al", "Cr"]),
    ("sí", "organización", ["M", "Al", "Al", "Cr", "Al", "Cr", "Al", "Cr"]),
]

TABLA_VERDAD_48: list[tuple[dict[str, str], str]] = [
    (
        {
            "activo_critico": a,
            "servicio_afectado": s,
            "datos_o_dinero_comprometidos": d,
            "alcance": l,
            "en_curso": c,
        },
        _ABREV[p_abrev],
    )
    for a, l, resultados in _FILAS_AL
    for (s, d, c), p_abrev in zip(_COLS_SDC, resultados)
]


# ---------------------------------------------------------------------------
# T1–T9 (§9.5)
# ---------------------------------------------------------------------------


def test_t1_las_324_entradas_producen_resultado_valido():
    """T1: las 324 entradas posibles producen un resultado válido."""
    entradas = _todas_entradas_324()
    assert len(entradas) == 324
    for ent in entradas:
        res = pr.calcular_prioridad(ent)
        assert isinstance(res, pr.ResultadoPrioridad)
        assert res.prioridad_min in pr.PRIORIDAD
        assert res.prioridad_max in pr.PRIORIDAD
        assert IDX_P[res.prioridad_min] <= IDX_P[res.prioridad_max]
        assert res.impacto_min in pr.IMPACTO
        assert res.impacto_max in pr.IMPACTO
        assert IDX_I[res.impacto_min] <= IDX_I[res.impacto_max]
        assert res.urgencia_min in pr.URGENCIA
        assert res.urgencia_max in pr.URGENCIA
        assert IDX_U[res.urgencia_min] <= IDX_U[res.urgencia_max]
        assert res.determinada == (res.prioridad_min == res.prioridad_max)
        esperados_faltantes = tuple(
            c for c in pr.VALORES if ent[c] == pr.DESCONOCIDO
        )
        assert res.campos_faltantes == esperados_faltantes


def test_t2_las_48_entradas_coinciden_con_tabla_de_verdad():
    """T2: las 48 entradas completas coinciden con la tabla de §9.4 transcrita a mano."""
    assert len(TABLA_VERDAD_48) == 48
    for ent, esperado in TABLA_VERDAD_48:
        res = pr.calcular_prioridad(ent)
        assert res.prioridad_min == esperado, f"Fallo en {ent}: {res}"
        assert res.prioridad_max == esperado, f"Fallo en {ent}: {res}"


def test_t3_determinismo_y_orden_de_campos():
    """T3: determinismo al repetir el cálculo y al cambiar el orden de los campos."""
    muestra = [
        {"activo_critico": "no", "servicio_afectado": "sí",
         "datos_o_dinero_comprometidos": "no", "alcance": "varios",
         "en_curso": "sí"},
        {"activo_critico": "desconocido", "servicio_afectado": "desconocido",
         "datos_o_dinero_comprometidos": "sí", "alcance": "desconocido",
         "en_curso": "no"},
        {c: pr.DESCONOCIDO for c in pr.VALORES},
    ]
    for ent in muestra:
        r1 = pr.calcular_prioridad(ent)
        r2 = pr.calcular_prioridad(ent)
        assert r1 == r2
        claves_invertidas = dict(reversed(list(ent.items())))
        r3 = pr.calcular_prioridad(claves_invertidas)
        assert r1 == r3


def test_t4_cuatro_niveles_alcanzables_y_conteo():
    """T4: los cuatro niveles son alcanzables (conteo §9.4: Baja 2, Media 12, Alta 22, Crítica 12)."""
    entradas = _todas_entradas_48()
    assert len(entradas) == 48
    conteo = {p: 0 for p in pr.PRIORIDAD}
    for ent in entradas:
        res = pr.calcular_prioridad(ent)
        conteo[res.prioridad_min] += 1
    assert conteo == {"Baja": 2, "Media": 12, "Alta": 22, "Crítica": 12}


def test_t5_monotonia_entradas_completas():
    """T5: en entradas completas, si x >= y campo por campo, P(x) >= P(y)."""
    entradas = _todas_entradas_48()
    resultados = [(e, IDX_P[pr.calcular_prioridad(e).prioridad_min]) for e in entradas]
    for e1, p1 in resultados:
        for e2, p2 in resultados:
            if all(ORDEN_CAMPOS[c][e1[c]] >= ORDEN_CAMPOS[c][e2[c]] for c in pr.VALORES):
                assert p1 >= p2, f"Violación de monotonía: {e1} ({p1}) < {e2} ({p2})"


def test_t6_monotonia_con_mismos_desconocidos():
    """T6: con el mismo conjunto de desconocidos y los conocidos >=, P_min y P_max son >=."""
    entradas = _todas_entradas_324()
    res_map = [
        (e, pr.calcular_prioridad(e))
        for e in entradas
    ]
    # Agrupamos por máscara de desconocidos para comparar solo pares comparables.
    por_mascara: dict[tuple[str, ...], list[tuple[dict[str, str], pr.ResultadoPrioridad]]] = {}
    for e, r in res_map:
        por_mascara.setdefault(r.campos_faltantes, []).append((e, r))

    for faltantes, grupo in por_mascara.items():
        conocidos = [c for c in pr.VALORES if c not in faltantes]
        for e1, r1 in grupo:
            for e2, r2 in grupo:
                if all(ORDEN_CAMPOS[c][e1[c]] >= ORDEN_CAMPOS[c][e2[c]] for c in conocidos):
                    assert IDX_P[r1.prioridad_min] >= IDX_P[r2.prioridad_min]
                    assert IDX_P[r1.prioridad_max] >= IDX_P[r2.prioridad_max]


def test_t7_inclusion_al_completar_desconocido():
    """T7: si x' completa algún desconocido de x, el rango de x' queda contenido en el de x."""
    entradas = _todas_entradas_324()
    for x in entradas:
        rx = pr.calcular_prioridad(x)
        for campo in rx.campos_faltantes:
            for val in pr.VALORES[campo]:
                x_prima = dict(x)
                x_prima[campo] = val
                rxp = pr.calcular_prioridad(x_prima)
                assert IDX_P[rx.prioridad_min] <= IDX_P[rxp.prioridad_min]
                assert IDX_P[rxp.prioridad_max] <= IDX_P[rx.prioridad_max]


def test_t8_entradas_completas_tienen_rango_colapsado():
    """T8: en toda entrada completa, P_min == P_max y determinada == True."""
    for ent in _todas_entradas_48():
        res = pr.calcular_prioridad(ent)
        assert res.prioridad_min == res.prioridad_max
        assert res.impacto_min == res.impacto_max
        assert res.urgencia_min == res.urgencia_max
        assert res.determinada is True
        assert res.campos_faltantes == ()


def test_t9_orden_de_la_cola_y_estabilidad():
    """T9: el orden de la cola es P_max desc, P_min desc, fecha asc, id asc y es estable."""
    items = [
        # (id, fecha, entrada)
        ("INC-03", "2026-11-28T10:00:00Z", {
            "activo_critico": "no", "servicio_afectado": "no",
            "datos_o_dinero_comprometidos": "no", "alcance": "individual",
            "en_curso": "no"}),  # Baja - Baja
        ("INC-02", "2026-11-28T09:00:00Z", {
            "activo_critico": "desconocido", "servicio_afectado": "sí",
            "datos_o_dinero_comprometidos": "sí", "alcance": "individual",
            "en_curso": "sí"}),  # Alta - Crítica
        ("INC-01", "2026-11-28T08:00:00Z", {
            "activo_critico": "sí", "servicio_afectado": "sí",
            "datos_o_dinero_comprometidos": "no", "alcance": "organización",
            "en_curso": "sí"}),  # Crítica - Crítica
        ("INC-05", "2026-11-28T11:00:00Z", {
            "activo_critico": "no", "servicio_afectado": "sí",
            "datos_o_dinero_comprometidos": "no", "alcance": "organización",
            "en_curso": "no"}),  # Alta - Alta
        ("INC-04", "2026-11-28T09:30:00Z", {
            "activo_critico": "desconocido", "servicio_afectado": "sí",
            "datos_o_dinero_comprometidos": "sí", "alcance": "individual",
            "en_curso": "sí"}),  # Alta - Crítica (fecha posterior a INC-02)
        ("INC-06", "2026-11-28T07:00:00Z", {
            "activo_critico": "desconocido", "servicio_afectado": "no",
            "datos_o_dinero_comprometidos": "no", "alcance": "individual",
            "en_curso": "sí"}),  # Media - Alta (menor P_min que INC-05 pese a fecha anterior)
        ("INC-04B", "2026-11-28T09:30:00Z", {
            "activo_critico": "desconocido", "servicio_afectado": "sí",
            "datos_o_dinero_comprometidos": "sí", "alcance": "individual",
            "en_curso": "sí"}),  # Alta - Crítica (empata P_max, P_min y fecha con INC-04)
    ]

    def ordenar(lista):
        return [
            iid for iid, _, _ in sorted(
                lista,
                key=lambda x: pr.clave_orden(
                    pr.calcular_prioridad(x[2]),
                    fecha_ingreso=x[1],
                    identificador=x[0],
                ),
            )
        ]

    orden_esperado = ["INC-01", "INC-02", "INC-04", "INC-04B", "INC-05", "INC-06", "INC-03"]
    assert ordenar(items) == orden_esperado
    # Estabilidad entre ejecuciones y ante distinto orden inicial
    assert ordenar(list(reversed(items))) == orden_esperado


# ---------------------------------------------------------------------------
# Pruebas adicionales de validación, presentación y casos límite
# ---------------------------------------------------------------------------


def test_validacion_entradas_invalidas():
    with pytest.raises(TypeError, match="dict"):
        pr.calcular_prioridad(["no", "no", "no", "individual", "no"])  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="campos faltantes"):
        pr.calcular_prioridad({})

    base = {c: pr.DESCONOCIDO for c in pr.VALORES}

    incompleto = dict(base)
    del incompleto["en_curso"]
    with pytest.raises(ValueError, match="campos faltantes"):
        pr.calcular_prioridad(incompleto)

    extra = dict(base)
    extra["categoria"] = "Phishing"
    with pytest.raises(ValueError, match="campos no reconocidos"):
        pr.calcular_prioridad(extra)

    for valor_invalido in ("si", "pais", "", None, True):
        valor_mal = dict(base)
        valor_mal["en_curso"] = valor_invalido  # type: ignore[assignment]
        with pytest.raises(ValueError, match="no admitido"):
            pr.calcular_prioridad(valor_mal)


def test_presentacion_determinada_y_con_faltantes():
    completa = {
        "activo_critico": "no", "servicio_afectado": "no",
        "datos_o_dinero_comprometidos": "no", "alcance": "individual",
        "en_curso": "no",
    }
    txt_comp = pr.presentar(pr.calcular_prioridad(completa))
    assert txt_comp == "Prioridad: Baja."

    parcial = {
        "activo_critico": "desconocido", "servicio_afectado": "sí",
        "datos_o_dinero_comprometidos": "no", "alcance": "individual",
        "en_curso": "no",
    }
    txt_parc = pr.presentar(pr.calcular_prioridad(parcial))
    assert "Prioridad posible: Media – Alta." in txt_parc
    assert "Máximo posible: Alta (no confirmado)." in txt_parc
    assert "Falta: activo_critico." in txt_parc


def test_determinada_pese_a_campos_desconocidos():
    """§9.3.3: si P_min == P_max, la prioridad está determinada aunque falten datos."""
    entrada = {
        "activo_critico": "desconocido",
        "servicio_afectado": "sí",
        "datos_o_dinero_comprometidos": "desconocido",
        "alcance": "organización",
        "en_curso": "sí",
    }
    res = pr.calcular_prioridad(entrada)
    assert res.prioridad_min == "Crítica"
    assert res.prioridad_max == "Crítica"
    assert res.determinada is True
    assert res.campos_faltantes == ("activo_critico", "datos_o_dinero_comprometidos")
    txt = pr.presentar(res)
    assert txt == (
        "Prioridad: Crítica. "
        "Falta: activo_critico, datos_o_dinero_comprometidos."
    )


def test_alcance_individual_y_varios_equivalentes():
    """§9.1: individual y varios producen siempre el mismo impacto y prioridad."""
    for ent in _todas_entradas_324():
        if ent["alcance"] == "individual":
            ent_varios = dict(ent, alcance="varios")
            assert pr.calcular_prioridad(ent) == pr.calcular_prioridad(ent_varios)


def test_todos_desconocidos():
    entrada = {c: pr.DESCONOCIDO for c in pr.VALORES}
    res = pr.calcular_prioridad(entrada)
    assert res.prioridad_min == "Baja"
    assert res.prioridad_max == "Crítica"
    assert res.impacto_min == "Bajo"
    assert res.impacto_max == "Alto"
    assert res.urgencia_min == "Normal"
    assert res.urgencia_max == "Alta"
    assert res.determinada is False
    assert res.campos_faltantes == tuple(pr.VALORES.keys())


def test_no_muta_entrada():
    entrada = {
        "activo_critico": "desconocido",
        "servicio_afectado": "sí",
        "datos_o_dinero_comprometidos": "no",
        "alcance": "varios",
        "en_curso": "desconocido",
    }
    copia = dict(entrada)
    pr.calcular_prioridad(entrada)
    assert entrada == copia


def test_extremos_impacto_y_urgencia_consistentes():
    """Verifica que los extremos de I y U no se presenten como confirmados si hay rango."""
    for ent in _todas_entradas_324():
        res = pr.calcular_prioridad(ent)
        if res.impacto_min == res.impacto_max and res.urgencia_min == res.urgencia_max:
            assert res.determinada is True
        if not res.determinada:
            txt = pr.presentar(res)
            assert "(no confirmado)" in txt
            assert "Prioridad posible:" in txt
            assert (res.impacto_min != res.impacto_max) or (res.urgencia_min != res.urgencia_max)
