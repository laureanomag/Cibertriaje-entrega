"""Pruebas de persistencia de fichas — sqlite :memory: con FK activas.

El último test (concurrencia de lotes) corre contra PostgreSQL real en
una base de prueba aislada ``cibertriaje_test_lotes``: nunca toca la
base operativa ``cibertriaje`` ni las tablas de Open-MalSec. Se omite
si no hay credenciales ``PG*``/``DATABASE_URL`` en el entorno.
"""
from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import persistencia_etl as etl
import persistencia_fichas as pf
import triaje
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError


def _engine():
    eng = pf.crear_engine_pruebas()
    pf.inicializar_fichas(eng)
    return eng


def _ficha(texto="La computadora de la recepción descargó un archivo "
                "desconocido y ahora el antivirus está bloqueado.",
           fecha="2026-12-05T00:00:00+00:00"):
    return triaje.procesar_reporte(texto=texto, fecha=fecha)


def test_engine_pruebas_tiene_fk_activas():
    eng = _engine()
    with eng.connect() as conn:
        assert conn.exec_driver_sql(
            "PRAGMA foreign_keys").scalar() == 1


def test_inicializar_solo_crea_tablas_propias():
    eng = _engine()
    assert set(inspect(eng).get_table_names()) == {"fichas", "lotes"}


def test_guardar_listar_y_obtener_ficha():
    eng = _engine()
    esperada = _ficha()
    pf.guardar_ficha(eng, esperada)
    assert pf.existe_ficha(eng, esperada["id"])
    servida = pf.obtener_ficha(eng, esperada["id"])
    assert servida["id"] == esperada["id"]
    assert servida["estado_revision"] == "pendiente de revisión humana"
    assert servida["observaciones_analista"] is None
    assert servida["lote_id"] is None
    assert len(pf.listar_fichas(eng)) == 1


def test_id_duplicado_lanza_integrity_error():
    eng = _engine()
    pf.guardar_ficha(eng, _ficha())
    with pytest.raises(IntegrityError):
        pf.guardar_ficha(eng, _ficha())


def test_revision_solo_toca_columnas_mutables():
    eng = _engine()
    esperada = _ficha()
    pf.guardar_ficha(eng, esperada)
    servida = pf.actualizar_revision(
        eng, esperada["id"], observaciones="Confirmado con el área",
        agregar_relacion={"categoria": "R4", "relacion": "engaño"})
    assert servida["observaciones_analista"] == "Confirmado con el área"
    humanas = [r for r in servida["categorias_relacionadas"]
               if r["origen"] == "revision_humana"]
    assert len(humanas) == 1 and humanas[0]["categoria"] == "R4"
    # cuerpo intacto: el snapshot no se altera
    with eng.connect() as conn:
        cuerpo = conn.execute(
            pf.fichas.select().where(
                pf.fichas.c.id == esperada["id"])).mappings().one()["cuerpo"]
    assert cuerpo == esperada


def test_actualizar_revision_id_inexistente():
    eng = _engine()
    assert pf.actualizar_revision(eng, "REP-inexistente",
                                  observaciones="x") is None


def test_crear_lote_asigna_id_unico_y_cuenta():
    eng = _engine()
    a = pf.crear_lote(eng, n_recibidos=3)
    b = pf.crear_lote(eng, n_recibidos=0)
    assert a != b and a.startswith("LT-")
    pf.actualizar_conteos_lote(eng, a, n_creados=2, n_duplicados=1,
                               n_rechazados=0)
    with eng.connect() as conn:
        fila = conn.execute(pf.lotes.select().where(
            pf.lotes.c.lote_id == a)).mappings().one()
    assert (fila["n_recibidos"], fila["n_creados"],
            fila["n_duplicados"]) == (3, 2, 1)
    assert pf.contar_lotes(eng) == 2  # el lote sin fichas también existe


def test_ficha_con_lote_respeta_fk():
    eng = _engine()
    lote = pf.crear_lote(eng, n_recibidos=1)
    pf.guardar_ficha(eng, _ficha(), lote_id=lote)
    assert pf.listar_fichas(eng)[0]["lote_id"] == lote
    with pytest.raises(IntegrityError):
        pf.guardar_ficha(
            eng, _ficha(fecha="2026-12-05T00:00:01+00:00"),
            lote_id="LT-inexistente")


# ------------------------------------------------ concurrencia (PG aislado)

DB_TEST_LOTES = "cibertriaje_test_lotes"


@pytest.mark.skipif(
    not (os.environ.get("DATABASE_URL") or os.environ.get("PGHOST")),
    reason="PostgreSQL no configurado (definir DATABASE_URL o PG*)")
def test_lotes_concurrentes_postgres():
    """N hilos concurrentes → N ``lote_id`` únicos, sin filas perdidas.

    Concurrencia real: ``ThreadPoolExecutor`` dispara los ``INSERT`` en
    paralelo contra PostgreSQL — la secuencia ``IDENTITY`` del motor
    asigna ``seq`` atómicamente. Base exclusiva de prueba
    (``cibertriaje_test_lotes``): la operativa ``cibertriaje`` no se
    toca. Las tablas del test se eliminan al final (drop_all solo
    afecta a ``METADATA_FICHAS`` dentro de la base de prueba).
    """
    url_base = etl.url_desde_env()
    admin = create_engine(url_base.rsplit("/", 1)[0] + "/postgres")
    with admin.connect().execution_options(
            isolation_level="AUTOCOMMIT") as conn:
        existe = conn.execute(text(
            "SELECT 1 FROM pg_database WHERE datname = :d"),
            {"d": DB_TEST_LOTES}).scalar()
        if not existe:
            conn.execute(text(f'CREATE DATABASE "{DB_TEST_LOTES}"'))
    eng = create_engine(url_base.rsplit("/", 1)[0] + "/" + DB_TEST_LOTES)
    n = 8
    try:
        pf.METADATA_FICHAS.drop_all(eng)   # esquema limpio
        pf.inicializar_fichas(eng)
        with ThreadPoolExecutor(max_workers=n) as pool:
            ids = list(pool.map(
                lambda _: pf.crear_lote(eng, n_recibidos=1), range(n)))
        assert len(set(ids)) == n            # todos únicos
        assert len(ids) == n                 # ninguno perdido
        assert pf.contar_lotes(eng) == n     # todas las filas persisten
    finally:
        pf.METADATA_FICHAS.drop_all(eng)
        eng.dispose()
        admin.dispose()
