# 06 · Matriz de trazabilidad y verificación (G3)

> Estado: 03/12/2026 — actualizado tras la sustitución de la consola
> por la aplicación React + FastAPI + PostgreSQL (A-9, I-4, J-2..J-4).
> como modelo operativo (generación del lote, entrenamiento e
> integración del prototipo; baseline_v2 queda como antecedente
> histórico).
> Propósito: vincular cada requisito del anteproyecto aprobado con su
> decisión metodológica, fundamento, componente, prueba y evidencia
> verificable, con estado honesto.
>
> **Nota de nomenclatura:** en `docs/04` §8.1 la etiqueta **G3** designa
> la *matriz de plausibilidad compartida de atributos del reporte*; ese
> artefacto fue **aprobado por Magalí el 28/11/2026** (fila D-2 de esta
> matriz). El entregable de esta fase es esta *matriz de trazabilidad y
> verificación*: su construcción no aprueba ni sustituye la decisión
> metodológica pendiente.

**Leyenda de estados:**
- **implementado** — código existe en `src/`/`app/`.
- **probado** — hay pruebas automáticas que pasan (suite `pytest tests/`).
- **documentado** — existe la especificación/decisión escrita.
- **pendiente** — falta ejecutar, aprobar o producir.
- **bloqueado** — depende de una decisión no tomada (E1–E2, E5, E6…).

Una prueba unitaria verifica **maquinaria**; nunca se marca como evidencia
de validación metodológica del sistema ni como resultado experimental.

---

## A. Objetivos del anteproyecto

