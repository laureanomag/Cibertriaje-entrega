# Auditoría metodológica del baseline — E2, calibración y umbral selectivo

**Proyecto:** Cibertriaje (TFI) · **Fecha:** 30/11/2026 · **Alcance:** solo
lectura sobre datos; ninguna decisión usa el test; artefactos nuevos en
`models/auditoria_baseline/` (separados de `models/baseline_v1/`).

---

## 1. Estado inicial y archivos inspeccionados

Dataset: **3.826 registros / 1.900 escenarios** (L1–L4.02, cerrados).
Baseline previo (`notebooks/03_entrenamientos/entrenar_baseline.py`,
semilla 20261204): partición agrupada 60/20/20 → pool_sel 1.140 /
val_sub 380 / test 380 escenarios; LinearSVC seleccionado por macro-F1
OOF (0,9304 vs NB 0,5627); test: accuracy 0,9464, macro-F1 0,9418,
weighted-F1 0,9462; τ* provisional 0,7738.

Pendientes heredados: (a) fusión E2 omitida antes del split;
(b) sigmoid adoptado sin la comparación Brier OOF de docs/04 §4.2;
(c) τ* sin intervalo de confianza.

Archivos inspeccionados: `docs/04_plan_de_datos.md` §1.1, §3.3, §4.1–4.3
y tabla de pendientes (D-2, E2, D-9); `src/fusion_grupos.py`,
`src/similitud_textual.py`, `src/particion_agrupada.py`,
`src/clasificacion.py`; artefactos de `models/baseline_v1/`; los 5
`lote_*_registros.json` (solo lectura, sha256 verificados, §10).

## 2. Auditoría E2 — fusión de grupos por similitud

**Qué se calcula:** coseno TF-IDF (`analyzer="char_wb"`, `ngram_range=(3,5)`
— representación D5, misma de `similitud_textual.py`) entre textos
representativos (variante 1 de cada escenario, decisión provisional
documentada en `fusion_grupos.py`). Fusión = **componentes conexas
transitivas** del grafo escenario–arista(sim ≥ u).

**Por qué:** dos escenarios con firma distinta pero texto casi idéntico
repartidos entre particiones producen fuga y métricas optimistas —
Roberts et al. 2017 (block CV ante dependencias; §3.4: «block
cross-validation is nearly universally more appropriate»); Kaufman et
al. 2012 (fuga como introducción de información no legítimamente
disponible); Lee et al. 2022 (el solape train/test por near-duplicates
hace sobreestimar el desempeño). El umbral `u` no tiene valor
universal: es corpus-específico → se inspecciona la distribución
(docs/04 §1.1, pendiente E2).

### Sensibilidad (1.900 escenarios; 121 pares con sim ≥ 0,50)

| u | pares ≥u | componentes | esc. fusionados | multiclase | comp. cross-partición |
|---|---|---|---|---|---|
| 0,85–0,90 | 0 | 0 | 0 | 0 | 0 |
| 0,80 | 0 | 0 | 0 | 0 | 0 |
| 0,75 | 0 | 0 | 0 | 0 | 0 |
| **0,70** | **3** | **3** | **6** | 0 | **1** |
| 0,65 | 5 | 5 | 10 | 0 | 3 |
| 0,60 | 12 | 12 | 24 | 0 | 9 |
| 0,55 | 50 | 36 | 90 | 2 | 28 |
| 0,50 | 121 | 71 | 170 | 3 | 52 |

Distribución del vecino más cercano cross-escenario: **máx. 0,7109 ·
p99 = 0,6144 · mediana 0,3744**. Artefacto: `e2_sensibilidad.json`
(incluye censo por componente y textos de los 12 pares ≥0,60).

### Inspección manual de los 12 pares ≥ 0,60 (lectura completa)

- **≥0,70 — paráfrasis estructural sustancial (3 pares):**
  ESC-000776~001180 (R1), ESC-001170~001653 (R1) y
  ESC-000258~000270 (R5, **pool_sel ↔ test**). Mismo esqueleto
  narrativo (p. ej. «archivo recibido → no lo instalé → el cliente de
  correo desactualizado intentó ejecutarlo → se bloqueó»), difieren
  solo en entidades, canal y detalles superficiales. **Son el tipo de
  par que E2 existe para agrupar.**
