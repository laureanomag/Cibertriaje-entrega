# Documentación técnica del prototipo — fundamentación de decisiones

> Estado: 01/12/2026 — actualizado tras la generación del lote sintético;
> **actualización 03/12/2026:** la aplicación operativa es React +
> FastAPI + PostgreSQL (§2.7); la consola Streamlit queda como
> herramienta de investigación de la etapa previa (§2.5–2.6, registro
> histórico de la decisión).
> (L5.01 incluido), el entrenamiento del baseline_v3 y su integración en
> el prototipo (baseline_v2 conservado como antecedente histórico).
> Propósito: dejar trazada, para cada decisión relevante del prototipo,
> la cadena **anteproyecto/diseño → fundamento → fuente verificable →
> alternativas → limitación → código → prueba**. No agrega decisiones
> metodológicas nuevas; documenta las implementadas y su respaldo.
> Las referencias citadas son las ya usadas en `docs/04` más las fuentes
> primarias de cada herramienta (documentación oficial de la versión
> instalada); no hay bibliografía decorativa.

## 1. Alcance del prototipo

Cadena implementada y verificada:

```
reporte manual / lote TXT-JSON ──→ POST /reportes ──→ src/triaje.py ──→ ficha (JSON)
   (interfaz React +                    │      │             │
    API FastAPI)                        │      │clasificación│ persistida en
                                        │      ▼             ▼ PostgreSQL 17
                                        │ src/inferencia.py   (fichas/lotes;
                                        │ (models/            GET /bandeja +
                                        │  baseline_v3, τ*)   PATCH revisión)
                                        ▼ priorización
                                   src/priorizacion.py
```

El explorador Open-MalSec fue retirado de la interfaz el 01/12 (fuente
de investigación, no funcionalidad del operador) — `data/processed/`
y el ETL siguen intactos para la generación/regeneración de datos.

La generación sintética se **ejecutó** bajo el contrato `docs/07` con
procedencia por lote declarada en cada bloque `generacion`: L1 mixta
(448 registros `claude-opus-5-5` pre-protocolo + 149 nuevos
`swe-2-high`, consolidada por Devin CLI); L2–L4.02 por **Claude Code
(CLI) `claude-opus-5-5`** — desviación de la herramienta decidida en G5
declarada por lote, con generador≠validador conservado; y **L5.01 por
Devin CLI — generador = validador (sin independencia), excepción
documentada en `docs/06` D-1, pendiente de ratificación**. El primer modelo integrado fue **baseline_v2**
(`LinearSVC` sobre TF-IDF `char_wb` 3–5, calibrado sigmoide,
τ\*=0,7787 con `c*`=0,80 — macro-F1 test 0,9489, cobertura efectiva
0,819): hoy es **antecedente histórico**, ya no es el modelo operativo.
La evaluación externa Open-MalSec corresponde a **v2** y se reporta
**aparte, nunca promediada** (macro-F1 0,1391 sobre 4 clases —
`notebooks/04_evaluacion_modelos/informe_evaluacion_om_v2.md`);
la evaluación externa de v3 continúa pendiente.

**Modelo operativo actual:** desde la incorporación de L5.01 el
prototipo clasifica con **baseline_v3** (`models/baseline_v3/` —
`pipe_cal_f`: `LinearSVC` + TF-IDF `char_wb` 3–5 + calibración sigmoide
sobre 6 lotes, 4.449 registros; τ\*=0,7454). El test v3 fue evaluado
**una única vez** (n=880) y sus métricas pertenecen a **dos estimadores
distintos**: `pipe` sin calibrar (no operativo) — macro-F1 **0,9615**,
accuracy **0,9602**; `pipe_cal_f` calibrado (operativo) — cobertura
**0,8386** (738/880 aceptados), accuracy sobre aceptados **0,9851**,
142 abstenciones; el macro-F1 del estimador calibrado **no está
disponible** en los artefactos actuales. baseline_v2 queda conservado
íntegro como antecedente histórico — **no** es un fallback: si faltan
los artefactos v3 el estado es `pendiente_clasificador`. Limitaciones
declaradas: riesgo residual de similitud narrativa entre particiones
por andamiajes compartidos (el control §6.5 solo acota a nivel
escenario); el dataset es 100 % sintético — no demuestra generalización
a entornos SOC reales; la evaluación externa congelada `evaluar_om_v2`
corresponde a **v2** — no es evaluación externa de v3, que continúa
pendiente.

## 2. Decisiones del prototipo de triaje

### 2.1 Servicio y ficha (`src/triaje.py`)

