# 07 · Contrato de generación sintética (Claude Pro) — cierre de G5

> **Estado: contrato preparado el 28/11/2026 — no ejecutado.** Este
> documento fija la especificación reproducible con la que **Claude Pro**
> generará los textos del lote sintético. **Ningún dato se generó todavía.**

## 1. Decisión G5 (registro)

- **Herramienta generativa:** **Claude Pro** (Anthropic), en modalidad
  **interactiva** (sesión de chat), como generador principal — decisión de
  Magalí del 28/11/2026.
- **Respaldo institucional:** el artículo 10 del Reglamento TFI 2026
  contempla expresamente la generación de datasets sintéticos mediante
  herramientas de IA cuando no se dispone de datos reales por restricciones
  de confidencialidad (criterio comunicado por la autora el 28/11/2026).
  **No existe una autorización individual adicional** — tampoco se exige:
  la consulta al tutor sobre el art. 10 deja de ser un requisito previo.
  **Pendiente documental:** el texto del Reglamento TFI no está en el
  repositorio; verificar la cita literal de los art. 10 y 11 e incorporar
  una copia o referencia archivada antes del informe.
- **Lo que queda decidido con G5:** herramienta (Claude Pro), modalidad
  (interactiva), responsables (Claude genera, Devin valida, Magalí revisa
  la muestra P-E), especificación de salida y de controles (este
  documento). **Lo que sigue pendiente es operativo, no metodológico**
  (§10 de este documento).

## 2. Roles y división de controles

| Control | Quién lo ejecuta | Naturaleza |
|---|---|---|
| Afirmar los hechos de la firma en el texto | Claude Pro | autocontrol del generador — **no** es validación independiente |
| Usar solo vocabularios controlados y marcadores | Claude Pro | autocontrol del generador |
| Variar estilo, registro y formulación por variante | Claude Pro | tarea asignada |
| `validar_lote` (firma única, coherencia de variantes, dedup, ids opacos, marcadores, `grupo_particion`, trazabilidad) | **Devin** | validación estructural independiente |
| Detección de duplicados exactos y fusión por `u` | **Devin** | independiente (`src/particion_agrupada.py`, E2 pendiente) |
| Hash SHA-256 y congelado del lote | **Devin** | independiente |
| Reanotación ciega de la muestra P-E (n=30) | **Magalí** | revisión humana independiente (P-E aprobada) |
| Verificación semántica texto↔firma | **nadie automáticamente** — solo la muestra P-E | limitación declarada (P-D) |

La revisión que Claude Pro haga de sus propios textos **no cuenta como
validación independiente**: sus autocontroles reducen errores pero no
sustituyen `validar_lote` ni la muestra P-E.

## 3. Entrada: plan de lote (determinista, producido por Devin)

- `planificar_lote(semilla=S)` (`src/generador_sinteticos.py`) produce:
  firmas únicas por categoría, `escenario_id` opacos (`ESC-######`),
  atributos del reporte sorteados por escenario y `n_variantes ∈ [1,3]`.
- **S** se elige y registra en `config_generacion` al ejecutar el plan
  (pendiente operativo §10; es parámetro, no decisión metodológica).
- Claude Pro **no elige ni modifica** firmas, escenarios ni atributos:
  recibe el plan y redacta textos. Toda desviación del plan es descarte.

## 4. Cantidades y distribución (verificadas contra `docs/04` §3 y anteproyecto p. 5)

- **300 escenarios** (opción B aprobada, G4): **R4 75 · R2 60 · R1 60 ·
  R3 45 · R5 30 · R6 30** — proporciones 25/20/20/15/10/10 del
  anteproyecto p. 5.
- **Registros:** uno por variante; `n_variantes` lo fija el plan con
  `rng.randint(1, 3)` — uniforme en {1,2,3} por escenario
  (`construir_escenarios`, verificado en código) → esperanza 2/escenario,
  total esperado **~600** (rango 300–900); el número exacto queda fijado
  por el plan y se reporta junto al número de escenarios («variantes
  multiplican registros, no información»).
