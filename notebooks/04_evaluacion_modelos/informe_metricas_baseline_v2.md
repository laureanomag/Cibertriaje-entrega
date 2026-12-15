# Justificación y selección metodológica de métricas — baseline v2

**Proyecto:** Cibertriaje (TFI) · **Fecha:** 30/11/2026
**Pregunta:** *¿Por qué este conjunto de métricas es adecuado para
evaluar Cibertriaje y cuáles son las métricas principales para
determinar su desempeño?*
**Datos:** predicciones y `p̂` ya existentes de `models/baseline_v2/`
(test = 781 registros, 380 escenarios). Sin reentrenar ni decidir
nada con test. Cómputo: `models/metricas_baseline_v2/metricas_completas.json`.

---

## 1. Tres planos de evaluación distintos

El sistema tiene **tres funciones separadas** que no deben medirse
con la misma vara (ni mezclarse, docs/04 §3.3):

| Plano | Qué evalúa | Métricas propias |
|---|---|---|
| **Clasificación** | asignar R1–R6 a cada reporte | P/R/F1 por clase, medias, matriz, MCC, accuracy |
| **Abstención** | derivar a revisión humana los casos dudosos (`p̂ < τ*`) | cobertura, riesgo selectivo, abstenciones por clase, curva RC |
| **Priorización** | orden de atención por impacto/urgencia | regla de `docs/02` §9 sobre campos del reporte — **etapa futura, no evaluable aquí** |

Confundirlos es un error: `p̂`/τ* miden **confianza del clasificador**,
no prioridad del incidente (docs/04 §3.3 lo prohíbe expresamente).
FIRST §6.2.1 (ver §5) mide la **función de triaje del CSIRT como
proceso** — tampoco coincide con el plano del clasificador.

## 2. Análisis por métrica

Notación: matriz de confusión `C[i,j]` (real i → predicha j);
`tp_c = C[c,c]`, `fn_c = Σ_{j≠c} C[c,j]`, `fp_c = Σ_{i≠c} C[i,c]`,
`n_c = Σ_j C[c,j]` (soporte), `N = Σ n_c`.

### 2.1 Precision por clase — `P_c = tp_c/(tp_c + fp_c)`
Cuánto de lo que el sistema *afirma* como c es correcto. Mide el
costo de **falsos positivos**: un reporte derivado como phishing (R4)
que no lo era desperdicia análisis y puede malorientar el manual de
respuesta. Ventaja: interpretable por categoría. Limitación: ignora
lo que se escapa (FN). En Cibertriaje: R4 tiene la P más baja (0,910)
→ la clase "absorbente" genera el grueso de FP.
*Sokolova & Lapalme 2009; Grandini et al. 2020.*

### 2.2 Recall por clase — `R_c = tp_c/(tp_c + fn_c)`
Cuánto de lo que realmente es c el sistema detecta. Mide el costo de
**falsos negativos**: un malware (R1) reportado como indeterminado o
fraude es el fallo más costoso en triaje de seguridad (incidente real
mal encaminado). Limitación: ignora FP. **Es la métrica más
operacionalmente crítica por clase** — la pregunta de triaje es
"¿detectamos los casos de cada tipo?". R6=0,795 es el punto débil.
*Sokolova & Lapalme 2009; FIRST §6.2.1 (la "error rate" operativa
descompone en FP+FN por categoría).*

### 2.3 F1 por clase — `F1_c = 2·P_c·R_c/(P_c + R_c)`
Media armónica P-R: castiga el peor de los dos (armónica < aritmética
cuando difieren). Resume el equilibrio de una clase; no dice *cuál*
de los dos falla → debe leerse junto a P y R. *van Rijsbergen 1979;
Sokolova & Lapalme 2009.*

