# Operación del backend API — Cibertriaje (Plan técnico v3)

> Destinatario: quien opera la demostración. Objetivo: levantar el
> backend FastAPI junto a PostgreSQL y, opcionalmente, habilitar el
> acceso desde otras computadoras de la misma red local.

## 1. Requisitos de la máquina anfitriona

- **Docker Desktop** (o Docker Engine + Compose v2) en funcionamiento.
- Repositorio con `src/`, `models/baseline_v3/`, `Dockerfile.api`,
  `docker-compose.yml` y `docker-compose.api.yml`.
- Archivo `.env` en la raíz (copiar `.env.example` y completar
  `PGPASSWORD`; el resto tiene valores por defecto válidos).
- Puerto **8000** libre en el host (configurable con `API_PORT`).

La base de datos es la misma instancia PostgreSQL del proyecto
(`postgres:17-alpine`, contenedor `cibertriaje-postgres`): la API crea
sus tablas propias (`fichas`, `lotes`) al arrancar y no modifica las
tablas de ingesta Open-MalSec.

## 2. Levantar los servicios

Desde la raíz del repositorio:

```bash
docker compose -f docker-compose.yml -f docker-compose.api.yml up -d --build
```

- Levanta `postgres` (si no estaba) y `api`; el servicio `api` espera a
  que postgres esté *healthy* antes de iniciar.
- Comprobación: `curl http://127.0.0.1:8000/salud` debe responder
  `{"estado":"ok","modelo":"baseline_v3","db":true}`.
- Detener: `docker compose -f docker-compose.yml -f docker-compose.api.yml down`
  (los datos persisten en el volumen `pgdata`).

Ejecución sin Docker (solo para desarrollo local, con `.env` cargado):

```bash
set -a && source .env && set +a   # o equivalente en PowerShell
PYTHONPATH=src python -m api_app
```

`python -m api_app` es el **único modo de ejecución soportado**: dentro
de Docker (`CIBERTRIAJE_DOCKER=1`, ya definido en la imagen) Uvicorn
escucha siempre en `0.0.0.0:8000`; fuera de Docker el bind lo decide
`API_BIND`. Invocar `uvicorn --host …` directamente queda fuera del
modo permitido porque saltea el control de seguridad.

## 3. Publicación del puerto: `API_BIND` y `API_PORT`

| Variable | Default | Qué controla |
|---|---|---|
| `API_BIND` | `127.0.0.1` | Dirección **del host** donde se publica el puerto (solo publicación; dentro del contenedor el bind es siempre `0.0.0.0`). |
| `API_PORT` | `8000` | Puerto **del host** publicado. |

- `API_BIND=127.0.0.1` → solo esta máquina accede (modo por defecto).
- `API_BIND=0.0.0.0` (o una IP LAN del host) → accesible desde otras
  computadoras de la red → **exige `DEMO_TOKEN`** (ver §4).

Configuración: en `.env` (el compose lo lee) — el puerto se publica como
`${API_BIND}:${API_PORT}:8000`.

## 4. `DEMO_TOKEN`: configuración y uso

- Variable de entorno en `.env`: `DEMO_TOKEN=<valor-secreto-elegido>`.
- Si `API_BIND` es loopback (`127.0.0.1`, `localhost`, `::1`) el token es
  opcional; en cualquier otro caso **la API no arranca sin él**
  (fail-fast en el inicio, con mensaje de error explícito).
- Los clientes lo envían en el encabezado `X-Demo-Token` de cada
  solicitud a los endpoints de API. `GET /salud`, los estáticos y las
  solicitudes `OPTIONS` (preflight CORS) están exentos.
- La comparación es de tiempo constante (`hmac.compare_digest`).
- No incluir el token en código, capturas ni documentos compartidos.
- **Única credencial aceptada:** el encabezado `X-Demo-Token`. La
  interfaz lo solicita a la persona usuaria mediante el modal
  "Conexión y token" al abrir la aplicación (y ante cualquier 401) y
  lo conserva en `sessionStorage` **solo después de que el servidor
  lo validó** (nunca un token rechazado con 401/429): sobrevive
  recargas de la misma pestaña y se borra al cerrarla — no usa
  `localStorage`, cookies ni URLs. El token no viaja en el bundle —
  se entrega por un canal separado al momento de la demostración.
- En red local y producción, `DEMO_TOKEN` exige una longitud mínima
  de 32 caracteres (el arranque lo rechaza si es más corto, sin
  imprimir el valor). En loopback aislado el requisito no aplica.