- **Sin controles negativos** R0/pendiente (decisión de la autora, G3 §2.2).

## 5. Esquema de salida por registro — procedencia inequívoca de cada campo

El dataclass es `Registro` (`src/generador_sinteticos.py:405`) + anotación
`docs/02` §6.1. **Tres procedencias; ningún campo tiene otra fuente:**

### 5.1 Provenientes del plan (`planificar_lote` + `sortear_atributos` — los copia Devin; Claude Pro nunca los elige ni modifica)

- **Identidad y diseño:** `id` (`SIN-000001`…, asignado por Devin),
  `escenario_id`/`grupo_particion` (opacos `ESC-######`), `variante`,
  `semilla`, `config_generacion`.
- **Intención de la firma:** `categoria_intencionada`,
  `estado_hecho_intencionado`, `vector_intencionado`, `roles`. Los demás
  componentes de la firma (`causa`, `efectos`, `accion_solicitada`) viven
  en el plan y son trazables por `escenario_id` — no se duplican por
  registro.
- **Atributos del reporte sorteados** (matriz G3, misma distribución para
  las seis clases): `canal_recepcion`, `sector`, `perfil_redactor`,
  `horario_reporte`, `usuarios_afectados` (mapea 1:1 a `alcance` por
  `ALCANCE_POR_USUARIOS`).

### 5.2 Producidos por la redacción (Claude Pro redacta; Devin asienta en el `Registro`)

- `texto` — único artefacto que Claude Pro escribe, bajo PROMPT-01.
- `fecha_hora`, `sistema_afectado`, `impacto` — **el plan no los sortea**
  (no están en `ATRIBUTOS_COMPARTIDOS` ni en `Firma`): se completan desde
  el contenido del reporte, coherentes con la firma. **No existe lista
  controlada vigente** para `sistema_afectado`/`impacto` — pendiente
  §10 si se decide cerrar vocabulario.

### 5.3 Reservados para anotación humana (vacíos en la generación — **no son salida ni verificación de Claude Pro**)

`categoria_principal`, `estado_hecho`, `regla_aplicada`,
`evidencia_textual` quedan **vacíos** en el lote generado: los completa la
revisión humana (reanotación ciega P-E y adjudicación §8.3 de `docs/02`).
La categoría que porta el registro es la **objetivo por construcción**
(`categoria_intencionada`); ninguna regla se aplica registro por registro
(P-D aprobada). Claude Pro **no** verifica ni adjudica etiquetas.

### 5.4 `roles` — modelo G6 aprobado (multivaluado, sin simplificar)

`roles` es un **conjunto de pares `(actor, mecanismo)`** — ejes separados
(«quién actúa» × «cómo opera»); un escenario lleva **un par por cada
agente con acción afirmada** (`docs/04` §1.1, aprobado 28/11/2026):

- **Actores (definición operativa):** `tercero` (externo no autorizado) ·
  `victima` (reportante cuando **ejecuta**: instala, entrega, paga,
  aprueba) · `usuario_interno` (privilegios propios, §5.8) · `proveedor`
  (externo no malicioso en su rol) · `proceso_interno` (falla sin actor) ·
  `indeterminado` (inatribuible).
- **Mecanismos:** `directo` · `engano` · `abuso_privilegios` · `ninguno` ·
  `indeterminado` (solo con actor `indeterminado` o `usuario_interno`).
- **Regla de asignación:** la víctima solo aparece si ejecuta;
  `indeterminado` solo cuando **ningún** agente es atribuible — no se
  mezcla con roles determinados.
- **Combinaciones válidas por categoría** (`ROLES_POR_CATEGORIA`):

| Categoría | Conjuntos de roles admitidos |
|---|---|
| R4 | {tercero·engano} ± {victima·engano} |
| R2 | {tercero·directo} ± {victima·engano} |
| R1 | {tercero·directo} \| {tercero·engano} ± {victima·engano} |
| R3 | {tercero·engano} ± {victima·engano} |
| R5 | {proceso_interno·ninguno} \| {tercero·directo} |
| R6 | {indeterminado·indeterminado} \| {tercero·directo} \| {usuario_interno·abuso_privilegios} |

