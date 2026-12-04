# Despliegue OCI Always Free — preparación (NO desplegado)

Configuración **preparada** para publicar Cibertriaje en Oracle Cloud
Infrastructure Always Free. **No hay despliegue real todavía**: no se
creó cuenta, instancia, dominio ni URL pública. Este directorio deja
lista la configuración para cuando la autora lo autorice.

## Arquitectura

```
Internet ──443──► Caddy (TLS automático, único puerto público)
                      │
                reverse_proxy api:8000   ← FastAPI + web estática (React)
                      │
                postgres:5432            ← solo red interna, sin publicar
```

- Base de datos del entorno docente: **copia de `cibertriaje_demo`**
  (13 reportes curados, sin datos personales). Nunca la base de
  desarrollo `cibertriaje`.
- `CIBERTRIAJE_ENV=produccion`: el guard de arranque exige
  `DEMO_TOKEN` (mínimo 32 caracteres), `API_BIND` loopback (R6) y
  `FORWARDED_ALLOW_IPS` explícito (C) — sin la lista de proxies la
  IP real no se conoce y el arranque falla; `/docs`, `/redoc` y
  `/openapi.json` quedan desactivados (R7); intentos fallidos de
  token limitados a 10/min por IP con HTTP 429 — en producción, con
  IP real confirmada (global y fuera de la lista de proxies), el
  bloqueo es estricto (ni el token válido pasa desde la IP
  bloqueada). En todos los entornos `FORWARDED_ALLOW_IPS` se
  valida (B): prohibidos `*`, rangos más amplios que /16 (v4) o
  /64 (v6) y entradas que no sean IP o CIDR.

## Archivos

| Archivo | Rol |
|---|---|
| `docker-compose.oci.yml` | Stack completo: postgres + api + caddy |
| `Caddyfile` | TLS automático con `DOMAIN` desde `.env` |
| `.env.oci.example` | Plantilla de variables — copiar a `deploy/.env` en la VM |

## Red de OCI (configuración pendiente, en la consola de Oracle)

Lista de seguridad del subnet (o NSG) — esto se configura en OCI, no
en archivos del repo:

| Puerto | Origen | Motivo |
|---|---|---|
| 22 TCP | IP autorizada de la autora | SSH administración |
| 80 TCP | 0.0.0.0/0 | ACME HTTP-01 + redirect a HTTPS |
| 443 TCP | 0.0.0.0/0 | HTTPS público |

- UFW en la VM no alcanza como control único: Docker publica puertos
  salteando UFW. La frontera real son las reglas de red de OCI.
- La VM objetivo: `VM.Standard.A1.Flex` (ARM64) — todas las imágenes
  usadas tienen variante arm64 (postgres:17-alpine, python:3.12-slim,
  caddy:2-alpine) y las dependencias Python tienen wheels aarch64.

## Secuencia de despliegue (cuando se autorice)

**Orden obligatorio: PostgreSQL primero, dump restaurado, API y Caddy
después.** Si la API arranca antes del restore, `inicializar_fichas`
crea las tablas vacías y `pg_restore` choca con objetos existentes.

1. Crear instancia A1.Flex en la región de origen (Ubuntu ARM64).
2. Registrar subdominio (p. ej. DuckDNS) apuntando a la IP pública
   **IPv4 solamente**: NO publicar registro AAAA hasta comprobar
   conectividad IPv6 real en la VM (si el registro existe sin IPv6
   funcional, parte del tráfico caerá sin tocar el servicio).
3. Clonar el repo y transferir `models/baseline_v3/`, `web/` y el
   dump de `cibertriaje_demo`. **Generación del respaldo** (en la PC
   local, sobre el contenedor `cibertriaje-postgres`; la base se
   indica **explícitamente** — nunca `cibertriaje` ni la variable
   `POSTGRES_DB`, que apunta a la base del último arranque):
   ```bash
   docker exec cibertriaje-postgres sh -c \
       'pg_dump -U "$POSTGRES_USER" -Fc -d cibertriaje_demo' \
       > cibertriaje_demo.dump
   ls -la cibertriaje_demo.dump          # existe y no está vacío
   sha256sum cibertriaje_demo.dump       # registrar el hash
   docker exec cibertriaje-postgres pg_restore --list \
       < cibertriaje_demo.dump | head    # formato legible
   ```
   El usuario sale del entorno del contenedor (sin contraseña en
   argumentos ni historial); el archivo queda en el directorio actual.
