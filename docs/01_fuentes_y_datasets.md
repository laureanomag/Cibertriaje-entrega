# 01 · Fuentes y datasets: auditoría de solo lectura

**Fecha de ejecución:** 2026-10-25.
**Notebook:** `notebooks/01_eda/02_auditoria_fuentes.ipynb`, ejecutado completo, sin errores.
**Revisiones y SHA-256 de los archivos:** ver `data/README.md`.

**Marcas:**
- **[F]** declarado por la fuente (documentación, MANIFEST, licencia).
- **[O]** resultado producido por el notebook 02.
- **[M]** revisión manual hecha fuera del notebook (se indica en cada caso).
- **[P]** decisión o propuesta del proyecto.
- **[?]** pendiente.

**Las equivalencias con las seis categorías son provisionales.** Se calculan según la especificación aprobada y **no constituyen un reetiquetado definitivo**. Las inciertas quedan pendientes de revisión manual.

## 1. Qué se ejecutó y qué queda pendiente

| Tarea | Estado |
|---|---|
| Descarga con revisión fijada y SHA-256 | Ejecutada |
| Verificación de integridad (SHA-256 propios y del MANIFEST de Open-MalSec) | Ejecutada: 27 de 27 archivos coinciden; 20 de 20 coinciden con el MANIFEST |
| Conteos por fuente, subconjunto, etiqueta e idioma | Ejecutada |
| Textos vacíos o breves | Ejecutada |
| Duplicados exactos y similitud con el vecino más cercano | Ejecutada (descriptiva; no se fijó un umbral de casi duplicado) |
| Familias y variantes; registros codificados por IA | Ejecutada |
| Distribución de equivalencias ciertas, inciertas y excluidas | Ejecutada (provisional) |
| Revisión manual de las equivalencias inciertas y de los `ddos` | **Pendiente** |
| Umbral de casi duplicado para la partición | **Pendiente** |
| Conjunto manual de evaluación en español | **Retirado** (28/11/2026, por autorización de Magalí; el protocolo deja de ser requisito activo — bitácora, entrada 2026-11-28) |
| Entrenamiento, generación de datos, reetiquetado definitivo | **No realizados**, por diseño |

## 2. Open-MalSec

### 2.1 Estructura y etiquetas

- **[F]** Release v2.0; 20 subconjuntos; 1.104 filas declaradas.
- **[O]** 1.104 registros cargados, con 1.104 `id` únicos. Las filas de cada subconjunto coinciden con el MANIFEST.
- **[O] Esquemas:**

  | Esquema | Registros | Subconjuntos | Texto canónico (representación aprobada 22/11/2026) | Etiquetas |
  |---|---:|---|---|---|
  | Estructurado v2 | 890 | 16 | `input.subject + " " + input.message` | `output.classification`, `output.threat_type`, `metadata.record_family` |
  | Plano | 162 | `ai-agents-social-phishing`, `botnet-ddos-misc`, `common-malware-vectors` | `Input` completo | `Metadata.threat_type`; **sin** `classification` |
  | Estructurado compat | 52 | `ceo-hr-phish-invoice-scam` | `input.subject + " " + input.message` | `classification` y `threat_type`; **sin** familia |

  La representación canónica la implementa `texto_canonico` en `src/extraccion_openmalsec.py` (aprobada el 22/11/2026): excluye `attachment`, `instruction`, `output`, `metadata`, `context`, `actor` y `case_reference`. **Nota:** las cifras de longitud y similitud de §2.2–§2.3 provienen de la ejecución con la representación anterior (solo `message`); su recálculo con la representación vigente queda pendiente.

- **[O] `classification`:** malicious 737 · benign 125 · suspicious 80 · sin valor 162 (los registros de esquema plano). Por subconjunto coincide con el `class_distribution` del MANIFEST.
- **[O]** Los `threat_type` por subconjunto coinciden con los `top_threat_types` del MANIFEST. La tabla completa está en el notebook (§2).
- **[O] Procedencia:**
  - `provenance = synthetic_curated` en 991 registros; sin valor en 113 (`botnet-ddos-misc` y `ceo-hr-phish-invoice-scam`);
  - `synthetic = True` en los 890 registros estructurados v2.
