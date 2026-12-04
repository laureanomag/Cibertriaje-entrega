"""Contraste automático de la matriz E-01…E-33 contra los vocabularios
y las combinaciones implementadas en ``generador_sinteticos`` (FASE 3).

Garantiza que los datos estructurados de ``matriz_escenarios`` no
contengan valores fuera de dominio ni combinaciones que ``Firma``
rechazaría, y que toda rama representable y completamente determinada
produzca una firma válida.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from generador_sinteticos import (
    Firma, ESTADO_HECHO, VECTOR_CONTROLADO, VECTOR_POR_CATEGORIA,
    CAUSA_CONTROLADA, EFECTOS, ACTOR, MECANISMO, ROLES_POR_CATEGORIA,
    ACCION_SOLICITADA,
)
from matriz_escenarios import ESCENARIOS


def test_cobertura_completa_33_escenarios():
    ids = [e.id for e in ESCENARIOS]
    assert ids == [f"E-{i:02d}" for i in range(1, 34)]
    assert all(e.ramas for e in ESCENARIOS)


def test_sin_escenarios_r5():
    """La matriz no inventa escenarios R5: quedan pendientes de la
    propuesta metodológica fundamentada."""
    assert not any(r.categoria == "R5" for e in ESCENARIOS for r in e.ramas)


@pytest.mark.parametrize("esc", ESCENARIOS, ids=lambda e: e.id)
def test_vocabularios_controlados(esc):
    """Todo valor de la rama pertenece a su lista controlada de §6.1/§5.4."""
    for rama in esc.ramas:
        assert rama.categoria in {f"R{i}" for i in range(7)} | {"pendiente"}
        assert set(rama.estado_hecho) <= set(ESTADO_HECHO), \
            f"{esc.id}: estado fuera de dominio"
        assert set(rama.vector) <= set(VECTOR_CONTROLADO), \
            f"{esc.id}: vector fuera de dominio"
        assert set(rama.causa) <= set(CAUSA_CONTROLADA), \
            f"{esc.id}: causa fuera de dominio: {rama.causa}"
        if rama.efectos is not None:
            assert set(rama.efectos) <= set(EFECTOS), \
                f"{esc.id}: efectos fuera de dominio"
            if set(rama.efectos) & {"ninguno", "desconocido"}:
                assert len(rama.efectos) == 1, \
                    f"{esc.id}: efectos excluyentes mezclados"
        assert set(rama.accion_solicitada) <= set(ACCION_SOLICITADA), \
            f"{esc.id}: acción fuera de §5.4"
        for rol in rama.roles:
            assert isinstance(rol, tuple) and len(rol) == 2
            actor, mecanismo = rol
            assert actor in ACTOR and mecanismo in MECANISMO, \
                f"{esc.id}: rol fuera de dominio: {rol}"


@pytest.mark.parametrize("esc", ESCENARIOS, ids=lambda e: e.id)
def test_combinaciones_por_categoria(esc):
    """vector y roles de cada rama están dentro del subconjunto de su
    categoría (cuando la categoría tiene tabla propia)."""
    for rama in esc.ramas:
        if rama.categoria == "pendiente" or not rama.roles:
            continue
        assert set(rama.vector) <= set(VECTOR_POR_CATEGORIA[rama.categoria]), \
            f"{esc.id} ({rama.categoria}): vector fuera del subconjunto"
        permitidos = set(ROLES_POR_CATEGORIA[rama.categoria])
        for rol in rama.roles:
            assert rol in permitidos, \
                f"{esc.id} ({rama.categoria}): rol {rol} no admitido"


def _ramas_firmables():
    for esc in ESCENARIOS:
        for i, rama in enumerate(esc.ramas):
            if (rama.representable and rama.estado_hecho
                    and rama.efectos is not None
                    and rama.categoria != "pendiente"):
                yield f"{esc.id}/r{i}", rama


def test_ramas_determinadas_producen_firma_valida():
    """Toda rama representable y completamente determinada construye una
    Firma que pasa la validación estricta — integración matriz↔código."""
    firmables = list(_ramas_firmables())
    assert firmables, "ninguna rama completamente determinada"
    for nombre, rama in firmables:
        Firma(categoria=rama.categoria, estado_hecho=rama.estado_hecho[0],
              vector=rama.vector, causa=rama.causa, efectos=rama.efectos,
              roles=rama.roles, accion_solicitada=rama.accion_solicitada)


def test_e06_e18_accion_secundaria_resuelta():
    """E-06 y E-18 documentan en `accion_solicitada` el mecanismo de la
    categoría secundaria (`pagar` → +R3, `revelar datos` → +R4) con
    `victima·engano` en roles: válidas desde la opción B aprobada para
    R-CONS-2 (docs/07 §6, 30/11/2026)."""
    for nombre, rama in _ramas_firmables():
        if nombre in ("E-06/r0", "E-18/r0"):
            assert ("victima", "engano") in rama.roles
            f = Firma(categoria=rama.categoria,
                      estado_hecho=rama.estado_hecho[0],
                      vector=rama.vector, causa=rama.causa,
                      efectos=rama.efectos, roles=rama.roles,
                      accion_solicitada=rama.accion_solicitada)
            assert f.categoria == "R2"


def test_ramas_con_efectos_variables_declaradas():
    """Las ramas con efectos «según texto» quedan identificadas como
    pendientes de decisión (no pueden materializar una Firma todavía)."""
    variables = [f"{e.id}" for e in ESCENARIOS for r in e.ramas
                 if r.representable and r.efectos is None]
    assert variables  # existen y están declaradas — no silenciadas


def test_no_representables_son_pendiente_o_r0():
    """Solo las ramas `pendiente` o `R0` quedan fuera del reparto."""
    for esc in ESCENARIOS:
        for rama in esc.ramas:
            if not rama.representable:
                assert rama.categoria in ("pendiente", "R0"), \
                    f"{esc.id}: rama {rama.categoria} marcada no " \
                    f"representable sin ser pendiente/R0"



