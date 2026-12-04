import hashlib
import json
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import persistencia_etl as etl

REG_V2 = {
    "id": "fam-001",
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
REG_PLANO = {"id": "plano-001", "Instruction": "Clasificá.",
             "Input": "Subject: Aviso Body: verifique su cuenta",
             "Output": "Phishing.", "Metadata": {"threat_type": "phishing"}}
REG_SIN_SUBJECT = {"id": "inc-1", "input": {"subject": "", "message": "solo msg"},
                   "output": {}}
REG_SIN_ID = {"input": {"subject": "s", "message": "m"}, "output": {}}
REG_MAL = "esto no es un objeto"


@pytest.fixture()
def datos(tmp_path):
    regs = [REG_V2, REG_PLANO, REG_SIN_SUBJECT, REG_SIN_ID, REG_MAL]
    (tmp_path / "familia-a.json").write_text(
        json.dumps(regs, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "MANIFEST.json").write_text("{}", encoding="utf-8")
    return tmp_path


@pytest.fixture()
def engine():
    eng = etl.crear_engine(":memory:")
    etl.inicializar(eng)
    return eng


def _query(engine, sql_tabla):
    with engine.connect() as c:
        return c.execute(select(func.count()).select_from(sql_tabla)).scalar()


def test_creacion_tablas(engine):
    from sqlalchemy import inspect
    assert set(inspect(engine).get_table_names()) == {
        "fuentes", "archivos", "registros", "registro_problemas", "cargas"}


def test_insercion_y_conteos(engine, datos):
    conteo = etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert conteo["registros_leidos"] == 5
    assert conteo["archivos_procesados"] == 1
    assert _query(engine, etl.registros) == 5   # incluido el malformado
    assert _query(engine, etl.cargas) == 1


def test_unicidad_identificadores(engine, datos):
    etl.cargar_openmalsec(engine, datos, revision="rev-test")
    with engine.connect() as c:
        dup = c.execute(
            select(etl.registros.c.clave_registro,
                   func.count()).group_by(etl.registros.c.clave_registro)
            .having(func.count() > 1)).all()
    assert dup == []


def test_recarga_sin_duplicacion(engine, datos):
    etl.cargar_openmalsec(engine, datos, revision="rev-test")
    etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert _query(engine, etl.registros) == 5
    assert _query(engine, etl.cargas) == 2      # cada ejecución se registra


def test_trazabilidad(engine, datos):
    etl.cargar_openmalsec(engine, datos, revision="rev-x")
    with engine.connect() as c:
        r = c.execute(select(
            etl.registros.c.registro_id, etl.registros.c.record_family,
            etl.registros.c.texto, etl.registros.c.texto_normalizado,
            etl.archivos.c.nombre, etl.fuentes.c.nombre,
            etl.fuentes.c.revision)
            .select_from(etl.registros.join(etl.archivos).join(etl.fuentes))
            .where(etl.registros.c.registro_id == "fam-001")).one()
    assert r[0] == "fam-001" and r[1] == "fam-a"
    assert r[2] == "Vence hoy Renueve en https://x.example.org"
    assert r[3] == "vence hoy renueve en https://x.example.org"
    assert (r[4], r[5], r[6]) == ("familia-a", "open-malsec", "rev-x")


def test_registros_problematicos_se_conservan(engine, datos):
    etl.cargar_openmalsec(engine, datos, revision="rev-test")
    probs = set()
    with engine.connect() as c:
        for (p,) in c.execute(select(etl.registro_problemas.c.problema)):
            probs.add(p)
    # sin id, sin subject, texto vacío y registro no-dict quedan registrados
    assert {"id_ausente", "subject_vacio", "texto_vacio", "registro_no_dict"} <= probs
    # el registro sin id sigue persistido con clave sustituta determinística
    with engine.connect() as c:
        fila = c.execute(select(etl.registros.c.clave_registro).where(
            etl.registros.c.registro_id.is_(None))).all()
    assert fila and fila[0][0].startswith("sha256:")


def test_integridad_fuentes(engine, datos):
    antes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
             for p in datos.glob("*.json")}
    etl.cargar_openmalsec(engine, datos, revision="rev-test")
    despues = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
               for p in datos.glob("*.json")}
    assert antes == despues