Las sub-opciones G6-2/3/4 quedan propuestas pendientes — no se aplican.

### 5.5 Valores admitidos y marcadores

El texto debe **sostener** las listas controladas (nunca violarlas):
`vector` ∈ `VECTOR_CONTROLADO` restringido por `VECTOR_POR_CATEGORIA` (R6
sin restricción); `causa` ∈ `CAUSA_CONTROLADA`; `efectos` ∈ `EFECTOS` con
`ninguno`/`desconocido` excluyentes; `estado_hecho` ∈ `{intento,
consumado, desconocido}`; `accion_solicitada` ∈ `ACCION_SOLICITADA` (∪ ∅).
**Marcadores obligatorios** (RFC 2606 + D10): dominios `*.invalid`,
CBU → `[CBU]`, teléfonos → `[TELÉFONO]`. Ningún dato personal real.

## 6. Correspondencia firma ↔ texto (anti-contradicción, P-D aprobada)

1. El texto **afirma exactamente los hechos de la firma**: categoría
   intencionada, `estado_hecho`, `vector`(es), `causa`, `efectos`,
   `roles` y `accion_solicitada`. Ni un hecho más que cambie la regla, ni
   uno menos que la firma exige.
2. Las **variantes de un mismo `escenario_id` afirman los mismos hechos**:
   cambian formulación, registro, extensión y errores menores — **nunca
   los hechos** (coherencia de variantes la audita `validar_lote`).
3. Si el texto no representa la firma: **descartar y regenerar** la
   variante; si el desvío es informativo, proponer **escenario nuevo**
   (nuevo `escenario_id`, con `regla_aplicada` y `evidencia_textual`).
   **Prohibido reetiquetar dentro del `escenario_id`.**

### Reglas de consistencia interna de la firma (R-CONS — aprobadas 28/11/2026, decisiones D1–D8)

Cada campo de la firma registra lo que la propia firma ya afirma en otro
campo: una firma no puede declarar en un campo lo que niega en otro. Las
reglas derivan de `docs/02` y no introducen valores ni categorías
nuevas; fueron fijadas tras la auditoría F1–F7/F8 del lote L1.

- **R-CONS-1 — Efecto definitorio de R5.** Toda firma `R5` incluye
  `servicio afectado` en `efecto_observado`: la categoría afirma
  «degradación o caída observada» (`docs/02` §5.6, §6.3) y ese hecho se
  registra con el código `servicio afectado` (T4, §6.2).
  - Inválido: `R5/consumado, efectos=[ninguno]` o `[desconocido]`;
    también efectos concretos sin `servicio afectado`.
  - Válido: `R5/consumado, efectos=[datos expuestos, servicio afectado]`.

- **R-CONS-2 — Acción solicitada por categoría.** `accion_solicitada`
  respeta el mecanismo definitorio de `docs/02` §5.4: R3 admite solo
  `()` o `pagar o entregar bienes` (nunca `revelar datos`, que es de
  R4); R4 admite `()`, `revelar datos` o `accion inducida` (nunca
  `pagar o entregar bienes`); R1 `()` o `accion inducida`; R5/R0
  solo `()`; R6 `()`, `revelar datos` o `accion inducida`.
  - **R2 — acción de la categoría secundaria (aprobada 30/11/2026):**
    además de `()` y `accion inducida`, R2 admite `pagar o entregar
    bienes` o `revelar datos` **cuando el conjunto de roles incluye
    `victima·engano`** — la firma afirma que la víctima ejecutó lo
    inducido, así que el pedido registrado es el mecanismo de la
    categoría secundaria documentada (`docs/02` §7.1 E-06: «se cumple
    R3»; §7.3 E-18: secundaria Phishing). Sin `victima·engano` no hay
    ejecución afirmada y la restricción base se mantiene.
  - Excepción aprobada (D4): `()` es admisible también con `consumado`
    cuando significa «solicitud no especificada en el reporte»; no se
    inventa una solicitud ni una acción. El `consumado` por engaño
    exige evidencia de que la víctima ejecutó la acción inducida.