- **No se observaron incidentes reales identificables.**

### 2.2 Idioma y longitud

- **[O] Idioma declarado:** `en` en 50 registros (`ai-agents-social-phishing`); ningún otro registro lo declara.
- **[O] Idioma según la heurística de palabras funcionales:** `en` 1.097 · indeterminado 7 · `es` 0.
  - La heurística **no es un detector validado**.
  - **No se encontraron textos en español.**
- **[O] Longitud en palabras:** ningún texto vacío ni de 5 palabras o menos; 7 textos de 10 palabras o menos.
  - Mínimo 10 · percentil 5: 13 · mediana 17 · percentil 95: 24 · máximo 28.
  - Son mensajes o descripciones de telemetría **muy breves**.

### 2.3 Duplicados, familias y plantillas

- **[O] Duplicados exactos:**
  - con normalización simple: 764 textos distintos; 425 registros en 85 grupos duplicados;
  - **enmascarando los dígitos: 532 textos distintos para 1.104 registros**; 715 registros en 143 grupos;
  - ningún texto aparece en más de un subconjunto.
- **[O] Familias:**
  - 178 familias, **todas con exactamente 5 variantes**;
  - **143 de las 178 tienen un único texto** si se enmascaran los dígitos; las otras 35 tienen 5 textos distintos.
- **[O] Sin `record_family`:** `ai-agents-social-phishing` 50, `botnet-ddos-misc` 61, `ceo-hr-phish-invoice-scam` 52 y `common-malware-vectors` 51.
- **[O] Contexto repetido:** en los registros estructurados v2 hay 5 `case_reference` y 5 organizaciones, y cada organización aparece 178 veces. Confirma que esos campos **no deben usarse como texto** del modelo.
- **[O] Similitud con el vecino más cercano** (coseno TF-IDF de n-gramas de caracteres, 3 a 5):

  | Intervalo | [0; 0,5) | [0,5; 0,7) | [0,7; 0,8) | [0,8; 0,9) | [0,9; 0,95) | [0,95; 0,99) | [0,99; 1] |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | Registros | 212 | 14 | 74 | 172 | 177 | 30 | 425 |

  - En los 890 registros con familia, el vecino más cercano es **siempre de la misma familia**: 890 de 890.
  - 1.023 de 1.104 tienen su vecino más cercano en el mismo subconjunto.
  - En los subconjuntos sin familia, la similitud máxima es baja: el máximo va de 0,357 (`botnet-ddos-misc`) a 0,679 (`ai-agents-social-phishing`). **No se comportan como familias de plantillas.**

### 2.4 Equivalencias provisionales

- **[O] Estado:** cierta 420 · incierta 242 · excluida 427 · **sin definir 15**.
- **[O] Motivos de exclusión:** subconjunto fuera de alcance 160 · benign 125 · suspicious 80 · tipo fuera de alcance 62.
- **[O] Equivalencias ciertas por categoría:**

  | Categoría provisional | Registros | Grupos de partición\* | Textos distintos (sin dígitos) |
  |---|---:|---:|---:|
  | Phishing | 153 | 26 | 81 |
  | Malware y ransomware | 121 | 12 | 97 |
  | Fraude y estafa en línea | 85 | 16 | 29 |
  | Accesos no autorizados | 56 | 12 | 12 |
  | Indisponibilidad del servicio | 5 | 1 | 1 |
  | Actividad anómala | 0 | — | — |

  \* Grupo = `record_family`. En los subconjuntos sin familia, el notebook cuenta el subconjunto entero como un solo grupo, que es el criterio más conservador. Con 2.3 a la vista, esos registros podrían agruparse de a uno.