| # | Requisito (ref. anteproyecto) | Decisión metodológica | Fundamento / fuente | Componente | Prueba | Evidencia verificable | Estado |
|---|---|---|---|---|---|---|---|
| A-1 | **Objetivo general** — procesar eventos/alertas, estimar categoría preliminar, prioridad y ficha estructurada para revisión humana | Ficha `procesar_reporte`: `id` (`REP-<sha256[:12]>`), `categoria`, `resumen`, `prioridad`, `campos_entrada`, `fecha_ingreso` UTC, `estado_revision`, campos descriptivos, `avisos`, `origen`; **enriquecida 01/12:** `clasificacion.alternativas` (distribución calibrada top-3), `categorias_relacionadas` (vínculo+evidencia+`origen`: `analisis_textual`/`revision_humana`), `phishing` — 10 dimensiones multivaluadas según `docs/09`: modalidades, canal, **recurso/destino** (sitio/app falso, QR — separado del canal de contacto), estrategia de segmentación, técnicas, suplantación, objetivo, acción solicitada, información buscada, resultado observado + `indicios` (señales débiles) + `estado` (`orientativo` cuando solo hay modalidad/recurso aislado — posible caso para revisión, no confirmación) + evidencia por dimensión —, `indicadores`, `seniales`, `observaciones_analista` | Anteproyecto «La solución propuesta»; `docs/02` §6.1 (campos), §6.2 (secundarias), §9 | `src/triaje.py` (`procesar_reporte`, `ordenar_fichas`), `src/inferencia.py`, `src/relaciones.py` | `test_triaje.py` (45), `test_inferencia.py` (12), `test_relaciones.py` (140 + 1 xfail) | Tests pasan; ficha afirma categoría con `p_max ≥ τ*`=0,7454 (v3) o deriva sin afirmar (`derivada_baja_confianza`); confianza calibrada en la ficha; relaciones derivadas solo por señales del texto, nunca presentadas como predicción del modelo | **Implementado + probado** — baseline_v3 integrado como modelo operativo; baseline_v2 (τ*=0,7787) conservado como antecedente histórico |
| A-2 | OE — explorar y validar repositorios de datos públicos (Hugging Face) | open-malsec descargado con revisión fijada + SHA-256; VCDB explorado y su rol de evaluación **revocado** (28/11/2026) | `docs/01` §2, §3, §6, §8.1 | `data/`, `notebooks/01_eda/02_auditoria_fuentes.ipynb` | — | `docs/01`; `data/README.md` | **Documentado** |
| A-3 | OE — pipeline ETL reproducible de limpieza y preparación | ETL Open-MalSec → SQLite/PostgreSQL, idempotente, `--revision` obligatoria, SAVEPOINT por registro, whitelist `ERRORES_DE_DATO`, `archivos_fallidos`/`registros_fallidos`, códigos de salida 0/1/2/3/4 | SQLAlchemy `begin_nested`; PEP 249; `docs/05` §2.3–2.4 | `src/persistencia_etl.py`, `src/extraccion_openmalsec.py` | `test_persistencia_etl.py` (46), `test_etl_cli.py` (27), `test_persistencia_postgres.py` (11 — base aislada `cibertriaje_test`) | 1104 registros cargados en `data/processed/cibertriaje.sqlite`; suite completa pasa | **Implementado + probado** |
| A-4 | OE — EDA sobre distribuciones y calidad de etiquetas | Auditoría de fuentes con equivalencias provisionales y revisión de certezas | `docs/01` §2–§5 | `notebooks/01_eda/02_auditoria_fuentes.ipynb` | — | `docs/01` (cifras observadas) | **Documentado**; lote sintético generado y cerrado (distribuciones en `models/baseline_v2/particion.json`); EDA formal del lote pendiente |
| A-5 | OE — taxonomía de incidentes coherente con los datos | Seis categorías del anteproyecto p. 5 + regla de precedencia R0–R6 + exclusión R0 | `docs/02` §1–§7; [G] Disposición 3/2023 (referencia); VERIS/RSIT (referencia) | `docs/02` | T1–T9 sobre la matriz de prioridad | `docs/02` v1 (borrador) | `docs/02` **congelado `v1.1`** (28/11/2026, SHA-256 `8c37effd…bc4fe32`) | **Documentado + congelado** — G1 resuelto |
| A-6 | OE — técnicas de PLN para vectorizar el texto | TF-IDF `char_wb` 3–5 **dentro** del `Pipeline` sklearn (sin fuga de IDF, C6); representación única vigente (D5) | Cavnar & Trenkle 1994; sklearn docs `TfidfVectorizer`/`Pipeline`; `docs/05` §3.4 | `src/clasificacion.py` (`construir_pipeline`) | `test_clasificacion.py` | Tests sobre fixtures | **Implementado + probado** (maquinaria) |
| A-7 | OE — entrenar y comparar algoritmos supervisados | Comparación ejecutada **MultinomialNB vs LinearSVC** (los dos algoritmos previstos del anteproyecto; LR quedó como tercer candidato posible); `svm_lineal` seleccionado (E6 resuelta 30/11) | Anteproyecto Fase 3 (ej. Naive Bayes, LinearSVC); McCallum & Nigam 1998; sklearn docs | `src/clasificacion.py` (`CONSTRUCTORES`, `evaluar_oof`); `models/baseline_v2/` | `test_clasificacion.py` | `oof_metricas.json` (v2: macro-F1 OOF 0,9251 vs NB 0,5699), `test_metricas.json` (v2: macro-F1 test 0,9489); replicado en v3: `oof_metricas_v3.json` (svm 0,9245 vs NB 0,5890) y `test_metricas_v3.json` | **Implementado + probado**; entrenamiento y selección **ejecutados** (30/11 v2; v3 con selección replicada) |
| A-8 | OE — mecanismo documentado de priorización con criterios explícitos (impacto, urgencia) | Matriz P = AF + EX + C sobre 5 campos con `desconocido` → rangos P_min–P_max; **independiente** de la categoría y del modelo | `docs/02` §9.1–§9.4 (demostración analítica); [G] §5.1 (inspiración de factores) | `src/priorizacion.py` (`calcular_prioridad`, `presentar`, `clave_orden`) | `test_priorizacion.py` T1–T9 + 7 tests de comportamiento | Tests pasan; demostración §9.4 | **Implementado + probado** |
| A-9 | OE — interfaz interactiva funcional (deployment) | Aplicación web React + TypeScript sobre API FastAPI con persistencia PostgreSQL: recepción → ingreso por unidad/lote (TXT/JSON) → bandeja ordenada + detalle completo → historial de fichas persistidas → revisión humana (observaciones + relaciones R1–R6). Consola Streamlit relegada a investigación | FastAPI/uvicorn, React 19 + Vite, Docker docs | `frontend/`, `src/api_app.py`, `Dockerfile.api`, `docker-compose.api.yml` | `test_api_fichas.py`, `test_api_seguridad.py` (22), `frontend/tests/run.cjs` (11/11), `test_docker_compose.py` | Contenedor `cibertriaje-api` **healthy**, `curl /salud → db:true`; E2E real R1→R2→R3 persistido en `cibertriaje_test_lotes` (02/12); 14 capturas `docs/evidencia_ficha/react_2026-12/` (03/12) | **Implementado + probado** |
| A-10 | OE — presupuesto financiero y matriz de riesgos | `docs/08` preparado: cronograma con evidencia, matriz de riesgos, infra/herramientas/costos verificables | Anteproyecto Fase 5 | `docs/08_gestion_fase5.md` | — | Datos económicos marcados `⚠ pendiente Magalí` (no inventados) | **Preparado** — cifras pendientes de confirmación |