- **R-CONS-3 — Valores especiales en `vector`.** `no aplica` es
  excluyente de cualquier otro valor (afirma que el campo no
  corresponde — `docs/02` §6.1). `desconocido` **sí** puede coexistir
  con vectores concretos con el sentido «vía parcialmente conocida»
  (decisión D2; precedente E-31 `aplicación web | desconocido`).
  `desconocido + no aplica` juntos es inválido.
  - Inválido: `vector=[correo electrónico, no aplica]`,
    `vector=[desconocido, no aplica]`.
  - Válido: `vector=[correo electrónico, desconocido]` (E-31, D2).

- **R-CONS-4 — `explotación de servicio` presupone agente.** El vector
  `explotación de servicio` es incompatible con el conjunto de roles
  `{proceso_interno·ninguno}` (no hay agente que explote). Es admisible
  con `tercero·directo` (explotación ejecutada), `tercero·ninguno`
  (escaneo/ataque sin acción ejecutada — matriz **E-30**, excepción
  documentada) e `indeterminado·indeterminado` (agente no determinado,
  R6).
  - Inválido: `R5, roles={proceso_interno·ninguno}, vector` con
    `explotación de servicio`.
  - Válido: `R5, roles={tercero·directo}, vector=[explotación de
    servicio]`; `R0, roles={tercero·ninguno}, vector=[explotación de
    servicio]` (E-30).

- **R-CONS-5 — Causa coherente con el mecanismo de engaño.** Si el
  conjunto de roles incluye `tercero·engano`, `causa_identificada`
  incluye `engaño o suplantación` (`docs/02` §6.1: se registran todos
  los factores identificados). El mecanismo `victima·engano` por sí
  solo **no** impone la causa — la causa raíz documentada puede ser
  otra (matriz **E-14**, excepción documentada: `causa=robo o
  filtración de credenciales` con `victima·engano`) o no ser
  determinable (`causa=[desconocido]`: la ejecución de la víctima
  puede estar documentada aunque ningún factor causal lo esté —
  la restricción que lo prohibía se retiró por extensión indebida,
  30/11/2026).
  - Inválido: `roles` con `tercero·engano` y `causa` sin `engaño o
    suplantación`.
  - Válido: `roles={t·directo, v·engano}, causa=[robo o filtración de
    credenciales]` (E-14); `roles={t·directo, v·engano},
    causa=[desconocido]`; `roles={tercero·engano}, causa=[engaño o
    suplantación]`.

- **R-CONS-6 — Unicidad tras corrección dirigida.** Toda corrección
  debe preservar la unicidad de las firmas del plan (la firma es clave
  del índice). Si la única corrección defendible produce una firma
  idéntica a otra existente, el escenario queda **pendiente** — no se
  fuerza una variante sin respaldo (caso documentado: ESC-000190 de L1).

## 7. Variabilidad textual

- **Permitida:** registro (afectado, familiar, empleado, soporte,
  proveedor — según `perfil_redactor` sorteado), longitud, muletillas,
  errores tipográficos leves, orden de narración, nivel técnico del
  redactor, datos de contacto con marcadores.
- **Prohibida como distintiva:** ninguna clase se distingue por longitud,
  estilo, canal ni palabras concretas (regla anti-atajo `docs/04` §2.2);
  atributos del reporte **no restringidos por categoría** (matriz G3).
- **Ambiguos e incompletos (anteproyecto p. 5):** previstos en la clase
  R6 — indicio observable según **P-A aprobada** (`docs/02` §12);
  textos sin indicio van a pendiente y **no** forman el reparto (no se
  generan como clase).

## 8. Prohibiciones, trazabilidad y registro de desvíos

- **Prohibido** inventar categorías, firmas, escenarios, etiquetas,
  vocabularios ni atributos; prohibido dato personal real (todo con
  marcadores); prohibido reetiquetar.