| Aspecto | Contenido |
|---|---|
| Decisión | `procesar_reporte` produce una ficha con: `id`, `fecha_ingreso` ISO UTC, `categoria`, `campos_entrada` (5 de `docs/02` §9.1), `prioridad` (rangos + presentación D-B), `estado_revision`, campos descriptivos (`canal`, `sector`, `sistema_afectado`, `impacto`, `usuarios_afectados`), `avisos`, `origen`. El `id` autogenerado es `REP-<sha256[:12]>` calculado **exactamente** sobre `texto` (crudo, **sin normalizar**) concatenado con `fecha_ingreso` (separador `¦`); los campos de entrada **no** participan del hash |
| Fundamento | El anteproyecto (p. 5) exige ficha con identificador, categoría, prioridad, campos de entrada, fecha y estado de revisión; `docs/02` §9 define la regla de prioridad con `desconocido` admitido. Incluir la fecha en el hash hace el id determinista por (texto, fecha) sin estado global |
| Alternativas | ID secuencial — descartado: sin base de datos no hay contador confiable. Inferir campos desde el texto — descartado: lo no afirmado no se infiere (`desconocido` es un valor legítimo del esquema) |
| Limitación del id | Como `fecha_ingreso` **forma parte del hash**, el mismo texto reenviado en otro instante genera un `id` **distinto**: el identificador **no** detecta reenvíos del mismo reporte ni deduplica por contenido — es solo un id determinista sin estado. Además el texto entra crudo: dos textos que difieren solo en espacios/case producen ids distintos |
| Clasificación | `clasificar_texto` delega en `inferencia.clasificar` (§3.6): con `p_max ≥ τ*` devuelve `clasificado` + categoría R1–R6 + confianza calibrada; con `p_max < τ*` devuelve `derivada_baja_confianza` **sin afirmar categoría**; sin stack ML (`ImportError`) o sin artefactos (`FileNotFoundError`) degrada a `pendiente_clasificador` con motivo explícito |
| Fuente | `docs/02` §9.1/§9.3.5; anteproyecto p. 5 |
| Pruebas | `tests/test_triaje.py` (45) — campos, revisión humana, desconocidos, validación estricta, orden de cola, no-mutación de entrada, estados de clasificación y degradación sin stack/artefactos |

### 2.2 Fechas: `datetime.fromisoformat`, zona obligatoria, UTC interno

| Aspecto | Contenido |
|---|---|
| Decisión | `fecha_ingreso` externa debe ser ISO 8601 **con** zona horaria; se normaliza a UTC dentro de la ficha. `ordenar_fichas` compara `datetime`, no cadenas |
| Fundamento | Dos representaciones del mismo instante en husos distintos (`10:00+01:00` vs `09:00Z`) ordenan igual; comparar cadenas las ordenaría distinto — bug real corregido en la revisión de cierre |
| Fuente | ISO 8601 / RFC 3339; documentación Python `datetime.fromisoformat` (Py 3.12: acepta `Z` y offsets) |
| Alternativas | Guardar la cadena original — descartado: la cola mezcla husos; comparación por instante exige normalizar |
| Limitación | Rechaza fechas naive: un usuario debe enviar la zona (decisión deliberada — mejor explícito que asumir el huso del servidor) |
| Pruebas | `tests/test_triaje.py`: husos distintos, naive rechazada, inválida rechazada, desempate por P_min, orden por instante |

### 2.3 ETL ejecutable y `--revision` obligatoria (`src/persistencia_etl.py`)

| Aspecto | Contenido |
|---|---|
| Decisión | `main()` con `--directorio`, `--destino`/`--postgres`, `--fuente`, `--revision` (obligatoria, no vacía). `--fuente` y `--revision` se validan en la CLI con `p.error` (rechazo de vacío/solo-espacios → código 2, error de uso). La misma validación vive **dentro** de `cargar_openmalsec` (`revision` keyword-only obligatoria; `fuente`/`revision` con `strip` y rechazo de vacío) — una llamada programática sin revisión también es rechazada. `_destino_publico` enmascara la contraseña para los mensajes |
| Fundamento | La procedencia se registra como `fuente@revisión`; una revisión vacía permitiría cargar la misma fuente como dos orígenes distintos — rompe la trazabilidad Art. 10. La normalización de espacios evita que `" rev "` y `"rev"` creen dos fuentes. Verificado: 20 archivos → 1.104 registros idempotente sobre `data/processed` |
| Fuente | Art. 10 del Reglamento (reproducibilidad); `docs/01` §2.4 (identificación de fuente); SQLAlchemy docs `URL.render_as_string(hide_password=True)` |
| Alternativas | Revisión opcional con default — descartado: el default sería un valor ficticio de procedencia |
| Limitación | `--revision` exige conocer el identificador de la fuente (p. ej., commit del dataset); no lo adivina |
| Pruebas | `tests/test_etl_cli.py` (27): carga, idempotencia, revisión vacía/ausente, `--postgres` sin env, masking, `listar_registros`, códigos de salida 0/1/2/3/4 |

### 2.4 SAVEPOINT por registro y estratificación de errores del ETL

