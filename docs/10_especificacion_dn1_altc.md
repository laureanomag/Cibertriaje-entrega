# Especificación DN-1 / ALT-C — vocabulario contextual de `engano`

**Estado:** implementado (incremento aprobado con observaciones).
**Archivo de producción:** `src/relaciones.py` — sha256
`f4b3672f8757f422cbf22a73c239e0636c0d9a908bf926f2e54786db5374c0e1`.
**Base:** DF-3 O2 aprobado (`5a8acba8…`). Corpus congelado: 4.449 registros.

## 1. Objetivo y alcance

Corregir omisiones de vocabulario de la señal `engano` documentadas en
auditoría: el corpus expresa suplantación y fabricación con marcas
adjetivas («correo falso», «falso técnico», «supuesto proveedor»,
«apócrifo», «trucho») que la lista original no reconocía. El incremento
agrega **cinco patrones contextuales** a `PATRONES_SENIAL["engano"]` y
cuatro léxicos. No modifica lógica de firmeza, dimensiones, relaciones,
negaciones ni ninguna otra señal.

## 2. Léxicos autorizados (reproducción exacta)

```python
_LEX_VEC_ENGANO = (
    r"correo|mail|e-?mail|mensaje|sms|whatsapp|llamada|llamado|"
    r"notificaci[oó]n|comunicaci[oó]n|nota|carta|folleto|factura|"
    r"sitio|web|p[aá]gina|aplicaci[oó]n|app|perfil|remitente")
# «aviso», «tarjeta» y «cuenta» quedan fuera de «vector falso» por
# sus otros sentidos (falsa alarma, tarjeta clonada, cuenta de
# prueba); sí son contexto válido de «apócrifo», que solo significa
# falsificado.
_LEX_VEC_AMBIG = r"aviso|tarjeta|cuenta"
_LEX_VEC_TRUCHO = (
    r"correo|mail|mensaje|sms|whatsapp|sitio|p[aá]gina|perfil|"
    r"cuenta|llamada")
_LEX_ROL_ENGANO = (
    r"agente|emplead[oa]s?|t[eé]cnico[a-z]*|tutor|proveedor[a-z]*|"
    r"soporte|asesor[a-z]*|vendedor[a-z]*|comprador[a-z]*|"
    r"funcionario[a-z]*|inspector[a-z]*|auditor[a-z]*|representante|"
    r"ejecutivo[a-z]*|cobrador|gestor|operario|encargado|gerente|"
    r"jef[ea]s?|director[a-z]*|mesa de ayuda|cl[ií]nica|banco|"
    r"cooperadora|tesorer[ií]a|contador[a-z]*|viajante|fot[oó]grafo|"
    r"cliente|compañero|familiar|rrhh|empresa|distribuidora|organismo|"
    r"ministerio|estudio|editorial|financiera|municipio|"
    r"inform[aá]tica|tienda|gremio|[aá]rea|entidad|mutual|cooperativa")
```

Evidencia de activación en el corpus evaluado (QA final):

- **Con activaciones observadas:** `mutual` (SIN-001928 «falsa
  mutual», SIN-002574 «mutual apócrifa», SIN-003522 «supuesta
  mutual») y `membrete` (SIN-002826 «membrete apócrifo»).
- **Ampliaciones léxicas autorizadas sin activaciones en este
  corpus:** `cooperativa`, `memorándum`, `formulario` y `documento`.
  Su efecto medido en esta medición es **nulo**; se conservan como
  cobertura autorizada del léxico, no como términos validados por
  datos.

## 3. Patrones implementados (literales, en `PATRONES_SENIAL["engano"]`)

```python
rf"\b(?:{_LEX_VEC_ENGANO})s?\s+fals[oa]s?\b",            # P1′
rf"\bfals[oa]s?\s+(?:{_LEX_ROL_ENGANO})\b",              # P2
rf"\b(?:{_LEX_VEC_ENGANO}|{_LEX_VEC_AMBIG}|"
rf"{_LEX_ROL_ENGANO}|membrete|memor[aá]ndum|formulario|"
rf"documento)s?(?:\s+\w+){{0,2}}?\s+ap[oó]crif[oa]s?\b", # P3′
rf"\b(?:{_LEX_VEC_TRUCHO})s?\s+truch[oa]s?\b",           # P4
rf"\bsupuest[oa]s?\s+(?:{_LEX_ROL_ENGANO})\b",           # P5
```

- **P1′** «vector falso»: fabricación del canal («correo falso»,
  «SMS falso», «web falsa», «carta falsa»). Excluye
  `aviso|tarjeta|cuenta`.
- **P2** «falso rol»: suplantación de persona/entidad («falso técnico»,
  «falso agente», «falsa mesa de ayuda»).
- **P3′** «apócrifo contextual»: exige vector, rol/entidad o instrumento
  (`membrete|memorándum|formulario|documento`) a ≤2 palabras.
  `aviso|tarjeta|cuenta` sí son contexto válido aquí porque «apócrifo»
  no admite el sentido «falsa alarma».
- **P4** «vector trucho»: fabricación («mail trucho», «SMS trucho»).
  Excluye por léxico «versión/software trucho» (piratería).
- **P5** «supuesto rol»: suplantación sospechada por el denunciante
  («supuesto técnico», «supuesto proveedor»). La estructura exige rol
  adyacente: «en el supuesto de que…» y «supuesta deuda» no matchean.

**Excluidos del incremento:** P6 («simulaba ser» — enmascaramiento
T1036, no suplantación de emisor; FP semántico confirmado en
SIN-000281), comillas («del "banco"», 195 registros — segundo
incremento aparte), «atribuido a» (34), «supuesta +cosa» (20),
`falso`/`supuesto` desnudos.