- **[O] Sin definir en la especificación** (necesita decisión): `phishing-email-inbound / malware_delivery` (5), `phishing-email-inbound / mfa_fatigue` (5) y `discord-social-engineering / oauth_phishing` (5). Las filas de `phishing-email-inbound` que no se habían inspeccionado antes de esta etapa contenían estos tipos.
- **[O] Inciertas:** 242 registros. La lista por subconjunto y `threat_type` está en el notebook (§5). Incluyen los 30 `ddos`, que se deciden registro por registro según D-A.

## 3. VCDB

### 3.1 Estructura y procedencia

- **[F]** Licencia CC BY-SA 4.0. El archivo unido excluye unas 5.000 brechas de tipo web skimmer (`NOTE.txt`).
- **[O]** El zip contiene `vcdb_1-of-1.json` (21.541.502 bytes): 10.047 registros.
  - 10.003 `incident_id` únicos y 10.044 `master_id` únicos. **[?]** No investigué el origen de los identificadores repetidos.
- **[O] Versiones del esquema:** 1.4.0 (9.907) · 1.4.1 (111) · 1.3.7 (26) · 1.3.5 (2) · 1.3.6 (1).
- **[O] Codificados por IA ("Encoded by AI"):** 10.
- **[O] Texto utilizable:** el campo `summary`. El resto del registro son datos estructurados VERIS (`action`, `attribute`, `victim`, `timeline`, etc.).

### 3.2 Idioma, longitud y cobertura geográfica

- **[O] Longitud del `summary`:** 519 vacíos · 1.975 con 5 palabras o menos · 3.172 con 10 palabras o menos.
  - Mediana 22 · percentil 95: 328 · máximo 2.826.
- **[O] Idioma heurístico** (9.528 resúmenes no vacíos): `en` 8.114 · indeterminado 1.407 · `es` 7.
  - **[M]** Revisé a mano los 7 marcados como `es` (sus `incident_id` están en el notebook): **los 7 están en inglés**. Son falsos positivos de la heurística.
  - **No se encontraron textos en español.**
- **[O] Países de la víctima:** 140 distintos.
  - Principales: US 7.326 · GB 577 · CA 371 · "Unknown" 221 · AU 166 · IN 138 · NZ 103 · JP 66 · CN 66 · IE 61.
  - **Argentina (AR): 13 registros, los 13 en inglés según la heurística.**
- **[O] Año del incidente:** mínimo 1971 · mediana 2014 · máximo 2026.

### 3.3 Acciones VERIS

- **[O] Categorías de acción por registro:** 1 (8.302) · 2 (1.489) · 3 (250) · 4 (5) · 5 (1).
- **[O] Frecuencia de cada categoría:** hacking 3.368 · error 2.681 · misuse 1.789 · malware 1.647 · physical 1.626 · social 647 · unknown 287 · environmental 10.

### 3.4 Duplicados y campañas

- **[O] Duplicados exactos** (9.528 resúmenes no vacíos): 8.329 textos distintos; 1.277 registros en 78 grupos duplicados.
- **[O] Frecuencias más altas de un mismo resumen:** 747, 88, 59, 33, 32, 27, 22, 18, 14 y 13. **1.087 registros** tienen un resumen que se repite 10 veces o más.
  - **[M]** El resumen repetido 747 veces es *"MOVEit vulnerability exploited. Data stolen."*. Esos registros están codificados como `hacking` + `malware` (Backdoor, Backdoor or C2, Ransomware). Los repetidos 88 y 59 veces corresponden a campañas (Red October, MiniDuke).
- **[O] Referencias compartidas:** 2.351 registros comparten exactamente la misma referencia con otro registro (180 referencias distintas).
- **[O] Similitud con el vecino más cercano:**

  | Intervalo | [0; 0,5) | [0,5; 0,7) | [0,7; 0,8) | [0,8; 0,9) | [0,9; 0,95) | [0,95; 0,99) | [0,99; 1] |
  |---|---:|---:|---:|---:|---:|---:|---:|
  | Registros | 6.313 | 1.445 | 259 | 148 | 40 | 31 | 1.292 |