### 2.4 Macro-precision — `P_macro = (1/K)·Σ P_c`
**2.5 Macro-recall — `R_macro = (1/K)·Σ R_c`**
Media no ponderada: cada clase pesa igual. `R_macro` es idéntico a
**balanced accuracy** (verificado: 0,9421 ambos). Detecta si el
clasificador "abandona" clases minoritarias: con R4 25 % del test, la
media ponderada puede lucir bien aunque R6 (9 %) falle — macro no lo
permite. Limitación: trata igual un fallo en clase grande que en
pequeña. **Es la métrica que el proyecto ya adoptó como criterio de
selección** (macro-F1 OOF, docs/04 §7).
*Sokolova & Lapalme 2009 (invarianza de medias); Brodersen et al.
2010 (balanced accuracy; ver §5).*

### 2.6 Macro-F1 — `(1/K)·Σ F1_c`
Resume equilibrio P-R por clase con pesos iguales. Ventaja sobre
accuracy: no lo infla la clase mayoritaria; sobre macro-P/macro-R:
condensa ambos. Limitación: hereda el sesgo de F1 (Powers 2011:
puede mejorar una media mientras empeora el desempeño "informado")
y no usa los TN. **Principal número de titular del proyecto.**

### 2.7 Weighted-P/R/F1 — media ponderada por `n_c`
`W_c = n_c/N` por clase: evalúa el desempeño **en la población real
del test**. `R_weighted` es idéntico a accuracy en problemas de
etiqueta única (verificado: 0,9526 ambos — Σ (n_c/N)·(tp_c/n_c) =
Σ tp_c/N). Responde "¿qué proporción de casos que veré en producción
estará bien?". Limitación: los errores de clases chicas casi no se
registran. Complementaria, nunca única.
*Sokolova & Lapalme 2009.*

### 2.8 Micro-P/R/F1
**En clasificación multiclase de etiqueta única, micro-P = micro-R =
micro-F1 = accuracy** — identidad matemática (Σ_tp/N en los tres
casos). Verificado empíricamente: los cuatro = 0,9526. **Redundante**
en este problema: no aporta información adicional — se reporta la
identidad, no como métrica distinta (error común: presentarla como
segunda evidencia). *Grandini et al. 2020; Sokolova & Lapalme 2009.*

### 2.9 Accuracy — `Σ tp_c/N`
La métrica más intuitiva y la menos discriminante en desequilibrio:
un clasificador trivial de clase mayoritaria obtiene el máximo del
muestreo. En este test (R4 25 %, no es desequilibrio severo ~2,7:1)
0,9526 es informativo pero **oculta R6=0,795**. Se reporta siempre
como contexto, nunca como indicador único — requisito explícito del
proyecto y de la literatura (Powers 2011; He & Garcia 2009).

### 2.10 Matriz de confusión
No es una métrica escalar: es **la evidencia primaria** — muestra
qué clase se confunde con cuál (R6→R4/R2: frontera indeterminado-
engaño/acceso). Todo lo anterior se deriva de ella. Obligatoria
para el análisis de errores y para detectar errores *asimétricos*
(p. ej., confundir R1 con R6 es más grave que R5 con R6 — el primero
pierde un incidente concreto, el segundo casi es coherente con la
semántica residual de R6).

### 2.11 MCC multiclase
Correlación Φ entre etiqueta real y predicha usando **toda** la
matriz (incluye TN implícitos): `MCC = (c·s − Σ p_k t_k) /
√[(s²−Σ p_k²)(s²−Σ t_k²)]` (Gorodkin 2004; formula en Grandini 2020
§5.1.2). Rango [-1,1], 0 = azar, robusto a desequilibrio y a clases
pequeñas; en binario demostrado superior a F1/accuracy
(Chicco & Jurman 2020). **Valor v2: 0,9419** — confirma el titular
con una medida de otro fundamento (concordancia vs. media armónica).
Limitación: un solo número, no diagnóstico de clase; en multiclase
su ventaja sobre macro-F1 es menos documentada que en binario.
**Aporta: un número robusto alternativo → complementaria.**

