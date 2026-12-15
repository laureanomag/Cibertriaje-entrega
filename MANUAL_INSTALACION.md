# Cibertriaje — Manual de instalación y ejecución

> El uso de la aplicación se explica en el Manual de usuario (`docs/14_manual_usuario.md`).

## 1. Alcance de este manual

Este manual explica cómo **instalar, configurar, poner en marcha y detener** Cibertriaje en una computadora, y cómo habilitar, si hace falta, el acceso desde otros equipos de la misma red local. El uso de la aplicación —cargar reportes, interpretar fichas y registrar la revisión— se explica en el *Manual de usuario*.

Cibertriaje se ejecuta con **Docker Compose** en dos contenedores (Tabla 1). No requiere conexión a Internet una vez instalado ni servicios en la nube.

Table: Tabla 1. Contenedores de la aplicación.

| Contenedor | Contenido | Puerto en el equipo |
|---|---|---|
| `cibertriaje-api` | API FastAPI, interfaz web compilada y modelo de clasificación | 8000 |
| `cibertriaje-postgres` | Base de datos PostgreSQL 17 | 5434 (solo accesible desde el propio equipo) |

## 2. Requisitos

### 2.1. Equipo

- Windows 10/11, macOS o Linux de 64 bits.
- Al menos 4 GB de RAM libres y 5 GB de espacio en disco para las imágenes y los datos.
- Puertos **8000** y **5434** libres. Ambos pueden cambiarse (sección 4).

### 2.2. Software

- **Docker Desktop** o Docker Engine con Compose v2. Debe estar **iniciado** antes de ejecutar cualquier comando.
- **Git**, para obtener el repositorio.
- Un navegador web actualizado.

No hace falta instalar Python, Node.js ni PostgreSQL en el equipo: todo se ejecuta dentro de los contenedores.

### 2.3. Materiales

La entrega tiene dos partes:

1. **Repositorio** (`https://github.com/laureanomag/Cibertriaje-entrega`): código fuente, interfaz compilada (`web/`), configuración de Docker y documentación.
2. **Paquete de artefactos**, que se entrega por separado porque no se versiona en Git por su tamaño. Contiene:
   - `models/baseline_v3/`: el modelo de clasificación y sus métricas. **Es obligatorio:** sin esta carpeta la imagen de la API no se construye.
   - `data/`: los lotes del dataset, como evidencia del trabajo.
   - el volcado de la base de demostración (`cibertriaje_demo_*.dump`), opcional.

## 3. Instalación

### 3.1. Obtener el repositorio

```bash
git clone https://github.com/laureanomag/Cibertriaje-entrega.git
cd Cibertriaje-entrega
```

### 3.2. Colocar los artefactos

Copiá el contenido del paquete de artefactos en la raíz del repositorio, de modo que queden estas rutas:

```
Cibertriaje-entrega/
├── models/baseline_v3/     (obligatorio)
└── data/lotes/             (evidencia del dataset)
```

### 3.3. Verificar la integridad (recomendado)

`SHA256SUMS-artefactos.txt`, incluido en el paquete de artefactos, lista el código de verificación de cada archivo entregado en él. Desde la raíz del paquete (o desde la raíz del repositorio si ya copiaste su contenido — las rutas son relativas):

```bash
# Linux, macOS o Git Bash: no muestra nada si todo es correcto
sha256sum -c SHA256SUMS-artefactos.txt --quiet
```

```powershell
# Windows PowerShell: no muestra nada si todo es correcto
Get-Content SHA256SUMS-artefactos.txt | ForEach-Object {
  $h, $f = $_ -split '\s+', 2
  if ((Get-FileHash $f -Algorithm SHA256).Hash -ne $h.ToUpper()) { "Distinto: $f" }
}
```

## 4. Configuración

La configuración se define en un archivo `.env` en la raíz del repositorio. Ese archivo **no se versiona** y nunca debe compartirse. Para crearlo, copiá la plantilla:

```bash
cp .env.example .env        # en PowerShell: Copy-Item .env.example .env
```

Editá `.env` y completá al menos `PGPASSWORD`. Las variables disponibles se detallan en la Tabla 2.

Table: Tabla 2. Variables de configuración.

