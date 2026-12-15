# 08 · Gestión del proyecto — Fase 5 (cronograma, riesgos, costos)

> Estado: 01/12/2026 — documento preparado durante el cierre técnico;
> actualizado 03/12/2026 (aplicación web operativa, persistencia,
> seguridad API, suite vigente).
> **Antecedente de trabajo:** los pendientes de presupuesto y horas que
> este documento marcaba como `⚠ pendiente de la autora` quedaron resueltos en
> el TFI definitivo (sección 16.4, Tablas 13 y 14), que es la referencia
> vigente. Este archivo se conserva como evidencia del proceso.
> Regla: **ninguna cifra de horas ni de dinero está inventada**.

## 1. Cronograma — plan vs. ejecutado

El anteproyecto aprobado (Art. 11–12 del Reglamento) planifica 13
semanas en cinco fases, cada una cerrando con un entregable. La
ejecución real se concentró en noviembre–diciembre de 2026:

| Fase AP (semanas) | Entregable planificado | Estado real | Evidencia |
|---|---|---|---|
| 1 · Descubrimiento (1–2) | Informe de viabilidad + taxonomía + dataset | **Ejecutado** | `docs/01` fuentes (22/11 representación canónica OM), `docs/02` taxonomía congelada v1.1 (28/11, SHA `8c37effd…`) |
| 2 · Ingeniería de datos (3–5) | Dataset curado + EDA | **Ejecutado** | ETL OM → 1.104 regs (`data/processed/cibertriaje.sqlite`); lotes sintéticos L1–L5.01 cerrados y validados (28–30/11, manifiestos por lote) |
| 3 · Modelado (6–8) | Informe comparativo + modelo | **Ejecutado** | NB vs LinearSVC (30/11 v2; replicado en v3); `informe_evaluacion_baseline_v3.md` (01/12); `informe_metricas_baseline_v2.md` |
| 4 · Prototipo + despliegue (9–11) | Aplicación web contenedorizada + prioridad | **Ejecutado** | App React + FastAPI + PostgreSQL operativa (03/12); api `healthy`, `curl /salud → db:true`; τ\* abstención integrada |
| 5 · Gestión y cierre (12–13) | Presupuesto, riesgos, documentación final | **En curso** | Este documento + `MANUAL_INSTALACION.md` + `SHA256SUMS-artefactos.txt` (del paquete de artefactos) + reanotación P-E humana (en progreso, material `data/lotes/PE_material_anotacion_180.docx`) |

**Hitos datados (trazables a la bitácora interna —no publicada—, a los
commits y a los manifiestos):**

- **24/10/2026** — inicialización del proyecto (commit inicial).
- **22/11/2026** — representación canónica Open-MalSec aprobada.
- **28/11/2026** — jornada principal: `docs/02` congelada v1.1
  (P-A…P-E aprobadas), matriz de plausibilidad G3 aprobada, G5
  resuelta (herramienta generativa + contrato `docs/07`), E2 `u`=0,70
  autorizado, 26 commits del repositorio.
- **30/11/2026** — cierres de L2/L3/L4.01/L4.02; baseline_v2
  entrenado y evaluado (E6/D-9/E1 resueltas); auditoría de métricas;
  evaluación externa OM sobre v2 (fecha nominal registrada en
  bitácora/manifiestos como `05/12` — sello de planificación del
  lote, trabajo realizado el 30/11–01/12).
- **01/12/2026** — L5.01 cerrado; baseline_v3 integrado como modelo
  operativo (test único, congelado); consola operativa; material
  P-E de 180 reportes generado y verificado; inicio de reanotación
  humana y de esta fase de cierre.
- **02/12/2026** — Interfaz React + API FastAPI + persistencia
  PostgreSQL; corrección de regresión RG-1 (relaciones humanas) con
  7 tests versionados; E2E real R1→R2→R3 en `cibertriaje_test_lotes`.
- **03/12/2026** — Seguridad API (token obligatorio en producción,
  rate limit, docs off en prod); paquete `deploy/` preparado (no
  desplegado — no requerido); respaldo `cibertriaje_demo` verificado;
  suite 611/12/1xfail + frontend 11/11; cierre documental.

*Nota honesta: el proyecto corrió en ~5–6 semanas reales concentradas,
no en las 13 semanas del plan nominal — el plan del AP sigue siendo el
marco oficial; esta tabla reporta lo que el repositorio evidencia.*

## 2. Matriz de riesgos

### 2.1 Riesgos iniciales del anteproyecto — estado de cada uno