## 5. Acceso desde otras computadoras de la misma red

1. Definir en `.env`:
   ```
   API_BIND=0.0.0.0
   DEMO_TOKEN=<valor-secreto>
   ```
2. Reiniciar el servicio: `docker compose -f docker-compose.yml -f docker-compose.api.yml up -d`.
3. Conocer la IP local del host (`ipconfig` en Windows, `ip addr` en
   Linux — por ejemplo `192.168.1.50`).
4. Los terceros acceden a `http://<IP-del-host>:8000/` — por ejemplo
   `http://192.168.1.50:8000/salud` para comprobar alcance.

## 6. Firewall

El sistema operativo del host puede bloquear el puerto publicado:

- **Windows:** Firewall de Windows Defender → regla de entrada nueva →
  puerto TCP `8000` (o el valor de `API_PORT`), perfil **Privada**
  únicamente. Docker Desktop suele crear la regla al publicar el
  puerto; si el acceso falla desde otra PC, revisar esta regla primero.
- **Linux (ufw):** `sudo ufw allow from <subred-LAN> to any port 8000 proto tcp`.
- Verificación desde otra PC: `curl http://<IP-del-host>:8000/salud`
  (responde sin token — es el endpoint público de salud).

## 7. Qué necesitan los usuarios externos

**Solo un navegador y el `DEMO_TOKEN`.** Al abrir la interfaz, el
modal "Conexión y token" solicita el token antes de cargar la
bandeja; luego funciona con normalidad. El token queda guardado en
la pestaña (`sessionStorage`) una vez que el servidor lo acepta — al
recargar no hay que reingresarlo; al cerrar la pestaña o abrir otra
sí. No necesitan instalar Python, Docker ni dependencias. El
`DEMO_TOKEN` se entrega por un canal separado al momento de la
demostración y nunca va en el código del frontend.

**Intentos fallidos (por entorno).** Las consultas sin credencial
reciben 401 sin contarse como intentos; los tokens incorrectos
alimentan un limitador de 10/min por IP (HTTP 429). En **red local**
el token correcto siempre pasa, aunque la IP compartida esté
saturada (detrás del gateway de Docker varios equipos comparten
origen). En **producción** se exige `FORWARDED_ALLOW_IPS` explícito
y válido al arranque (sin él no arranca); con la IP real del
visitante confirmada — dirección **global** fuera de la lista de
proxies, vía `X-Forwarded-For` confiable — el bloqueo es estricto:
durante la ventana ni el token correcto pasa desde la IP bloqueada.
Si la IP no puede confirmarse (la resuelta es privada o la del
propio proxy), se conserva el modo permisivo y la degradación queda
registrada en el log — nunca hay bloqueo colectivo ni degradación
silenciosa. `FORWARDED_ALLOW_IPS` se valida en todo entorno:
prohibidos `*`, rangos más amplios que /16 (v4) o /64 (v6) y
entradas no-IP.

## 8. Advertencia de seguridad (sin TLS)

La configuración actual **no usa TLS**: todo el tráfico — incluido el
encabezado `X-Demo-Token` — viaja **sin cifrar** y puede ser leído por
cualquiera con acceso a la red. Por eso:

- el acceso abierto está limitado a **una red local de confianza**
  (LAN de laboratorio/demostración);
- no exponer el servicio a Internet ni a redes no controladas;
- apagar el servicio (`docker compose … down`) al terminar la sesión;
- para uso fuera de LAN se requeriría un proxy con TLS — fuera del
  alcance de este prototipo.

## 9. Referencia rápida

| Recurso | Método | Token | Descripción |
|---|---|---|---|
| `/salud` | GET | no | estado del servicio y de la base |
| `/reportes` | POST | sí | ingreso por unidad |
| `/reportes/lote` | POST | sí | lote JSON o `.txt` (1 reporte/línea) |
| `/bandeja` | GET | sí | cola ordenada de fichas |
| `/fichas/{id}/revision` | PATCH | sí | observaciones y relación humana |
| `/` y estáticos | GET | no | interfaz web (cuando exista `web/`) |

Límites: máx. 100 reportes por lote, 5.000 caracteres por reporte,
100 KB por archivo `.txt`. CORS solo si `CIBERTRIAJE_CORS_ORIGINS`
lista orígenes explícitos (vacío = deshabilitado; nunca `*`).
