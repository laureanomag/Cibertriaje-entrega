"""Pruebas del punto de entrada CLI del ETL (``persistencia_etl.main``).

Verifica:
- Carga desde un directorio de JSON hacia un SQLite destino.
- Idempotencia: reejecutar no duplica registros (cada ejecución se
  registra en ``cargas``).
- ``MANIFEST.json`` se excluye como en ``cargar_registros``.
- Directorio inexistente → error de uso (SystemExit ≠ 0).
- ``--revision`` obligatorio y no vacío (clave de procedencia).
- ``--postgres`` sin variables de entorno → error explícito, sin
  credenciales en la línea de comandos.
- ``listar_registros``: consulta de solo lectura para el dashboard.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import persistencia_etl as etl

REG_OK = {
    "id": "cli-001",
    "input": {"subject": "Alerta", "message": "Servicio caído"},
    "output": {"classification": "malicious", "threat_type": "dos"},
    "metadata": {"record_family": "fam-cli", "variant": 1},
}


def _directorio_om(tmp_path: Path, registros=None) -> Path:
    datos = tmp_path / "om_rev"
    datos.mkdir()
    (datos / "subset-a.json").write_text(
        json.dumps(registros if registros is not None else [REG_OK]),
        encoding="utf-8")
    (datos / "MANIFEST.json").write_text("{}", encoding="utf-8")
    return datos


def test_main_carga_y_reporta(tmp_path, capsys):
    datos = _directorio_om(tmp_path)
    destino = tmp_path / "salida.sqlite"
    rc = etl.main(["--directorio", str(datos), "--destino", str(destino),
                   "--revision", "rev-cli"])
    assert rc == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["archivos_procesados"] == 1   # MANIFEST excluido
    assert salida["registros_cargados"] == 1
    assert salida["errores"] == []
    engine = etl.crear_engine(destino)
    assert etl.contar_registros(engine) == 1


def test_main_es_idempotente(tmp_path):
    datos = _directorio_om(tmp_path)
    destino = tmp_path / "salida.sqlite"
    argv = ["--directorio", str(datos), "--revision", "r1",
            "--destino", str(destino)]
    etl.main(argv)
    etl.main(argv)
    engine = etl.crear_engine(destino)
    assert etl.contar_registros(engine) == 1  # sin duplicar
    from sqlalchemy import func, select
    with engine.connect() as conn:
        n_cargas = conn.execute(
            select(func.count()).select_from(etl.cargas)).scalar()
    assert n_cargas == 2  # cada ejecución queda registrada


def test_main_directorio_inexistente(tmp_path):
    with pytest.raises(SystemExit) as exc:
        etl.main(["--directorio", str(tmp_path / "no-existe"),
                  "--revision", "r1",
                  "--destino", str(tmp_path / "x.sqlite")])
    assert exc.value.code != 0


def test_main_postgres_sin_env_codigo_4(tmp_path, monkeypatch, capsys):
    """Sin credenciales PG el error de infraestructura no propaga como
    excepción: se informa en stderr y el código es 4."""
    for var in ("DATABASE_URL", "PGHOST", "PGDATABASE", "PGUSER",
                "PGPASSWORD", "PGPORT"):
        monkeypatch.delenv(var, raising=False)
    datos = _directorio_om(tmp_path)
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--postgres"])
    assert rc == 4
    assert "variables de entorno" in capsys.readouterr().err


def test_main_respeta_registro_malformado(tmp_path):
    datos = _directorio_om(tmp_path, registros=[REG_OK, "no-dict", 42])
    destino = tmp_path / "salida.sqlite"
    assert etl.main(["--directorio", str(datos), "--revision", "r1",
                     "--destino", str(destino)]) == 0
    engine = etl.crear_engine(destino)
    assert etl.contar_registros(engine) == 3  # nada se descarta


# ---------------------------------------------------------------------------
# Código de salida (D1): 0 solo si ni archivos ni registros fallaron;
# los problemas de calidad de registros cargados no afectan el código.
# ---------------------------------------------------------------------------

def test_main_codigo_1_registro_fallido(tmp_path, monkeypatch, capsys):
    """Un registro que falla → código 1: cargó algo pero con fallos —
    una carga parcial no se reporta como éxito (D1)."""
    dos = [REG_OK, dict(REG_OK, id="cli-002")]
    datos = _directorio_om(tmp_path, registros=dos)
    original = etl._upsert_registro
    calls = {"n": 0}

    def falla_segundo(conn, archivo_id, clave, fila):
        calls["n"] += 1
        if calls["n"] == 2:
            raise etl.ErrorDatoInvalido("dato inválido simulado")
        return original(conn, archivo_id, clave, fila)

    monkeypatch.setattr(etl, "_upsert_registro", falla_segundo)
    destino = tmp_path / "parcial.sqlite"
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--destino", str(destino)])
    assert rc == 1
    salida = json.loads(capsys.readouterr().out)
    assert salida["registros_fallidos"] == 1
    assert salida["registros_cargados"] == 1  # el bueno sí cargó
    assert etl.contar_registros(etl.crear_engine(destino)) == 1


def test_main_codigo_1_archivo_corrupto(tmp_path, capsys):
    """Un archivo ilegible cuenta en `archivos_fallidos` y el código
    es 1 (parcial) porque el resto del lote cargó (D1 + D4)."""
    datos = _directorio_om(tmp_path)
    (datos / "roto.json").write_text("{no es json", encoding="utf-8")
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--destino", str(tmp_path / "x.sqlite")])
    assert rc == 1
    salida = json.loads(capsys.readouterr().out)
    assert salida["archivos_fallidos"] == 1
    assert salida["archivos_procesados"] == 1  # el sano procesó
    assert salida["registros_cargados"] == 1


def test_main_codigo_3_todos_archivos_corruptos(tmp_path, capsys):
    """Todos los archivos corruptos → 0 cargados → código 3
    (carga fallida, no parcial)."""
    datos = tmp_path / "om_todo_roto"
    datos.mkdir()
    (datos / "a.json").write_text("{roto", encoding="utf-8")
    (datos / "b.json").write_text("[1,2", encoding="utf-8")
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--destino", str(tmp_path / "x.sqlite")])
    assert rc == 3
    salida = json.loads(capsys.readouterr().out)
    assert salida["archivos_fallidos"] == 2
    assert salida["registros_cargados"] == 0


def test_main_codigo_3_directorio_vacio(tmp_path):
    """Una carpeta vacía NO es una carga completa: código 3."""
    datos = tmp_path / "vacio"
    datos.mkdir()
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--destino", str(tmp_path / "x.sqlite")])
    assert rc == 3


def test_main_codigo_3_solo_manifest(tmp_path):
    """Una carpeta que solo contiene MANIFEST.json no carga nada:
    código 3, no 0."""
    datos = tmp_path / "solo_manifest"
    datos.mkdir()
    (datos / "MANIFEST.json").write_text("{}", encoding="utf-8")
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--destino", str(tmp_path / "x.sqlite")])
    assert rc == 3


def test_main_codigo_4_conexion_rechazada(tmp_path, monkeypatch, capsys):
    """Conexión PG rechazada (puerto cerrado) → error de
    infraestructura: código 4 y diagnóstico en stderr."""
    datos = _directorio_om(tmp_path)
    for var, val in (("PGHOST", "127.0.0.1"), ("PGPORT", "1"),
                     ("PGDATABASE", "x"), ("PGUSER", "x"),
                     ("PGPASSWORD", "x"), ("DATABASE_URL", None)):
        if val is None:
            monkeypatch.delenv(var, raising=False)
        else:
            monkeypatch.setenv(var, val)
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--postgres"])
    assert rc == 4
    assert "OperationalError" in capsys.readouterr().err


def test_main_codigo_4_destino_sqlite_inubicable(tmp_path, capsys):
    """Un destino SQLite en un directorio inexistente → el engine no
    puede crear el archivo: código 4 con diagnóstico."""
    datos = _directorio_om(tmp_path)
    rc = etl.main(["--directorio", str(datos), "--revision", "r1",
                   "--destino", str(tmp_path / "noexiste" / "x.sqlite")])
    assert rc == 4
    assert capsys.readouterr().err.strip()  # diagnóstico no oculto


def test_main_problemas_calidad_no_cambian_codigo(tmp_path):
    """Registros cargados CON problemas de calidad (malformado, sin id)
    siguen siendo éxito: código 0 — un problema de calidad no es un
    fallo de procesamiento (D1/D4)."""
    datos = _directorio_om(tmp_path, registros=[REG_OK, "no-dict", 42])
    assert etl.main(["--directorio", str(datos), "--revision", "r1",
                     "--destino", str(tmp_path / "x.sqlite")]) == 0


# ---------------------------------------------------------------------------
# --revision: obligatorio, no vacío, clave de procedencia
# ---------------------------------------------------------------------------

def _n_fuentes(engine):
    from sqlalchemy import func, select
    with engine.connect() as conn:
        return conn.execute(
            select(func.count()).select_from(etl.fuentes)).scalar()


def test_revision_obligatoria(tmp_path):
    datos = _directorio_om(tmp_path)
    with pytest.raises(SystemExit) as exc:
        etl.main(["--directorio", str(datos),
                  "--destino", str(tmp_path / "x.sqlite")])
    assert exc.value.code != 0


@pytest.mark.parametrize("rev", ["", "   "])
def test_revision_vacia_rechazada(tmp_path, rev):
    datos = _directorio_om(tmp_path)
    with pytest.raises(SystemExit) as exc:
        etl.main(["--directorio", str(datos), "--revision", rev,
                  "--destino", str(tmp_path / "x.sqlite")])
    assert exc.value.code != 0


@pytest.mark.parametrize("fuente", ["", "   "])
def test_fuente_vacia_rechazada_codigo_2(tmp_path, fuente):
    """--fuente vacía o solo espacios es error de USO (código 2), no
    estructural: la validación va por p.error igual que --revision."""
    datos = _directorio_om(tmp_path)
    with pytest.raises(SystemExit) as exc:
        etl.main(["--directorio", str(datos), "--revision", "r1",
                  "--fuente", fuente,
                  "--destino", str(tmp_path / "x.sqlite")])
    assert exc.value.code == 2


def test_revisiones_distintas_son_fuentes_distintas(tmp_path):
    datos = _directorio_om(tmp_path)
    destino = tmp_path / "salida.sqlite"
    for rev in ("rev-a", "rev-b"):
        etl.main(["--directorio", str(datos), "--revision", rev,
                  "--destino", str(destino)])
    engine = etl.crear_engine(destino)
    assert _n_fuentes(engine) == 2


def test_misma_revision_no_crea_fuente_nueva(tmp_path):
    datos = _directorio_om(tmp_path)
    destino = tmp_path / "salida.sqlite"
    argv = ["--directorio", str(datos), "--revision", "rev-a",
            "--destino", str(destino)]
    etl.main(argv)
    etl.main(argv)
    engine = etl.crear_engine(destino)
    assert _n_fuentes(engine) == 1
    assert etl.contar_registros(engine) == 1


def test_destino_publico_enmascara_password():
    url = "postgresql://user:secreto123@db.ejemplo:5432/base"
    enmascarado = etl._destino_publico(url)
    assert "secreto123" not in enmascarado
    assert "user" in enmascarado  # usuario sí, contraseña no


def test_destino_publico_sin_credenciales_intacto():
    assert etl._destino_publico("data/x.sqlite") == "data/x.sqlite"


def test_destino_publico_url_rara_no_filtra_secreto():
    """URL con credenciales rara: la contraseña nunca aparece en la
    salida, sea por enmascaramiento o por el fallback del esquema."""
    raro = "motor://user:secreto@@@roto"
    assert "secreto" not in etl._destino_publico(raro)


# ---------------------------------------------------------------------------
# listar_registros: consulta de solo lectura para el dashboard
# ---------------------------------------------------------------------------

def test_listar_registros_devuelve_campos_y_trazabilidad(tmp_path):
    datos = _directorio_om(tmp_path)
    destino = tmp_path / "salida.sqlite"
    etl.main(["--directorio", str(datos), "--revision", "r1",
              "--destino", str(destino)])
    regs = etl.listar_registros(etl.crear_engine(destino))
    assert len(regs) == 1
    r = regs[0]
    for clave in ("id", "clave_registro", "registro_id", "esquema",
                  "texto", "threat_type", "record_family", "archivo"):
        assert clave in r, f"falta {clave}"
    assert r["archivo"] == "subset-a"
    assert r["texto"] == "Alerta Servicio caído"
    assert r["threat_type"] == "dos"


def test_listar_registros_respeta_limite_y_orden(tmp_path):
    datos = _directorio_om(
        tmp_path, registros=[dict(REG_OK, id=f"r{i}") for i in range(5)])
    destino = tmp_path / "salida.sqlite"
    etl.main(["--directorio", str(datos), "--revision", "r1",
              "--destino", str(destino)])
    engine = etl.crear_engine(destino)
    assert len(etl.listar_registros(engine, limite=3)) == 3
    ids = [r["id"] for r in etl.listar_registros(engine)]
    assert ids == sorted(ids)  # orden estable por PK de inserción


def test_listar_registros_sin_limite_devuelve_todos(tmp_path):
    datos = _directorio_om(
        tmp_path, registros=[dict(REG_OK, id=f"r{i}") for i in range(7)])
    destino = tmp_path / "salida.sqlite"
    etl.main(["--directorio", str(datos), "--revision", "r1",
              "--destino", str(destino)])
    regs = etl.listar_registros(etl.crear_engine(destino))
    assert len(regs) == 7


def test_listar_registros_incluye_fuente_y_revision(tmp_path):
    datos = _directorio_om(tmp_path)
    destino = tmp_path / "salida.sqlite"
    etl.main(["--directorio", str(datos), "--revision", "rev-abc",
              "--destino", str(destino)])
    r = etl.listar_registros(etl.crear_engine(destino))[0]
    assert r["fuente"] == "open-malsec"
    assert r["revision"] == "rev-abc"