## B. Alcance y exclusiones del prototipo

| # | Exclusión (anteproyecto «NO incluye») | Cómo se garantiza | Estado |
|---|---|---|---|
| B-1 | Forense digital / cadena de custodia / evidencia | Ningún componente la implementa | **Por construcción** |
| B-2 | Atribución de atacantes (actores de amenaza) | La firma usa `actor` como rol funcional genérico (`tercero`, `victima`…), nunca identificación de actores reales | **Por construcción** |
| B-3 | Monitoreo en tiempo real, packet sniffing, escaneo | Ningún componente | **Por construcción** |
| B-4 | Integración con SIEM/firewalls/infra real | Persistencia local SQLite/PG de laboratorio; dashboard local | **Por construcción** |
| B-5 | Respuesta automática/remediación/bloqueos | La ficha es solo orientación; no hay acciones sobre sistemas | **Por construcción** |
| B-6 | Detección de amenazas desconocidas / zero-day | Clasificador supervisado limitado a las categorías aprendidas; R6 existe como categoría pero no detecta «lo desconocido» | **Declarado** (`docs/02` §2; limitación del diseño) |
| B-7 | PLN universal / fluidez garantizada en español | Modelo acotado al dataset; limitación declarada (`docs/04` §5.2) | **Declarado** |
| B-8 | Sustituir al analista humano | `estado_revision` = «pendiente de revisión humana» en toda ficha; la app lo muestra como requisito de validación | **Implementado** (ficha); flujo completo de revisión **pendiente** (P14 de `docs/02` §11) |
| B-9 | Software comercial, alta disponibilidad, Big Data | Prototipo local académico | **Por construcción** |

## C. Fuentes y preparación de datos

| # | Requisito / aspecto | Decisión | Fundamento / fuente | Componente / artefacto | Prueba / evidencia | Estado |
|---|---|---|---|---|---|---|
| C-1 | Datos públicos: open-malsec (MIT, Hugging Face) | Descarga con revisión fijada y SHA-256 (`data/README.md`); representación canónica aprobada 22/11/2026 | Anteproyecto «Estrategia de datos»; `docs/01` §2.4 | `data/raw/` + `data/processed/` | Inventario y equivalencias en `docs/01` §2 | **Documentado + verificado** |
| C-2 | Limpieza y preparación ETL | Ver fila A-3 | — | — | — | **Implementado + probado** |
| C-3 | Eliminación de duplicados | Upsert por `(archivo, clave_registro)` idempotente + dedup exacto normalizado en lote sintético | `docs/04` §6.6 | `persistencia_etl._upsert_registro`; `validaciones_lote` | `test_persistencia_etl` (recarga idempotente); `test_validaciones_lote` | **Implementado + probado** |
| C-4 | VCDB | **Sin rol** en evaluación ni datos (revocado 28/11/2026); solo antecedente exploratorio | `docs/01` §6/§8.1 | — | `docs/01` §6 | **Resuelto (revocado)** |
| C-5 | Evaluación separada pública/sintética | OM `cierta` = conjunto «datos públicos» con alcance limitado declarado (4 clases tras reclasificación pendiente de `resource_exhaustion`) | `docs/04` §5.2; anteproyecto p. 5 | `data/processed/om_evaluacion_elegibles_v1.csv` (SHA `39e537ec…cd0f47`, 343 reg/91 grupos) | Recálculo de similitudes `om_auditoria_similitud_v2.csv` (0 cross ≥0,8) | **Documentado**; evaluación **ejecutada** (30/11): macro-F1 OM **0,1391** sobre 4 clases presentes (IC95 [0,085;0,198]) — informe separado `informe_evaluacion_om_v2.md`, nunca promediado con el test interno |