| # | Riesgo inicial | Mitigación prevista | Resultado real | Estado |
|---|---|---|---|---|
| R-AP-1 | Disponibilidad de datos | Fuentes públicas + sintéticos IA | Materializado: OM no cubre las categorías → dataset 100 % sintético (4.449 regs, 6 lotes) | **Cerrado** — mitigación funcionó |
| R-AP-2 | Calidad de datos | Limpieza + validación | Contenido: `validar_lote`, dedup exacto, P-E ciego humano (180/623 escenarios en curso) | **En mitigación** — P-E en curso |
| R-AP-3 | Desempeño del modelo | Comparación + ajuste | Contenido: macro-F1 test 0,9615 (`pipe`), pero métricas potencialmente optimistas por dataset sintético (OM externo 0,1391 — desplazamiento de dominio documentado) | **Contenido con limitación declarada** |
| R-AP-4 | Restricciones de tiempo | Planificación gradual | Materializado parcialmente: ejecución concentrada; fases documentadas con evidencia | **Cerrado** |
| R-AP-5 | Infraestructura/despliegue | Versión local + capas gratuitas | No materializado: dashboard corre local/Docker; tope de costos en la práctica = $0 cloud | **Cerrado** — sin gasto de nube |

### 2.2 Riesgos detectados durante la ejecución (nuevos, con evidencia)

| # | Riesgo | Probabilidad | Impacto | Mitigación adoptada | Estado / quién resuelve |
|---|---|---|---|---|---|
| R-6 | **Generalización a texto real** — dataset 100 % sintético con arquetipos recurrentes | Alta | Alto | Evaluación externa OM aparte (nunca promediada); limitación declarada en informes v3 §8 | **Aceptado** — límite del prototipo académico |
| R-7 | **Procedencia generativa desviada** — G5 decidió «Claude Pro»; L2–L4.02 se generaron con Claude Code (CLI) `claude-opus-5-5` | Ocurrió | Medio | Declarado por lote en `generacion`, `docs/06` D-1, `docs/05` §1/§5 — transparencia, generador≠validador conservado | **Documentado**; ratificación pendiente de la autora |
| R-8 | **L5.01 sin validación independiente** — Devin CLI generó y validó el mismo lote | Ocurrió | Medio | Muestra P-E + reanotación humana en curso como control posterior; documentado en `docs/06` D-1 | **Ratificación pendiente de la autora** |
| R-9 | **Exposición parcial de la muestra P-E** — 10 ítems de L1 discutidos previamente en sesión externa (posibles categorías conversadas) | Ocurrió | Bajo–Medio | Registro metodológico `PE_material_anotacion_180_registro.md`: los 10 no se tratan como independientes de esa exposición (`exposicion_previa = sí` en comparación posterior) | **Contenido** — control documentado |
| R-10 | **Optimismo de métricas internas** — andamiajes compartidos pueden inflar el test sintético | Media | Medio | Control anti-atajo §6.5 ejecutado (bajo azar); partición por grupos; comparación externa OM muestra el desplazamiento real | **Contenido** — declarado |
| R-11 | **Test congelado** — ninguna comparación futura posible sobre este test | Cierta | Bajo | Decisión deliberada (evaluación única); cualquier evaluación nueva exige nueva partición/documentación | **Aceptado** |
| R-12 | **Fichas no persistentes** — cola vive en `session_state` | Cierta | Bajo | **Resuelto 02/12:** fichas/lotes persisten en PostgreSQL; revisión humana persistida con idempotencia | **Cerrado** |
| R-13 | **Costos de servicios IA** (generación, herramientas agente) — suscripciones pueden exceder lo previsto | Media | Bajo | Tope operativo: todo el runtime es local/OSS; costos de generación se documentan en §3.3 | **Parcial** — cifras pendientes de la autora |
| R-14 | **Datos de horas/costos no verificables** — riesgo de reportar cifras inventadas | — | Alto (auditoría) | Este documento solo afirma lo trazable; todo lo demás queda `⚠ pendiente de la autora` | **En curso** |

### 2.3 Riesgos residuales declarados (aceptados por diseño)

- Vocabulario del dominio real vs. plantillas controladas (el detector
  OOD por abstención funcionó: 92,4 % de derivación en OM).
- Revisión humana obligatoria permanece como requisito por diseño
  (B-8, `estado_revision` en cada ficha) — el prototipo **no**
  sustituye al analista.
- `pendiente_clasificador` honesto sin artefactos (sin fallback
  silencioso a modelos viejos).

## 3. Infraestructura, herramientas y costos

### 3.1 Stack verificable — costo $0 (licencias OSS / gratuito)