## 3. Métricas de clasificación selectiva

Se calculan sobre `p̂` del modelo calibrado con τ* fijo (0,7787) —
**no son métricas del clasificador base**: describen la decisión de
derivar a revisión humana (El-Yaniv & Wiener 2010; Geifman &
El-Yaniv 2017).

| Métrica | Definición | v2 (test) |
|---|---|---|
| Cobertura `c(τ)` | P(p̂ ≥ τ) | **0,8195** (640/781) |
| Tasa de abstención | 1 − c(τ) | 0,1805 (141) |
| Riesgo selectivo | P(error | aceptado) | **0,0094** |
| Accuracy de aceptados | 1 − riesgo | **0,9906** |
| Acc. de abstenciones | (contraste) | 0,8085 |
| Abstención por clase | tasa en cada categoría | R1 6,7 % · R2 17,0 % · R3 16,7 % · R4 19,1 % · R5 19,5 % · **R6 43,8 %** |

**Curva riesgo-cobertura** (barrido τ sobre el test ya evaluado):
monótona decreciente en cobertura → aceptados perfectos desde
cobertura ≤ 0,625 (τ≈0,91). La monotonía **no es universal**
(El-Yaniv & Wiener 2010) — aquí es empírica y favorable porque `p̂`
ordenó bien los errores. Es la evidencia de que **la confianza
calibrada separa correctamente lo revisable**.

Interpretación: abstener concentra justo la clase débil (R6: 44 % de
sus casos derivados) — el sistema "sabe qué no sabe". Esto
**complementa** las métricas de clasificación: un R6 aceptado se
clasifica al 0,957 de recall entre aceptados; el residuo va a
humano — coherente con el diseño de derivación a revisión.

## 4. FIRST CSIRT Services Framework §6.2.1 (verificado)

Referencia: *Metrics for the CSIRT Services Framework v1.1* (FIRST
Metrics SIG, mayo 2026), §6.2.1 «Information security incident triage
(prioritization and categorization)», first.org/global/sigs/metrics.

- **Métrica 6.2.1.1 — Error rate of incident triage**:
  `(N2/N1)·100` donde N1 = incidentes triados y N2 = aquellos donde
  la **revisión de un experto en la materia** reveló triaje
  incorrecto según la política. Tipo: efectividad (menor es mejor).
- **Métrica 6.2.1.2 — Incidents with altered priority**: incidentes
  cuya prioridad cambió tras revisión — aplica a la etapa de
  **priorización** (docs/02 §9), no al clasificador.

**Aplicación a Cibertriaje sin confundir planos:**

1. La métrica FIRST mide el **proceso de triaje** (incluye al humano
   que revisa), no un modelo. El análogo en operación de Cibertriaje
   sería: reportes cuya categoría asignada (o "aceptada") resulta
   errónea ante revisión experta / total triados. **No existe todavía
   ese dato**: exige un lazo de revisión en producción.
2. **Estimación pre-despliegue**: la tasa de error del clasificador
   sobre test (1 − accuracy = 4,74 %, o 0,94 % entre aceptados con
   derivación) es el *estimador experimental* de esa tasa de error de
   triaje — con la salvedad de que las etiquetas "verdaderas" son
   intención sintética, no adjudicación experta.
3. **Conexión directa con el pendiente del proyecto**: la
   reanotación ciega P-E humana (L2–L4.02, pendiente de la autora) es
   exactamente la "SME review" que FIRST requiere para N2. Cuando se
   realice, medir desacuerdo experto-etiqueta-sistema completa la
   métrica FIRST de forma legítima.
4. La abstención implementa la parte "derivar a revisión" del
   proceso: la *tasa de abstención* mide la carga derivada (18 %) y
   el *riesgo selectivo* mide el error residual del triaje aceptado
   (0,94 %) — descomposición que FIRST contempla al distinguir
   "incidentes donde el triaje fue incorrecto".

