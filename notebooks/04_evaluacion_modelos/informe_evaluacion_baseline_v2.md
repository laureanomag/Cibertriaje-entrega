# Baseline definitivo v2 — evaluación final (con E2)

**Proyecto:** Cibertriaje (TFI) · **Fecha:** 30/11/2026 ·
**Script:** `notebooks/03_entrenamientos/entrenar_baseline_v2.py`
(semilla 20261204) · **Artefactos:** `models/baseline_v2/`
(`baseline_v1` y `auditoria_baseline` conservados intactos).

**Decisiones autorizadas aplicadas:** fusión E2 `u=0,70` (Magalí);
calibración `sigmoid` (ratificada por Brier OOF); τ* estimado por
estadístico de orden con IC bootstrap; `c*=0,80` (parámetro operativo
de docs/04, sin fuente — no universal).

---

## 1. Fusión E2 ejecutada (u = 0,70)

Componentes conexas transitivas sobre coseno TF-IDF `char_wb` 3–5 de
textos representativos (variante 1). **3 componentes / 6 escenarios**:

| Grupo (raíz) | Miembros | Clase | Destino |
|---|---|---|---|
| ESC-000258 | ESC-000258, ESC-000270 | R5 | pool_sel |
| ESC-000776 | ESC-000776, ESC-001180 | R1 | pool_sel |
| ESC-001170 | ESC-001170, ESC-001653 | R1 | pool_sel |

1.900 escenarios → **1.897 grupos de partición**. Las componentes son
atómicas (verificado: cada una cayó entera en una sola partición) —
la fuga textual por paráfrasis cross-partición queda eliminada
(Roberts et al. 2017; Kaufman et al. 2012). Registro completo:
`e2_grupos.json`.

## 2. Nueva partición (misma semilla, conjunto de grupos modificado)

| Partición | Grupos | Registros | Dist. registros |
|---|---|---|---|
| pool_sel | 1.138 | 2.290 | R4 578, R1 459, R2 447, R3 346, R6 233, R5 227 |
| val_sub | 379 | 755 | R4 183, R1 155, R2 147, R3 120, R5 80, R6 70 |
| test | 380 | 781 | R4 199, R1 165, R2 147, R3 120, R5 77, R6 73 |

0 solapes (`verificar_sin_solape`). Al cambiar el conjunto de grupos,
la asignación difiere de v1 — esperado y documentado; el protocolo
(misma función, misma semilla, mismos tamaños relativos) es idéntico.

## 3. Selección (macro-F1 OOF en pool_sel, StratifiedGroupKFold ×5)

| Modelo | macro-F1 OOF |
|---|---|
| **LinearSVC** | **0,9251** ← seleccionado |
| MultinomialNB | 0,5699 |

Test no participó en la selección (Varma & Simon 2006; Cawley &
Talbot 2010).

## 4. τ* (estadístico de orden, docs/04 §4.1)

Calibración sigmoid (`CalibratedClassifierCV`, cv interno
`StratifiedGroupKFold(3)`) entrenada en pool_sel → `p̂` en val_sub.

- **τ\* = 0,7787** · cobertura val_sub 0,8000 · acc. aceptados 0,9818.
- **IC95 bootstrap de conglomerados** (B=1.000, unidad=escenario):
  **[0,742 ; 0,813]** · media 0,779 · SD 0,018.
- El IC representa la **incertidumbre muestral** del estimador sobre
  `val_sub` (remuestreo de escenarios); no incluye variación del
  entrenamiento del modelo (Efron & Tibshirani 1986; Davison &
  Hinkley 1997; Cameron & Miller 2015).
- Consistencia: 0,7787 queda dentro del IC aprobado en auditoría
  ([0,754 ; 0,826]) — el τ* operativo aceptado (0,7807) sigue siendo
  válido; el valor recomputado (0,7787) lo sustituye como estimación
  puntual de la versión v2.

## 5. Evaluación única en test (781 registros — solo el modelo elegido)

**accuracy 0,9526 · macro-F1 0,9489 · weighted-F1 0,9520**

| Clase | P | R | F1 | n |
|---|---|---|---|---|
| R1 Malware | 0,982 | 0,988 | 0,985 | 165 |
| R2 Accesos no autorizados | 0,944 | 0,925 | 0,935 | 147 |
| R3 Fraude | 0,975 | 0,975 | 0,975 | 120 |
| R4 Phishing | 0,910 | 0,970 | 0,939 | 199 |
| R5 Indisponibilidad | 0,975 | **1,000** | 0,987 | 77 |
| R6 Indeterminado | 0,967 | **0,795** | 0,872 | 73 |

**Matriz de confusión** (filas=real):