- **0,62–0,67 (5 pares):** comparten arquetipo pero con **hechos de
  firma distintos** (vectores, actores y mecanismos diferentes:
  «SMS de telefonía» vs «carta con cupón DNI», etc.) → falsas
  fusiones.
- **Duplicados textuales: ninguno.** Ningún par es copia literal.

**Recomendación: `u = 0,70`** — corte natural de la distribución:
los únicos pares por encima son paráfrasis reales; por debajo
empiezan los falsos agrupamientos de arquetipo. *Limitación
declarada:* la frontera 0,705/0,665 es fina; el fundamento es la
inspección, no el número. **Consecuencia si se aprueba:** el par
pool_sel/test se fusiona → la partición cambia (4 registros viajan
juntos) y hay que repartir, reentrenar y reevaluar. Alternativa
conservadora `u = 0,75`: cero cambios pero deja las 3 paráfrasis sin
agrupar (fuga residual pequeña, cuantificable). **Pendiente de
autorización** — no se modificó la partición.

## 3. Calibración — comparación Brier OOF

**Problema técnico identificado:** docs/04 §4.2 pide comparar Brier
OOF del pipeline «sin calibrar» vs `CalibratedClassifierCV(sigmoid)`,
pero LinearSVC no emite probabilidades → «Brier sin calibrar» es
literalmente indefinido. **Comparación válida diseñada** (sin cambiar
el protocolo): mismos scores base de LinearSVC bajo tres mapeos a
probabilidad — `sigmoid` (Platt 1999; Lin et al. 2007 corrige el
algoritmo numérico que usa sklearn), `isotonic` (Niculescu-Mizil &
Caruana 2005) y **softmax T=1 sobre decision_function** como
referencia sin calibración aprendida (es el caso T=1 del temperature
scaling, Guo et al. 2017).

**Diseño:** CV agrupada externa 5× (`StratifiedGroupKFold`,
random_state=20261204) sobre `pool_sel`; dentro de cada pliegue, la
calibración se ajusta con `StratifiedGroupKFold(3)` interno pasado
como iterable — **0 fuga de variantes entre pliegues en cualquier
nivel**. Métricas: Brier multiclase (Σ_k (p_k−y_k)²), log-loss, Brier
por clase y tablas de fiabilidad top-label por deciles de confianza.

| Método | Brier ↓ | Log-loss ↓ |
|---|---|---|
| sigmoid | 0,1157 | **0,2413** |
| isotonic | **0,1139** | 0,2755 |
| softmax T=1 (sin calibrar) | 0,3394 | 0,7489 |

**Resultado:** la calibración aprendida mejora masivamente la
referencia → **sigmoid queda ratificado** por el criterio fijo de
docs/04 §4.2 (se adopta solo si mejora Brier OOF). Isotonic es
marginalmente mejor en Brier (−0,0018) pero peor en log-loss
(+0,034 — colas más extremas, coherente con su sobreajuste
documentado: Niculescu-Mizil & Caruana 2005, §4 «isotonic regression
needs more data»); la diferencia no justifica apartarse del método
fijado a priori.

**Limitación del Brier** (declarada): mezcla calibración y
discriminación — Murphy 1973 (partición incertidumbre/fiabilidad/
resolución). La comparación aquí es limpia porque los tres mapeos
operan sobre *los mismos* scores: la parte discriminativa es idéntica
y lo que difiere es el mapeo a probabilidad. Artefacto:
`brier_oof_pool_sel.json`.

## 4. τ* — bootstrap por conglomerados

**Definición (docs/04 §4.1):** τ\* = p̂\_(n−⌈c\*·n⌉+1), estadístico de
orden sobre `val_sub` con el modelo entrenado en `pool_sel`.
**Revisión aplicada:** la calibración interna pasó de KFold(3) no
agrupado a `StratifiedGroupKFold(3)` → τ\* puntual revisado:
**0,7807** (vs 0,7738; Δ+0,007, dentro del IC).

