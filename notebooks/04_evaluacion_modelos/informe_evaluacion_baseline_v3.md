# Baseline definitivo v3 — evaluación final

> **Estado:** ejecutado 01/12/2026 · test evaluado **una única vez** ·
> congelado — no se re-ejecutará.
>
> **Identificación de estimadores (crítica):**
> - **`pipe`** — pipeline TF-IDF `char_wb` 3–5 + `LinearSVC`, **sin
>   calibrar**, ajustado sobre `train_all` (2.682 regs). Es el
>   estimador al que pertenecen macro-F1/accuracy/F1 por clase del
>   test.
> - **`pipe_cal`** — `CalibratedClassifierCV` sigmoide sobre el mismo
>   pipeline, ajustado **solo en `pool_sel`**: se usó exclusivamente
>   para estimar τ\* (desplazamiento declarado, docs/04 §4.1).
> - **`pipe_cal_f`** — `CalibratedClassifierCV` sigmoide ajustado sobre
>   **`train_all`**: es el **modelo operativo** con abstención. De él
>   se reportan cobertura, accuracy de aceptados y recall por clase
>   **sobre los aceptados**. Su macro-F1 sobre el test completo **no
>   está registrada en ningún artefacto y no se reporta** — derivarla
>   exigiría re-evaluar el test, que está congelado.
>
> Los tres son **estimadores distintos**: ninguna métrica de uno se
> atribuye a otro.

## 1. Datos (dataset v3)

4.449 registros · 1.802 escenarios · 2.197 grupos de partición
(componentes conexas post-E2, u=0,70). Lotes L1, L2, L3, L4.01, L4.02
y **L5.01** (300 escenarios nuevos — ver `manifiesto_dataset_v3.json`,
sha256 por lote). Procedencia de generación por lote: `docs/06` D-1.

## 2. Partición (misma semilla 20261204, conjunto de grupos v3)

| Subconjunto | Grupos | Registros |
|---|---|---|
| `pool_sel` | 60 % | 2.682 |
| `val_sub` | 20 % | 887 |
| `test` | 20 % | 880 |

`particion_v3.json` — asignación por grupo, nunca por registro.

## 3. Selección (macro-F1 OOF en `pool_sel`, StratifiedGroupKFold ×5)

`oof_metricas_v3.json` (n=2.682):

| Estimador | macro-F1 OOF | acc OOF |
|---|---|---|
| **svm_lineal** | **0,9245** | 0,9292 |
| nb_multinomial | 0,5890 | 0,7036 |

Réplica de la selección v2 (svm_lineal también ganó allí: 0,9251 vs
0,5699). **Modelo seleccionado: `svm_lineal`** — único estimador que
se ajustó sobre `train_all` y se evaluó en test.

## 4. τ\* (estadístico de orden, docs/04 §4.1)

`tau_estrella_v3.json` — estimado con **`pipe_cal`** (calibrado solo
en `pool_sel`) sobre `val_sub` (n=887), c\*=0,80:

- **τ\* = 0,7454419550511542** · cobertura en `val_sub` 0,8005 ·
  acc. aceptados 0,9789 · IC95 bootstrap por grupos **[0,712; 0,773]**
  (B=1000, misma semilla).

## 5. Evaluación única en test (880 registros)

### 5.1 `pipe` — estimador sin calibrar

`test_metricas_v3.json` — **accuracy 0,9602 · macro-F1 0,9615 ·
weighted-F1 0,9603**:

| Clase | P | R | F1 | n |
|---|---|---|---|---|
| R1 Malware | 0,995 | 0,989 | 0,992 | 183 |
| R2 Accesos no autorizados | 0,942 | 0,942 | 0,942 | 171 |
| R3 Fraude | 0,948 | 0,955 | 0,952 | 134 |
| R4 Phishing | 0,938 | 0,959 | 0,948 | 219 |
| R5 Indisponibilidad | 0,976 | 0,976 | 0,976 | 84 |
| R6 Indeterminado | 0,988 | 0,933 | 0,960 | 89 |

**Matriz de confusión** (filas=real):

```
      R1   R2   R3   R4   R5   R6
R1   181    0    0    2    0    0
R2     1  161    2    4    2    1
R3     0    1  128    5    0    0
R4     0    4    5  210    0    0
R5     0    0    0    2   82    0
R6     0    5    0    1    0   83
```

### 5.2 `pipe_cal_f` — modelo operativo con abstención (τ\* aplicado)

`cobertura_v3.json` — probabilidad máxima calibrada ≥ τ\*:

- **Cobertura efectiva 0,8386** → 738 aceptados / **142 abstenciones**
  (vs c\*=0,80: +0,0386 por el desplazamiento previsto al reentrenar
  — se reporta, no se presume, El-Yaniv & Wiener 2010).