## 4. Señal vs. clasificación vs. causalidad

- La señal `engano` afirma que **el texto describe un engaño**; no
  clasifica el incidente ni afirma que el engaño lo causó.
- El estado `firme` del bloque phishing significa **engaño confirmado
  en el texto** (regla preexistente, `relaciones.py` l. ~739), no
  phishing completo identificado ni daño atribuido al engaño.
- Toda relación automática es `coocurrencia` (DF-4); la causalidad
  (`mecanismo`/`consecuencia`/`efecto`) solo la confirma revisión
  humana.

## 5. Resultados: simulación y medición real (coincidencia exacta)

| Métrica | Baseline DF-3 | ALT-C simulado | Medición real |
|---|---|---|---|
| firme / orientativo / none | 2 336 / 413 / 1 700 | 2 512 / 360 / 1 577 | **2 512 / 360 / 1 577** |
| nuevos `engano` | — | 404 | **404** |
| none→firme / orient→firme | — | 123 / 53 | **123 / 53** |
| `malware_como_carga` | — | +99 | **+99** (52 sin mod. · 10 pres. · 2 mixta · 35 remota) |
| R3 / R2 / R4 | — | +119 / +20 / +20 | **+119 / +20 / +20** (todas `coocurrencia`) |
| Inventario `none` 127 | — | 123 | **123** |
| `casos.json` | — | sin cambios | **hash idéntico** |

Pruebas: **140 aprobadas + 1 `xfail`** en `test_relaciones.py`
(hash vigente `e3308c58…`). Suite completa — ejecución de Devin
(env `cibertriaje`, Python 3.12.15): **560 passed, 11 skipped,
1 xfailed, 0 fallos**. Ejecución independiente de Claude
(Python 3.14.6): **559 passed, 11 skipped, 1 xfailed, 1 fallo**
atribuible a la ausencia de `psycopg` en su entorno — ambiental, no
de la implementación; las dos ejecuciones no son idénticas y se
informan por separado. SHA256SUMS: 248/248.

## 6. Limitaciones aceptadas (seis, con magnitud)

1. **`engano` solo basta para `firme`** (regla preexistente): +123
   none→firme; **6 firmes sin dimensiones** (SIN-000137, 000183,
   000298, 002148, 002171, 003563) + **18 solo-`suplantacion`**
   (SIN-000090, 000207, 000258, 000970, 001219, 001234, 001235,
   001437, 001438, 001667, 002043, 002050, 002120, 002197, 002989,
   003151, 003866, 004034). Condición ya existente: 34+76=110 firmes
   delgados en baseline → 40+94=134.
2. **`malware_como_carga` sin canal remoto**: 62 de los 99 nuevos (52
   sin modalidad + 10 solo presencial) — «falso técnico conecta
   pendrive» etiqueta «phishing con malware» por la regla DF-1
   (engaño+malware); cumple `docs/09` §2.3 literal.
3. **Relaciones**: todas `coocurrencia`; verificado 0 automáticas de
   otro tipo.
4. **22 registros con suplantación sin evidencia de inducción causal
   quedan firmes**: SIN-000205, 000207, 000293, 000297, 000298, 000299,
   000301, 000302, 000319, 000338, 000380, 000381, 001445, 002175,
   002197, 002199, 002268, 002269, 002336, 002371, 003433, 003440.
   La suplantación está afirmada en el texto; la causalidad queda
   para revisión humana.
5. **`engano` sin guarda de negación** (`_SENIALES_NEGABLES` intacto):
   «no recibí ningún correo falso» dispara firme — `xfail` estricto en
   tests; corrección diferida a etapa dedicada.
6. **Exclusiones**: SIN-000281 (P6, enmascaramiento); SIN-001881,
   001958, 002531 («aviso falso» — fabricación real pero sentido
   ambiguo; la variante contextual «aviso falso dentro de la app» es
   incremento futuro posible, no implementado).

**Observación adicional (QA):** «el supuesto técnico que luego resulta
ser el real» — P5 dispara por la forma léxica aunque el texto revele
legitimidad posterior; sin registros de ese tipo en el corpus, es
riesgo prospectivo documentado.

## 7. Alcance real de las pruebas de regresión

Las cinco pruebas `test_dn1_reg_*` son **casos sintéticos inspirados
en registros del corpus** — fragmentos recortados de los textos, no
reproducciones literales. No garantizan por sí solas el estado
integral de esos registros:

- SIN-002050, SIN-002120, SIN-003151 y SIN-003866 **sí** llevan
  `suplantacion` en sus dimensiones con el texto completo; en los
  fragmentos recortados de las pruebas la dimensión queda vacía.
  Por eso la aserción acepta dims ⊆ {`suplantacion`} y no la
  igualdad.
- La verificación de los 22 casos discutibles, las dimensiones y
  las relaciones se hizo por **medición sobre textos completos**
  (`despues_dn1`), no mediante estas pruebas.
- Las pruebas no fijan literalmente los registros del corpus; fijan
  el comportamiento aprobado de las familias y limitaciones.

## 8. Verificación

- `relaciones.py` `f4b3672f…` · `test_relaciones.py` `e3308c58…`
- Medición: `Temp\devin_linea_base_df1_df4\despues_dn1\`
  (`registros.jsonl` `80d565d8…`).
- Inventario de los 127 `none` revisado individualmente:
  123 justificados por suplantación/fabricación real; 4 excluidos
  (§6.6).
