# Respaldo y restauración de PostgreSQL — Cibertriaje

> Procedimiento verificado el 2026-12-03 sobre `postgres:17-alpine`
> (pg_dump/pg_restore 17.12). Sin credenciales aquí: la autenticación
> dentro del contenedor usa el socket local (método `trust` de la
> imagen oficial); ningún comando expone `PGPASSWORD`.

## Alcance del respaldo

`pg_dump -Fc` cubre **toda** la base `cibertriaje`: tablas de fichas
(`fichas`, `lotes`) y las cinco tablas Open-MalSec (`registros`,
`archivos`, `cargas`, `fuentes`, `registro_problemas`).

## Procedimiento de backup

```bash
TS=$(date +%Y%m%d-%H%M%S)
docker exec cibertriaje-postgres \
  pg_dump -U cibertriaje -Fc -d cibertriaje -f "/tmp/cibertriaje_${TS}.dump"
docker cp "cibertriaje-postgres:/tmp/cibertriaje_${TS}.dump" \
  "<carpeta-local-de-respaldos>/cibertriaje_${TS}.dump"
docker exec cibertriaje-postgres rm "/tmp/cibertriaje_${TS}.dump"
```

Notas:
- El respaldo queda **fuera del repositorio** (una carpeta local de respaldos
  fuera del clon) y fuera de `web/` (nada publicado por la API lo sirve).
- En Git Bash anteponer `MSYS_NO_PATHCONV=1` si las rutas `/tmp/...`
  se convierten a rutas Windows.
- Registrar SHA-256: `sha256sum <archivo>.dump`.
- Verificar integridad: copiar el dump al contenedor y
  `docker exec cibertriaje-postgres pg_restore --list /tmp/verify.dump`
  (debe listar las entradas TOC sin error).

## Restauración en producción (misma base)

> **Solo en contingencia** — sobrescribe la base actual.

```bash
docker cp <dump> cibertriaje-postgres:/tmp/restore.dump
# Crear una base vacía o limpiar la existente, luego:
docker exec cibertriaje-postgres \
  pg_restore -U cibertriaje -d cibertriaje --clean --if-exists /tmp/restore.dump
docker exec cibertriaje-postgres rm /tmp/restore.dump
```

## Restauración aislada (prueba sin tocar la base real)

```bash
docker run -d --name pg-restore-test \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=restore_test \
  postgres:17-alpine
docker cp <dump> pg-restore-test:/tmp/restore.dump
docker exec pg-restore-test \
  pg_restore -U postgres -d restore_test --no-owner /tmp/restore.dump
# ... verificaciones ...
docker rm -f -v pg-restore-test
```

## Prueba ejecutada (2026-12-03)

- Respaldo: `cibertriaje_20261203-160116.dump` — 81.493 B —
  SHA-256 `64c2ee2c876992d866e418b50703a7140dc3a51067b5e0538b42deeec376102b`.
- `pg_restore --list`: formato CUSTOM legible, 57 entradas TOC.
- Restauración aislada: **sin errores**; conteos idénticos a la base
  original en las 7 tablas (fichas 58, lotes 28, registros 1.104,
  archivos 20, cargas 2, fuentes 1, registro_problemas 17).
- Integridad: 0 fichas sin id, 0 fichas huérfanas de lote,
  0 lotes con conteos incoherentes; observaciones y relaciones
  humanas conservadas (3 + 3).

## Dependencias y limitaciones

- Requiere los contenedores `cibertriaje-postgres` (backup) y la
  imagen `postgres:17-alpine` (restauración aislada, ya en caché local).
- El respaldo contiene **todos los datos** (fichas reales incluidas):
  tratarlo como información sensible — no compartirlo ni versionarlo.
- Sin programación automática: el respaldo es manual; para la demo
  basta una copia previa al evento.
- `--clean --if-exists` sobre la base original no se ejecutó en la
  prueba (prohibido por el alcance); el formato custom es el mismo
  que acepta ese modo.

## Respaldo de `cibertriaje_demo` registrado (2026-12-03, 21:43 ART)

- Archivo: `cibertriaje_demo_20261203-214340.dump` — **9.289 B**.
- SHA-256: `b57cae0e772492416e9b5be27ff90933d289f68a25033540f8fc695dbf29f8ea`.
- Generado con `pg_dump -Fc` **apuntando explícitamente a
  `cibertriaje_demo`** (sin depender de `POSTGRES_DB`, que refleja el
  último `PGDATABASE` del arranque).
- `pg_restore --list`: formato CUSTOM legible, **16 entradas TOC**
  (`fichas`, `lotes`, secuencia, PKs, FK — solo las tablas de la
  aplicación).
- Base de origen intacta tras el respaldo (13 fichas / 1 lote); la API
  siguió conectada a `cibertriaje_demo` (`/salud → db:true`).
- `cibertriaje` (base original, 92 fichas / 44 lotes) **no fue
  respaldada ni tocada** en esta operación.