| Variable | Valor recomendado | Función |
|---|---|---|
| `PGPASSWORD` | una contraseña propia | Contraseña de PostgreSQL. **Obligatoria.** |
| `PGUSER` | `cibertriaje` | Usuario de PostgreSQL. |
| `PGDATABASE` | `cibertriaje_demo` | Base que usa la aplicación. Para una demostración, usá `cibertriaje_demo`. |
| `PGPORT` | `5434` | Puerto de PostgreSQL en el equipo (solo acceso local). |
| `API_BIND` | `127.0.0.1` | Dónde se publica la aplicación: `127.0.0.1` solo para el propio equipo; `0.0.0.0` para la red local. |
| `API_PORT` | `8000` | Puerto de la aplicación en el equipo. |
| `DEMO_TOKEN` | vacío (uso local) o un valor aleatorio largo (red local) | Token de acceso. **Obligatorio** si `API_BIND` no es `127.0.0.1`. |
| `CIBERTRIAJE_CORS_ORIGINS` | vacío | Orígenes externos admitidos. No hace falta: la interfaz se sirve desde la misma dirección. |

Para generar un token aleatorio:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**Importante:** PostgreSQL crea la base indicada en `PGDATABASE` **la primera vez** que arranca su contenedor. Si después cambiás ese valor, la base nueva no se crea sola. Definí `PGDATABASE=cibertriaje_demo` antes del primer arranque.

## 5. Puesta en marcha

### 5.1. Primer arranque

Desde la raíz del repositorio:

```bash
docker compose -f docker-compose.yml -f docker-compose.api.yml up -d --build
```

El primer arranque construye la imagen de la API y puede tardar varios minutos. Los siguientes arranques pueden omitir `--build`.

### 5.2. Comprobar que funciona

```bash
docker ps --format "{{.Names}} {{.Status}}"
```

Los dos contenedores deben figurar como `(healthy)`. Después, abrí en el navegador:

```
http://localhost:8000/salud
```

La respuesta esperada es:

```json
{"estado":"ok","modelo":"baseline_v3","db":true}
```

### 5.3. Abrir la aplicación

Abrí `http://localhost:8000`. Si configuraste un `DEMO_TOKEN`, la interfaz pide el token al entrar. El uso continúa en el *Manual de usuario*.

### 5.4. Cargar la base de demostración (opcional)

En una instalación nueva, la base arranca vacía: la aplicación crea sus tablas automáticamente y la bandeja aparece sin reportes. Para ver los reportes de demostración, restaurá el volcado entregado en el paquete de artefactos (en los comandos, reemplazá `cibertriaje_demo.dump` por el nombre real del archivo):

```bash
# 1. Copiar el volcado al contenedor de PostgreSQL
docker cp cibertriaje_demo.dump cibertriaje-postgres:/tmp/demo.dump

# 2. Restaurarlo en la base de demostración (reemplaza su contenido)
docker exec cibertriaje-postgres pg_restore -U cibertriaje \
    -d cibertriaje_demo --clean --if-exists --no-owner /tmp/demo.dump

# 3. Eliminar la copia temporal
docker exec cibertriaje-postgres rm /tmp/demo.dump
```

En Git Bash, anteponé `MSYS_NO_PATHCONV=1` a los comandos que usan rutas `/tmp/…`. Después, actualizá la bandeja en el navegador.

### 5.5. Detener y volver a iniciar

```bash
# Detener (los datos se conservan)
docker compose -f docker-compose.yml -f docker-compose.api.yml down

# Volver a iniciar
docker compose -f docker-compose.yml -f docker-compose.api.yml up -d
```

Las fichas se guardan en el volumen `pgdata` y **persisten** al detener los contenedores y al reiniciar el equipo. Solo se borran si se elimina el volumen de forma explícita (`down -v`), operación que no debe ejecutarse sobre la base de demostración.

## 6. Acceso desde otros equipos de la red local

Para que otras personas usen la aplicación desde sus computadoras o celulares, **sin instalar nada**:

1. En `.env` del equipo que ejecuta la aplicación, configurá:
   ```
   API_BIND=0.0.0.0
   DEMO_TOKEN=<token aleatorio largo>
   ```
2. Reiniciá la aplicación: `docker compose -f docker-compose.yml -f docker-compose.api.yml up -d`.
3. Averiguá la dirección IP local del equipo: `ipconfig` en Windows, o `ip addr` en Linux y macOS. Por ejemplo, `192.168.1.50`.
4. Desde los otros equipos, abrí `http://<IP-del-equipo>:8000`. Para verificar el acceso, usá `http://<IP-del-equipo>:8000/salud`, que responde sin token. Para que cada persona entre desde el celular podés generar un QR del enlace:

   ```bash
   python scripts/generar_qr_acceso.py --url http://<IP-del-equipo>:8000 --permitir-http
   ```

   El QR contiene **únicamente el enlace**, nunca el token.