## D. Generación de reportes sintéticos — **ejecutada** (lotes cerrados; ver bitácora)

| # | Requisito / aspecto | Decisión | Fundamento / fuente | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|---|---|
| D-1 | Reportes sintéticos en español «generados mediante inteligencia artificial» (AP p. 5) | **G5 resuelto 28/11/2026:** Claude Pro (interactivo) como generador; contrato reproducible en `docs/07`; respaldo art. 10 Reglamento | `docs/07`; `docs/04` §6 ítem 2; Art. 10 Reglamento (cita literal pendiente) | `src/generador_sinteticos.py` (`redactar_texto`, `main` → `NotImplementedError`) | Tests verifican el bloqueo del esqueleto; lotes cerrados con `validacion_lote_*_final` | **Documentado + contrato fijado**; generación **ejecutada** con procedencia por lote declarada en cada bloque `generacion`: **L1** (pre-protocolo) consolidado por Devin CLI — 448 registros preexistentes de `claude-opus-5-5` + 149 nuevos `swe-2-high`; **L2–L4.02** generados por **Claude Code (CLI) `claude-opus-5-5`** — desviación de la herramienta decidida en G5 («Claude Pro» interactivo), declarada en cada lote, con generador≠validador conservado (validación por Devin); **L5.01** generado y validado por **Devin CLI (swe-2-high)** — concentración de roles: **sin validación independiente**, pendiente de ratificación de Magalí; el `config_generacion` por registro conserva metadatos obsoletos del plan («Claude Pro», modelo placeholder — errata documentada, artefacto congelado). `redactar_texto`/`main` permanecen bloqueados: la generación fue externa a ese código, per `docs/07` |
| D-2 | Valores admitidos por campo y categoría (AP p. 5) | Matriz de plausibilidad compartida (atributos idénticos por clase; `vector` multivaluado por categoría; `ROLES_POR_CATEGORIA` de G6) | Kaufman et al. 2012 (fuga); `docs/04` §2.1–2.2 | `src/generador_sinteticos.py` (`ATRIBUTOS_COMPARTIDOS`, `VECTOR_POR_CATEGORIA`, `ROLES_POR_CATEGORIA`) | `test_generador_sinteticos`, `test_matriz_escenarios` | **Implementado + probado**; matriz **aprobada 28/11/2026** (G3-plaus. resuelto); verificación experimental de fuga (`docs/04` §6.5) **ejecutada** sobre `pool_sel` v3 (`atajo_6_5_v3.json`: solo-longitud 0,0703 / solo-campos 0,1317, ambas < azar ~0,167 — sin alerta) |
| D-3 | Distribución 25/20/20/15/10/10, ninguna clase <10 % | G4 aprobada: B=300 escenarios → 75/60/60/45/30/30 | Anteproyecto p. 5 (verificado); `docs/04` §3.1–3.2 | `generador_sinteticos.planificar_lote` | Smoke verificado 28/11: reparto exacto, 300 firmas únicas | **Aprobado + verificado** (estructura); textos generados en los lotes cerrados |
| D-4 | Firma de hechos única + roles actor×mecanismo | G6 aprobada: `roles` = conjunto de pares `(actor, mecanismo)` con combinaciones válidas por categoría | `docs/04` §1.1; Hovy & Lavid 2010 | `generador_sinteticos.Firma`/`Escenario`/`Registro` | `test_generador_sinteticos`, `test_matriz_escenarios` | **Implementado + probado** |
| D-5 | Reportes ambiguos/incompletos previstos | Umbral observable R6↔pendiente: **P-A aprobada 28/11/2026** (indicio por acción de tercero exige descripción observable concreta) | `docs/02` §12 P-A; `docs/02` §4/§5.3 | — | — | **Aprobado**; aplicada en la generación de los lotes (campo `ambiguo` por registro, contrato `docs/07`) |
| D-6 | Revisión manual de una muestra (AP p. 5) | P-E aprobada: n=30, 5 escenarios/categoría, unidad `escenario_id`, un registro por escenario, control exploratorio sin cotas por clase | `docs/02` §12 P-E; Hanley & Lippman-Hand 1983 (por estrato) | Sorteo con `random.Random(semilla)` (funciones del generador) | Muestras sorteadas y revisadas internamente en L1 (retrospectiva), L2, L3, L4.01, L4.02 (`muestra_pe_*.json` / `pe_magali`, 28–30/30 ok); **L5.01: muestra sorteada y hoja ciega preparada** (`muestra_pe_l5_01.json` + `pe_magali/`, 30 ítems — revisión interna NO independiente: mismo agente que generó); **reanotación ciega humana pendiente** en todos los lotes (no bloqueante) | **Aprobado**; revisión interna ejecutada (L1–L4.02); hojas ciegas preparadas en los 6 lotes; reanotación humana pendiente |