- **Trazabilidad por lote:** `config_generacion` registra herramienta
  («Claude Pro»), **identificador del modelo mostrado por la interfaz al
  momento de ejecutar** (la versión no puede fijarse por adelantado —
  pendiente operativo §10), versión del prompt, `semilla`, fecha y hash
  SHA-256 del lote (`hash_lote`).
- **Registro de desvíos:** cada variante descartada o regenerada se anota
  con `escenario_id`, motivo y destino (descarte/regeneración/escenario
  nuevo) — trazabilidad del lote (P-D).

## 9. Prompts versionados

**PROMPT-01 (v1) — redacción de una variante.** Plantilla fija; los campos
entre `{}` se completan desde el plan por Devin:

> Sos una persona que reporta un incidente de seguridad a un servicio de
> atención. Redactá **solo el texto del reporte**, en español, en primera
> persona, como `{perfil_redactor}`, para ser recibido por `{canal_recepcion}`.
> El reporte debe afirmar exactamente estos hechos y ningún otro:
> - vector: {vector}; causa: {causa}; efectos: {efectos}; estado: {estado_hecho}
> - actores y mecanismos: {roles}; pedido a la víctima: {accion_solicitada}
> - usuarios afectados declarados: {usuarios_afectados}; sector: {sector};
>   sistema afectado: {sistema_afectado}; fecha/hora del reporte: {fecha_hora}
> Si corresponde, usá los marcadores `.invalid`, `[CBU]`, `[TELÉFONO]`;
> nunca datos personales reales. No nombres la categoría ni uses jerga de
> clasificación. No agregues hechos que cambiarían la naturaleza del caso;
> no omitas los listados. {indicio_r6}

`{indicio_r6}` se completa desde el plan: **vacío** para escenarios no
R6; para escenarios R6 (firma con naturaleza indeterminable — causa
`desconocido`, roles `indeterminado·indeterminado`), Devin inserta la
instrucción fija: *«el texto debe mostrar un indicio concreto cuya
naturaleza no se puede determinar (P-A, `docs/02` §12)»*. El criterio
P-A se conserva; lo que se eliminó es el campo `ambiguo` (ya no forma
parte de `Registro` — ver §10.5).

**PROMPT-02 (v1) — Autocontrol estructurado firma↔texto.** Plantilla fija;
**autocontrol del propio generador — no es validación independiente**:
la revisión humana ciega es P-E (autora, muestra n=30) y la validación
estructural la ejecuta Devin (`validar_lote`). La corrección usa el
criterio de **anti-contradicción** de §6: se detectan incompatibilidades,
no se deduce la categoría correcta ni se evalúa plausibilidad — eso
corresponde a la revisión humana (capa «interpretada», P-D).

> Sos el revisor interno del lote {lote_id}. No reescribís textos ni
> evaluás estilo: verificás cada texto contra **su** firma. Emití, por
> cada `(escenario_id, variante)`, una salida estructurada con estas
> secciones en este orden:
>
> 1. **Hechos representados** — tabla por componente de la firma:
>    `componente | hecho de la firma | frase literal del texto que lo
>    afirma | estado`, donde `estado` ∈ {afirmado, implícito,
>    sin_evidencia}. La frase debe ser cita literal; `sin_evidencia`
>    cuando no exista.
> 2. **Hechos omitidos** — componentes de la firma sin afirmación en el
>    texto (lista; vacía si ninguno).
> 3. **Hechos agregados** — afirmaciones del texto que exceden la firma
>    (lista; vacía si ninguna).
> 4. **Hechos contradictorios** — afirmaciones que contradicen la firma
>    (lista; vacía si ninguna). Incluye toda incompatibilidad con
>    `categoria_intencionada` (corrección §7): una variante con
>    contradicción **no es `ok`** aunque todos los componentes figuren.
> 5. **Violaciones de contrato** — vocabulario no sostenido, marcador
>    faltante (`*.invalid`, `[CBU]`, `[TELÉFONO]`) o valor fuera de las
>    listas controladas.
> 6. **Resultado** — `ok` / `descartar y regenerar` / `escenario nuevo
>    (firma nueva)`. Nunca cambies categoría, etiqueta ni firma dentro
>    del `escenario_id` (anti-reetiquetado, P-D).
>
> Cerrá con un **CSV anexo** (una fila por variante):
> `escenario_id,variante,resultado,hechos_omitidos,hechos_agregados,
> hechos_contradictorios,violaciones,comentario`.