### 3.5 Equivalencias provisionales

- **[O] Estado:** cierta 2.438 · incierta 1.532 · excluida 5.548 · sin texto 519 · excluida por IA 10.
- **[O] Equivalencias ciertas por categoría:**

  | Categoría provisional | Registros | Resúmenes distintos | En resúmenes repetidos 10 veces o más | Mediana de palabras |
  |---|---:|---:|---:|---:|
  | Malware y ransomware | 1.638 | 694 | 918 | 5 |
  | Accesos no autorizados | 582 | 534 | 46 | 23 |
  | Indisponibilidad del servicio | 145 | 109 | 33 | 9 |
  | Phishing | 73 | 73 | 0 | 31 |
  | Fraude y estafa en línea | 0 (por diseño: sus equivalencias son inciertas) | — | — | — |
  | Actividad anómala | 0 | — | — | — |

- **[O]** 1.365 de las ciertas tienen más de una categoría posible (subconjunto VCDB-multiacción).
- **[O]** 166 registros tienen `hacking.DoS`.
- **[O]** 2 de las ciertas tienen víctima en Argentina.
- **[P] Cómo el notebook aplicó la especificación** (tres decisiones que necesitan confirmación):
  1. **Accesos cierta** solo con las variedades que nombra la especificación: Use of stolen creds, Brute force, Exploit vuln y SQLi. Las demás variedades de `hacking` (excepto DoS, Scan network y Profile host) se marcaron como **inciertas**.
  2. **`hacking.DoS` cierta solo si `attribute.availability`** incluye Interruption o Degradation. Es la forma de aplicar D-A (degradación observada) con los campos de VERIS.
  3. **`malware` cuyas variedades se reducen a Adminware, o vacías → incierta.**

## 4. Problemas encontrados

1. **Open-MalSec tiene poca diversidad efectiva.** Son 532 textos distintos (enmascarando dígitos) para 1.104 registros. Entre las ciertas, Accesos tiene **12 textos distintos** e Indisponibilidad **1**. Open-MalSec **no puede sostener por sí solo** esas dos categorías.
2. **Hay 15 registros de Open-MalSec con tipos no contemplados** en la especificación (§2.4).
3. **En VCDB, una sola campaña domina la categoría Malware:** 918 de las 1.638 ciertas de Malware están en resúmenes repetidos 10 veces o más, y uno solo se repite 747 veces. Si se evaluara sin eliminar duplicados, el resultado de esa categoría reflejaría sobre todo ese texto.
4. **Los resúmenes de VCDB en Malware son muy breves:** mediana de 5 palabras. 519 resúmenes están vacíos.
5. **VCDB no tiene ninguna equivalencia cierta para Fraude ni para Actividad anómala**, y solo 73 para Phishing.
6. **[?]** Hay una discrepancia entre los 10.047 registros del archivo unido y los 10.597 archivos de `validated/`, y hay `incident_id` repetidos (10.047 registros, 10.003 únicos).
7. **El disco C: tenía 13 GB libres** (95 % de uso) al momento de la descarga. La descarga usó unos 6,4 MB.

## 5. Limitaciones de la evaluación con VCDB

**[P] VCDB no es evidencia suficiente de rendimiento en reportes argentinos en español.**

| Dimensión | Limitación observada |
|---|---|
| **Idioma** | No se encontraron textos en español [O, M]. Un modelo entrenado en español solo puede evaluarse con VCDB en un experimento bilingüe; la evaluación no mide el rendimiento en español |
| **Estilo** | Son resúmenes periodísticos o de analista, en tercera persona y a menudo muy breves (Malware: mediana de 5 palabras) [O]. No son reportes de una víctima ni de una mesa de ayuda |
| **Procedencia** | Incidentes publicados en medios, con predominio de EE. UU. (7.326 de 10.047). Solo 13 casos con víctima argentina, todos en inglés [O]. Hay campañas que generan muchos registros iguales (MOVEit: 747) [O, M] |
| **Cobertura de categorías** | Hay ciertas para Malware, Accesos, Indisponibilidad y Phishing. **No hay ninguna para Fraude ni para Anómala** [O]. Predominan las acciones *error*, *misuse* y *physical*, que quedan fuera de alcance [O] |