def test_correspondencia_origen_persistidos(engine, datos):
    etl.cargar_openmalsec(engine, datos, revision="rev-test")
    origen = {r["id"] for r in json.loads(
        (datos / "familia-a.json").read_text()) if isinstance(r, dict) and r.get("id")}
    with engine.connect() as c:
        persistidos = {r[0] for r in c.execute(
            select(etl.registros.c.registro_id)
            .where(etl.registros.c.registro_id.is_not(None)))}
    assert origen == persistidos


def test_archivo_corrupto_registra_error(engine, tmp_path):
    (tmp_path / "roto.json").write_text("{no es json", encoding="utf-8")
    conteo = etl.cargar_openmalsec(engine, tmp_path, revision="rev-test")
    assert conteo["errores"] and "roto.json" in conteo["errores"][0]
    assert conteo["archivos_fallidos"] == 1
    assert _query(engine, etl.cargas) == 1  # el error queda en la bitácora


def test_archivo_fallido_vs_archivo_procesado(engine, tmp_path, datos):
    """Un archivo corrupto se cuenta en `archivos_fallidos` y el
    procesable carga normal: son contadores separados (D4)."""
    (datos / "roto.json").write_text("{no es json", encoding="utf-8")
    conteo = etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert conteo["archivos_fallidos"] == 1
    assert conteo["archivos_procesados"] == 1
    assert conteo["registros_cargados"] == 5  # solo los del archivo sano


def test_problemas_de_calidad_no_son_fallos(engine, datos):
    """registro_no_dict/sin id/etc. son problemas de CALIDAD
    (`registro_problemas`), no fallos de procesamiento: no cuentan en
    `registros_fallidos` (D4)."""
    conteo = etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert conteo["registros_con_problemas"] > 0
    assert conteo["registros_fallidos"] == 0
    assert conteo["registros_cargados"] == 5


def test_cargas_persiste_conteos_y_revision(engine, datos):
    """`cargas` registra revision, registros_fallidos y
    archivos_fallidos (D2)."""
    etl.cargar_openmalsec(engine, datos, revision="rev-xyz")
    with engine.connect() as c:
        fila = c.execute(select(
            etl.cargas.c.revision, etl.cargas.c.registros_fallidos,
            etl.cargas.c.archivos_fallidos,
            etl.cargas.c.registros_cargados)).one()
    assert fila == ("rev-xyz", 0, 0, 5)


def test_migracion_cargas_base_vieja(datos):
    """Una base con el `cargas` del esquema viejo (sin `revision` ni
    contadores de fallos) recibe las columnas por ALTER TABLE aditivo;
    las filas viejas se conservan (revision queda NULL — no se inventa)."""
    from sqlalchemy import text
    eng = etl.crear_engine(":memory:")
    with eng.begin() as c:
        c.execute(text("""CREATE TABLE cargas (
            id INTEGER PRIMARY KEY, fecha TEXT NOT NULL,
            fuente TEXT NOT NULL, directorio TEXT NOT NULL,
            archivos_procesados INTEGER NOT NULL DEFAULT 0,
            registros_leidos INTEGER NOT NULL DEFAULT 0,
            registros_cargados INTEGER NOT NULL DEFAULT 0,
            registros_con_problemas INTEGER NOT NULL DEFAULT 0,
            errores TEXT)"""))
        c.execute(text(
            "INSERT INTO cargas (fecha, fuente, directorio) "
            "VALUES ('2026-11-01T00:00:00+00:00','open-malsec','/viejo')"))
    conteo = etl.cargar_openmalsec(eng, datos, revision="rev-nueva")
    assert conteo["registros_cargados"] == 5
    with eng.connect() as c:
        filas = c.execute(text(
            "SELECT fuente, revision, registros_fallidos "
            "FROM cargas ORDER BY id")).all()
    assert len(filas) == 2
    assert filas[0] == ("open-malsec", None, None)  # fila vieja intacta
    assert filas[1] == ("open-malsec", "rev-nueva", 0)


# ---------------------------------------------------------------------------
# Revisión obligatoria dentro de la función (no solo en main)
# ---------------------------------------------------------------------------

def test_cargar_sin_revision_lanza(engine, datos):
    with pytest.raises(TypeError):
        etl.cargar_openmalsec(engine, datos)  # revision es keyword-only


@pytest.mark.parametrize("rev", ["", "   "])
def test_cargar_revision_vacia_lanza(engine, datos, rev):
    with pytest.raises(ValueError, match="revision"):
        etl.cargar_openmalsec(engine, datos, revision=rev)