```
      R1   R2   R3   R4   R5   R6
R1   163    0    0    2    0    0
R2     1  136    1    7    1    1
R3     0    1  117    2    0    0
R4     2    1    2  193    0    1
R5     0    0    0    0   77    0
R6     0    6    0    8    1   58
```

**Cobertura con τ\* aplicado al modelo final calibrado** (p̂):
0,8195 → **640 aceptados / 141 abstenciones** · acc. aceptados
**0,9906** · acc. abstenciones 0,7822 · recall aceptados: R1 1,000,
R2 0,974, R3 1,000, R4 0,994, R5 1,000, R6 0,957. Cobertura > c* por
el desplazamiento previsto al reentrenar (docs/04 §4.1) — se reporta,
no se presume (El-Yaniv & Wiener 2010).

## 6. Análisis de errores (37 errores, 4,7 %)

Confusiones frecuentes: R6→R4 (8), R2→R4 (7), R6→R2 (6), dispersos
R4↔R1/R3. Mismo patrón de v1, esperado taxonómicamente: R6 es el
residuo indeterminado (frontera con phising/accesos) y R4 absorbe
errores por vocabulario de engaño compartido. Ejemplos:
`errores_analisis.json`. R6 sigue siendo el punto débil (recall
0,795); R5 llega a recall 1,000.

## 7. Limitaciones

1. Representante E2 = variante 1 (provisional); una definición
   distinta podría mover similitudes marginales.
2. Desplazamiento de τ* al reentrenar: cobertura en test ≠ c*
   exacto — reportada (0,8195).
3. Dataset sintético con arquetipos recurrentes: métricas posible-
   mente optimistas respecto de texto real; la evaluación externa OM
   `cierta` (docs/04 §5.1) sigue pendiente como contraste.
4. R6 indeterminado: su recall bajo es estructural (clase residual);
   no se afirma cumplimiento de objetivo de recall — no existe
   umbral aprobado.
5. τ* y cobertura dependen de la calibración sigmoid — validada por
   Brier OOF, pero `p̂` de SVM calibrado es estimación paramétrica.

## 8. Reproducibilidad e integridad

- Semilla única 20261204 en partición, CV, SVC, calibración y
  bootstrap → ejecución determinista en el entorno fijado.
- `config.json` registra: u=0,70, tamaños, criterio, campos, hashes
  sha256 de los 5 lotes, versiones (sklearn 1.9.1, numpy 2.5.4,
  Python 3.12.15).
- Lotes originales intactos (sha256 re-verificados contra
  `baseline_v1/config.json`: idénticos).
- `baseline_v1/` y `auditoria_baseline/` conservados sin modificar.
- Modelos persistidos: `modelo_svm_lineal.joblib` (clasificador) +
  `modelo_svm_lineal_cal.joblib` (calibrado, para τ*/cobertura).

## 9. Bibliografía (verificada — ver informe de auditoría para detalle)

Roberts et al. 2017 *Ecography* 40(8):913–929 doi:10.1111/ecog.02881 ·
Kaufman et al. 2012 *ACM TKDD* 6(4) art.15 doi:10.1145/2382577.2382579 ·
Lee et al. 2022 *ACL* (Long) 8424–8445 doi:10.18653/v1/2022.acl-long.577 ·
Varma & Simon 2006 *BMC Bioinf.* 7:91 doi:10.1186/1471-2105-7-91 ·
Cawley & Talbot 2010 *JMLR* 11(70):2079–2107 · Platt 1999/2000 MIT
Press 61–74 doi:10.7551/mitpress/1113.003.0008 · Lin et al. 2007
*Mach. Learn.* 68(3):267–276 doi:10.1007/s10994-007-5018-6 ·
Niculescu-Mizil & Caruana 2005 *ICML* 625–632
doi:10.1145/1102351.1102430 · Guo et al. 2017 *ICML* PMLR 70:1321–1330 ·
Brier 1950 *MWR* 78(1):1–3 · Murphy 1973 *J. Appl. Meteorol.*
12(4):595–600 · El-Yaniv & Wiener 2010 *JMLR* 11(53):1605–1641 ·
Efron & Tibshirani 1986 *Stat. Sci.* 1(1):54–75
doi:10.1214/ss/1177013815 · Davison & Hinkley 1997 §3.8/§5.4 ·
Cameron & Miller 2015 *JHR* 50(2):317–372 doi:10.3368/jhr.50.2.317 ·
Cavnar & Trenkle 1994 *SDAIR-94* · Sokolova & Lapalme 2009 *IP&M*
45(4):427–437 doi:10.1016/j.ipm.2009.03.002 · scikit-learn 1.9.1 docs
(CalibratedClassifierCV, StratifiedGroupKFold).