| Aspecto | Contenido |
|---|---|
| Decisión | Cada registro se inserta/actualiza dentro de `conn.begin_nested()`. La recuperación por registro usa una **whitelist cerrada** (`ERRORES_DE_DATO = (ErrorDatoInvalido, DataError, IntegrityError)`): solo un error de dato justificable revierte su savepoint — se cuenta en `registros_fallidos` como `archivo[índice]: TipoExcepción: mensaje`. **Todo lo demás propaga y aborta la carga con rollback completo**: estructura/motor (`ProgrammingError`, `InternalError`, `NotSupportedError`), conexión (`OperationalError`, `InterfaceError`), transacción/sentencia (`PendingRollbackError`, `StatementError` — nunca se degradan a "dato sucio") y programación (`AttributeError`, `KeyError`, `TypeError`, `ValueError`, `NameError`), **incluso si ocurren dentro de `extraer_registro`**. `BaseException` nunca se captura. `ErrorDatoInvalido` es la excepción propia del ETL: se lanza **explícitamente** donde el código detecta una condición de dato inválido irresoluble — nunca por conversión de excepciones genéricas (esas clases también las produce un bug). No hay `try/except` alrededor de `extraer_registro`: lo que salga de ahí es un bug y propaga (código 4 en la CLI). `extraer_registro` ya resuelve las formas de dato conocidas como problemas de calidad (`registro_problemas`); por eso hoy ningún camino la lanza. A nivel archivo, un JSON ilegible/corrupto se cuenta en `archivos_fallidos` y el lote continúa. `cargas` registra `revision`, `archivos_fallidos` y `registros_fallidos` por ejecución. **Código de salida de la CLI**: `0` completa (≥1 archivo procesado, ambos contadores en 0); `1` parcial (cargó algo con fallos); `2` uso (argparse — incluye `--fuente`/`--revision` vacías); `3` fallida (`registros_cargados == 0` **o** `archivos_procesados == 0` — una carpeta vacía o solo-MANIFEST no es una carga completa); `4` estructural/infraestructura (`main()` captura la excepción, imprime `TipoExcepción: mensaje` en stderr — sin ocultar el diagnóstico — y devuelve 4) |
| Fundamento | En PostgreSQL un error dentro de una transacción la deja abortada hasta `ROLLBACK`; sin savepoint un registro malo se lleva el lote. La **política** de clasificación es común a todos los motores — se decide por familia de excepción DB-API (PEP 249) tal como la envuelve `sqlalchemy.exc`, no por mensaje — pero las **clases concretas** que llegan dependen de la implementación DB-API y del driver: la misma condición puede llegar con clases distintas en SQLite y en PostgreSQL (p. ej., tabla inexistente: `OperationalError` con sqlite3, `ProgrammingError` con psycopg). SQLAlchemy lo advierte explícitamente: «there is no guarantee that different DB-API implementations will raise the same exception type for any given error condition». Por eso la whitelist nombra familias amplias (las de error de dato) y deja propagar todo lo demás — incluida cualquier clase que un driver concreto pueda lanzar y que no esté prevista. La whitelist invierte el riesgo de una captura amplia: en vez de enumerar lo que NO se traga (lista siempre incompleta), se enumera lo que SÍ — cualquier excepción nueva o imprevista cae del lado seguro (propaga). `PendingRollbackError`/`StatementError` indican estado transaccional o sentencia corrupta, no contenido del registro; `KeyError`/`TypeError`/`ValueError` en código propio son bugs — reclasificarlos en `ErrorDatoInvalido` por conversión ocultaría el bug (defecto corregido). `metadata`/`Metadata` no-dict se tolera como problema de calidad (`metadata_no_dict`) en la propia extracción — elimina la única vía real de `AttributeError` por dato. Los contadores separan **fallo de procesamiento** de **problemas de calidad** (`registro_problemas`) — un registro malformado que sí cargó no es un fallo |
| Fuente | SQLAlchemy docs — `begin_nested` y [Core Exceptions](https://docs.sqlalchemy.org/en/20/core/exceptions.html) (jerarquía `sqlalchemy.exc`; garantía limitada de uniformidad entre drivers); PEP 249/DB-API 2.0 (familias de errores); PostgreSQL docs (estado de transacción tras error); Python docs (jerarquía `Exception`/`BaseException`, `sys.exit`); POSIX/convención de códigos de salida (2 = uso incorrecto, como argparse) |
| Alternativas | Capturar solo `SQLAlchemyError` — descartado (verificado: un `ValueError` abortaba el lote, 0 registros). `Exception` menos una blacklist — descartado (la lista de "lo que no se traga" es inherentemente incompleta: `KeyError`/`TypeError` de programación quedaban registrados como datos inválidos — defecto confirmado por la revisión). Conversión genérica de excepciones de extracción a `ErrorDatoInvalido` — descartada: reclasificaba un bug de extracción como fallo de dato recuperable; hoy `ErrorDatoInvalido` solo se lanza explícitamente. Abortar al N-ésimo error por umbral — sin justificación a esta escala: la clase de excepción ya discrimina, y un fallo *sistemático* se ve como `registros_fallidos == registros_leidos`. FK a `fuentes` para la revisión de la carga — descartado: `(fuente, revision)` como texto reconstruye inequívocamente la fila de `fuentes` |
| Limitación | Filas de `cargas` anteriores al esquema nuevo quedan con `revision` NULL — la revisión de cargas pasadas no es reconstruible (se documenta, no se inventa). Migración: `inicializar` aplica `ALTER TABLE ... ADD COLUMN` aditivo e idempotente (`_migrar_cargas`). La whitelist es deliberadamente estrecha: una condición de dato real que un driver concreto llegue con una clase no prevista (p. ej., una clase propia del driver que no subclase `DataError`/`IntegrityError`) propagaría y abortaría el lote — comportamiento seguro pero conservador; ampliarla exigiría una prueba real que demuestre la clase concreta. `ErrorDatoInvalido` no tiene hoy ningún lanzador real en el ETL (la extracción resuelve todo como problemas de calidad): queda como contrato para la primera condición irresoluble detectada explícitamente |
| Pruebas | `test_persistencia_etl.py`: recuperables (`ErrorDatoInvalido` explícito, `IntegrityError`/`DataError` DB-API) + propagación parametrizada (`test_errores_no_recuperables_abortan` ×9: `InternalError`, `ProgrammingError`, `NotSupportedError`, `PendingRollbackError`, `StatementError`, `AttributeError`, `NameError`, `KeyError`, `TypeError`) + propagación de errores genéricos **dentro de la extracción** (`test_extraccion_bug_interno_propaga`, `test_extraccion_error_generico_propaga` ×4 — ninguna se reclasifica) + savepoint con escritura parcial y violación NOT NULL **reales** (`test_savepoint_revierte_escritura_parcial_real`) + `metadata_no_dict`; `test_etl_cli.py`: códigos `0/1/2/3/4` — completo, parcial (registro y archivo fallidos), carpeta vacía, solo-MANIFEST, todo corrupto (3), `--fuente`/`--revision` vacías (2), conexión rechazada y destino inubicable (4), problemas de calidad=0; `test_persistencia_postgres.py`: savepoint con **`SELECT 1/0` real en el servidor** (SQLSTATE 22012 → `DataError`) tras escritura parcial real + `ProgrammingError` aborta + `cargas` con revisión — **ejecutados sobre `cibertriaje_test` real (Docker), 28/11** |

### 2.5 Dashboard Streamlit (consola de investigación — etapa previa)

> Reemplazada como aplicación operativa por la arquitectura de §2.7 el
> 02–03/12/2026. Esta sección queda como registro de la decisión
> original y de la verificación con daemon de esa consola.

| Aspecto | Contenido |
|---|---|
| Decisión | `app/streamlit_app.py` — **consola operativa** para el destinatario del anteproyecto (analista SOC L1 / Help Desk). **Rediseño SOC (01/12):** navegación lateral con tres secciones reales — **Inicio** (bienvenida neutral «Te damos la bienvenida a Cibertriaje» + KPIs calculados de la sesión: procesados, pendientes de revisión, prioridad crítica determinada, sin categoría estimada), **Ingreso de reportes** (pestañas «Por unidad»/«Por lote»: unidad sin metadatos obligatorios — los campos §9.1 y descriptivos van en un expander opcional; lote con `LT-<año>-<seq>` que agrupa, CID por reporte, errores por línea aislados, textarea o archivo .txt) y **Bandeja de atención** (tabla ordenada §9.3.5 con columna Lote, búsqueda por CID/categoría/texto y selector; panel de detalle con resumen limpio — CID, lote, categoría, prioridad, estado, confianza, fecha, origen, resumen del reporte — y «Ver análisis completo» bajo demanda). Ingreso individual y sucesivo; tres estados del clasificador con rótulos legibles; aviso permanente de revisión humana; dedup de fichas por `id`. **Ficha enriquecida (01/12):** resumen del incidente, categoría principal con confianza/abstención, **distribución del modelo** (top-3 probabilidades calibradas — salida del clasificador, no relaciones), **categorías relacionadas** con vínculo, evidencia y badge de origen, **modalidad de phishing tipada** (modalidades + canal/recurso-destino/estrategia/técnicas/suplantación/objetivo/acción solicitada/información/resultado, con estado `orientativo` cuando solo hay modalidad o recurso aislado), **indicadores** extraídos del texto (URLs, correos, teléfonos, QR, canales, menciones de dinero/credenciales/software), motivo + señales textuales, prioridad, estado de revisión y **aportación del analista** (observaciones + relación confirmada por revisión humana) |
| Fundamento | El anteproyecto pide una demo del flujo con ficha para revisión humana; la UI se reescribió 01/12 como consola de operador real: la clase muestra denominación oficial de `docs/02` §6, la abstención no inventa categoría («Sin categoría estimada»), y `pendiente_clasificador` muestra el motivo real del servicio. La ficha distingue **tres orígenes de información**: predicción del modelo (categoría + distribución), **análisis textual determinista** (`src/relaciones.py` — reglas §6.1/§6.2 aplicadas a señales del texto, badge «Análisis textual») y **revisión humana** (badge «Revisión humana»); lo sin evidencia queda `no_determinado`, nunca se presenta como hecho. El explorador Open-MalSec fue **retirado de la interfaz** — fuente de investigación, no funcionalidad del operador (artefactos OM y ETL intactos) |
| Fuente | Streamlit docs (`AppTest`); `docs/02` §6 (campos de anotación: `categorias_secundarias`, `vector`, `causa_identificada`, `efecto_observado`), §6.2 (regla de secundarias), §9; **`docs/09` taxonomía de phishing** (modalidades/estrategia/técnicas con MITRE T1566, T1557, CISA, ENISA, Disp. 3/2023) |
| Alternativas | `st.form` — descartado (AppTest sin doble submit). Explorador OM dentro de la consola — retirado: la herramienta de evaluación/desarrollo no pertenece al flujo del operador. Relaciones multietiqueta por el modelo — descartado: requeriría reentrenar (fuera de alcance); el análisis textual cubre la necesidad sin tocar el modelo |
| Limitación | La cola es `session_state` (se pierde al recargar — limitación declarada J-4); sin auth ni exportación ni acciones de cierre. El análisis textual es determinista por señales: no sustituye juicio del analista y puede omitir relaciones que el texto no evidencia (falsos negativos aceptados) |
| Pruebas | `tests/test_app_streamlit.py` (21): arranque, bienvenida neutral, estados vacíos, ficha clasificada + navegación a bandeja, rechazo, campos priorización + complementarios opcionales, ingreso por lote (identificador `LT-`, CID por reporte, líneas inválidas aisladas), lote vacío rechazado, bandeja ordenada con columna Lote, búsqueda/filtro, ingreso sucesivo, denominación oficial, abstención sin código R1–R6, avisos permanentes, consulta de ficha, detalle resumen + «Ver análisis completo», ausencia de extracción inventada, `presentacion` oficial, KPIs calculados de la sesión. `tests/test_relaciones.py` (140 + 1 xfail vigente; en la fecha de esta
decisión eran 57): señales, relación engaño→acceso (R4↔R2) y engaño→pago (R4↔R3), regla §6.2 malware+caída≠R5 secundaria, ausencia de relaciones sin evidencia, modalidades (vishing/llamada automatizada/mensajería/email/presencial), estrategia (whaling con cargo del **destinatario** — el cargo suplantado no basta; spear con personalización sobre la víctima; masivo con evidencia obligatoria), técnicas (pharming solo con redirección, adjunto solo indicio, BEC con doble condición, consent solo con permisos explícitos, AiTM, clone solo como réplica de mensaje — sitio idéntico es `recurso: sitio_falso`, angler, malware como carga), dimensión `recurso` (canal ≠ destino), estado `orientativo` por modalidad aislada, `pago_realizado` con conjugaciones y negación, indicios suprimidos al identificar, campos `no_determinado`, indicadores, resumen |

### 2.6 Docker del dashboard Streamlit (etapa previa)

> Ídem §2.5: registro histórico de la contenedorización de la consola
> de investigación. El despliegue operativo vigente es
> `Dockerfile.api` + `docker-compose.api.yml` (§2.7).

| Aspecto | Contenido |
|---|---|
| Decisión | `Dockerfile.dashboard` (python:3.12-slim, usuario `triaje` uid 1001, `HEALTHCHECK` sobre `/_stcore/health` — endpoint de salud real de Streamlit, deps fijadas) + **dos compose files**: `docker-compose.yml` contiene solo `postgres` y `docker-compose.dashboard.yml` contiene solo `dashboard` (`CIBERTRIAJE_DB` por defecto a `/app/data/...`, `./data:/app/data:ro` solo lectura, puerto `DASHBOARD_PORT`→8501) + `.dockerignore` que limita el contexto a `src/`+`app/`+`models/baseline_v3/` (modelo operativo) |
| Fundamento | Un servicio con `profiles` en el mismo archivo **igualmente arrastraba postgres**: los servicios sin perfil siempre se inician, así `--profile dashboard` requería `PGPASSWORD` aunque el dashboard no use PG — defecto verificado con `docker compose config --profile dashboard` (28/11). La separación en dos archivos es la solución que propone la propia documentación de compose para servicios independientes: el dashboard corre solo y `docker compose up -d` sigue siendo solo postgres. No-root y healthcheck son las prácticas estándar; `_stcore/health` es el endpoint de salud que expone el servidor de Streamlit; el montaje `ro` es coherente con el explorador (nunca escribe la base) |
| Fuente | Docker docs de Compose (modelo de perfiles — "services without profiles are always enabled"; múltiples `-f` para componer); Docker docs (`HEALTHCHECK`, `.dockerignore`); Streamlit docs (`/_stcore/health`); CIS Docker Benchmark (usuario no-root) |
| Alternativas | `profiles` en el mismo archivo — descartado (arrastra postgres y exige `.env`). `depends_on` condicional — no existe semántica de "arrancar sin dependencia" por perfil |
| Limitación | Dos archivos en vez de uno: para levantar ambos hay que pasar `-f` dos veces (documentado en README) |
| Pruebas | `tests/test_docker_compose.py` (11): parsea los YAML reales — servicios por archivo, `:?` en `PGPASSWORD` intacto, sin `${PG*}` en el dashboard, mount `ro`, `/_stcore/health`, `USER` no-root. **Verificado con daemon (28/11; re-verificado 30/11)**: imagen construida con `models/baseline_v2/` dentro, contenedor `healthy`, `curl /_stcore/health` → 200, inferencia R1–R6 y abstención por τ\* verificadas con `docker exec`, postgres no iniciado por el dashboard. **Re-verificado 01/12 con baseline_v3 (modelo operativo)**: imagen reconstruida con `models/baseline_v3/`, contenedor `healthy`, `/_stcore/health` → 200, inferencia y abstención por τ\*=0,7454 verificadas dentro del contenedor |

### 2.7 Aplicación operativa React + API FastAPI + PostgreSQL (vigente, 02–03/12/2026)

| Aspecto | Contenido |
|---|---|
| Decisión | La interfaz operativa pasa a ser una **aplicación web React 19 + TypeScript** (`frontend/`, build versionado en `web/` servido por la propia API) sobre **API FastAPI** (`src/api_app.py`, contenedor `cibertriaje-api`) con **persistencia PostgreSQL 17** (`fichas`/`lotes` vía `src/persistencia_fichas.py`, que reutiliza la conexión de `persistencia_etl.py`). Endpoints: `POST /reportes` (201), `POST /reportes/lote` (TXT/JSON), `GET /bandeja` (orden contractual P_max → P_min → fecha → id), `PATCH /fichas/{id}/revision` (observaciones + relaciones R1–R6; una relación ya confirmada para la misma categoría no se duplica y la respuesta es 200), `GET /salud` (healthcheck). Autenticación `X-Demo-Token` obligatoria cuando hay token configurado y **siempre en producción** (`CIBERTRIAJE_ENV=produccion`), con rate limit de intentos fallidos por IP y `forwarded_allow_ips` restringido a la subred Docker |
| Fundamento | J-4 pedía persistencia real para el circuito de revisión humana; la consola de prototipado mantenía las fichas en `session_state` (se perdían al recargar) y sin autenticación. La separación frontend/API reproduce la arquitectura prevista en el anteproyecto (aplicación + servicio de triaje + almacenamiento) sin agregar funcionalidades al alcance |
| Fuente | `src/api_app.py`; `frontend/`; `docker-compose.api.yml`; `docs/11_operacion_api.md`; contratos verificados en `frontend/tests/run.cjs` |
| Limitación | Token de demostración compartido (sin usuarios ni roles); entorno local controlado; `test_app_streamlit.py` sigue vigente para la consola de investigación |
| Pruebas | `tests/test_api_fichas.py` + `tests/test_api_seguridad.py` (22): token obligatorio en producción, 401 sin/con mal token, 429 tras 10 fallos, aislamiento por IP, `/docs` fuera en producción; `frontend/tests/run.cjs` (11/11): contrato `/bandeja` y relaciones humanas (regresión RG-1); E2E real R1→R2→R3 persistido en `cibertriaje_test_lotes` (02/12); verificación en vivo `curl /salud → db:true` |

## 3. Bloque pipeline sintético → clasificador (maquinaria ejecutada sobre el lote del estudio)

### 3.1 Planificación determinista del lote (`generador_sinteticos.planificar_lote`)

| Aspecto | Contenido |
|---|---|
| Decisión | `sortear_firma` → `construir_escenarios` → `planificar_lote(semilla)`: firmas únicas por categoría en el reparto G4 (75/60/60/45/30/30 de 300), ids opacos `ESC-######`, atributos de la matriz compartida, `grupo_particion = escenario_id`, ya fusionado por `u`=0,70 (E2 resuelta 30/11) |
| Fundamento | El reparto proporcional y B=300 son G4 aprobada; firma única es B4; el sorteo con `random.Random(semilla)` hace el plan **reproducible** — misma semilla, mismo plan (Art. 10) |
| Fuente | `docs/04` §1.1, §3.2–3.3 |
| Alternativas | Generar texto primero y firmar después — descartado: la firma es la unidad de unicidad (B4); el texto es su realización |
| Limitación | **La matriz (G3) fue aprobada el 28/11/2026**: el sorteo usa las tablas aprobadas de `docs/04` §2.1–2.2. El lote ya existe (generado por Claude Pro en modalidad interactiva bajo `docs/07` — lotes registrados en la bitácora); `redactar_texto` y `main` siguen como `NotImplementedError`: la generación fue externa a este módulo, que solo planifica y valida |
| Pruebas | `tests/test_generador_sinteticos.py` (+7): validez de firmas, determinismo, dedup, reparto, bloqueo de `redactar_texto`/`main` |

### 3.2 Validaciones del lote (`src/validaciones_lote.py`)

| Aspecto | Contenido |
|---|---|
| Decisión | `validar_lote(registros)` → informe `valido/errores/advertencias`: firma única, coherencia de variantes (P-D), dedup exacto cross-escenario, `grupo_particion` consistente, trazabilidad (ids opacos `SIN-######`, semilla, config), marcadores `.invalid` (D10), anti-delación como advertencia estadística |
| Fundamento | docs/04 §6 lista estas comprobaciones como condición previa a particionar/entrenar; separar errores (bloquean) de advertencias (revisión humana) refleja que la delación estadística es una señal, no una violación |
| Fuente | `docs/04` §6; P-D/B4/D10 de `docs/02` §12; B2 §2 |
| Alternativas | Delación como error — descartado: un valor exclusivo de una categoría puede ocurrir azarosamente en lotes chicos; se informa para revisión |
| Limitación | La fusión por similitud ≥ `u` no vive en este módulo: se aplicó en la etapa de partición con `u`=0,70 autorizado (E2 resuelta 30/11; `models/baseline_v2/e2_grupos.json`); el dedup de `validar_lote` es exacto (normalizado) |
| Pruebas | `tests/test_validaciones_lote.py` (20) |

### 3.3 Partición agrupada (`src/particion_agrupada.py`)

| Aspecto | Contenido |
|---|---|
| Decisión | `particionar_grupos(grupos_clases, tamanos, semilla)`: asignación de **grupos completos** a `pool_sel`/`val_sub`/`test` (180/60/60, G4), reparto por clase con método del resto mayor, verificación de solapamiento cero |
| Fundamento | Las variantes de un escenario comparten el hecho: si cayeran en train y evaluación, el modelo mediría memoria, no generalización — CV aleatoria sobre datos dependientes subestima gravemente el error |
| Fuente | **Roberts et al. 2017**, *Ecography* 40(8):913–929 (doi:10.1111/ecog.02881) — ya citado en `docs/04` §1.3; **Kaufman et al. 2012**, *ACM TKDD* 6(4) art. 15 (fuga aprender/predecir) |
| Alternativas | `GroupShuffleSplit` de sklearn — descartado para la partición nominal: no garantiza conteos exactos por partición ni estratificación por clase a la vez; este reparto los fija por construcción |
| Limitación | Estratifica por clase, no por similitud — la fusión por `u`=0,70 fue un paso previo independiente (E2 resuelta; `e2_grupos.json`) |
| Pruebas | `tests/test_particion_agrupada.py` (11): disjuntas, completas, deterministas, estratificadas, conflictos de clase |

### 3.4 Pipeline TF-IDF y los dos clasificadores (`src/clasificacion.py`)

| Aspecto | Contenido |
|---|---|
| Decisión | Pipeline `TfidfVectorizer(char_wb, 3–5)` + clasificador, todo dentro del `Pipeline` de sklearn; candidatos del anteproyecto: **Naive Bayes multinomial** (`MultinomialNB`) y **SVM lineal** (`LinearSVC`) |
| Fundamento | El anteproyecto prevé NB y SVM lineal como los algoritmos a comparar (E6 admite además regresión logística como tercer candidato posible — queda fuera de la comparación principal por instrucción explícita, no por deficiencia del método). NB multinomial es el baseline clásico de clasificación de texto (McCallum & Nigam 1998, *AAAI-98 Workshop on Learning for Text Categorization*): baja varianza, adecuado a TF-IDF de conteos; `LinearSVC` aplica margen máximo lineal, el estándar efectivo para texto disperso de alta dimensión (documentación sklearn: «LinearSVC […] similar to SVC with kernel='linear'»). Para probabilidades, `LinearSVC` se envuelve en `CalibratedClassifierCV(method='sigmoid')` (**D-9 ratificada 30/11/2026**: sigmoide adoptado por mejor Brier OOF en `pool_sel`) — no necesita `predict_proba` nativo |
| TF-IDF `char_wb` 3–5 | Representación vigente única del repo (D5 — la misma de `similitud_textual` y del recálculo E4). `analyzer="char_wb"` genera n-gramas solo dentro de los límites de palabra (sklearn docs) — captura morfología y errores tipográficos frecuentes en reportes de usuarios sin el coste de vocabulario de palabra completa; el rango 3–5 es el evaluado y fijado en el diseño (docs/04 §2.1 auditoría, D5). La técnica de n-gramas de caracteres para categorización de texto es de Cavnar & Trenkle 1994 (*Proc. SDAIR-94*) |
| Fuente | Anteproyecto (dos clasificadores); `docs/04` §7 D-3/D-5/D-9, §8.2 E6; sklearn 1.9.1 docs (`TfidfVectorizer`, `LinearSVC`, `MultinomialNB`, `Pipeline`); McCallum & Nigam 1998; Cavnar & Trenkle 1994 |
| Alternativas | Regresión logística — fuera de la comparación principal por decisión del proyecto (NB + SVM lineal son los dos algoritmos previstos del anteproyecto); queda como tercer candidato posible que E6 podría reincorporar. TF-IDF *word* — descartado: D5 fijó char 3–5 y una sola representación vigente evita divergencias entre auditoría de similitud y clasificación |
| Resultado | **Entrenamiento ejecutado (30/11/2026, v2 — histórico)**: `svm_lineal` seleccionado en `pool_sel` por macro-F1 OOF (**0,9251** vs NB 0,5699 — E6 resuelta); macro-F1 test **0,9489** (`models/baseline_v2/test_metricas.json`). Replicado en **v3** (con L5.01): svm OOF 0,9245 vs NB 0,5890; test v3 único — `pipe` sin calibrar macro-F1 **0,9615** / `pipe_cal_f` operativo cobertura **0,8386**, acc aceptados **0,9851** (`models/baseline_v3/`). `C` quedó en el default 1.0 (sin búsqueda de hiperparámetros — decisión del proyecto). Las pruebas verifican la maquinaria sobre fixtures separables — las métricas del estudio viven en `models/baseline_v*/` |
| Pruebas | `tests/test_clasificacion.py` (11): estructura de métricas, zero-division, aprendizaje en separables, OOF sin fuga, grupos insuficientes, ranking, holdout, paridad con `similitud_textual` |

### 3.5 Evaluación OOF agrupada y métricas por clase

| Aspecto | Contenido |
|---|---|
| Decisión | `evaluar_oof`: bucle explícito de `StratifiedGroupKFold(shuffle=True, random_state)` con `clone` del pipeline por pliegue → predicciones out-of-fold → `metricas_por_clase` (precision/recall/F1/soporte por clase + macro-F1 + accuracy + matriz de confusión) |
| Fundamento | La comparación de candidatos en `pool_sel` es por **macro-F1 OOF** (docs/04 §7); el vectorizador dentro del pipeline evita fuga de IDF (corrección C6); el bucle manual propaga `groups` al splitter sin depender del metadata-routing (artefacto E3) |
| Fuente | docs/04 §7 (tabla de decisiones), §5 (C6); **Varma & Simon 2006** (*BMC Bioinformatics* 7:91 — sesgo de usar el error de CV para seleccionar y reportar a la vez) ya citado en D-9; **Sokolova & Lapalme 2009** (*Inf. Process. Manag.* 45(4):427–437) para el análisis sistemático de medidas por clase |
| Alternativas | `cross_val_predict(groups=…)` — equivalente pero pasa por el routing; el bucle explícito es más auditable y permite inspeccionar pliegues |
| Limitación | Macro-F1 pondera clases minoritarias igual que las grandes — apropiado para comparar, pero el informe debe acompañarla con métricas por clase (implementadas); con clases de < n_splits grupos la CV no es posible (la función lo detecta y lo explica) |
| Pruebas | `tests/test_clasificacion.py` |

### 3.6 Clasificador integrado en el servicio (`src/inferencia.py`)

| Aspecto | Contenido |
|---|---|
| Decisión | `clasificar(texto)` carga con caché `lru_cache` los tres artefactos de `models/baseline_v3/` (`modelo_svm_lineal_v3.joblib`, `modelo_svm_lineal_cal_v3.joblib`, `tau_estrella_v3.json`) y predice con el pipeline **calibrado** (`predict_proba`): `p_max ≥ τ*` → `clasificado` con `categoria` R1–R6 + `confianza`; `p_max < τ*` → `derivada_baja_confianza` con `categoria=None`. Categoría y confianza salen del mismo vector de probabilidades calibradas — nunca divergen |
| Fundamento | La derivación selectiva con cobertura objetivo `c*`=0,80 es D-1/E1 (`docs/04` §4.1); τ\* operativo = **0,7454** estimado en `val_sub` de v3 (IC95 bootstrap de grupos B=1000: [0,712;0,773]); el τ\*=0,7787 histórico de v2 sigue en `models/baseline_v2/tau_estrella.json`; la abstención no afirma categoría — regla aprobada en la integración del 30/11/2026 y mantenida en v3 |
| Fuente | `docs/04` §4.1–4.2 (D-1, D-9, E1); El-Yaniv & Wiener 2010; `models/baseline_v3/tau_estrella_v3.json` |
| Limitación | Sin stack ML (`ImportError`) o sin artefactos (`FileNotFoundError`) el servicio degrada a `pendiente_clasificador` con motivo explícito — la app muestra el estado real; cualquier otro error propaga (fallo real, no estado). En OM la abstención actuó como detector de OOD (92,4 % derivado) pero τ\* no garantiza cobertura objetivo fuera de dominio (`informe_evaluacion_om_v2.md`) |
| Pruebas | `tests/test_inferencia.py` (12): carga/caché/τ\* fijado, clasificación, abstención, coherencia categoría↔confianza, artefactos faltantes, tipos, guard de versión del directorio y anti-fallback a v2 |

## 4. Trazabilidad resumida

| Exigencia (origen) | Implementación | Verificación |
|---|---|---|
| Ficha con id/categoría/prioridad/campos/fecha/estado + relaciones/modalidad/indicadores (anteproyecto p.5; docs/02 §6.1/§6.2/§9) | `src/triaje.py` + `src/relaciones.py` | `test_triaje.py`, `test_relaciones.py` |
| Revisión humana obligatoria | `requiere_revision_humana` + `estado_revision` | `test_triaje.py` |
| ETL reproducible e idempotente (Art. 10; docs/01 §2.4) | `persistencia_etl.main()` | `test_etl_cli.py` |
| Interfaz de demostración (anteproyecto) | `frontend/` + `src/api_app.py` + PostgreSQL (§2.7); consola de investigación `app/streamlit_app.py` | `test_api_fichas.py`, `test_api_seguridad.py`, `frontend/tests/run.cjs`; `test_app_streamlit.py` (consola) |
| API + PostgreSQL contenedorizados (api `healthy`, db interna) | `docker-compose.api.yml` + `Dockerfile.api` | `test_docker_compose.py` + verificación en vivo `curl /salud` |
| Firma única/variantes/trazabilidad (docs/04 §1.1, §6; B4/P-D/D10) | `generador_sinteticos` + `validaciones_lote` | `test_generador_sinteticos.py`, `test_validaciones_lote.py` |
| Partición por `grupo_particion` (docs/04 §1.2; Roberts 2017; G4) | `particion_agrupada` | `test_particion_agrupada.py` |
| ≥2 clasificadores sobre TF-IDF (anteproyecto: NB + SVM lineal; E6) | `clasificacion` (NB multinomial + LinearSVC) | `test_clasificacion.py` |
| Estimar categoría preliminar con derivación por confianza (anteproyecto; D-1/E1) | `src/inferencia.py` + `models/baseline_v3/` | `test_inferencia.py` |
| CV agrupada, macro-F1 OOF, métricas/clase (docs/04 §7) | `clasificacion.evaluar_oof` | `test_clasificacion.py` |

## 5. Lo que falta (pendientes reales, no disfrazados)

1. **Generación ejecutada** — procedencia por lote declarada en `generacion`: L1 mixta (448 regs `claude-opus-5-5` + 149 `swe-2-high`, consolidada por Devin), L2–L4.02 por **Claude Code (CLI)** `claude-opus-5-5` bajo el contrato `docs/07` (generador≠validador conservado) y **L5.01 por Devin CLI (swe-2-high)** — concentración de roles (generador = validador, sin independencia), documentada en `docs/06` D-1 y pendiente de ratificación; `redactar_texto`/`main` siguen bloqueados en código: la generación no pasó por este módulo.
2. **G1 y G3 resueltas el 28/11/2026** — `docs/02` congelada `v1.1` (SHA-256 registrado en bitácora/`docs/06`) y el sorteo usa las tablas aprobadas de `docs/04` §2.1–2.2.
3. **E2 resuelta 30/11/2026** — `u`=0,70 autorizado y aplicado antes del split (3 componentes fusionados; 1.897 grupos).
4. **E6 resuelta 30/11/2026** — `svm_lineal` seleccionado (macro-F1 OOF 0,9251 vs NB 0,5699) y evaluado: macro-F1 test 0,9489; D-9 ratificada (sigmoide por Brier OOF); E1 resuelta (`c*`=0,80 → τ\*=0,7787). Evaluación externa OM ejecutada y reportada aparte (macro-F1 0,1391 — desplazamiento de dominio detectado por abstención). *Cifras de baseline_v2 (histórico)*: en v3 se replicó la selección (svm_lineal OOF 0,9245 vs NB 0,5890) con los resultados del «Modelo operativo actual»; la evaluación OM citada corresponde solo a v2.
5. **Pendientes reales que siguen abiertos:** reanotación ciega humana P-E (muestras sorteadas y revisadas internamente en L1–L4.02; **L5.01: muestra sorteada y hoja ciega preparada, sin revisión interna independiente** — la reanotación de la anotadora humana sigue pendiente en los 6 lotes, no bloqueante), E5 (confirmación de la reclasificación de `resource_exhaustion`), E7/T7b (listas de activos críticos), P14 (circuito de revisión humana, `docs/02` §11) y Fase 5 (presupuesto y matriz de riesgos). La verificación anti-atajo `docs/04` §6.5 **ya fue ejecutada** sobre el `pool_sel` v3 (`models/baseline_v3/atajo_6_5_v3.json`: solo-longitud macro-F1 0,0703 y solo-campos 0,1317, por debajo del azar ~0,167 — sin alerta de fuga estructural).