def test_cargar_fuente_vacia_lanza(engine, datos):
    with pytest.raises(ValueError, match="fuente"):
        etl.cargar_openmalsec(engine, datos, fuente="  ",
                              revision="r1")


def test_revision_y_fuente_normalizan_espacios(engine, datos):
    """`"  rev "` y `"rev"` deben ser la misma procedencia (una fuente)."""
    etl.cargar_openmalsec(engine, datos, revision="  rev-x  ")
    etl.cargar_openmalsec(engine, datos, revision="rev-x")
    with engine.connect() as c:
        filas = c.execute(select(etl.fuentes.c.revision)).all()
    assert [r[0] for r in filas] == ["rev-x"]  # una sola fuente, sin duplicar


# ---------------------------------------------------------------------------
# Fallo recuperable por registro (SAVEPOINT): un registro malo no se lleva
# el lote — aplica a cualquier excepción, no solo a errores de base.
# ---------------------------------------------------------------------------

def test_fallo_recuperable_dato_invalido(engine, datos, monkeypatch):
    """ErrorDatoInvalido en un registro no aborta la carga: el savepoint
    revierte solo ese registro y el resto se persiste."""
    original = etl._upsert_registro
    calls = {"n": 0}

    def falla_segundo(conn, archivo_id, clave, fila):
        calls["n"] += 1
        if calls["n"] == 2:
            raise etl.ErrorDatoInvalido("dato inválido simulado")
        return original(conn, archivo_id, clave, fila)

    monkeypatch.setattr(etl, "_upsert_registro", falla_segundo)
    conteo = etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert conteo["registros_cargados"] == 4      # 5 leídos − 1 fallido
    assert conteo["registros_fallidos"] == 1      # explícito, no "éxito limpio"
    assert len(conteo["errores"]) == 1
    assert "ErrorDatoInvalido" in conteo["errores"][0]  # tipo visible
    assert "[1]" in conteo["errores"][0]          # índice del registro
    assert _query(engine, etl.registros) == 4
    assert _query(engine, etl.cargas) == 1        # transacción comprometida


def test_error_estructural_conexion_aborta(engine, datos, monkeypatch):
    """Un OperationalError (conexión/driver) NO se traga por registro:
    propaga y la transacción hace rollback — no se carga nada."""
    from sqlalchemy.exc import OperationalError

    def falla_siempre(conn, archivo_id, clave, fila):
        raise OperationalError("stmt", {}, Exception("connection lost"))

    monkeypatch.setattr(etl, "_upsert_registro", falla_siempre)
    with pytest.raises(OperationalError):
        etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert _query(engine, etl.registros) == 0     # rollback completo


def test_error_estructural_interface_aborta(engine, datos, monkeypatch):
    """InterfaceError (driver DB-API) tampoco es recuperable por registro."""
    from sqlalchemy.exc import InterfaceError

    def falla_siempre(conn, archivo_id, clave, fila):
        raise InterfaceError("stmt", {}, Exception("driver error"))

    monkeypatch.setattr(etl, "_upsert_registro", falla_siempre)
    with pytest.raises(InterfaceError):
        etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert _query(engine, etl.registros) == 0


def _excepcion_no_recuperable(tipo):
    """Instancia una excepción NO recuperable por registro para el
    monkeypatch (las DBAPIError reciben (statement, params, orig))."""
    from sqlalchemy.exc import (InternalError, NotSupportedError,
                                PendingRollbackError, ProgrammingError,
                                StatementError)
    if tipo == "AttributeError":
        return AttributeError("atributo inexistente simulado")
    if tipo == "NameError":
        return NameError("nombre inexistente simulado")
    if tipo == "KeyError":
        return KeyError("clave inexistente simulada")
    if tipo == "TypeError":
        return TypeError("tipo inesperado simulado")
    if tipo == "PendingRollbackError":
        return PendingRollbackError("transacción ya revertida")
    if tipo == "StatementError":
        return StatementError("error de sentencia", "SELECT 1", {},
                              Exception("orig"))
    cls = {"InternalError": InternalError,
           "ProgrammingError": ProgrammingError,
           "NotSupportedError": NotSupportedError}[tipo]
    return cls("stmt", {}, Exception(f"{tipo} simulado"))


