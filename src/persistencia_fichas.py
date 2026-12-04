"""Persistencia de fichas de triaje — PostgreSQL (operación) y SQLite (pruebas).

Esquema PROPIO (`METADATA_FICHAS`): tablas ``fichas`` y ``lotes``,
independientes de ``persistencia_etl.METADATA`` — ``create_all`` solo
puede crear estas dos; las cinco tablas de ingesta de Open-MalSec
(``fuentes``, ``archivos``, ``cargas``, ``registros``,
``registro_problemas``) no se tocan.

Fuente de verdad: la columna ``cuerpo`` (JSONB en PostgreSQL, JSON en
SQLite) guarda la ficha íntegra tal como la produce
``triaje.procesar_reporte`` y **nunca se actualiza**. Los campos que el
analista puede modificar viven como columnas separadas
(``observaciones_analista``, ``relaciones_humanas``); al servir la ficha
se superponen sobre el snapshot, sin duplicación divergente (ver
:func:`_ficha_servida`).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (JSON, Column, ForeignKey, Integer, MetaData, Table,
                        Text, create_engine, event, func, insert, select,
                        update)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool

import persistencia_etl

METADATA_FICHAS = MetaData()

lotes = Table(
    "lotes", METADATA_FICHAS,
    # La base asigna `seq` atómicamente (SERIAL en PostgreSQL, rowid
    # en SQLite): único bajo concurrencia, sin consulta MAX ni estado
    # en memoria.
    Column("seq", Integer, primary_key=True),
    # NULL durante la creación inicial: se asigna tras obtener `seq`.
    Column("lote_id", Text, unique=True),
    Column("fecha", Text, nullable=False),
    Column("n_recibidos", Integer, nullable=False, default=0),
    Column("n_creados", Integer, nullable=False, default=0),
    Column("n_duplicados", Integer, nullable=False, default=0),
    Column("n_rechazados", Integer, nullable=False, default=0),
)

fichas = Table(
    "fichas", METADATA_FICHAS,
    Column("id", Text, primary_key=True),
    Column("fecha_ingreso", Text, nullable=False),
    Column("lote_id", Text, ForeignKey("lotes.lote_id"), nullable=True),
    Column("cuerpo", JSONB().with_variant(JSON(), "sqlite"),
           nullable=False),
    Column("estado_revision", Text, nullable=False),
    Column("observaciones_analista", Text),
    Column("relaciones_humanas",
           JSONB().with_variant(JSON(), "sqlite"),
           nullable=False, default=list),
)


# ------------------------------------------------------------------ motores

def crear_engine_fichas() -> Engine:
    """Engine PostgreSQL desde las variables ``PG*`` del entorno.

    Reutiliza la configuración de ``persistencia_etl`` (misma instancia
    ``PGHOST:PGPORT/PGDATABASE``) — tablas nuevas, base existente.
    """
    return persistencia_etl.crear_engine_desde_env()


def crear_engine_pruebas() -> Engine:
    """Engine SQLite ``:memory:`` para tests.

    ``StaticPool`` + ``check_same_thread=False`` comparten la misma
    conexión entre hilos (TestClient); ``PRAGMA foreign_keys=ON``
    activa la integridad referencial como en PostgreSQL.
    """
    engine = create_engine("sqlite://",
                           connect_args={"check_same_thread": False},
                           poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _registro):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    return engine


def inicializar_fichas(engine: Engine) -> None:
    """Crea las tablas propias (idempotente). No toca otras tablas."""
    METADATA_FICHAS.create_all(engine)


# ------------------------------------------------------------------ lectura

def _ficha_servida(fila) -> dict:
    """Reconstruye la ficha: snapshot ``cuerpo`` + columnas mutables.

    ``categorias_relacionadas`` = vínculos automáticos del snapshot
    (``analisis_textual``) + relaciones humanas del analista — misma
    estructura combinada que produce la consola.
    """
    cuerpo = dict(fila["cuerpo"])
    relacionadas = list(cuerpo.get("categorias_relacionadas") or [])
    ficha = cuerpo
    ficha["estado_revision"] = fila["estado_revision"]
    ficha["observaciones_analista"] = fila["observaciones_analista"]
    ficha["lote_id"] = fila["lote_id"]
    ficha["categorias_relacionadas"] = (
        relacionadas + list(fila["relaciones_humanas"] or []))
    return ficha


def listar_fichas(engine: Engine) -> list[dict]:
    """Todas las fichas persistidas, en forma servida."""
    with engine.connect() as conn:
        filas = conn.execute(select(fichas)).mappings().all()
    return [_ficha_servida(f) for f in filas]


def obtener_ficha(engine: Engine, ficha_id: str) -> dict | None:
    """Una ficha por id, en forma servida; ``None`` si no existe."""
    with engine.connect() as conn:
        fila = conn.execute(
            select(fichas).where(fichas.c.id == ficha_id)).mappings().first()
    return _ficha_servida(fila) if fila else None


def existe_ficha(engine: Engine, ficha_id: str) -> bool:
    with engine.connect() as conn:
        return conn.execute(
            select(fichas.c.id).where(fichas.c.id == ficha_id)
        ).first() is not None


# ------------------------------------------------------------------ escritura

def guardar_ficha(engine: Engine, ficha: dict, lote_id: str | None = None) -> None:
    """Inserta la ficha. PK duplicada → ``IntegrityError`` (409/dup)."""
    with engine.begin() as conn:
        conn.execute(insert(fichas).values(
            id=ficha["id"],
            fecha_ingreso=ficha["fecha_ingreso"],
            lote_id=lote_id,
            cuerpo=ficha,
            estado_revision=ficha["estado_revision"],
            observaciones_analista=None,
            relaciones_humanas=[],
        ))


def actualizar_revision(engine: Engine, ficha_id: str,
                        observaciones: str | None = None,
                        agregar_relacion: dict | None = None) -> dict | None:
    """Aplica la revisión humana. Devuelve la ficha servida o ``None``.

    Solo toca las columnas mutables: ``cuerpo`` queda intacto.
    """
    actual = obtener_ficha(engine, ficha_id)
    if actual is None:
        return None
    with engine.begin() as conn:
        if observaciones is not None:
            conn.execute(update(fichas).where(fichas.c.id == ficha_id).values(
                observaciones_analista=observaciones or None))
        if agregar_relacion is not None:
            fila = conn.execute(
                select(fichas.c.relaciones_humanas)
                .where(fichas.c.id == ficha_id)).mappings().first()
            humanas = list(fila["relaciones_humanas"] or [])
            if not any(r.get("categoria") == agregar_relacion["categoria"]
                       and r.get("origen") == "revision_humana"
                       for r in humanas):
                humanas.append({
                    "categoria": agregar_relacion["categoria"],
                    "tipo": "confirmada",
                    "relacion": (agregar_relacion.get("relacion") or "").strip()
                                or "vínculo confirmado por el analista",
                    "origen": "revision_humana",
                    "evidencia": [],
                })
                conn.execute(
                    update(fichas).where(fichas.c.id == ficha_id).values(
                        relaciones_humanas=humanas))
    return obtener_ficha(engine, ficha_id)


# ------------------------------------------------------------------ lotes

def crear_lote(engine: Engine, n_recibidos: int,
               fecha_iso: str | None = None) -> str:
    """Primera transacción del lote: fila + ``seq`` + ``lote_id``.

    ``n_recibidos`` queda registrado en esta misma transacción. La fila
    existe aunque luego no se cree ninguna ficha; la secuencia la asigna
    la base (segura ante concurrencia).
    """
    fecha_iso = fecha_iso or datetime.now(timezone.utc).isoformat()
    with engine.begin() as conn:
        seq = conn.execute(insert(lotes).values(
            lote_id=None, fecha=fecha_iso, n_recibidos=n_recibidos,
        )).inserted_primary_key[0]
        lote_id = f"LT-{datetime.now(timezone.utc).year}-{seq:04d}"
        conn.execute(update(lotes).where(lotes.c.seq == seq).values(
            lote_id=lote_id))
    return lote_id


def actualizar_conteos_lote(engine: Engine, lote_id: str, *,
                            n_creados: int, n_duplicados: int,
                            n_rechazados: int) -> None:
    """Transacción final del lote: persiste los conteos del proceso."""
    with engine.begin() as conn:
        conn.execute(update(lotes).where(lotes.c.lote_id == lote_id).values(
            n_creados=n_creados, n_duplicados=n_duplicados,
            n_rechazados=n_rechazados))


def contar_lotes(engine: Engine) -> int:
    with engine.connect() as conn:
        return conn.execute(
            select(func.count()).select_from(lotes)).scalar()
