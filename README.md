# Cibertriaje

Sistema de recepción, clasificación, priorización y revisión humana de
reportes de incidentes de ciberseguridad.

Trabajo Final Integrador — Tecnicatura Superior en Ciencia de Datos e
IA, **I.E.S. N.º 7 «Populorum Progressio»**.

## Qué es

Prototipo web que recibe reportes de incidentes (individuales o por lote),
los clasifica en seis categorías R1–R6 con un modelo supervisado
(SVM lineal calibrado, `baseline_v3`), les asigna una prioridad orientativa
y deja constancia de la **revisión humana** obligatoria: el sistema
prioriza y orienta, no decide.

El dataset es **100 % sintético**: los resultados no demuestran
generalización a entornos SOC reales.

## Estructura

```
src/            API FastAPI, clasificador, priorización y persistencia de fichas
web/            Interfaz React compilada (la sirve la propia API)
frontend/       Código fuente de la interfaz (TypeScript + Vite)
app/            Consola Streamlit (herramienta de investigación, opcional)
docs/           Fundamentación, metodología, operación y manuales
notebooks/      Entrenamiento y evaluación del modelo
tests/          Suite de pruebas del backend
scripts/        Utilidades (QR de acceso LAN, capturas)
entrega_tfi/    Figuras y capturas citadas por los documentos de la entrega
data/README.md  Convenciones del dataset (los datos viajan aparte)
```

## Materiales

La entrega tiene dos partes:

1. **Este repositorio**: código fuente, interfaz compilada, configuración
   de Docker y documentación.
2. **Paquete de artefactos** (se entrega por separado; no se versiona en
   Git por su tamaño): `models/baseline_v3/` — **obligatorio** para
   construir la imagen —, los seis lotes del dataset en `data/lotes/` y
   el volcado de la base de demostración (`cibertriaje_demo_*.dump`).
   Incluye `SHA256SUMS-artefactos.txt` para verificar su integridad.

## Puesta en marcha

Requisito: Docker Desktop o Docker Engine con Compose v2.

```bash
# 1. Clonar y copiar el contenido del paquete de artefactos en la raíz
#    (de modo que exista models/baseline_v3/ junto a Dockerfile.api)
git clone https://github.com/laureanomag/Cibertriaje-entrega.git
cd Cibertriaje-entrega

# 2. Configurar: crear .env desde la plantilla y completar PGPASSWORD
#    (para la demo, PGDATABASE=cibertriaje_demo)
cp .env.example .env

# 3. Construir e iniciar API + PostgreSQL
docker compose -f docker-compose.yml -f docker-compose.api.yml up -d --build

# 4. Verificar: http://localhost:8000/salud
#    → {"estado":"ok","modelo":"baseline_v3","db":true,"auth_requerida":false}
#    Aplicación: http://localhost:8000
```

Para ver los 13 reportes curados de la demostración, restaurar el volcado
incluido en el paquete de artefactos (`pg_restore`, ver `docs/13` y el
LEEME del paquete). La guía completa está en `MANUAL_INSTALACION.md`
y el uso de la aplicación en `docs/14_manual_usuario.md`.

## Métricas del modelo operativo (baseline_v3)

Estimador calibrado `pipe_cal_f` (TF-IDF `char_wb` 3–5 + `LinearSVC` +
calibración sigmoide), evaluado una única vez sobre test v3 (n = 880):

- Cobertura **0,8386** (p_max ≥ τ\* = 0,7454).
- Accuracy sobre los aceptados **0,9851**; 142 abstenciones derivadas a
  revisión humana.

Cuando la confianza es menor que τ\*, la ficha queda sin categoría
afirmada y deriva a revisión humana — la abstención es deliberada.

## Avisos

- `models/`, `data/` (salvo `data/README.md`) y `.env` no se versionan:
  los artefactos viajan en el paquete separado y `.env` se crea localmente.
- Nunca compartir el `.env` ni el token de demostración.
- La documentación metodológica (`docs/`) menciona la bitácora interna de
  desarrollo (`docs/bitacora_desarrollo.md`) y las hojas de anotación
  P-E (`data/lotes/*/pe_magali/`): son **material interno de trabajo, no
  publicado**; los resultados pertinentes están resumidos en el TFI.