@pytest.mark.parametrize("tipo", [
    "InternalError", "ProgrammingError", "NotSupportedError",
    "PendingRollbackError", "StatementError",
    "AttributeError", "NameError", "KeyError", "TypeError",
])
def test_errores_no_recuperables_abortan(engine, datos, monkeypatch, tipo):
    """Whitelist estricta: estructurales, transaccionales/sentencia y
    errores de programación (incluidos KeyError/TypeError, antes
    tragados) NO se registran como fallo de un registro: propagan y
    la transacción hace rollback completo (D3)."""
    exc = _excepcion_no_recuperable(tipo)

    def falla_siempre(conn, archivo_id, clave, fila):
        raise exc

    monkeypatch.setattr(etl, "_upsert_registro", falla_siempre)
    with pytest.raises(type(exc)):
        etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert _query(engine, etl.registros) == 0   # rollback completo
    assert _query(engine, etl.cargas) == 0      # no quedó carga fantasma


def test_savepoint_revierte_escritura_parcial_real(engine, datos,
                                                  monkeypatch):
    """Savepoint con escritura parcial REAL y error SQL REAL en SQLite:
    el registro se inserta, luego una violación NOT NULL real revierte
    solo su savepoint — sin cambios parciales; el siguiente carga."""
    original = etl._upsert_registro
    calls = {"n": 0}

    def falla_segundo(conn, archivo_id, clave, fila):
        calls["n"] += 1
        rid = original(conn, archivo_id, clave, fila)  # parcial REAL
        if calls["n"] == 2:
            # Error SQL real: problema NOT NULL viola la restricción
            conn.execute(etl.registro_problemas.insert().values(
                registro_fk=rid, problema=None))
        return rid

    monkeypatch.setattr(etl, "_upsert_registro", falla_segundo)
    conteo = etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert conteo["registros_cargados"] == 4
    assert conteo["registros_fallidos"] == 1
    with engine.connect() as c:
        ids = {r[0] for r in c.execute(select(etl.registros.c.registro_id))}
    # el 2.º registro (plano-001) falló: su escritura parcial se revirtió
    assert "plano-001" not in ids
    assert {"fam-001", "inc-1"} <= ids       # anterior y posterior sí
    assert _query(engine, etl.registros) == 4  # 4 filas cargadas


def test_extraccion_bug_interno_propaga(engine, tmp_path, monkeypatch):
    """Un error inesperado dentro de `extraer_registro` (un bug, no un
    dato) NO se convierte en fallo recuperable: propaga y la
    transacción hace rollback completo — en la CLI termina como
    error estructural (código 4)."""
    (tmp_path / "a.json").write_text(json.dumps([REG_V2, REG_PLANO]),
                                     encoding="utf-8")

    def extrae_mal(subconjunto, reg):
        raise AttributeError("bug simulado dentro de extracción")

    monkeypatch.setattr(etl, "extraer_registro", extrae_mal)
    with pytest.raises(AttributeError):
        etl.cargar_openmalsec(engine, tmp_path, revision="rev-test")
    assert _query(engine, etl.registros) == 0   # rollback completo
    assert _query(engine, etl.cargas) == 0      # no quedó carga fantasma


@pytest.mark.parametrize("tipo", ["KeyError", "TypeError", "ValueError",
                                  "AttributeError"])
def test_extraccion_error_generico_propaga(engine, tmp_path, monkeypatch,
                                           tipo):
    """Ninguna excepción genérica lanzada dentro de `extraer_registro`
    se reclasifica como ErrorDatoInvalido: todas propagan — la whitelist
    recuperable no se amplía por conversión."""
    (tmp_path / "a.json").write_text(json.dumps([REG_V2]), encoding="utf-8")

    def extrae_mal(subconjunto, reg):
        raise {"KeyError": KeyError, "TypeError": TypeError,
               "ValueError": ValueError,
               "AttributeError": AttributeError}[tipo]("simulado")

    monkeypatch.setattr(etl, "extraer_registro", extrae_mal)
    with pytest.raises({"KeyError": KeyError, "TypeError": TypeError,
                        "ValueError": ValueError,
                        "AttributeError": AttributeError}[tipo]):
        etl.cargar_openmalsec(engine, tmp_path, revision="rev-test")
    assert _query(engine, etl.registros) == 0
    assert _query(engine, etl.cargas) == 0