- **acc. aceptados 0,9851** · acc. abstenciones 0,7887.
- Recall sobre aceptados: R1 1,000 · R2 0,973 · R3 0,991 ·
  R4 0,988 · R5 0,986 · R6 0,952.
- **Macro-F1 de `pipe_cal_f` en test: no registrada — no se reporta**
  (la predicción argmax del estimador calibrado no fue guardada en el
  artefacto; re-calcularla requeriría tocar el test congelado).

## 6. Verificación anti-atajo (docs/04 §6.5, ejecutada sobre `pool_sel`)

`atajo_6_5_v3.json` — modelos deliberadamente degradados:

| Variante | macro-F1 OOF |
|---|---|
| solo-longitud del texto | 0,0703 |
| solo-campos estructurados | 0,1317 |
| azar (referencia) | ~0,167 |

Ambas por debajo del azar → **sin alerta de fuga estructural**
(umbral de alerta 0,35). La longitud por clase se solapa (medias
198–230, p10/p90 solapados).

## 7. Análisis de errores (35 errores, 4,0 %)

`errores_analisis_v3.json` — confusiones frecuentes: R3→R4 (5),
R6→R2 (5), R4→R3 (5), R2→R4 (4), R4→R2 (4). Mismo patrón que v2:
R6 es la frontera residual (indicios insuficientes confundidos con
accesos/fraude) y R4 absorbe vocabulario de engaño compartido. A
diferencia de v2 (recall R6 0,795), el recall de R6 en test v3 es
0,933 — mejora atribuible a los 300 escenarios nuevos de L5.01
(diversidad de casos indeterminados), aunque la muestra por clase es
pequeña (n=89) para afirmar la causalidad.

## 8. Limitaciones

1. **Macro-F1 del operativo calibrado no disponible** — solo cobertura
   y accuracy de aceptados; no se deriva por congelamiento del test.
2. Desplazamiento de τ\*: cobertura en test 0,8386 ≠ c\*=0,80 —
   reportada (docs/04 §4.1).
3. Dataset 100 % sintético con arquetipos recurrentes: las métricas
   pueden ser optimistas respecto de texto real. La evaluación externa
   Open-MalSec existe solo para **v2** (`evaluacion_om.json`, macro-F1
   0,1391 — desplazamiento de dominio) — la de v3 sigue pendiente.
4. Test consumido: ninguna comparación futura con otro modelo podrá
   hacerse sobre este test sin nueva partición (y sería otra
   evaluación única distinta).
5. τ\* depende de la calibración sigmoid — `p̂` de SVM calibrado es
   estimación paramétrica (D-9 ratificado por Brier OOF en v2).

## 9. Reproducibilidad e integridad

- Semilla única 20261204 en partición, CV, SVC, calibración y
  bootstrap → determinista en el entorno fijado (sklearn 1.9.1,
  Python 3.12.15).
- `config_v3.json` registra u, tamaños, criterio de partición,
  vectorizador, criterio de selección y configuración de calibración.
- Modelos persistidos (ajuste determinista sobre `train_all`):
  - `modelo_svm_lineal_v3.joblib` — sha256 `cc2a22ce…a49ec3`
  - `modelo_svm_lineal_cal_v3.joblib` — sha256 `083c688a…38ae8b`
  - Script productor: `notebooks/03_entrenamientos/persistir_modelos_v3.py`
    sha256 `9730971a…4c66e82` — re-ajusta sobre `train_all` con los
    mismos constructores/semilla que este entrenamiento; no toca test.
  - Registro completo: `models/baseline_v3/manifiesto_modelos_v3.json`.
- Datos: `manifiesto_dataset_v3.json` (sha256 de los 6 archivos de
  datos); lotes originales intactos.
- `baseline_v2/` conservado sin modificar como antecedente histórico;
  `evaluacion_om_v2/` corresponde solo a v2.

## 10. Referencias

- `entrenar_baseline_v3.py` · `persistir_modelos_v3.py` ·
  `particion_v3.json` · `oof_metricas_v3.json` · `tau_estrella_v3.json`
  · `test_metricas_v3.json` · `cobertura_v3.json` ·
  `atajo_6_5_v3.json` · `errores_analisis_v3.json` ·
  `matriz_confusion_v3.json` · `manifiesto_dataset_v3.json` ·
  `manifiesto_modelos_v3.json` · `auditoria_incorporacion_v3.md` ·
  `docs/04` §4.1/§6.5 · `docs/06` E6/E1/D-9.
- El-Yaniv & Wiener 2010 (selective prediction); Varma & Simon 2006
  (CV anidada); Kaufman et al. 2012 (fuga por grupos); sklearn 1.9.1
  (`CalibratedClassifierCV`).