## 6. Combinación de fuentes que sigue en pie, según la evidencia

- **Entrenamiento principal:** reportes sintéticos propios en español. **[P]** La auditoría refuerza esta decisión: ninguna fuente aporta texto en español, y Open-MalSec tiene poca diversidad en Accesos e Indisponibilidad.
- **Open-MalSec:** experimento complementario (M5), solo con las ciertas, partido por `record_family` y usando la representación canónica aprobada (estructurado: `subject + message`; plano: `Input`). **[Actualización 2026-11-28 — propuesta pendiente de aprobación:]** `docs/04` v2 (§5) propone que las equivalencias `cierta` de Open-MalSec sean también el conjunto de evaluación sobre «datos públicos» que exige el anteproyecto, con alcance declarado limitado a los tipos equivalenciados (no desempeño sobre reportes reales ni evaluación completa de las seis clases). El rol M5 sigue vigente como complementario.
- **VCDB — rol de evaluación revocado el 28/11/2026 por autorización de Magalí.** VCDB no tiene ningún rol activo en la evaluación; queda únicamente como antecedente exploratorio documentado en las §3–§5. (Revoca el rol «solo evaluación bilingüe complementaria» y la forma de informe prevista en §8.1, puntos 4–5.)

## 7. Preparación del conjunto manual de evaluación en español — **RETIRADO**

> **Retirado el 28/11/2026 por autorización expresa de Magalí.** El conjunto
> manual deja de ser un requisito metodológico activo; el contenido de esta
> sección y el protocolo de `docs/03_protocolo_conjunto_manual.md` se conservan
> solo como antecedente histórico (bitácora, entrada 2026-11-28). Nunca se creó
> ningún archivo ni ningún texto.

Protocolo propuesto **[P]** *(retirado)*. Todavía no se creó ningún archivo ni ningún texto.

1. **Independencia:**
   - lo redacta una persona, **sin usar el generador de datos sintéticos** y **sin ver sus prompts ni plantillas**;
   - se redacta y se congela (commit con hash) **antes** de diseñar los prompts de generación.
   - Si eso no es posible, se registra el orden real en que se hizo.
2. **Contenido:**
   - reportes en español con los campos de la ficha, inspirados en descripciones públicas (avisos del BCRA, CERT.ar, ESET), **parafraseadas y sin copiar**;
   - **cada caso se identifica como hipotético**;
   - cubre las 6 categorías, casos límite de la especificación (§4.2 y §4.3) y algunos casos fuera de alcance (R0) para la evaluación fuera de distribución.
   - **No incluye grooming.**
3. **Tamaño:** se fija antes de redactar, con una justificación de tiempo y de la cantidad mínima de casos por clase. **No se fija en este documento.**
4. **Etiquetado:** con la regla R y los campos de la especificación; doble anotación temporal de una muestra (D7); casos ambiguos en un subconjunto aparte.
5. **Uso:** **solo** para la evaluación final. No se usa para elegir modelos, umbrales ni alternativas.
6. **Ubicación propuesta:** `data/manual/`. Está excluida de Git por el `.gitignore` actual; **hay que decidir** si este conjunto propio se versiona.

## 8. Decisiones

### 8.1 Decisiones aprobadas por la autora (2026-10-25) [P]