## E. Validación de datos y escenarios

| # | Requisito | Decisión | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|---|
| E-1 | Reglas automáticas de validación | `validar_lote`: firma única, coherencia variantes (P-D), dedup exacto, ids opacos, marcadores `.invalid`, anti-delación como advertencia | `src/validaciones_lote.py` | `test_validaciones_lote.py` (20) | **Implementado + probado** |
| E-2 | Cobertura de escenarios límite | 33 escenarios de `docs/02` §7 cubiertos por la matriz (verificación exhaustiva §2.2) | `docs/04` §2.2 | Documentado | **Documentado** |
| E-3 | Fusión por similitud antes de particionar | Umbral `u` fijado inspeccionando el conjunto generado: **0,70** (E2 resuelta 30/11/2026) | `docs/04` §1.1 | `models/baseline_v2/e2_grupos.json` (v2: 3 componentes fusionados, 6 escenarios); `models/baseline_v3/e2_grupos_v3.json` (v3, con L5.01) | **Resuelto (E2)** |
| E-4 | Pruebas de atajo anti-fuga (longitud, campos de diseño) | Ejecutadas en baseline_v3 sobre `pool_sel` (`models/baseline_v3/atajo_6_5_v3.json`): macro-F1 OOF solo-longitud 0,0703 y solo-campos 0,1317 — ambas por debajo del azar (≈0,167); sin atajo explotable; distribución de longitud por clase homogénea | `docs/04` §6.5 | — | **Ejecutado** |
| E-5 | Anti-reetiquetado dentro de `escenario_id` | **P-D aprobada 28/11/2026:** descartar/regenerar o escenario nuevo; categoría por construcción auditada por muestra P-E (sin regla aplicada registro por registro) | `docs/02` §12 P-D; `validaciones_lote` (estructura, no semántica) | `test_validaciones_lote.py`; `muestra_pe_*.json`/`pe_magali` (6 lotes) | **Aprobado**; muestras P-E revisadas internamente (L1–L4.02); L5.01 con muestra sorteada y hoja ciega preparada (sin revisión interna independiente); reanotación ciega humana pendiente |

## F. Partición agrupada (anti-fuga)

| # | Requisito | Decisión | Fundamento / fuente | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|---|---|
| F-1 | Evaluación agrupada para evitar fuga | `grupo_particion` opaco; grupos completos a `pool_sel`/`val_sub`/`test` (180/60/60, G4); solapamiento cero verificado | Roberts et al. 2017; Kaufman et al. 2012; `docs/04` §1.2–1.3, §3.3 | `src/particion_agrupada.py` (`particionar_grupos`, `verificar_sin_solape`, `asignar_particion`) | `test_particion_agrupada.py` (11) | **Implementado + probado**; particiones del estudio en `models/baseline_v2/particion.json` (v2, 1.897 grupos, solape cero) y `models/baseline_v3/particion_v3.json` (v3, con L5.01, solape cero) |
| F-2 | CV agrupada para selección | `StratifiedGroupKFold` + `clone` por pliegue → OOF | sklearn docs; Varma & Simon 2006 (sesgo de selección) | `clasificacion.evaluar_oof` | `test_clasificacion.py` | **Implementado + probado** |

