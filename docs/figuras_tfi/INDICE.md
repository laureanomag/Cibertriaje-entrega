# Índice de figuras del TFI — Cibertriaje

Figuras y diagramas producidos a partir de los artefactos y datos de la
**última versión funcional** (árbol de trabajo posterior al 28/11, modelo
`baseline_v3`). Ningún dato, resultado ni artefacto original fue modificado;
todas las métricas provienen de los JSON guardados, sin recalcular el test.

## A. EDA — `eda/`

| Figura | Fuente | Sección TFI sugerida |
|---|---|---|
| `eda_01_distribucion_categorias.png` | conteo sobre `data/lotes/L*/lote_*_registros.json` + `indice_lotes.json` (escenario→categoría). R6 = 439 (9,87 %) marcado bajo el mínimo 10 % | §5.3 Composición del dataset |
| `eda_02_registros_por_lote.png` | conteo directo por lote (597/594/610/1.021/1.004/623) | §5.2 Construcción del corpus |
| `eda_03_longitud_por_clase.png` | longitud en caracteres de `texto_generado` por clase (corpus completo, solo lectura) | §5.3 EDA / §5.4 control anti-atajo |
| `eda_04_pares_similitud_cross.png` | `models/baseline_v3/manifiesto_dataset_v3.json` → `pares_banda_060_070_cross` (21 pares) | §5.4 / §10.1 fuga residual |

## B. Evaluación del modelo v3 — `modelo_v3/`

| Figura | Fuente | Sección TFI sugerida |
|---|---|---|
| `mod_01_matriz_confusion.png` | `matriz_confusion_v3.json` (test n=880, estimador `pipe` SIN calibrar) | §8.1 Resultados sin calibrar |
| `mod_02_f1_por_clase.png` | `test_metricas_v3.json` (`por_clase`, macro-F1 0,9615, acc 0,9602 — `pipe`) | §8.1 |
| `mod_03_cobertura_abstencion.png` | `cobertura_v3.json` (738/142, acc 0,9851/0,7887, τ\*=0,7454 — `pipe_cal_f`) | §8.3 Operación con abstención |
| `mod_04_seleccion_estimadores.png` | `oof_metricas_v3.json` (OOF SGKF×5 en pool_sel: svm 0,9245 vs NB 0,5890) | §8.2 Selección del clasificador |
| `mod_05_anti_atajo.png` | `atajo_6_5_v3.json` — prueba de longitud marcada **degenerada/no concluyente** | §5.4 / §10.1 |
| `mod_06_analisis_errores.png` | `errores_analisis_v3.json` (`confusiones_frecuentes`, 35 errores) | §8.4 Análisis de errores |

## C. Diagramas metodológicos — `diagramas/`

Convención: relleno sólido = implementado; borde punteado naranja =
pendiente/no integrado.

| Figura | Representa (verificado en) | Sección TFI sugerida |
|---|---|---|
| `dia_01_construccion_corpus.png` | AP → matriz de plausibilidad → generación por tandas → validación → controles → dataset congelado; P-E como pendiente lateral | §5.2 |
| `dia_02_flujo_pln.png` | texto crudo → TfidfVectorizer char_wb(3,5) en Pipeline → LinearSVC → calibración → p_max; vía paralela capa léxica | §4.2 / §6.2 |
| `dia_03_entrenamiento_evaluacion.png` | fusión de grupos u\* → partición 60/20/20 → OOF selección → calibración/τ\* en val_sub → reentrenamiento → test único | §8 metodología de evaluación |
| `dia_04_umbral_abstencion.png` | decisión p_max ≥ 0,7454 → clasificado / derivada_baja_confianza → revisión humana | §6.3 / §8.3 |
| `dia_05_arquitectura_funcional.png` | Streamlit → procesar_reporte → inferencia+priorización+léxica → ficha → cola → analista; despliegue pendiente | §6 Arquitectura |
| `dia_06_circuito_atencion.png` | ingreso → ficha → bandeja ordenada → detalle → revisión → fin (sin persistencia, pendiente) | §7 Implementación / §9 |

## Advertencias de uso

- `mod_01`/`mod_02` corresponden al estimador **`pipe` sin calibrar**;
  `mod_03` al operativo **`pipe_cal_f`**. No presentarlos como la misma
  medición.
- La evaluación externa OM (macro-F1 0,1391) es de **baseline_v2**: no
  se graficó para no mezclar versiones; citarla solo como limitación (§10.1).
- Las figuras no incluyen resultados de entrenamientos nuevos: todo sale
  de los JSON de `models/baseline_v3/` y de conteos de solo lectura.