**Bootstrap:** unidad = **escenario** (`grupo_particion`); cada réplica
remuestrea 380 escenarios con reemplazo y arrastra todas sus
variantes; B = 1.000; `np.random.default_rng(20261204)`; en cada
réplica se recalcula τ\* por la fórmula del protocolo; IC = percentil
2,5–97,5 (95 %). El remuestreo **por grupos** es obligatorio porque
los registros del mismo escenario son dependientes (comparten firma y
vocabulario): remuestrear registros subestimaría la varianza — Efron
& Tibshirani 1986; Davison & Hinkley 1997 §3.8/§5.4 (bootstrap de
conglomerados); Cameron & Miller 2015 §VII.C (wild/cluster bootstrap
como práctica correcta con dependencia intra-cluster).

| Medida | Valor |
|---|---|
| τ\* puntual | 0,7807 |
| media / mediana / SD | 0,7855 / 0,7800 / 0,0183 |
| **IC95 percentil** | **[0,7536 ; 0,8264]** |
| rango réplicas | 0,7187 – 0,8532 |
| cobertura media réplicas | 0,8012 |
| acc. aceptados media | 0,9828 |

τ\* es **razonablemente estable** (IC de amplitud ±0,04). El τ*
anterior (0,7738) queda dentro del IC → las cifras de cobertura en
test reportadas antes (0,8099 con el modelo final; acc aceptados
0,9906) siguen siendo válidas como estimación, no como verificación
de c\*. **c\* = 0,80 es parámetro operativo del proyecto sin fuente**
(docs/04 lo declara); el bootstrap muestra que con τ\*≈0,78 la
cobertura efectiva es estable en torno a 0,80 — su aceptación como
objetivo sigue pendiente. Fundamento del análisis riesgo–cobertura:
El-Yaniv & Wiener 2010 — la exactitud de aceptados se **reporta**
(0,9906 test), no se presume monótona. Artefacto: `tau_bootstrap.json`.

## 5. Bibliografía técnica verificada

Toda referencia verificada en fuente original (DOI/página oficial);
las que el informe anterior citaba mal se corrigen expresamente:

- **Partición/split por grupos y fuga:** Roberts, D. R. et al. (2017),
  «Cross-validation strategies for data with temporal, spatial,
  hierarchical, or phylogenetic structure», *Ecography* **40**(8),
  913–929, doi:10.1111/ecog.02881 — **corrección: es Ecography, no
  Methods in Ecology and Evolution** como se citó en el informe
  intermedio. Kaufman, S., Rosset, S., Perlich, C. y Stitelman, O.
  (2012), «Leakage in Data Mining: Formulation, Detection, and
  Avoidance», *ACM TKDD* **6**(4), art. 15, 1–21,
  doi:10.1145/2382577.2382579 — el listado recibido omite al cuarto
  autor. Lee, K. et al. (2022), «Deduplicating Training Data Makes
  Language Models Better», *ACL 2022* (Long Papers), 8424–8445,
  doi:10.18653/v1/2022.acl-long.577 — **corrección: acl-long, no
  acl-short**. Broder, A. Z. (1997), «On the resemblance and
  containment of documents», *Compression and Complexity of
  Sequences*, IEEE, 21–29 — concepto de near-duplicate; los umbrales
  son corpus-específicos (no da valor para u).
- **Selección de modelo sin optimismo:** Varma, S. y Simon, R. (2006),
  «Bias in error estimation when using cross-validation for model
  selection», *BMC Bioinformatics* **7**:91,
  doi:10.1186/1471-2105-7-91. Cawley, G. C. y Talbot, N. L. C. (2010),
  «On Over-fitting in Model Selection and Subsequent Selection Bias
  in Performance Evaluation», *JMLR* **11**(70):2079–2107. → separan
  datos de selección de los de evaluación; por eso `pool_sel`,
  `val_sub` y `test` tienen roles disjuntos.