## 5. Comparación empírica (predicciones v2 ya existentes)

| Métrica | Valor | Qué muestra/oculta |
|---|---|---|
| accuracy = micro-P/R/F1 = weighted-R | **0,9526** | identidades verificadas; oculta R6 |
| weighted-P / weighted-F1 | 0,9534 / 0,9520 | visión poblacional |
| **macro-P / macro-R / macro-F1** | 0,9588 / 0,9421 / **0,9489** | equidad inter-clases |
| balanced accuracy | 0,9421 | = macro-R (identidad) |
| **MCC** | **0,9419** | número único robusto, usa TN |
| Matriz | (ver informe v2 §5) | R6→R4 8, R2→R4 7, R6→R2 6 |
| Por clase (P/R/F1) | R1 .982/.988/.985 · R2 .944/.925/.935 · R3 .975/.975/.975 · R4 .910/.970/.939 · R5 .975/1.000/.987 · R6 .967/**.795**/.872 | debilidad = recall R6 |
| Selectiva | cov 0,8195 · riesgo 0,0094 · abst/clase R6 44 % | el umbral deriva lo difícil |

**Qué conclusión cambia según la métrica:**
- Con accuracy/weighted/micro (~0,95): el sistema luce uniformemente
  bueno — **conclusión engañosa**: R6 pierde 1 de cada 5 casos.
- Con macro-R/per-class: la debilidad de R6 y la absorción de R4
  (P=0,910) aparecen — **conclusión correcta**: el problema es la
  frontera indeterminado↔engaño/acceso.
- Con MCC ≈ macro-F1 ≈ 0,94: el titular se confirma con un estimador
  distinto → el desempeño global no es artefacto de la media
  armónica.
- Sin selectiva: no se vería que el 44 % de los R6 problemáticos ya
  va a revisión humana — el panorama cambia de "clase débil" a
  "clase débil parcialmente cubierta por abstención".

## 6. Propuesta razonada de métricas

**Criterios**: multiclase etiqueta-única; desequilibrio moderado
(~2,7:1); errores asimétricos (FN en clase de incidente real > FP);
minoría R6 estructuralmente difícil; existe vía de revisión humana;
prototipo offline sobre datos sintéticos.

### Principales (titular)
1. **Matriz de confusión + P/R/F1 por clase** — la evidencia
   primaria; detecta las confusiones reales y los errores asimétricos.
2. **Macro-F1** — número de titular ya adoptado como criterio de
   selección (consistencia docs/04 §7); protege minorías.
3. **Macro-recall** (= balanced accuracy) — la pregunta operativa:
   "¿detectamos cada tipo de incidente?"; es la medida más sensible
   al costo de FN.
4. **Cobertura + riesgo selectivo (acc. aceptados) + tasa de
   abstención por clase** — el plano selectivo es función del
   sistema, no accesorio.

### Complementarias
5. **Accuracy** — contexto intuitivo e identidad con weighted-R/
   micro (declarar la equivalencia para no inflar evidencia).
6. **Weighted-F1** — desempeño en la población.
7. **MCC** — número único robusto que usa toda la matriz; valida el
   titular con otra construcción.
8. **Curva riesgo-cobertura** — perfil operativo completo del umbral.

### Secundarias / diagnóstico
9. Micro-F1 — solo para declarar su identidad con accuracy.
10. Precision por clase ya cubierta; κ de Cohen — opcional,
    subsumida por MCC (Gorodkin 2004).

## 7. Limitaciones declaradas

- **Ninguna métrica es universalmente superior**: la elección es
  contextual (Powers 2011; Sokolova & Lapalme 2009). Aquí manda la
  asimetría del costo FN + minoría R6 + existencia de abstención.
- Métricas sobre **datos sintéticos** con arquetipos: los valores son
  cotas optimistas probables; el contraste OM `cierta` sigue
  pendiente.