4. `cp deploy/.env.oci.example deploy/.env` y completar valores.
5. **Solo PostgreSQL:**
   ```bash
   docker compose -f deploy/docker-compose.oci.yml \
       --env-file deploy/.env up -d postgres
   docker compose -f deploy/docker-compose.oci.yml \
       --env-file deploy/.env ps    # postgres healthy
   ```
6. **Restaurar el dump** (`pg_restore --no-owner --no-privileges`).
   Las credenciales se leen **dentro del contenedor** (`$POSTGRES_USER`
   /`$POSTGRES_DB` ya están en su entorno) — no hace falta cargar
   `deploy/.env` en el shell del host ni exponer la contraseña en
   argumentos ni en el historial:
   ```bash
   cat cibertriaje_demo.dump | docker exec -i \
       cibertriaje-prod-postgres sh -c \
       'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --no-owner --no-privileges'
   docker exec cibertriaje-prod-postgres sh -c \
       'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "select count(*) from fichas"'   # → 13
   ```
7. **API + Caddy:**
   ```bash
   docker compose -f deploy/docker-compose.oci.yml \
       --env-file deploy/.env up -d --build api caddy
   ```
8. **Verificación de aceptación:** `curl https://<dominio>/bandeja`
   sin token debe responder **401**; con `X-Demo-Token` válido, 200.
   `/salud` debe responder `{"estado":"ok","db":true}` (exenta de
   token, solo lectura de salud).
9. **Verificación de IP de visitantes (I-2 en vivo):** revisar el
   access log de la API tras algunas visitas reales —
   `docker logs cibertriaje-prod-api` debe mostrar la IP pública de
   cada visitante. **Cualquier aparición de una IP `172.30.0.x` es
   motivo para detener la habilitación del acceso docente** hasta
   investigar y corregir la topología — el rate limit por IP y toda
   auditoría dependen de la IP real:
   - `172.30.0.1` u otra IP de gateway → revisar NAT / proxy de
     espacio de usuario de Docker (el origen llega enmascarado).
   - La IP del contenedor Caddy → revisar la confianza de
     `X-Forwarded-For`/`FORWARDED_ALLOW_IPS` en la cadena Caddy→API.

## Acceso docente (flujo remoto)

Una vez desplegado el stack, el ingreso de cada docente es:

1. **Enlace HTTPS**: `https://<DOMAIN>` — funciona desde PC o celular,
   fuera de la red local. La interfaz se sirve desde el mismo origen
   que la API: no hay URL que configurar.
2. **QR individual** (opcional): el QR codifica **solo el enlace** —
   nunca el token. Generarlo con:
   ```bash
   python scripts/generar_qr_acceso.py --url https://<DOMAIN> \
       --salida qr_docente.png
   ```
   (o sin `--url`: toma `DOMAIN` de `deploy/.env`).
3. **Token privado**: al abrir el enlace, la interfaz consulta
   `/salud` (público) y pide el token **antes** de cualquier consulta
   protegida. Cada docente lo ingresa en la ventana de conexión; el
   token se conserva en la pestaña durante la sesión y se borra al
   cerrarla.
4. **Validado → bandeja directa**: sin pasos técnicos adicionales.
5. **Token perdido**: el docente lo solicita nuevamente por el canal
   institucional definido. Si un token se expone, rotar `DEMO_TOKEN`
   en `deploy/.env`, reiniciar `api` y redistribuir el nuevo valor.

**Limitador (R7):** 10 intentos con token incorrecto por minuto por
IP. Las consultas sin credencial no se cuentan como intentos. Con la
IP real del visitante **confirmada** (XFF confiable solo desde la
subred interna de Caddy y cliente resuelto fuera de esa lista), el
bloqueo es **estricto**: ni el token correcto pasa desde la IP
bloqueada durante la ventana. Si la IP real no puede confirmarse
(la IP vista es la del propio proxy), el modo es permisivo — el
token correcto sigue pasando — para no castigar a todos los
clientes que comparten esa dirección.

## Riesgos declarados (auditoría OCI)

- **Reclamación por inactividad**: Oracle puede reclamar instancias
  Always Free si CPU/red/memoria quedan <20 % durante 7 días. Una demo
  poco usada cumple el criterio. Contingencia: dump + `.env` fuera de
  la instancia y este compose para recrearla.
- **Capacidad**: "out of host capacity" al provisionar A1 es común;
  reintentar o cambiar de availability domain.
- La oferta puede cambiar (A1 se redujo a 2 OCPU/12 GB en 2026).
- La ejecución local/LAN (`docker-compose.api.yml`) sigue siendo el
  plan de respaldo para la defensa presencial.
