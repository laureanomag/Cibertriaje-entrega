"""Pruebas de la partición agrupada por ``grupo_particion`` (docs/04 §1.2-2)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from particion_agrupada import (PARTICIONES_G4, asignar_particion,
                                particion_de_registros, particionar_grupos,
                                verificar_sin_solape)


def _grupos(n_por_clase=(("R4", 8), ("R2", 8), ("R1", 8))):
    """Mapa {grupo: clase} de prueba."""
    mapa = {}
    for clase, n in n_por_clase:
        for i in range(n):
            mapa[f"{clase}-{i:02d}"] = clase
    return mapa


def test_particiones_disjuntas_y_completas():
    grupos = _grupos()
    part = particionar_grupos(
        grupos, {"pool_sel": 12, "val_sub": 6, "test": 6}, semilla=7)
    union = set().union(*part.values())
    assert union == set(grupos)
    verificar_sin_solape(part)  # no lanza
    assert {n: len(g) for n, g in part.items()} == {
        "pool_sel": 12, "val_sub": 6, "test": 6}


def test_determinista_misma_semilla():
    grupos = _grupos()
    p1 = particionar_grupos(grupos, {"a": 10, "b": 14}, semilla=42)
    p2 = particionar_grupos(grupos, {"a": 10, "b": 14}, semilla=42)
    assert p1 == p2
    p3 = particionar_grupos(grupos, {"a": 10, "b": 14}, semilla=43)
    assert p3 != p1


def test_estratificacion_por_clase():
    """Cada partición recibe grupos de todas las clases (resto mayor)."""
    grupos = _grupos()
    part = particionar_grupos(
        grupos, {"pool_sel": 12, "val_sub": 6, "test": 6}, semilla=1)
    for nombre, conjunto in part.items():
        clases = {grupos[g] for g in conjunto}
        assert clases == {"R4", "R2", "R1"}, nombre


def test_mapa_inverso():
    grupos = _grupos((("R4", 4), ("R2", 4)))
    part = particionar_grupos(grupos, {"a": 5, "b": 3}, semilla=0)
    mapa = asignar_particion(part)
    assert len(mapa) == 8
    for nombre, conjunto in part.items():
        for g in conjunto:
            assert mapa[g] == nombre


def test_error_grupos_insuficientes():
    with pytest.raises(ValueError, match="grupos"):
        particionar_grupos({"g1": "R4"}, {"a": 5}, semilla=0)


def test_verificar_solape_detecta():
    with pytest.raises(ValueError, match="comparte"):
        verificar_sin_solape({"a": {"g1", "g2"}, "b": {"g2", "g3"}})


def test_particion_de_registros():
    regs = [
        {"grupo_particion": f"G{i}", "categoria_intencionada": "R4",
         "id": i}
        for i in range(6)
    ]
    regs += [{"grupo_particion": f"H{i}", "categoria_intencionada": "R2"}
             for i in range(6)]
    part = particion_de_registros(regs, {"a": 6, "b": 6}, semilla=0)
    assert sum(len(s) for s in part.values()) == 12


def test_grupo_multiclase_atomico_y_estrato_multiconjunto():
    """Grupos fusionados E2 con clases distintas: atómicos (nunca se
    reparten) y estratificados por su multi-conjunto completo
    (docs/04 §3.2), no restringidos a pares monoclase."""
    regs = []
    # 6 grupos monoclase R4 + 6 R2 + 2 grupos multiclase {R4,R3}
    for i in range(6):
        regs.append({"grupo_particion": f"G{i}", "categoria_intencionada": "R4"})
        regs.append({"grupo_particion": f"H{i}", "categoria_intencionada": "R2"})
    for j in range(2):
        regs.append({"grupo_particion": f"M{j}", "categoria_intencionada": "R4"})
        regs.append({"grupo_particion": f"M{j}", "categoria_intencionada": "R3"})
    part = particion_de_registros(regs, {"a": 7, "b": 7}, semilla=5)
    verificar_sin_solape(part)
    assert sum(len(s) for s in part.values()) == 14
    # cada grupo multiclase entero en una sola partición
    mapa = asignar_particion(part)
    assert {"M0", "M1"} <= set(mapa)
    # determinismo
    assert particion_de_registros(regs, {"a": 7, "b": 7}, semilla=5) == part


def test_particionar_grupos_acepta_iterables_y_str():
    """``grupos_clases`` admite str (monoclase) o iterable (multiclase);
    un grupo sin clases lanza ValueError."""
    grupos = {f"g{i}": "R4" for i in range(4)}
    grupos.update({f"m{i}": {"R4", "R6"} for i in range(4)})
    part = particionar_grupos(grupos, {"a": 4, "b": 4}, semilla=1)
    verificar_sin_solape(part)
    assert sum(len(s) for s in part.values()) == 8
    with pytest.raises(ValueError, match="sin clases"):
        particionar_grupos({"x": set(), "y": "R4"}, {"a": 1}, semilla=0)


def test_monoclase_inalterado_por_multiclase():
    """La vía monoclase (str) sigue produciendo la misma partición —
    regresión del comportamiento anterior a la fusión."""
    grupos = _grupos()
    p = particionar_grupos(grupos, {"a": 10, "b": 14}, semilla=42)
    assert sum(len(s) for s in p.values()) == 24
    assert p == particionar_grupos(
        {g: {c} for g, c in grupos.items()}, {"a": 10, "b": 14},
        semilla=42)


def test_particiones_g4_suman_300():
    assert sum(PARTICIONES_G4.values()) == 300
    assert set(PARTICIONES_G4) == {"pool_sel", "val_sub", "test"}