**Versionado:** cualquier cambio de plantilla crea `PROMPT-XX (v{n+1})`;
el lote registra la versión usada en `config_generacion`.

## 10. Pendientes operativos (no metodológicos)

1. Elegir y registrar `semilla` del lote v1 (parámetro del plan).
2. Registrar en `config_generacion` el identificador del modelo que muestre
   la interfaz de Claude Pro al ejecutar (no fijable por adelantado).
3. Archivar/verificar la cita literal de los art. 10 y 11 del Reglamento
   TFI 2026 (no está en el repo).
4. Umbral `u` de fusión (E2) — se fija inspeccionando el lote generado.
5. **Fuente de `ambiguo` — RESUELTO por eliminación del campo:** sin una
   fuente válida en el plan (ni `Firma` ni `Escenario` portaban la
   intención y no era derivable de la categoría — E-27 DoS es R6
   determinado), `ambiguo` se **retiró definitivamente** de `Registro`,
   `validar_lote`, la matriz de escenarios, los prompts y este contrato.
   El criterio P-A para R6 se conserva intacto: un reporte R6 exige
   indicio observable, no una declaración genérica (`docs/02` §12; vía
   `{indicio_r6}` en PROMPT-01).
6. **Vocabulario de `sistema_afectado` e `impacto`:** el plan no los
   sortea y no existe lista controlada vigente (§5.2) — pendiente si se
   decide cerrar vocabulario; si no, se completan desde el texto con
   coherencia de firma.

## 11. Limitaciones declaradas

- **Reproducibilidad por semilla no aplicable:** la interfaz de Claude
  Pro no expone `seed` ni `temperature`; la reproducibilidad del lote se
  sostiene por plan determinista + prompts versionados + hash, **no** por
  igualdad literal de salida entre corridas. Un lote nuevo con el mismo
  plan puede producir textos distintos — por eso el lote aceptado se
  congela con SHA-256.
- **Sin verificación semántica automática:** texto↔firma solo se verifica
  por muestreo (P-E, n=30 exploratorio) — los no muestreados portan
  categoría por construcción sin verificación individual (P-D).
- **G5 cerrado en lo metodológico:** herramienta, contrato y controles
  fijados; la generación sigue **sin ejecutar**.

## 12. Fundamentación (fuentes)

| Decisión | Fuente | Alcance |
|---|---|---|
| Generación sintética con IA permitida | Reglamento TFI 2026, art. 10 (criterio comunicado por la autora; cita literal pendiente §10.3) | respaldo institucional |
| «Reportes generados con IA», ambiguos/incompletos, distribución, validación automática+dedup+muestra | Anteproyecto p. 5 (cita literal en `docs/04` §3.1) | requisitos primarios |
| Reparto y volumen (B=300, 75/60/60/45/30/30) | G4 aprobada; Brown, Cai & DasGupta 2001 (IC n pequeño) | honestidad estadística |
| Anti-reetiquetado y capas de etiqueta | P-D aprobada `docs/02` §12; Tan et al. cap. 3 (ruido de clase) | integridad del etiquetado |
| Reanotación ciega muestra | P-E aprobada `docs/02` §12; Hanley & Lippman-Hand 1983 (por estrato) | control de calidad |
| Matriz compartida anti-fuga | G3 aprobada `docs/04` §2.1; Kaufman et al. 2012 (leakage) | evita fuga por atributos |
| Marcadores | RFC 2606 (dominios de ejemplo); D10 | no datos reales |
| Congelado por hash | `hashlib` SHA-256; práctica ya aplicada a `docs/02` v1.1 y E8 | trazabilidad |
