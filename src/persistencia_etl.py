"""ETL y persistencia relacional de fuentes procesadas de Cibertriaje.

Esquema SQLite (SQLAlchemy Core), diseñado sobre los campos ya aprobados de
``extraccion_openmalsec.extraer_registro`` — sin inventar etiquetas,
prioridades, estados de revisión ni relaciones entre incidentes:

- ``fuentes``: una fila por fuente + revisión fijada (procedencia).
- ``archivos``: una fila por archivo de datos dentro de una fuente.
- ``registros``: una fila por registro, con ``clave_registro`` única por
  archivo (el ``id`` original; si falta, un sustituto determinístico
  ``sha256:`` del JSON del registro — se documenta, no se inventa un id).
- ``registro_problemas``: una fila por problema detectado (los registros
  problemáticos se conservan; nunca se descartan silenciosamente).
- ``cargas``: bitácora técnica de cada ejecución del ETL (fuente,
  revisión, archivos procesados/fallidos, registros leídos/cargados/
  fallidos/con problemas, errores).

La carga es **repetible sin duplicar**: actualiza por clave natural
(``archivo_id``, ``clave_registro``) dentro de una única transacción con
un savepoint por registro.
Los **problemas de calidad** de un registro (id ausente, texto vacío,
malformado) se conservan en ``registro_problemas`` — no son fallos de
procesamiento. Los **errores de carga** (por registro o por archivo) se
anotan en ``cargas.errores`` y en los contadores del resultado — no se
ocultan ni se confunden con los problemas de calidad.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (Column, ForeignKey, Integer, MetaData, Table, Text,
                        UniqueConstraint, create_engine, select)
from sqlalchemy.exc import (DataError, IntegrityError, SQLAlchemyError)

from extraccion_openmalsec import extraer_registro
from similitud_textual import normalizar

METADATA = MetaData()

fuentes = Table(
    "fuentes", METADATA,
    Column("id", Integer, primary_key=True),
    Column("nombre", Text, nullable=False),
    Column("revision", Text, nullable=False, default=""),
    UniqueConstraint("nombre", "revision"),
)

archivos = Table(
    "archivos", METADATA,
    Column("id", Integer, primary_key=True),
    Column("fuente_id", Integer, ForeignKey("fuentes.id"), nullable=False),
    Column("nombre", Text, nullable=False),
    Column("sha256", Text),
    Column("registros_leidos", Integer, nullable=False, default=0),
    UniqueConstraint("fuente_id", "nombre"),
)

registros = Table(
    "registros", METADATA,
    Column("id", Integer, primary_key=True),
    Column("archivo_id", Integer, ForeignKey("archivos.id"), nullable=False),
    Column("clave_registro", Text, nullable=False),
    Column("registro_id", Text),               # id original del JSON (puede ser NULL)
    Column("esquema", Text),
    Column("texto", Text),
    Column("texto_normalizado", Text),
    Column("asunto", Text),
    Column("classification", Text),
    Column("threat_type", Text),
    Column("record_family", Text),
    Column("variant", Text),
    Column("synthetic", Integer),              # 0/1/NULL
    Column("provenance", Text),
    Column("idioma_declarado", Text),
    Column("case_reference", Text),
    Column("organisation", Text),
    UniqueConstraint("archivo_id", "clave_registro"),
)

registro_problemas = Table(
    "registro_problemas", METADATA,
    Column("id", Integer, primary_key=True),
    Column("registro_fk", Integer, ForeignKey("registros.id"), nullable=False),
    Column("problema", Text, nullable=False),
)

cargas = Table(
    "cargas", METADATA,
    Column("id", Integer, primary_key=True),
    Column("fecha", Text, nullable=False),
    Column("fuente", Text, nullable=False),
    Column("directorio", Text, nullable=False),
    Column("revision", Text),                  # NULL en filas de bases viejas
    Column("archivos_procesados", Integer, nullable=False, default=0),
    Column("archivos_fallidos", Integer, nullable=False, default=0),
    Column("registros_leidos", Integer, nullable=False, default=0),
    Column("registros_cargados", Integer, nullable=False, default=0),
    Column("registros_fallidos", Integer, nullable=False, default=0),
    Column("registros_con_problemas", Integer, nullable=False, default=0),
    Column("errores", Text),
)


# ---------------------------------------------------------------------------
# Clasificación de excepciones del bucle por registro — WHITELIST
# ---------------------------------------------------------------------------
class ErrorDatoInvalido(ValueError):
    """Dato de registro inválido detectado en extracción o validación.

    Es la ÚNICA excepción propia recuperable por registro. Debe lanzarse
    **explícitamente**, en el punto exacto donde el código detecta una
    condición de dato inválido que no puede resolver; nunca se obtiene
    convirtiendo excepciones genéricas (``KeyError``, ``TypeError``…),
    porque esas clases también las produce un bug.

    Estado actual: ningún camino del ETL la lanza todavía.
    ``extraer_registro`` resuelve todas las formas de dato conocidas
    (tipos inesperados, campos ausentes) como *problemas de calidad*
    del registro (``registro_problemas``), sin fallar. La clase queda
    en la whitelist para la primera condición irresoluble que se
    detecte explícitamente.

    Hereda de ``ValueError`` para que `except ValueError` genérico en
    código cliente siga funcionando.
    """


# Recuperables por registro — lista CERRADA. Solo errores atribuibles
# al contenido del registro cuya recuperación es segura:
#
#   - ErrorDatoInvalido: dato inválido detectado y lanzado de forma
#     explícita (nunca por conversión de excepciones genéricas).
#   - IntegrityError (DB-API): violación de restricción causada por el
#     dato del registro (duplicado de clave, nulo en columna NOT NULL…).
#   - DataError (DB-API): valor que el motor no puede representar
#     (división por cero en expresión, tipo no convertible…).
#
# TODO lo demás propaga y aborta la carga — en particular:
#   - errores de motor/driver/infraestructura (OperationalError,
#     InterfaceError, InternalError, NotSupportedError);
#   - errores del propio ETL (ProgrammingError — SQL mal construido);
#   - errores transaccionales/de sentencia (PendingRollbackError,
#     StatementError): nunca se convierten en "dato sucio";
#   - errores de programación (AttributeError, KeyError, TypeError,
#     ValueError, NameError), también cuando ocurren dentro de
#     `extraer_registro`: un bug del código no es un registro malo;
#   - BaseException (KeyboardInterrupt, SystemExit).
#
# La POLÍTICA de clasificación es común a todos los motores: se decide
# por familia de excepción DB-API (PEP 249) tal como la envuelve
# `sqlalchemy.exc`, no por mensaje. Las CLASES concretas que llegan en
# cada caso dependen de la implementación DB-API y del driver: la misma
# condición puede llegar con clases distintas en SQLite y en PostgreSQL
# (p. ej., una tabla inexistente llega como OperationalError con
# sqlite3 y como ProgrammingError con psycopg). SQLAlchemy lo advierte:
# «there is no guarantee that different DB-API implementations will
# raise the same exception type for any given error condition»
# (https://docs.sqlalchemy.org/en/20/core/exceptions.html).
ERRORES_DE_DATO = (ErrorDatoInvalido, DataError, IntegrityError)


def crear_engine(destino):
    """Engine para la persistencia ETL.

    ``destino`` puede ser una URL completa de SQLAlchemy (p. ej.
    ``postgresql+psycopg://…`` o ``sqlite:///…``) o una ruta de archivo
    SQLite — incluido ``:memory:`` para pruebas.
    """
    if "://" in str(destino):
        return create_engine(str(destino))
    return create_engine(f"sqlite:///{destino}")


def url_desde_env(prefijo="PG"):
    """Construye la URL PostgreSQL desde variables de entorno.

    Reconoce ``DATABASE_URL`` (completa) o las variables
    ``{prefijo}HOST``, ``{prefijo}PORT``, ``{prefijo}DATABASE``,
    ``{prefijo}USER`` y ``{prefijo}PASSWORD`` (ver ``.env.example``).
    Sin credenciales en el código: si falta alguna variable, lanza
    ``RuntimeError`` con las que faltan.
    """
    import os
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    claves = ["HOST", "DATABASE", "USER", "PASSWORD"]
    faltan = [f"{prefijo}{k}" for k in claves if not os.environ.get(f"{prefijo}{k}")]
    if faltan:
        raise RuntimeError(f"variables de entorno faltantes: {', '.join(faltan)}")
    return ("postgresql+psycopg://"
            f"{os.environ[f'{prefijo}USER']}:{os.environ[f'{prefijo}PASSWORD']}"
            f"@{os.environ[f'{prefijo}HOST']}:{os.environ.get(f'{prefijo}PORT', '5432')}"
            f"/{os.environ[f'{prefijo}DATABASE']}")


def crear_engine_desde_env():
    """Engine PostgreSQL configurado por entorno (ver ``url_desde_env``)."""
    return create_engine(url_desde_env())


def inicializar(engine):
    METADATA.create_all(engine)
    _migrar_cargas(engine)


# Columnas agregadas a ``cargas`` después del esquema inicial. La
# migración es **aditiva**: `create_all` no altera tablas existentes,
# así que una base creada antes recibe las columnas con ALTER TABLE —
# las filas viejas quedan intactas (``revision`` queda NULL porque la
# revisión de cargas pasadas no es reconstruible: se documenta, no se
# inventa).
_COLUMNAS_CARGAS_MIGRACION = (
    ("revision", "TEXT"),
    ("archivos_fallidos", "INTEGER"),
    ("registros_fallidos", "INTEGER"),
)


def _migrar_cargas(engine):
    """ALTER TABLE idempotente de ``cargas`` en bases existentes.

    Funciona igual en SQLite y PostgreSQL: las columnas nuevas son
    NULLables, así que no hace falta valor por defecto ni reescritura
    de filas.
    """
    from sqlalchemy import inspect, text
    with engine.begin() as conn:
        existentes = {c["name"]
                      for c in inspect(conn).get_columns("cargas")}
        for nombre, tipo in _COLUMNAS_CARGAS_MIGRACION:
            if nombre not in existentes:
                conn.execute(text(
                    f"ALTER TABLE cargas ADD COLUMN {nombre} {tipo}"))


def _sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _clave_registro(reg, registro_id):
    """Clave única por registro dentro del archivo.

    ``id`` original si existe; si falta, un sustituto determinístico
    derivado del contenido para que la recarga siga siendo idempotente.
    """
    if registro_id is not None:
        return str(registro_id)
    contenido = json.dumps(reg, ensure_ascii=False, sort_keys=True)
    return "sha256:" + hashlib.sha256(contenido.encode("utf-8")).hexdigest()[:32]


def _upsert_fuente(conn, nombre, revision):
    fila = conn.execute(
        select(fuentes.c.id).where(fuentes.c.nombre == nombre,
                                   fuentes.c.revision == revision)).first()
    if fila:
        return fila[0]
    return conn.execute(fuentes.insert().values(
        nombre=nombre, revision=revision)).inserted_primary_key[0]


def _upsert_archivo(conn, fuente_id, nombre, sha256, n_leidos):
    fila = conn.execute(
        select(archivos.c.id).where(archivos.c.fuente_id == fuente_id,
                                    archivos.c.nombre == nombre)).first()
    if fila:
        conn.execute(archivos.update().where(archivos.c.id == fila[0]).values(
            sha256=sha256, registros_leidos=n_leidos))
        return fila[0]
    return conn.execute(archivos.insert().values(
        fuente_id=fuente_id, nombre=nombre, sha256=sha256,
        registros_leidos=n_leidos)).inserted_primary_key[0]


def _upsert_registro(conn, archivo_id, clave, fila):
    valores = dict(
        archivo_id=archivo_id, clave_registro=clave,
        registro_id=None if fila["id"] is None else str(fila["id"]),
        esquema=fila["esquema"], texto=fila["texto"],
        texto_normalizado=normalizar(fila["texto"]),
        asunto=fila.get("asunto"), classification=fila["classification"],
        threat_type=fila["threat_type"], record_family=fila["record_family"],
        variant=None if fila["variant"] is None else str(fila["variant"]),
        synthetic=None if fila["synthetic"] is None else int(bool(fila["synthetic"])),
        provenance=fila["provenance"], idioma_declarado=fila["idioma_declarado"],
        case_reference=fila.get("case_reference"),
        organisation=fila.get("organisation"))
    existente = conn.execute(
        select(registros.c.id).where(registros.c.archivo_id == archivo_id,
                                     registros.c.clave_registro == clave)).first()
    if existente:
        rid = existente[0]
        conn.execute(registros.update().where(registros.c.id == rid).values(**valores))
        conn.execute(registro_problemas.delete().where(
            registro_problemas.c.registro_fk == rid))
        return rid
    return conn.execute(registros.insert().values(**valores)).inserted_primary_key[0]


def cargar_openmalsec(engine, directorio, fuente="open-malsec", *,
                      revision):
    """ETL completo sobre un directorio de JSON de datos.

    Devuelve un dict con los conteos de la ejecución (incluye
    ``registros_fallidos`` y el detalle en ``errores``: una carga
    parcial nunca se reporta como éxito limpio). Los JSON de origen son
    de solo lectura; ``MANIFEST.json`` se omite igual que en
    ``cargar_registros``.

    Dos niveles de aislamiento:

    - Registro (SAVEPOINT, ``Connection.begin_nested``): un error de
      datos de UN registro se revierte solo a él; cada error queda en
      ``errores`` con archivo, índice, tipo de excepción y mensaje, y
      se cuenta en ``registros_fallidos``.
    - Archivo: un JSON ilegible/corrupto no aborta el lote: se cuenta
      en ``archivos_fallidos`` y queda en ``cargas.errores``.

    Recuperación por registro estricta (whitelist ``ERRORES_DE_DATO``):
    solo ``ErrorDatoInvalido``, ``DataError`` e ``IntegrityError``
    revierten su savepoint. Todo lo demás — estructura, transacción
    (``PendingRollbackError``, ``StatementError``), motor, conexión y
    programación (``KeyError``, ``TypeError``, ``AttributeError``…) —
    propaga y hace rollback de la transacción: un fallo estructural o
    un bug no se disfrazan de datos sucios. La política de clasificación
    (por familia DB-API) es común a todos los motores; las clases
    concretas dependen del driver (ver el comentario de
    ``ERRORES_DE_DATO``).

    ``revision`` es **obligatoria y no vacía**: la tupla
    ``(fuente, revision)`` es la clave natural de procedencia. La
    validación vive aquí y no solo en ``main()`` — cualquier invocación
    programática con revisión vacía lanza ``ValueError``. Ambos valores
    se normalizan (``strip``) antes de usarse para que ``" rev "`` y
    ``"rev"`` sean la misma fuente.
    """
    fuente = str(fuente).strip()
    revision = str(revision).strip()
    if not fuente:
        raise ValueError("fuente no puede estar vacía")
    if not revision:
        raise ValueError(
            "revision es obligatoria: (fuente, revision) es la clave de "
            "procedencia — una revisión vacía permitiría cargar la misma "
            "fuente como dos procedencias distintas")
    directorio = Path(directorio)
    conteo = dict(archivos_procesados=0, archivos_fallidos=0,
                  registros_leidos=0, registros_cargados=0,
                  registros_con_problemas=0, registros_fallidos=0,
                  errores=[])
    inicializar(engine)
    try:
        with engine.begin() as conn:
            fuente_id = _upsert_fuente(conn, fuente, revision)
            for ruta in sorted(directorio.glob("*.json")):
                if ruta.name == "MANIFEST.json":
                    continue
                try:
                    datos = json.loads(ruta.read_text(encoding="utf-8"))
                    if not isinstance(datos, list):
                        raise ValueError("el JSON no es una lista de registros")
                except (OSError, ValueError, json.JSONDecodeError) as exc:
                    # Archivo fallido: no se pudo leer ni decodificar.
                    # Se cuenta aparte de los registros fallidos — un
                    # archivo corrupto no es "un registro malo" y sus
                    # registros no llegan a `registros_leidos`.
                    conteo["archivos_fallidos"] += 1
                    conteo["errores"].append(f"{ruta.name}: {exc}")
                    continue
                archivo_id = _upsert_archivo(
                    conn, fuente_id, ruta.stem, _sha256_archivo(ruta), len(datos))
                conteo["archivos_procesados"] += 1
                conteo["registros_leidos"] += len(datos)
                for idx, reg in enumerate(datos):
                    try:
                        # SAVEPOINT por registro: en PostgreSQL un fallo
                        # abortaría toda la transacción externa; el savepoint
                        # revierte solo este registro y la carga continúa.
                        with conn.begin_nested():
                            if isinstance(reg, dict):
                                # Sin conversión de excepciones: la
                                # extracción resuelve los datos raros
                                # como problemas de calidad; cualquier
                                # excepción que salga de acá es un bug
                                # y propaga (código 4 en la CLI).
                                fila = extraer_registro(ruta.stem, reg)
                            else:
                                # El registro se conserva igual: fila mínima
                                # con clave determinística y problemas
                                # explícitos.
                                fila = dict(
                                    subconjunto=ruta.stem, id=None,
                                    esquema="malformado", texto="",
                                    asunto=None, classification=None,
                                    threat_type=None, record_family=None,
                                    variant=None, synthetic=None,
                                    provenance=None, idioma_declarado=None,
                                    case_reference=None, organisation=None,
                                    problemas=["registro_no_dict",
                                               "texto_vacio"])
                            clave = _clave_registro(reg, fila["id"])
                            rid = _upsert_registro(
                                conn, archivo_id, clave, fila)
                            for p in fila["problemas"]:
                                conn.execute(registro_problemas.insert().values(
                                    registro_fk=rid, problema=p))
                        conteo["registros_cargados"] += 1
                        if fila["problemas"]:
                            conteo["registros_con_problemas"] += 1
                    except ERRORES_DE_DATO as exc:
                        # Error de DATO de UN registro (whitelist cerrada):
                        # el savepoint revierte solo sus escrituras
                        # parciales; el tipo de excepción queda en el
                        # reporte y el contador explícito impide presentar
                        # una carga parcial como éxito limpio.
                        # TODO lo demás (estructura, transacción, motor,
                        # programación) propaga y aborta la carga.
                        conteo["registros_fallidos"] += 1
                        conteo["errores"].append(
                            f"{ruta.name}[{idx}]: "
                            f"{type(exc).__name__}: {exc}")
            conn.execute(cargas.insert().values(
                fecha=datetime.now(timezone.utc).isoformat(),
                fuente=fuente, directorio=str(directorio),
                revision=revision,
                archivos_procesados=conteo["archivos_procesados"],
                archivos_fallidos=conteo["archivos_fallidos"],
                registros_leidos=conteo["registros_leidos"],
                registros_cargados=conteo["registros_cargados"],
                registros_fallidos=conteo["registros_fallidos"],
                registros_con_problemas=conteo["registros_con_problemas"],
                errores="\n".join(conteo["errores"]) or None))
    except SQLAlchemyError:
        raise  # la transacción hace rollback; el error no se oculta
    return conteo


def contar_registros(engine):
    with engine.connect() as conn:
        return conn.execute(select(registros.c.id)).all().__len__()


def listar_registros(engine, limite=None):
    """Lista los registros persistidos para consulta (solo lectura).

    Devuelve una lista de dicts con trazabilidad suficiente para el
    dashboard de triaje: identificador dentro del archivo, subconjunto,
    metadatos declarados por la fuente, la tupla de procedencia
    ``(fuente, revision)`` y el texto canónico. **No** infiere ni mapea
    la categoría: la equivalencia con la taxonomía es una decisión
    metodológica aparte (docs/01 §8, docs/04 §5.2).

    ``limite=None`` (por defecto) devuelve **todos** los registros;
    un entero positivo recorta el resultado (p. ej., para vistas
    preliminares sobre bases grandes).
    """
    consulta = (
        select(registros.c.id, registros.c.clave_registro,
               registros.c.registro_id, registros.c.esquema,
               registros.c.texto, registros.c.asunto,
               registros.c.threat_type, registros.c.record_family,
               registros.c.variant, registros.c.provenance,
               archivos.c.nombre.label("archivo"),
               fuentes.c.nombre.label("fuente"),
               fuentes.c.revision.label("revision"))
        .join(archivos, registros.c.archivo_id == archivos.c.id)
        .join(fuentes, archivos.c.fuente_id == fuentes.c.id)
        .order_by(registros.c.id))
    if limite is not None:
        consulta = consulta.limit(limite)
    with engine.connect() as conn:
        filas = conn.execute(consulta).mappings().all()
    return [dict(f) for f in filas]


def crear_engine_solo_lectura(ruta):
    """Engine SQLite **de solo lectura** para consultar bases persistidas.

    Usado por el explorador de registros del dashboard. Reglas:

    - ``ruta`` debe ser una **ruta de archivo local**; las URLs
      (``://``, ``file:``) se rechazan — la app no abre conexiones
      arbitrarias.
    - El archivo debe existir: si no, ``FileNotFoundError`` antes de
      conectar. En modo ``ro`` SQLite tampoco crearía el archivo, pero
      el error explícito es más claro.
    - La conexión abre con ``mode=ro``: ninguna consulta accidental puede
      escribir en la base (y SQLite nunca crea el archivo).
    """
    s = str(ruta)
    if not s or not s.strip():
        raise ValueError("ruta de base SQLite vacía")
    if "://" in s or s.startswith("file:"):
        raise ValueError(
            f"se espera una ruta de archivo SQLite local, no una URL: "
            f"{s!r}")
    ruta = Path(s)
    if not ruta.is_file():
        raise FileNotFoundError(f"base SQLite inexistente: {ruta}")
    abs_posix = ruta.resolve().as_posix()
    return create_engine(
        f"sqlite:///file:{abs_posix}?mode=ro&uri=true")


def _destino_publico(destino) -> str:
    """Destino apto para imprimir: enmascara la contraseña si ``destino``
    es una URL con credenciales (``postgresql://user:***@host/db``)."""
    s = str(destino)
    if "://" not in s:
        return s
    try:
        from sqlalchemy.engine.url import make_url
        return make_url(s).render_as_string(hide_password=True)
    except Exception:
        return s.split("://", 1)[0] + "://***"


def main(argv=None):
    """Punto de entrada del ETL de Open-MalSec.

    Uso::

        python src/persistencia_etl.py \\
            --directorio data/raw/open-malsec/<revisión>/ \\
            --revision <commit fijado> \\
            --destino data/processed/cibertriaje.sqlite

    ``--revision`` es **obligatorio y no vacío**: la tupla
    ``(fuente, revision)`` es la clave natural de la fuente; una
    revisión vacía permitiría cargar la misma fuente como dos
    procedencias distintas (``""`` vs ``"<commit>"``).

    Con ``--postgres`` se conecta al servidor de ``docker compose``
    usando las variables ``PG*``/``DATABASE_URL`` del entorno (sin
    credenciales en la línea de comandos). Si ``--destino`` recibe una
    URL con credenciales, el resumen impreso la enmascara
    (:func:`_destino_publico`).

    La carga es **idempotente**: reejecutar actualiza por clave natural
    sin duplicar registros; cada ejecución queda en la tabla ``cargas``.

    **Código de salida** (definición precisa e inequívoca):

    - ``0`` — carga completa: al menos un archivo procesado, cero
      ``archivos_fallidos`` y cero ``registros_fallidos``. Los
      *problemas de calidad* de los registros cargados
      (``registros_con_problemas``: id ausente, texto vacío,
      malformado) **no** afectan el código — el registro se procesó,
      no falló.
    - ``1`` — carga parcial: se cargaron registros pero hubo archivos
      o registros fallidos (``archivos_fallidos +
      registros_fallidos > 0``). El resumen JSON igual se imprime.
    - ``2`` — error de uso de ``argparse`` (directorio inexistente,
      ``--revision`` ausente o vacía).
    - ``3`` — carga fallida: nada se cargó (``registros_cargados == 0``
      o ``archivos_procesados == 0``). Una carpeta vacía o que solo
      contiene ``MANIFEST.json`` **no** es una carga completa.
    - ``4`` — error estructural o de infraestructura: cualquier
      excepción que aborte la carga (conexión rechazada, motor caído,
      bug del ETL, error transaccional). El diagnóstico se imprime en
      stderr como ``TipoExcepción: mensaje`` — no se oculta ni se
      confirma una carga inexistente.

    """
    import argparse
    import sys
    p = argparse.ArgumentParser(
        prog="persistencia_etl",
        description="ETL Open-MalSec → SQLite/PostgreSQL (idempotente).")
    p.add_argument("--directorio", required=True,
                   help="carpeta con los JSON de la revisión fijada")
    p.add_argument("--destino", default="data/processed/cibertriaje.sqlite",
                   help="ruta SQLite o URL SQLAlchemy "
                        "(default: %(default)s)")
    p.add_argument("--postgres", action="store_true",
                   help="usar PostgreSQL vía variables de entorno "
                        "(ignora --destino)")
    p.add_argument("--fuente", default="open-malsec",
                   help="nombre de la fuente (default: %(default)s)")
    p.add_argument("--revision", required=True,
                   help="revisión fijada de la fuente (commit/tag); "
                        "obligatoria y no vacía — es la clave de "
                        "procedencia")
    args = p.parse_args(argv)

    if not args.revision.strip():
        p.error("--revision no puede estar vacía")
    if not args.fuente.strip():
        p.error("--fuente no puede estar vacía")
    if not Path(args.directorio).is_dir():
        p.error(f"directorio inexistente: {args.directorio}")

    try:
        engine = (crear_engine_desde_env() if args.postgres
                  else crear_engine(args.destino))
        conteo = cargar_openmalsec(engine, args.directorio,
                                 fuente=args.fuente,
                                 revision=args.revision)
    except Exception as exc:
        # Fallo estructural/infraestructura o bug: se informa el
        # diagnóstico completo en stderr y se devuelve 4 — no se
        # imprime un resumen de carga que no existió.
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 4
    salida = dict(conteo,
                  destino=("postgresql"
                           if args.postgres
                           else _destino_publico(args.destino)))
    print(json.dumps(salida, ensure_ascii=False, indent=2))
    # Códigos: 3 si nada se cargó (aunque no haya errores registrados:
    # una carpeta vacía o solo MANIFEST no es una carga completa);
    # 1 si hubo fallos pero algo cargó; 0 solo en carga completa.
    if (conteo["registros_cargados"] == 0
            or conteo["archivos_procesados"] == 0):
        return 3
    if conteo["archivos_fallidos"] + conteo["registros_fallidos"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