- **Calibración:** Platt, J. C. (1999/2000), «Probabilistic Outputs
  for Support Vector Machines…», en *Advances in Large Margin
  Classifiers*, MIT Press, 61–74, doi:10.7551/mitpress/1113.003.0008.
  Lin, H.-T., Lin, C.-J. y Weng, R. C. (2007), «A note on Platt's
  probabilistic outputs for support vector machines», *Machine
  Learning* **68**(3):267–276, doi:10.1007/s10994-007-5018-6 —
  corrección numérica que implementa sklearn. Niculescu-Mizil, A. y
  Caruana, R. (2005), «Predicting Good Probabilities with Supervised
  Learning», *ICML '05*, 625–632, doi:10.1145/1102351.1102430 —
  Platt vs isotonic y datos necesarios. Guo, C. et al. (2017), «On
  Calibration of Modern Neural Networks», *ICML*, PMLR 70:1321–1330 —
  softmax/T como referencia. Brier, G. W. (1950), *MWR* **78**(1):1–3,
  doi:10.1175/1520-0493(1950)078<0001:VOFEIT>2.0.CO;2. Murphy, A. H.
  (1973), *J. Appl. Meteorol.* **12**(4):595–600,
  doi:10.1175/1520-0450(1973)012<0595:ANVPOT>2.0.CO;2 — Brier mezcla
  fiabilidad y resolución.
- **Clasificación selectiva y bootstrap:** El-Yaniv, R. y Wiener, Y.
  (2010), «On the Foundations of Noise-free Selective
  Classification», *JMLR* **11**(53):1605–1641 — trade-off
  riesgo–cobertura. Efron, B. y Tibshirani, R. (1986), *Statistical
  Science* **1**(1):54–75, doi:10.1214/ss/1177013815. Davison, A. C.
  y Hinkley, D. V. (1997), *Bootstrap Methods and Their Application*,
  Cambridge UP, §3.8, §5.4. Cameron, A. C. y Miller, D. L. (2015),
  «A Practitioner's Guide to Cluster-Robust Inference», *J. Human
  Resources* **50**(2):317–372, doi:10.3368/jhr.50.2.317.
- **Representación y métricas:** Cavnar, W. B. y Trenkle, J. M.
  (1994), «N-Gram-Based Text Categorization», *Proc. SDAIR-94*,
  161–175 — char n-gramas (D5). Sokolova, M. y Lapalme, G. (2009),
  «A systematic analysis of performance measures for classification
  tasks», *IP&M* **45**(4):427–437, doi:10.1016/j.ipm.2009.03.002 —
  macro/weighted F1. Documentación oficial scikit-learn 1.9.1:
  `CalibratedClassifierCV`, `StratifiedGroupKFold`, metadata routing
  (verificado en el entorno: `groups` solo enruta con
  `enable_metadata_routing=True` — por eso la calibración interna usa
  splits precomputados).

## 6. Resultados experimentales reproducibles

| Análisis | Resultado | Artefacto |
|---|---|---|
| Partición re-ejecutada | idéntica a `particion.json` | `particion.json` |
| Vecino cross-escenario máx. | 0,7109 (p99 0,6144) | `e2_sensibilidad.json` |
| Fusiones a u=0,80 | **0** (1.900 solitarios) | idem |
| Fusiones a u=0,70 | 3 comp. (6 esc., 1 cross-partición) | idem |
| Brier OOF sigmoid/isotonic/T1 | 0,1157 / 0,1139 / 0,3394 | `brier_oof_pool_sel.json` |
| Log-loss idem | 0,2413 / 0,2755 / 0,7489 | idem |
| τ* revisado (calibr. agrupada) | 0,7807 | `tau_bootstrap.json` |
| IC95 τ* (B=1000 cluster) | [0,754 ; 0,826] | idem |
| Cobertura test con τ* fijo | 0,8099 (acc acept. 0,9906) | informe previo |

## 7. Limitaciones y riesgos metodológicos

1. **u=0,70 depende de inspección manual** de 12 pares — razonable
   pero no exhaustiva por debajo de 0,60; umbrales menores fusionan
   arquetipos, no paráfrasis. Si la autora prefiere minimizar falsas
   fusiones: u=0,75–0,80 con costo = fuga residual de 3 pares.
2. **Representante = variante 1** (provisional): un representante por
   promedio/max entre variantes podría mover similitudes marginales.
3. **Brier multiclase** mezcla fiabilidad/resolución (Murphy 1973) —
   mitigado porque se comparan mapeos sobre los mismos scores.
4. **Desplazamiento de τ\* al reentrenar** (docs/04 §4.1): la
   cobertura en test no será exactamente c* — se reporta (0,8099).