## G. Clasificadores

| # | Requisito | Decisión | Fundamento / fuente | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|---|---|
| G-1 | ≥2 algoritmos a comparar | **MultinomialNB** + **LinearSVC** (`CONSTRUCTORES`); LR fuera de la comparación principal (tercer candidato posible de E6) | Anteproyecto Fase 3; McCallum & Nigam 1998; sklearn docs | `clasificacion.pipeline_nb`, `pipeline_svm` | `test_clasificacion.py`; `models/baseline_v2/oof_metricas.json` (v2), `models/baseline_v3/oof_metricas_v3.json` (v3) | **Implementado + probado**; comparación **ejecutada** (E6 resuelta): `svm_lineal` seleccionado — v2: OOF 0,9251 vs NB 0,5699; v3: OOF 0,9245 vs NB 0,5890 |
| G-2 | Calibración de probabilidad | D-9 ratificada 30/11/2026: `CalibratedClassifierCV(sigmoid)` con TF-IDF dentro del calibrador, adoptada por mejor Brier OOF | Niculescu-Mizil & Caruana 2005; Varma & Simon 2006 | `models/baseline_v3/modelo_svm_lineal_cal_v3.joblib` (operativo); `models/baseline_v2/modelo_svm_lineal_cal.joblib` (histórico); `src/inferencia.py` | artefacto `test_metadata_routing.py` (4) verifica propagación de `groups`; `test_inferencia.py` (12, incl. guard de versión y anti-fallback) | **Resuelto (D-9)** |
| G-3 | Umbral de derivación τ\* | D-1 resuelta 30/11/2026: τ\* = max{τ: cobertura ≥ c\*}; `c* = 0,80` **aprobado** (E1) | El-Yaniv & Wiener 2010 | `models/baseline_v3/tau_estrella_v3.json` (operativo); `models/baseline_v2/tau_estrella.json` (histórico); `src/inferencia.py` | Operativo (v3): τ\*=0,7454 en `val_sub` (IC95 [0,712;0,773]); histórico v2: τ\*=0,7787 (IC95 [0,742;0,813]); `test_inferencia.py` | **Resuelto (D-1/E1)** — abstención integrada con τ\* v3 |

## H. Métricas y evaluación

| # | Requisito (AP Fase 3 / p. 7) | Decisión | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|---|
| H-1 | Precision, Recall, F1, soporte por clase | `metricas_por_clase` (precision/recall/F1/soporte + macro-F1 + accuracy + confusión); macro-F1 OOF como métrica principal de selección | `clasificacion.metricas_por_clase` | `test_clasificacion.py`; `models/baseline_v2/test_metricas.json` (v2); `models/baseline_v3/test_metricas_v3.json` + `cobertura_v3.json` (v3) | **Implementado + probado**; valores v2 — macro-F1 0,9489 / acc 0,9526; valores **v3** (test único, n=880): `pipe` sin calibrar — macro-F1 **0,9615** / acc **0,9602**; `pipe_cal_f` operativo — cobertura **0,8386**, acc aceptados **0,9851**, 142 abstenciones; macro-F1 del calibrado no disponible en artefactos |
| H-2 | Informe comparativo de modelos | Candidatos con macro-F1 OOF + varianza entre pliegues; sin afirmar superioridad | `docs/04` §4.3, §5.3 | `notebooks/04_evaluacion_modelos/informe_evaluacion_baseline_v2.md`, `informe_metricas_baseline_v2.md`, `informe_evaluacion_baseline_v3.md` | **Ejecutado**: comparación NB vs LinearSVC documentada en v2 y replicada en v3 (`informe_evaluacion_baseline_v3.md` — métricas por estimador: `pipe` sin calibrar macro-F1 0,9615 / `pipe_cal_f` operativo cobertura 0,8386, acc aceptados 0,9851; macro-F1 del calibrado no registrada) |
| H-3 | IC por bootstrap de grupos | Diseñado (`docs/04` §5.3) y ejecutado en la evaluación (B=1000, unidad escenario) | `docs/04` §5.3 | `models/baseline_v3/tau_estrella_v3.json` (v3: IC95 τ\* [0,712;0,773]); `models/baseline_v2/tau_estrella.json` (v2: IC95 τ\* [0,742;0,813]); IC95 macro-F1 OM [0,085;0,198] en `informe_evaluacion_om_v2.md` | **Ejecutado** |
| H-4 | Evaluación OM separada, nunca promediada | `docs/04` §5; elegibles congelados (E8) | `data/processed/om_evaluacion_elegibles_v1.csv` | `notebooks/04_evaluacion_modelos/informe_evaluacion_om_v2.md` | **Documentado**; evaluación **ejecutada** (30/11, **sobre baseline_v2**): macro-F1 0,1391 sobre 4 clases — informe separado del test interno; **no es evaluación externa de v3** — la evaluación OM de v3 continúa pendiente |