5. Entregá el token por un canal separado. Cada persona lo ingresa en la ventana de conexión de la interfaz: el token se conserva durante la sesión de la pestaña (no hace falta reingresarlo en cada recarga) y se borra al cerrarla.

**Intentos fallidos.** La API limita los intentos con token **incorrecto** a 10 por minuto por dirección IP; al superarse responde HTTP 429 y el usuario debe esperar un minuto. Las consultas sin credencial reciben 401 sin contarse como intentos. En **red local** quien tiene el token correcto nunca queda bloqueado, aunque otro dispositivo haya saturado el límite (detrás del gateway de Docker todos los clientes comparten una IP interna). En **producción** (detrás de Caddy, con la IP real del visitante confirmada vía `X-Forwarded-For` confiable) el bloqueo es estricto: durante la ventana ni el token correcto pasa desde la IP bloqueada — protección más fuerte posible porque allí la IP sí identifica al visitante.

**Longitud del token.** En red local y producción la API exige `DEMO_TOKEN` de **al menos 32 caracteres** (el arranque lo rechaza si es más corto). El generador sugerido (`secrets.token_urlsafe(32)`) produce 43 caracteres.

**Firewall.** Si los otros equipos no logran conectarse, permití conexiones entrantes al puerto 8000 en el firewall del equipo:
- **Windows:** creá una regla de entrada TCP para el puerto 8000, en el perfil de red **Privada**.
- **Linux:** `sudo ufw allow from <subred-local> to any port 8000 proto tcp`.

**Seguridad.** En este modo la comunicación **no está cifrada** (no usa HTTPS): el token y los reportes viajan en texto claro por la red local. Usalo solo en redes de confianza, no publiques el puerto hacia Internet y detené la aplicación al terminar la sesión.

## 7. Herramienta auxiliar (opcional)

El repositorio incluye una consola Streamlit, utilizada como herramienta de investigación durante el desarrollo. **No es la aplicación operativa** y no guarda fichas. Si se quiere consultar:

```bash
docker compose -f docker-compose.dashboard.yml up --build     # http://localhost:8501
```

## 8. Ejecución de las pruebas (opcional)

Estos pasos requieren tener Python 3.12 o posterior y Node.js en el equipo. Están dirigidos a quien quiera verificar el código; no hacen falta para usar la aplicación.

```bash
# Pruebas del backend (desde la raíz del repositorio)
pip install -r requirements.txt
python -m pytest -q

# Pruebas del frontend
cd frontend
npm install
npm test
```

Las pruebas que requieren una base PostgreSQL de prueba se omiten automáticamente si no está configurada.

## 9. Solución de problemas

Table: Tabla 3. Problemas frecuentes y cómo resolverlos.

| Síntoma | Causa probable | Solución |
|---|---|---|
| Los comandos `docker` fallan con «cannot connect» | Docker Desktop no está iniciado | Iniciá Docker Desktop y esperá a que termine de cargar. |
| La construcción falla al copiar `models/baseline_v3` | Falta la carpeta del modelo | Copiá el paquete de artefactos (sección 3.2). |
| El arranque falla con «Definir PGPASSWORD en .env» | No existe `.env` o falta la contraseña | Creá `.env` desde la plantilla y completá `PGPASSWORD`. |
| La API no arranca con `API_BIND=0.0.0.0` | Falta `DEMO_TOKEN` (control de seguridad) | Definí un `DEMO_TOKEN`. |
| «port is already allocated» | El puerto 8000 o 5434 está en uso | Cerrá el programa que lo usa o cambiá `API_PORT` o `PGPORT`. |
| `/salud` responde `"db": false` | PostgreSQL no está listo o la base no existe | Esperá a que figure `(healthy)`; verificá `PGDATABASE`. |
| `http://localhost:8000` responde «Not Found» | Falta la interfaz compilada | Verificá que exista `web/index.html` en el repositorio. |
| La bandeja aparece vacía | Base nueva sin datos | Es normal; podés cargar la base de demostración (sección 5.4). |
| La interfaz pide el token al abrir otra pestaña o ventana | El token se conserva solo en la pestaña en uso (sessionStorage); se borra al cerrarla | Ingresá el token nuevamente en la pestaña nueva. |
| La interfaz muestra «Demasiados intentos» (HTTP 429) | Se superó el límite de intentos con token incorrecto | Esperá un minuto y reingresá el token correcto — el token válido nunca queda bloqueado. |
| Otros equipos no se conectan | Firewall, `API_BIND` o red distinta | Revisá la sección 6. |

Para ver el registro de la aplicación:

```bash
docker logs cibertriaje-api --tail 50
docker logs cibertriaje-postgres --tail 50
```