def test_dato_invalido_explicito_es_recuperable(engine, tmp_path):
    """ErrorDatoInvalido lanzada EXPLÍCITAMENTE (la condición se detectó
    como dato inválido, no por conversión) sí es recuperable por
    registro — queda en la whitelist cerrada."""
    (tmp_path / "a.json").write_text(
        json.dumps([REG_V2, dict(REG_V2, id="v2-2")]), encoding="utf-8")
    original = etl.extraer_registro
    calls = {"n": 0}

    def extrae_con_dato_invalido(subconjunto, reg):
        calls["n"] += 1
        if calls["n"] == 1:
            raise etl.ErrorDatoInvalido("condición de dato detectada")
        return original(subconjunto, reg)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(etl, "extraer_registro", extrae_con_dato_invalido)
        conteo = etl.cargar_openmalsec(engine, tmp_path, revision="rev-test")
    assert conteo["registros_cargados"] == 1
    assert conteo["registros_fallidos"] == 1
    assert "ErrorDatoInvalido" in conteo["errores"][0]
    assert _query(engine, etl.registros) == 1


def test_metadata_no_dict_es_problema_no_fallo(engine, tmp_path):
    """metadata con tipo inesperado no rompe la extracción: el registro
    carga con problema `metadata_no_dict` (calidad, no fallo)."""
    reg = dict(REG_V2)
    reg["metadata"] = "esto no es un dict"
    (tmp_path / "a.json").write_text(json.dumps([reg]), encoding="utf-8")
    conteo = etl.cargar_openmalsec(engine, tmp_path, revision="rev-test")
    assert conteo["registros_cargados"] == 1
    assert conteo["registros_fallidos"] == 0
    with engine.connect() as c:
        probs = {r[0] for r in c.execute(
            select(etl.registro_problemas.c.problema))}
    assert "metadata_no_dict" in probs


@pytest.mark.parametrize("tipo", ["IntegrityError", "DataError"])
def test_fallo_recuperable_dbapi_datos(engine, datos, monkeypatch, tipo):
    """Los errores DB-API de datos justificados (IntegrityError,
    DataError) se recuperan por registro: el savepoint revierte solo
    ese registro."""
    from sqlalchemy.exc import DataError, IntegrityError
    cls = {"IntegrityError": IntegrityError,
           "DataError": DataError}[tipo]
    original = etl._upsert_registro
    calls = {"n": 0}

    def falla_primero(conn, archivo_id, clave, fila):
        calls["n"] += 1
        if calls["n"] == 1:
            raise cls("stmt", {}, Exception(f"{tipo} simulado"))
        return original(conn, archivo_id, clave, fila)

    monkeypatch.setattr(etl, "_upsert_registro", falla_primero)
    conteo = etl.cargar_openmalsec(engine, datos, revision="rev-test")
    assert conteo["registros_cargados"] == 4
    assert conteo["registros_fallidos"] == 1
    assert tipo in conteo["errores"][0]
    assert _query(engine, etl.registros) == 4


# ---------------------------------------------------------------------------
# crear_engine_solo_lectura: ruta existente, rechazo de URLs, modo ro
# ---------------------------------------------------------------------------

def _base_ro(tmp_path, datos):
    destino = tmp_path / "ro.sqlite"
    etl.cargar_openmalsec(etl.crear_engine(destino), datos,
                          revision="rev-test")
    return destino


def test_engine_ro_lee_base_existente(tmp_path, datos):
    destino = _base_ro(tmp_path, datos)
    eng = etl.crear_engine_solo_lectura(destino)
    assert etl.contar_registros(eng) == 5


def test_engine_ro_no_crea_archivo(tmp_path):
    faltante = tmp_path / "no-existe.sqlite"
    with pytest.raises(FileNotFoundError, match="inexistente"):
        etl.crear_engine_solo_lectura(faltante)
    assert not faltante.exists()  # no se creó el archivo


@pytest.mark.parametrize("ruta", [
    "sqlite:///data/x.sqlite", "postgresql://h/db", "file:data/x.sqlite",
])
def test_engine_ro_rechaza_urls(ruta):
    with pytest.raises(ValueError, match="URL"):
        etl.crear_engine_solo_lectura(ruta)


def test_engine_ro_rechaza_escritura(tmp_path, datos):
    destino = _base_ro(tmp_path, datos)
    eng = etl.crear_engine_solo_lectura(destino)
    from sqlalchemy.exc import OperationalError
    from sqlalchemy import text
    with pytest.raises(OperationalError):
        with eng.begin() as c:
            c.execute(text(
                "INSERT INTO fuentes (nombre, revision) VALUES ('x','y')"))