5. **Bootstrap de conglomerados con pocos conglomerados por clase**
   en val_sub puede inflar la varianza del IC en colas.
6. **Métricas por clase en test**: R6=0,822 recall es el punto débil
   (42 errores totales; R6→R4/R2 dominan) — no se afirma cumplimiento
   de objetivo de recall porque no hay umbral aprobado para él.
7. **Sesgo de diseño**: el dataset es sintético con arquetipos
   recurrentes; las métricas pueden ser optimistas respecto de texto
   real — mitigación futura: evaluación externa (OM `cierta`,
   docs/04 §5.1).

## 8. Tabla de decisiones

| # | Decisión | Fundamento bibliográfico | Evidencia del proyecto | Recomendación | Estado |
|---|---|---|---|---|---|
| D1 | Partición 60/20/20 por grupos | Roberts 2017; Kaufman 2012 | 1.140/380/380, 0 solapes, reproducida | Mantener | **Resuelta** |
| D2 | Selección por macro-F1 OOF en pool_sel | Varma & Simon 2006; Cawley & Talbot 2010 | LinearSVC 0,9304 vs NB 0,5627 | Mantener | **Resuelta** |
| D3 | TF-IDF char_wb 3–5 | Cavnar & Trenkle 1994; D5 aprobado | mismo vectorizador en toda la cadena | Mantener | **Resuelta** |
| D4 | Calibración sigmoid (Platt) | Platt 1999; Lin 2007; Niculescu-Mizil & Caruana 2005 | Brier OOF 0,116 vs 0,339 sin calibrar | **Ratificada** por el criterio fijo | **Resuelta** |
| D5 | τ\* = 0,7807 (estadístico de orden) | El-Yaniv & Wiener 2010 | IC95 [0,754;0,826], cob. val 0,801 | Aceptar valor revisado | **Pendiente** (autorización) |
| D6 | c\* = 0,80 | — **sin fuente** | cob. efectiva ~0,80 estable | Decisión operativa | **Pendiente** (autora) |
| D7 | u de fusión E2 | Sin umbral universal (Broder 1997; Lee 2022); procedimiento docs/04 §1.1 | corte natural en 0,70 por inspección | **u = 0,70** propuesto | **Pendiente** (autora) |
| D8 | Softmax T=1 como referencia «sin calibrar» | Guo 2017 (T-scaling); Platt 1999 | diseño propio de la comparación | Aceptada como técnica | **Resuelta** (informada) |
| D9 | Congelar baseline como definitivo | todo lo anterior | depende solo de D7 | Congelar si u≥0,75; rehacer si u=0,70 | **Pendiente** |

## 9. Archivos y comandos

- `notebooks/03_entrenamientos/entrenar_baseline.py` — baseline
  (ejecutado previamente; no modificado).
- `notebooks/04_evaluacion_modelos/auditoria_baseline_v1.py` — este
  análisis completo: `python notebooks/04_evaluacion_modelos/auditoria_baseline_v1.py`
- Módulos usados: `src/fusion_grupos.py`, `src/similitud_textual.py`,
  `src/particion_agrupada.py`, `src/clasificacion.py`.
- Salidas (gitignored): `models/auditoria_baseline/e2_sensibilidad.json`,
  `brier_oof_pool_sel.json`, `tau_bootstrap.json`.
- Versiones: Python 3.12.15, scikit-learn 1.9.1, numpy 2.5.4, scipy.

## 10. Integridad y hashes

Artefactos nuevos (sha256):
- `e2_sensibilidad.json` `cfd47e14d16cae7ea457b24a66d0be36c59ff37902071b7cb2721e356ce78d15`
- `brier_oof_pool_sel.json` `a009c55225992012a0a2a48e45c973ad727f0dcc12bd70eda54e7771942d0aa2`
- `tau_bootstrap.json` `b497fdf27ae9d13c4daaeeb3c1be8db5ba6afbc5b53fed9edac71922f23286a8`

Datos originales: los 5 `lote_*_registros.json` verificados por sha256
contra `models/baseline_v1/config.json` — **idénticos**; partición
re-ejecutada — **idéntica**; reentrenamiento del LinearSVC final —
**accuracy idéntico** (0,9464). Artefactos de `models/baseline_v1/`
sin modificar.