- `p̂` depende de la calibración sigmoid (validada, pero paramétrica).
- La "error rate de triaje" tipo FIRST solo será verdaderamente
  operativa cuando exista revisión experta en producción
  (P-E pendiente).
- MCC en multiclase tiene menos literatura que en binario: se usa
  como validación, no como criterio de selección.

## 8. Respuesta a la pregunta

Este conjunto es adecuado porque cubre los **tres planos** sin
confundirlos: (a) evidencia primaria por clase (matriz + P/R/F1)
para el diagnóstico; (b) un titular equitativo entre categorías
(macro-F1/macro-recall) coherente con el desequilibrio y el costo
asimétrico de FN; (c) el plano selectivo (cobertura/riesgo/
abstención por clase + curva RC) que es función propia del sistema;
y (d) métricas agregadas (accuracy/weighted/MCC) como contexto y
verificación cruzada. Micro-F1 queda explícitamente declarada
redundante. Las **métricas principales** son: matriz de confusión y
P/R/F1 por clase, **macro-F1 y macro-recall como titulares** del
clasificador, y **cobertura + riesgo selectivo + abstención por
clase** como titulares de la decisión de derivar a humano.

## 9. Bibliografía verificada

- Sokolova, M. y Lapalme, G. (2009), «A systematic analysis of
  performance measures for classification tasks», *IP&M* 45(4):
  427–437, doi:10.1016/j.ipm.2009.03.002 — taxonomía e invarianza
  de medidas, medias macro/micro/weighted.
- Powers, D. M. W. (2011), «Evaluation: From Precision, Recall and
  F-Measure to ROC, Informedness, Markedness & Correlation»,
  *J. Mach. Learn. Technol.* 2(1):37–63 — sesgos de P/R/F1/accuracy.
- Grandini, M., Bagli, E. y Visani, G. (2020), «Metrics for
  Multi-Class Classification: an Overview», arXiv:2008.05756 —
  medias, identidad micro=accuracy, MCC multiclase (§5.1.2).
- Matthews, B. W. (1975), «Comparison of the predicted and observed
  secondary structure of T4 phage lysozyme», *BBA* 405(2):442–451,
  doi:10.1016/0005-2795(75)90109-9.
- Chicco, D. y Jurman, G. (2020), «The advantages of the Matthews
  correlation coefficient…», *BMC Genomics* 21:6,
  doi:10.1186/s12864-019-6413-7 — MCC en binario.
- Gorodkin, J. (2004), «Comparing two K-category assignments by a
  K-category correlation coefficient», *Comput. Biol. Chem.* 28(5–6):
  367–374 — MCC multiclase (χ²/Rk de Gorodkin).
- El-Yaniv, R. y Wiener, Y. (2010), *JMLR* 11(53):1605–1641 —
  trade-off riesgo–cobertura, selectividad.
- Geifman, Y. y El-Yaniv, R. (2017), «Selective Classification for
  Deep Neural Networks», *NeurIPS 30* (arXiv:1705.08500) — umbral
  de confianza con garantía de riesgo.
- FIRST Metrics SIG (2026), *Metrics for the CSIRT Services
  Framework v1.1*, §6.2.1 — error rate de triaje N2/N1 con revisión
  experta; first.org/global/sigs/metrics.
- He, H. y Garcia, E. A. (2009), «Learning from Imbalanced Data»,
  *IEEE TKDE* 21(9):1263–1284, doi:10.1109/TKDE.2008.239 — sesgo de
  medidas ante desequilibrio.
- Brodersen, K. H. et al. (2010), «The balanced accuracy and its
  posterior distribution», *ICPR* 3121–3124,
  doi:10.1109/ICPR.2010.764 — balanced accuracy = macro-recall.
- van Rijsbergen, C. J. (1979), *Information Retrieval*, 2ª ed.,
  Butterworths — medida F.
- scikit-learn 1.9.1 documentación de métricas — fórmulas de
  precision/recall/f1/mcc/balanced_accuracy.