## I. Priorización y revisión humana

| # | Requisito | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|
| I-1 | Mecanismo de prioridad documentado | `docs/02` §9 + `src/priorizacion.py` | T1–T9 ejecutadas (`test_priorizacion.py`) | **Implementado + probado** |
| I-2 | Ficha técnica (id, categoría, prioridad, campos, fecha, estado) + categorías relacionadas, taxonomía de phishing por dimensiones (`docs/09` — 10 dimensiones con `recurso` y estado `orientativo`), indicadores e indicios, y aportación del analista | `src/triaje.py` + `src/relaciones.py` | `test_triaje.py`, `test_relaciones.py` (57) | **Implementado + probado** |
| I-3 | Cola ordenada para atención | `ordenar_fichas` / `clave_orden` (P_max → P_min → fecha → id) | `test_triaje.py`, `test_priorizacion.py` (T9) | **Implementado + probado** |
| I-4 | Revisión humana obligatoria | `estado_revision` en ficha + avisos + **observaciones del analista y relaciones R1–R6 persistidas** vía `PATCH /fichas/{id}/revision` (relación duplicada → no se agrega, 200) | `test_api_fichas.py`, `frontend/tests/run.cjs` (RG-1), E2E en `cibertriaje_test_lotes` | **Implementado parcialmente** — persistencia y marcado operativos; valores del flujo completo de estados **pendientes** (`docs/02` §11 P14) |
| I-5 | Ajuste de prioridad por tipo de organización sin reentrenar | `activo_critico` por listas sectoriales de configuración externa | `docs/02` §9.1 | **Diseñado**; contenido de listas **pendiente (E7/T7b)** |

## J. Persistencia, interfaz y límites del prototipo

| # | Aspecto | Decisión | Componente | Prueba / evidencia | Estado |
|---|---|---|---|---|---|
| J-1 | Persistencia ETL | SQLite (`data/processed/cibertriaje.sqlite`) + PostgreSQL opcional (`--postgres`) | `persistencia_etl.py` | 46 tests ETL + 11 PG (base aislada) | **Implementado + probado** |
| J-2 | Interfaz operativa | React 19 + Vite (`frontend/`, build en `web/`): recepción, carga múltiple, bandeja + filtros/búsqueda, historial, ficha + revisión humana, modal de conexión con token | `frontend/` | `frontend/tests/run.cjs` (11/11); 14 capturas `react_2026-12/` | **Implementado + probado** |
| J-3 | Contenedorización | `Dockerfile.api` + `docker-compose.api.yml` (api + postgres, healthcheck `/salud`); `Dockerfile.dashboard` conservado para la consola de investigación | `docker-compose*.yml` | `test_docker_compose.py` + `curl /salud` en vivo | **Implementado + probado** |
| J-4 | Límites declarados | **Persistencia resuelta:** fichas/lotes en PostgreSQL + revisión humana persistida. Vigentes: token compartido sin usuarios/roles; entorno local; sin paginación; sin stack/artefactos el clasificador degrada a `pendiente_clasificador` | `docs/05` §2.7, `src/api_app.py`, README | Documentado + tests de seguridad | **Resuelto en parte; resto declarado** |

## K. Gestión y cierre (Fase 5 del anteproyecto)

