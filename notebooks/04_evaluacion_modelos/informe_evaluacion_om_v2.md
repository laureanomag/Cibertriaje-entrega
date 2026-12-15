# Cibertriaje — Evaluación externa del baseline v2 sobre Open-MalSec `cierta`

Fecha: 05/12/2026 · Operador: Devin · Protocolo: `docs/04` §5.1–5.3 (D-7, E4, E5, E8)
Modelo: `models/baseline_v2/` (TF-IDF char_wb 3–5 + LinearSVC + calibración sigmoid + τ*=0,7787)
Script reproducible: `notebooks/04_evaluacion_modelos/evaluar_om_v2.py`
Artefacto: `models/evaluacion_om_v2/evaluacion_om.json`

> **Informe separado** (§5.3): estos resultados describen la evaluación sobre datos
> públicos equivalenciados y **nunca se promedian** con la evaluación sintética.
> No se afirma superioridad ni desempeño real (limitación C5).

---

## 1. Inspección de `docs/04 §5.1` — qué exige el protocolo

| Requisito | Fuente | Cumplimiento |
|---|---|---|
| Población: Open-MalSec `cierta`, informe separado | §5.1 | ✔ lista elegible congelada |
| Elegibilidad: lista por `registro_id` 28/11/2026 | §5.2 / E8 | ✔ `om_evaluacion_elegibles_v1.csv` |
| Representación canónica aprobada 22/11/2026 | §5.2 | ✔ `texto_canonico` (`src/extraccion_openmalsec.py`) |
| OM **solo se transforma**: vectorizador y modelo ajustados solo en sintético | §5.2 | ✔ modelos `baseline_v2` cargados sin reentrenar |
| Agrupación bootstrap: `(subconjunto, record_family)`, fallback por registro | §5.2/§5.3 | ✔ columna `grupo` de la lista |
| Métricas: matriz, P/R/F1 por clase, macro-F1 (4 clases presentes), weighted-F1, cobertura y derivaciones bajo τ* | §5.3 | ✔ todas computadas |
| IC por bootstrap de grupos | §5.3 | ✔ B=1000, semilla 20261204 |
| Prohibido ajustar τ ni `c*` con test ni con OM | §4.3 | ✔ τ* fijo (0,7787), OM no usado para decisión alguna |

**Conjunto evaluado:** 343 registros / 4 clases presentes (R1 50 · R2 55 · R3 85 · R4 153; R5 y R6 inexistentes en OM elegible) / 91 grupos / 12 subconjuntos. SHA-256 de la lista: `39e537ec…cd0f47` (verificado). Revisión OM: `df041836…` (data/raw/open-malsec).

**Advertencia de elegibilidad (pendiente):** la lista aplica la reclasificación propuesta de `resource_exhaustion` → incierta (E5), **pendiente de confirmación de la autora**. Si se rechaza, el conjunto sería 348 registros / 5 clases (IN/R5: 5 registros, 1 grupo) — variante documentada, no ejecutada.

## 2. Viabilidad

Viable y autorizada por el protocolo: fuente real, documentada, descargada en revisión fijada, transformación aprobada, lista congelada. Los textos son **plantillas en inglés (~20 palabras) con etiqueta derivada de equivalencias de tipo** — no incidentes reales argentinos. La evaluación describe **separabilidad de tipos equivalenciados bajo la representación canónica**, no desempeño en producción (C5).

## 3. Resultados (modelo v2 aplicado sin reentrenar)

### 3.1 Clasificación

| Métrica | Valor |
|---|---|
| accuracy | 0,2157 |
| **macro-F1 (4 clases presentes) — principal** | **0,1391** · IC95 [0,085 ; 0,198] (bootstrap de grupos, B=1000) |
| macro-precision / macro-recall | 0,169 / 0,128 |
| weighted-F1 | 0,230 |
| MCC | 0,017 (≈ azar) |

### 3.2 Por clase (solo clases presentes; macro-F1 definido sobre ellas)

| Clase | n | Precision | Recall | F1 |
|---|---|---|---|---|
| R1 Malware y ransomware | 50 | 0,000 | 0,000 | 0,000 |
| R2 Accesos no autorizados | 55 | — (0 predichos) | 0,000 | 0,000 |
| R3 Fraude y estafa en línea | 85 | 0,192 | 0,059 | 0,090 |
| R4 Phishing | 153 | 0,483 | 0,451 | 0,466 |

**Confusiones dominantes** (269 errores de 343): R4→R5 (67), R3→R5 (45), R1→R5 (36), R3→R4 (35), R2→R4 (30), R2→R5 (25). R5 — clase sin ejemplos OM — es la predicción más frecuente: bajo desplazamiento de dominio el modelo emigra masa hacia la clase «anómala». R5/R6 aparecen solo como predichas, nunca como reales.

### 3.3 Clasificación selectiva (τ*=0,7787 fijo)

| Métrica | Valor |
|---|---|
| Cobertura | **0,0758** (26 aceptados / 317 abstenciones — 92,4 % derivado) |
| Accuracy aceptados | 0,5385 · **riesgo selectivo 0,4615** |
| Accuracy abstenciones | 0,2208 |
| Abstención por clase | R1 100 % · R2 100 % · R3 92,9 % · R4 86,9 % |

