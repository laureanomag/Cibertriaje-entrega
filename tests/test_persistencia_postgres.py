"""Pruebas de integración contra PostgreSQL real (vía Docker Compose).

Se ejecutan solo si las variables de entorno de conexión están definidas
(DATABASE_URL o PGHOST/PGDATABASE/PGUSER/PGPASSWORD). Con SQLite siguen
corriendo las pruebas de `test_persistencia_etl.py`.
"""

import json
import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import persistencia_etl as etl

pytestmark = pytest.mark.skipif(
    not (os.environ.get("DATABASE_URL") or os.environ.get("PGHOST")),
    reason="PostgreSQL no configurado (definir DATABASE_URL o PG*)")

REG_V2 = {
    "id": "pg-fam-001",
    "instruction": "Analizá este escenario.",
    "input": {"source": "email", "actor": "synthetic-fam-1",
              "subject": "Vence hoy", "message": "Renueve en https://x.example.org",
              "artifacts": [],
              "context": {"case_reference": "INC-1", "organisation": "Org",
                          "subject_user": "U", "device": "D"}},
    "output": {"classification": "phishing", "threat_type": "phishing",
               "summary": "Phishing.", "indicators": [],
               "attack_techniques": [], "recommended_actions": []},
    "metadata": {"record_family": "fam-a", "variant": 1, "synthetic": True,
                 "provenance": "synthetic_curated"},
}
REG_PLANO = {"id": "pg-plano-001", "Instruction": "Clasificá.",
             "Input": "Subject: Aviso Body: verifique su cuenta",
             "Output": "Phishing.", "Metadata": {"threat_type": "phishing"}}
REG_SIN_ID = {"input": {"subject": "s", "message": "m"}, "output": {}}
REG_MAL = "no es un objeto"


TEST_DB = "cibertriaje_test"


@pytest.fixture(scope="session")
def _pg_url():
    """Crea la base de prueba ``cibertriaje_test`` si no existe (la base
    real ``cibertriaje`` nunca se toca) y devuelve su URL."""
    url_base = etl.url_desde_env()
    eng_admin = etl.crear_engine(url_base.rsplit("/", 1)[0] + "/postgres")
    from sqlalchemy import text
    with eng_admin.connect().execution_options(
            isolation_level="AUTOCOMMIT") as c:
        existe = c.execute(text(
            "SELECT 1 FROM pg_database WHERE datname = :d"),
            {"d": TEST_DB}).scalar()
        if not existe:
            c.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    eng_admin.dispose()
    return url_base.rsplit("/", 1)[0] + "/" + TEST_DB


@pytest.fixture()
def pg_engine(_pg_url):
    """Engine sobre la base de prueba con esquema limpio por test."""
    eng = etl.crear_engine(_pg_url)
    etl.METADATA.drop_all(eng)
    etl.inicializar(eng)
    yield eng
    eng.dispose()