1. **`mfa_fatigue` → Accesos no autorizados (cierta) solo si el texto confirma que se aprobó la solicitud de MFA**; si no, incierta. Coincide con `docs/02` §6.3 (Accesos consumado).
2. **`malware_delivery` → incierta**, en todos los subconjuntos.
3. **`oauth_phishing` (Discord) → Phishing (cierta) solo si el texto satisface la definición de la categoría** (`docs/02` §2: suplantación para que la víctima revele credenciales, códigos o datos); si no, incierta.
4. **Se confirman las tres reglas de aplicación de §3.5 para VCDB:**
   - Accesos cierta solo con evidencia según la especificación (variedades Use of stolen creds, Brute force, Exploit vuln y SQLi);
   - `hacking.DoS` cierta solo con interrupción o degradación explícita en `attribute.availability`;
   - `malware` con variedades vacías o reducidas a Adminware → incierta.
5. **VCDB se informa de dos formas:** con todos los registros y con los resúmenes duplicados controlados.
   - **Criterio de control de duplicados:** se agrupan los registros con resumen no vacío cuyo texto normalizado es idéntico (función `normalizar` del notebook 02: minúsculas y espacios consecutivos reducidos a uno). Cada grupo cuenta como **un solo caso** de evaluación. Con esa normalización hay 8.329 textos distintos entre 9.528 resúmenes no vacíos [O, §3.4].
   - **Los registros originales no se eliminan:** el control de duplicados es una vista calculada sobre los archivos descargados, que no se modifican.
   - **[?]** Falta decidir qué hacer si los registros de un mismo grupo tienen equivalencias distintas entre sí (no se cuantificó). Si todos tienen la misma, la elección del representante no cambia las métricas, porque el modelo solo recibe el texto.
   - **[?]** Este criterio controla duplicados exactos, no casi duplicados (ver 8.3).
   - **[Actualización 2026-11-28:]** el rol de evaluación de VCDB fue **revocado por autorización de Magalí** (ver §6). Los puntos 4 y 5 se conservan como antecedente de las reglas exploradas; ya no rigen ninguna evaluación.
6. **El conjunto manual en español — retirado el 28/11/2026 por autorización de Magalí.** El protocolo de `docs/03_protocolo_conjunto_manual.md` y el preliminar de §7 quedan sin efecto como requisitos y se conservan solo como antecedente (bitácora, entrada 2026-11-28).

### 8.2 Estado de aplicación

- **Las decisiones 1, 3 y 5 todavía no se aplicaron en el notebook 02.** Las cifras de §2.4 (incluidos los 15 registros "sin definir") y de §3.5 corresponden a la ejecución **anterior** a estas decisiones. Para actualizarlas hace falta modificar el notebook, con autorización.
- **[O]** Las decisiones 1 y 3 alcanzan también a registros que el notebook hoy cuenta como **ciertos sin revisar el texto**: `mfa_fatigue` en `cloud-saas-identity-attacks` (Accesos) y `oauth_phishing` en `phishing-email-inbound` (Phishing). Al aplicarlas, esos registros pasan a depender de lo que afirme cada texto, y las cifras de equivalencias ciertas de §2.4 pueden bajar.
- La decisión 2 coincide con el criterio que ya aplicaba el notebook a `malware_delivery` en los demás subconjuntos; los 5 registros de `phishing-email-inbound` figuran todavía como "sin definir".
- La decisión 4 coincide con lo que ya aplica el notebook (§3.5).

### 8.3 Decisiones que siguen pendientes [?]

1. **Umbral de casi duplicado** para Open-MalSec y los datos sintéticos, a partir de las distribuciones de 2.3.
2. **Revisión manual de las equivalencias inciertas**, incluidos los 30 `ddos` (D-A).
3. **Discrepancia** entre los 10.047 registros del archivo unido de VCDB y los 10.597 archivos de `validated/`, e `incident_id` repetidos (§3.1). *(Sin efecto práctico desde la revocación del rol de evaluación de VCDB, 28/11/2026: queda registrado por completitud.)*
4. **Grupos con equivalencias distintas** en el control de duplicados de VCDB (8.1, punto 5). *(Igual que el punto 3: pendiente histórico sin efecto tras la revocación.)*