El mecanismo selectivo **detecta el desplazamiento de dominio** (abstiene masivamente donde la confianza es baja), pero no lo anula: los 26 aceptados conservan riesgo 0,46 — el umbral τ* calibrado sobre sintético ES no es transferible en cobertura a OM.

## 4. Interpretación

1. **Contraste de optimismo confirmado y extremo:** sintético test macro-F1 0,9489 → OM 0,1391 (IC95 [0,085;0,198]). La brecha no es degradación moderada: el clasificador **no separa los tipos equivalenciados OM** bajo la representación canónica.
2. **Causa estructural, no de umbral:** el vocabulario controlado español de la firma (D-5) y las plantillas inglesas OM comparten poquísimos n-gramas char_wb 3–5; el vectorizador proyecta OM a una región casi vacía del espacio de rasgos y el SVM asigna por geometría residual (predominio de R5/R4). Es el fallo esperado de un modelo monolingüe de vocabulario cerrado ante OOD interlingüístico — coherente con la literatura de fuga/validez externa (Kaufman et al. 2012; Roberts et al. 2017): el alto desempeño sintético mide ajuste al generador, no generalización.
3. **La abstención funciona como detector de OOD** (92,4 % derivado a humano — comportamiento deseable del triaje real), pero τ* no garantiza cobertura objetivo fuera de dominio.
4. **Qué NO puede concluirse:** nada sobre R5/R6 (sin ejemplos reales); nada sobre incidentes reales argentinos (OM no los es); ninguna comparación de modelos (OM no se usó para seleccionar).

## 5. Limitaciones declaradas

- **C5 del protocolo:** inglés, plantillas, etiqueta derivada, 4/6 clases. El resultado caracteriza la separabilidad de tipos equivalenciados, no el sistema desplegado.
- **Doble naturaleza del desplazamiento:** idioma + vocabulario controlado + plantillas ~20 palabras — no es posible descomponer cuánto del colapso se debe a cada factor con los datos disponibles.
- **Elegibilidad pendiente:** `resource_exhaustion`→incierta sin confirmar (E5); si se rechaza, existe la variante 348/5 clases.
- **Etiqueta derivada:** las equivalencias OM→categoría son una operacionalización aprobada (docs/01 §8.1), no etiquetas verificadas por expertos.
- **Versión sklearn:** el unpickle en env base (1.9.0) produjo métricas idénticas a `cibertriaje` (1.9.1) — sin sensibilidad de versión observada; ejecución canónica en `cibertriaje`.
- **OM no alimenta decisiones:** ni τ*, ni calibración, ni selección se modificaron con estos datos (§4.3).

## 6. Tabla de decisiones

| Decisión | Fundamento | Evidencia | Estado |
|---|---|---|---|
| Evaluar solo elegible congelado (343/4 clases) | §5.2/E8 | sha256 verificado | Resuelta (con pendiente E5) |
| `texto_canonico` como entrada | §5.2 (aprobada 22/11) | 343/343 textos no vacíos | Resuelta |
| Modelo v2 sin reentrenar; τ* fijo | §4.3/§5.2 | joblib baseline_v2 | Resuelta |
| macro-F1 sobre 4 clases presentes | §5.2/D-6 | R5/R6 ausentes en y_real | Resuelta |
| IC por bootstrap de grupos `(subconjunto, record_family)` | §5.3; Roberts et al. 2017 | 91 grupos, B=1000 | Resuelta |
| Interpretar resultado como separabilidad equivalenciada, no desempeño real | C5/§5.2 | — | Resuelta |

## 7. Reproducibilidad e integridad

- Comando: `conda run -n cibertriaje --no-capture-output python notebooks/04_evaluacion_modelos/evaluar_om_v2.py`
- Entradas: `data/processed/om_evaluacion_elegibles_v1.csv` (sha256 `39e537ec…cd0f47`), `data/raw/open-malsec/df041836…/`, `models/baseline_v2/*.joblib`, `tau_estrella.json`.
- Salida: `models/evaluacion_om_v2/evaluacion_om.json` (métricas, matriz, selectiva, IC, errores con texto truncado, versiones).
- Intocables verificados: lotes L1–L4.02, docs/02, anteproyecto, partición y artefactos baseline_v1/v2, test nunca releído.

## 8. Bibliografía (verificada en sesiones previas; aplica a este informe)

- Kaufman, S., Rosset, S., Perlich, C. y Stitelman, O. (2012). Leakage in data mining. *ACM TKDD* 6(4):15. doi:10.1145/2382577.2382579 — validez externa / fuga.
- Roberts, D. R. et al. (2017). *Ecography* 40(8):913–929. doi:10.1111/ecog.02881 — bootstrap/evaluación respetando estructura de grupos.
- El-Yaniv, R. y Wiener, Y. (2010). *JMLR* 11:1605–1641 — cobertura y riesgo selectivo.
- Sokolova, M. y Lapalme, G. (2009). *Information Processing & Management* 45(4):427–437. doi:10.1016/j.ipm.2009.03.002 — macro/micro/weighted.
- FIRST Metrics SIG (2026). *Metrics for the CSIRT Services Framework* v1.1, §6.2.1 — la métrica de proceso «error rate of incident triage» requiere revisión de experto; la evaluación OM mide separabilidad del clasificador, no el proceso humano.
- docs/04 §5.1–5.3, D-6/D-7, E4/E5/E8; docs/01 §2.4/§8.1 (equivalencias OM).