@pytest.fixture()
def datos(tmp_path):
    regs = [REG_V2, REG_PLANO, REG_SIN_ID, REG_MAL]
    (tmp_path / "familia-pg.json").write_text(
        json.dumps(regs, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "MANIFEST.json").write_text("{}", encoding="utf-8")
    return tmp_path


def _contar(engine, tabla):
    with engine.connect() as c:
        return c.execute(select(func.count()).select_from(tabla)).scalar()


def test_pg_creacion_tablas(pg_engine):
    from sqlalchemy import inspect
    assert set(inspect(pg_engine).get_table_names()) >= {
        "fuentes", "archivos", "registros", "registro_problemas", "cargas"}


def test_pg_insercion_unicidad(pg_engine, datos):
    conteo = etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    assert conteo["registros_cargados"] == 4
    assert _contar(pg_engine, etl.registros) == 4
    with pg_engine.connect() as c:
        dup = c.execute(
            select(etl.registros.c.clave_registro, func.count())
            .group_by(etl.registros.c.clave_registro)
            .having(func.count() > 1)).all()
    assert dup == []


def test_pg_recarga_idempotente(pg_engine, datos):
    etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    assert _contar(pg_engine, etl.registros) == 4
    assert _contar(pg_engine, etl.cargas) == 2


def test_pg_trazabilidad(pg_engine, datos):
    etl.cargar_openmalsec(pg_engine, datos, revision="pg-rev")
    with pg_engine.connect() as c:
        fila = c.execute(select(
            etl.registros.c.registro_id, etl.registros.c.record_family,
            etl.archivos.c.nombre, etl.fuentes.c.revision)
            .select_from(etl.registros.join(etl.archivos).join(etl.fuentes))
            .where(etl.registros.c.registro_id == "pg-fam-001")).one()
    assert fila == ("pg-fam-001", "fam-a", "familia-pg", "pg-rev")


def test_pg_transaccion_rollback(pg_engine):
    from sqlalchemy.exc import IntegrityError
    with pg_engine.connect() as c:
        try:
            with c.begin():
                c.execute(etl.fuentes.insert().values(nombre="t1", revision="r"))
                c.execute(etl.fuentes.insert().values(nombre="t1", revision="r"))
        except IntegrityError:
            pass
    assert _contar(pg_engine, etl.fuentes) == 0   # rollback confirmado


def test_pg_problematicos_conservados(pg_engine, datos):
    etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    probs = set()
    with pg_engine.connect() as c:
        for (p,) in c.execute(select(etl.registro_problemas.c.problema)):
            probs.add(p)
    assert {"id_ausente", "registro_no_dict", "texto_vacio"} <= probs


def test_pg_savepoint_error_real_en_servidor(pg_engine, datos,
                                             monkeypatch):
    """Escritura parcial REAL + error real en el servidor dentro del
    savepoint: ``SELECT 1/0`` hace que PostgreSQL aborte la
    subtransacción (SQLSTATE 22012 → DataError); el savepoint la
    revierte, el registro fallido no deja escrituras parciales y el
    siguiente registro persiste. Sin savepoint toda la transacción
    quedaría en estado abortado."""
    from sqlalchemy import text
    original = etl._upsert_registro
    calls = {"n": 0}

    def falla_segundo(conn, archivo_id, clave, fila):
        calls["n"] += 1
        rid = original(conn, archivo_id, clave, fila)   # parcial REAL
        if calls["n"] == 2:
            conn.execute(text("SELECT 1/0"))   # error real del servidor
        return rid

    monkeypatch.setattr(etl, "_upsert_registro", falla_segundo)
    conteo = etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    assert conteo["registros_cargados"] == 3   # 4 leídos − 1 fallido
    assert conteo["registros_fallidos"] == 1
    assert len(conteo["errores"]) == 1
    with pg_engine.connect() as c:
        ids = {r[0] for r in c.execute(
            select(etl.registros.c.registro_id))}
    assert "pg-plano-001" not in ids   # escritura parcial revertida
    assert "pg-fam-001" in ids         # el anterior persistió
    assert _contar(pg_engine, etl.registros) == 3  # el posterior sí
    assert _contar(pg_engine, etl.cargas) == 1


def test_pg_error_conexion_aborta_lote(pg_engine, datos, monkeypatch):
    """Un OperationalError (nivel conexión/driver) no es un error de
    datos: propaga, la transacción hace rollback y no queda ningún
    registro — un fallo estructural no se disfraza de datos sucios."""
    from sqlalchemy.exc import OperationalError

    def falla_siempre(conn, archivo_id, clave, fila):
        raise OperationalError("stmt", {}, Exception("connection lost"))

    monkeypatch.setattr(etl, "_upsert_registro", falla_siempre)
    with pytest.raises(OperationalError):
        etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    assert _contar(pg_engine, etl.registros) == 0
    assert _contar(pg_engine, etl.cargas) == 0


def test_pg_programming_error_aborta(pg_engine, datos, monkeypatch):
    """ProgrammingError (bug del ETL, no del dato) aborta también en
    PostgreSQL — la clasificación por clase de excepción es coherente
    entre motores (D3)."""
    from sqlalchemy.exc import ProgrammingError

    def falla_siempre(conn, archivo_id, clave, fila):
        raise ProgrammingError("stmt", {}, Exception("bug simulado"))

    monkeypatch.setattr(etl, "_upsert_registro", falla_siempre)
    with pytest.raises(ProgrammingError):
        etl.cargar_openmalsec(pg_engine, datos, revision="rev-test")
    assert _contar(pg_engine, etl.registros) == 0
    assert _contar(pg_engine, etl.cargas) == 0


def test_pg_cargas_persiste_revision_y_fallidos(pg_engine, datos):
    """`cargas` registra revision + contadores de fallos igual que en
    SQLite (D2, coherente entre motores)."""
    conteo = etl.cargar_openmalsec(pg_engine, datos, revision="pg-rev-2")
    assert conteo["registros_fallidos"] == 0
    with pg_engine.connect() as c:
        fila = c.execute(select(
            etl.cargas.c.revision, etl.cargas.c.registros_fallidos,
            etl.cargas.c.archivos_fallidos,
            etl.cargas.c.registros_cargados)).one()
    assert fila == ("pg-rev-2", 0, 0, 4)


def test_pg_archivo_corrupto_cuenta_archivos_fallidos(pg_engine, tmp_path):
    """Un JSON ilegible se cuenta en archivos_fallidos (D4) y el lote
    continúa — mismo comportamiento que SQLite."""
    (tmp_path / "roto.json").write_text("{no es json", encoding="utf-8")
    (tmp_path / "ok.json").write_text(
        json.dumps([REG_PLANO], ensure_ascii=False), encoding="utf-8")
    conteo = etl.cargar_openmalsec(pg_engine, tmp_path, revision="pg-rev-3")
    assert conteo["archivos_fallidos"] == 1
    assert conteo["archivos_procesados"] == 1
    assert conteo["registros_cargados"] == 1