| Componente | Uso | Licencia / costo |
|---|---|---|
| Python 3.12.15 + Pandas/NumPy | Pipeline, ETL | OSS, $0 |
| Scikit-learn 1.9.1 | TF-IDF char_wb 3–5, LinearSVC, MultinomialNB, CalibratedClassifierCV | OSS, $0 |
| React 19 + Vite + TypeScript | Interfaz operativa | OSS, $0 |
| FastAPI + Uvicorn | API del servicio de triaje | OSS, $0 |
| PostgreSQL 17 (contenedor) | Persistencia de fichas/lotes | OSS, $0 |
| Streamlit | Consola de investigación (etapa previa) | OSS, $0 |
| Docker Desktop | Contenedorización dashboard/PostgreSQL | Gratuito uso personal/educativo (verificado AP) |
| PostgreSQL (docker) | Destino ETL opcional | OSS, $0 |
| Jupyter Notebook | Exploración/EDA | OSS, $0 |
| VS Code / Git / GitHub (repo) | IDE / VCS | Gratuito, $0 |
| pytest | 611 tests (03/12/2026: 611 pass + 12 skip + 1 xfail) | OSS, $0 |
| Node/npm tests | 11/11 (`frontend/tests/run.cjs`) | OSS, $0 |

### 3.2 Infraestructura cloud — **$0**

Todo el sistema corre local: aplicación en `http://localhost:8000`
(contenedores `cibertriaje-api` + `cibertriaje-postgres`), PostgreSQL
local, sin despliegue cloud ni
servicios gestionados. La mitigación del AP («versión local +
capas gratuitas») resultó en **costo de infraestructura nulo**.

Resuelto en el TFI definitivo (§16.4, Tabla 13): infraestructura en la
nube **no contratada, USD 0** — el prototipo se ejecuta localmente.

### 3.3 Servicios de IA utilizados (generación + desarrollo)

| Herramienta | Rol real en el proyecto | Costo |
|---|---|---|
| Claude Pro (interactivo) | Planificado en G5 para generación sintética | Resuelto en TFI §16.4, Tabla 13 |
| Claude Code (CLI) `claude-opus-5-5` | Generación real de L2–L4.02 (desviación declarada) | Resuelto en TFI §16.4, Tabla 13 |
| Devin (plan Max) | Generación L5.01, consolidación L1, desarrollo, tests, integración v3, documentación | Resuelto en TFI §16.4, Tabla 13 |
| ChatGPT | Discusión previa de posibles categorías (expone 10 ítems L1 — registrado en P-E) | Resuelto en TFI §16.4, Tabla 13 |

Las cifras confirmadas se publican en el TFI definitivo (§16.4, Tabla
13 — costo monetario directo total y modalidad de cada servicio); esta
tabla documenta el **rol real** de cada herramienta en el proyecto.

### 3.4 Horas-hombre

Resuelto en el TFI definitivo (§16.4, **Tabla 14**): dedicación estimada
por fases, **92–128 horas** en total, presentadas en cantidad **sin
valorización monetaria** — corresponden a trabajo académico de la autora.

Evidencia que sostuvo ese cálculo: jornadas de trabajo con output
verificable (24/10, 22/11, 28/11, 30/11, 01/12, 02/12, 03/12) y el
detalle sesión por sesión de la bitácora interna de desarrollo (material
interno, no publicado).

## 4. Pendientes que requieren intervención de la autora

| # | Ítem | Qué falta |
|---|---|---|
| P-1 | Horas-hombre por fase (§3.4) | **Resuelto** — TFI §16.4, Tabla 14 (92–128 h, sin valorización) |
| P-2 | Costos de servicios IA (§3.3) | **Resuelto** — TFI §16.4, Tabla 13 (costo monetario directo) |
| P-3 | Ratificación procedencia L2–L5.01 (R-7/R-8) | Aceptar o repudiar la desviación de herramienta y la falta de validación independiente de L5.01 |
| P-4 | Canal final del bundle de artefactos | `MANUAL_INSTALACION.md` §8 — formato de entrega a acordar con cátedra |
| P-5 | Reanotación humana P-E (180 reportes) | En curso; join post-anotación por `registro_id` — no bloqueante para esta documentación |
| P-6 | Recursos visuales para portfolio digital | Parte del entregable de Fase 5 — aporta la autora |
| P-7 | E5 — reclasificación `resource_exhaustion` OM | Confirmación metodológica pendiente (`docs/06`) |
| P-8 | E7/P14 — listas de activos críticos + circuito de revisión | Definición pendiente (`docs/06`) |

## 5. Referencias

Anteproyecto oficial (`docs/Anteproyecto_TFI_CIBERTRIAJE_OFICIAL.pdf`,
Fase 5 + riesgos iniciales + recursos) · Reglamento TFI 2026
(`Reglamento TFI 2026 - CIENCIA DE DATOS E IA_v1.pdf`, Art. 8/11/12)
· `docs/06` (matriz de trazabilidad, estados honestos) ·
bitácora interna de desarrollo (material interno, no publicado) ·
`MANUAL_INSTALACION.md` · `SHA256SUMS-artefactos.txt` (del paquete de
artefactos) · `models/baseline_v3/` (manifiestos, en el paquete de
artefactos) · `data/lotes/*/pe_magali/manifiesto_pe_*.json` (material
interno de anotación, no publicado).