| # | Requisito | Estado |
|---|---|---|
| K-1 | Presupuesto financiero general | **Preparado** (`docs/08` §3) — OSS $0 + cloud $0; tarifas de servicios IA `⚠ pendiente Magalí` |
| K-2 | Costos de infraestructura/nube | **Resuelto**: $0 — todo el runtime es local/Docker (`docs/08` §3.2) |
| K-3 | Horas-hombre invertidas | **Pendiente de Magalí** — plantilla + evidencia datada en `docs/08` §3.4 (no se estiman) |
| K-4 | Matriz de riesgos + portfolio | **Preparado** (`docs/08` §2: 5 riesgos AP + 9 detectados + residuales); recursos visuales del portfolio `⚠ pendiente Magalí` |

---

## Estados de bloqueo explícitos (resumen)

| Bloqueo | Estado real | Quién resuelve |
|---|---|---|
| **G1** — congelar `docs/02` v1.1 + SHA | **RESUELTO 28/11/2026**: P-A…P-E aprobadas; `docs/02` congelado `v1.1`, SHA-256 `8c37effd…bc4fe32` (completo en bitácora) | Ya otorgada |
| **G3** (plausibilidad, `docs/04` §2.1–2.2) | **Aprobada 28/11/2026** (atributos, ponderaciones, `vector` por categoría, `usuarios_afectados`↔`alcance`, R6 sin restricción; controles negativos R0/pendiente excluidos; verificación §6.5 ejecutada en v3 — `atajo_6_5_v3.json`, sin alerta) | Ya otorgada |
| **G3** (trazabilidad, este documento) | **Construido y verificable** — satisface el entregable de esta fase | — |
| **G5** — herramienta generativa + Art. 10 | **RESUELTO 28/11/2026**: Claude Pro (interactivo) + contrato `docs/07`; art. 10 como respaldo (sin consulta obligatoria); pendientes operativos `docs/07` §10. **Ejecución real por lote:** L2–L4.02 por Claude Code (CLI) `claude-opus-5-5` (≠ Claude Pro decidido — desviación de herramienta declarada por lote; generador≠validador conservado); L5.01 por Devin CLI `swe-2-high` (generador = validador, sin independencia); L1 mixta pre-protocolo — pendiente de ratificación (ver fila D-1) | Ya otorgada |
| **E2** — umbral `u` | **RESUELTO 30/11/2026**: `u`=0,70 autorizado y aplicado antes del split (3 componentes fusionados, 6 escenarios; `e2_grupos.json`) | Ya otorgada |
| **E6** — selección NB vs LinearSVC | **RESUELTO 30/11/2026** (histórico v2): `svm_lineal` seleccionado (macro-F1 OOF 0,9251 vs NB 0,5699); evaluado en test (macro-F1 0,9489). Replicado en v3: OOF 0,9245 vs NB 0,5890; test v3 único — `pipe` sin calibrar macro-F1 0,9615 / `pipe_cal_f` operativo cobertura 0,8386, acc aceptados 0,9851 | Ya otorgada |
| **E1** — `c*` (propuesta 0,80) | **RESUELTO 30/11/2026**: `c*`=0,80 aprobado; τ\*=0,7787 en `val_sub` v2 (IC95 [0,742;0,813]) — histórico; **operativo v3: τ\*=0,7454** (IC95 [0,712;0,773]); abstención integrada en `inferencia` | Ya otorgada |
| **D-9** — calibración | **RESUELTO 30/11/2026**: `sigmoid` ratificado por mejor Brier OOF en `pool_sel` (`modelo_svm_lineal_cal.joblib` v2 — histórico; artefacto operativo `modelo_svm_lineal_cal_v3.joblib`) | Ya otorgada |
| **E5** — reclasificación `resource_exhaustion` | **Pendiente de confirmación** (propuesta aplicada en la lista E8: 343 elegibles / 4 clases) | Magalí confirma |
| **P-A, P-D** (`docs/02` §12) | **Aprobadas 28/11/2026** (incluidas en el congelado `v1.1`) | Ya otorgada |
| **P14 / E7** — `estado_revision` y listas de activos críticos | **Pendientes de definición** | Magalí + Devin |
| **Fase 5** — presupuesto y riesgos | **Preparado** (`docs/08`) — horas, tarifas IA, canal del bundle y ratificaciones de procedencia pendientes de Magalí | Magalí completa cifras/ratificaciones |
