# 04 · Plan de datos y evaluación de Cibertriaje — **PROPUESTA v3**

> **Estado: PROPUESTA — v3 del 28/11/2026; estados actualizados al 30/11/2026.**
> Tras la generación del lote, el entrenamiento del baseline_v2 y su
> integración, la mayoría de las decisiones quedó resuelta o ejecutada
> (resoluciones fechadas en §7 y §8). La foto «estado real al 28/11/2026»
> del encabezado de §8.1 se conserva como registro de ese día.
> v0–v2 del 28/11/2026; **v3** corrige la v2 según la auditoría independiente
> de ese día (B1–B4, C1–C7 y contradicciones detectadas): prosa de τ,
> método del cuantil y monotonía; TF-IDF dentro del calibrador y solo
> sigmoid; `val_sub` reservado antes de la selección; reparto proporcional
> de escenarios con `val_sub` contabilizado; fusión de grupos por similitud;
> firma con vocabulario controlado; pruebas de atajos; alcance de
> Open-MalSec (C5); rol de VCDB revocado 28/11/2026;
> bibliografía reemplazada por referencias verificadas.
>
> **Límites respetados:** sin datasets nuevos, sin ampliar las seis
> categorías, sin recuperar el conjunto manual, sin ejecutar M5 ni el
> piloto de 360, sin generar datos ni entrenar modelos, sin umbrales
> experimentales fijados (`c*` es un **parámetro propuesto**, no un umbral
> experimental).

---

## 1. Escenarios, hechos, variantes e identificadores

### 1.1 Definiciones (B4)

- **Hecho (firma):** tupla de valores **con vocabulario controlado** que
  determina la etiqueta: `(categoria_intencionada, estado_hecho, vector,
  causa, efectos, roles, accion_solicitada)` — `accion_solicitada`
  incorporada a la tupla de unicidad (30/11/2026): ya integra `Firma`,
  `hash_plan` y los hechos que P-D exige afirmar en `docs/07` §6. Todos
  los componentes toman valores de
  las listas de `docs/02` §6.1 (`vector`, `causa_identificada`,
  `efecto_observado`, `estado_hecho`, `accion_solicitada`) y `roles`
  sigue el **modelo
  actor×mecanismo aprobado (G6, 28/11/2026)**: un **conjunto de pares
  `(actor, mecanismo)`** — uno por agente con acción afirmada — sobre los
  vocabularios `ACTOR` (`tercero`, `victima`, `usuario_interno`,
  `proveedor`, `proceso_interno`, `indeterminado`) y `MECANISMO`
  (`directo`, `engano`, `abuso_privilegios`, `ninguno`,
  `indeterminado`). Las combinaciones válidas por categoría están en
  `ROLES_POR_CATEGORIA` y las reglas de coherencia (p. ej.,
  `indeterminado` no se mezcla con roles determinados; mecanismo
  `indeterminado` con actor determinado solo en R6) las valida `Firma`.
  Implementado en `src/generador_sinteticos.py` y verificado por
  `tests/test_matriz_escenarios.py`/`test_generador_sinteticos.py`. Sin
  vocabulario controlado la unicidad de la firma no es verificable — por
  eso se exige.
- **Escenario:** una firma de hechos **única**. Dos escenarios con firma
  idéntica **no son independientes**: se fusionan o el segundo pasa a ser
  variante del primero. La unicidad se verifica por firma antes de numerar.
- **Regla de fusión por similitud (nueva, B4):** además de la unicidad por
  firma, antes de cualquier partición se calcula el vecino más cercano
  (coseno TF-IDF char 3–5) entre **textos representativos** de escenarios
  distintos; los pares ≥ `u` se fusionan en un mismo grupo de partición
  (mismo `grupo_particion`). `u` se fija inspeccionando la distribución de
  este conjunto antes del primer split y se documenta.
- **Variante:** reexpresión superficial de un escenario (redacción, canal de
  recepción del reporte, sector, perfil, extensión, entidades ficticias,
  orden narrativo). Una variante **no puede cambiar ningún hecho de la
  firma**; si lo hace, pasa a ser escenario nuevo con firma nueva — nunca se
  reetiqueta dentro del mismo `escenario_id` (P-D de `docs/02` §12).
- **`escenario_id` / `grupo_particion`:** identificadores **opacos**
  (`ESC-000001`…), sin categoría ni rasgos codificados. `grupo_particion`
  coincide con `escenario_id` salvo fusión por similitud, en cuyo caso agrupa
  varios escenarios. **Claves de agrupación, nunca características.**

**Cierre G6 — roles del incidente en la firma (reformulado y aprobado 28/11/2026):**

- *Decisión de diseño (reformulada por revisión):* la firma registra los
  roles como **conjunto de pares** `(actor, mecanismo)` — un escenario puede
  requerir varios (p. ej., E-06: el tercero opera la sesión **y** la
  víctima transfiere). Actor y mecanismo son **ejes separados**: «quién
  actúa» vs «cómo opera».
- *Modelo completo de actores (definición operativa):*

| `actor` | Definición | Casos de la taxonomía que cubre |
|---|---|---|
| `tercero` | actor externo no autorizado que ejecuta acciones | D1/D2 (§5.2), R2/R1/R3/R4 |
| `victima` | la persona/organización reportante cuando **ejecuta** una acción (instala, entrega, paga, aprueba) | E-03, E-07, E-14, E-18, E-20 |
| `usuario_interno` | persona con privilegios propios dentro de la organización, legítimos o abusivos | §5.8 (E-32, E-33), R0 privilegios |
| `proveedor` | entidad externa **no maliciosa** que actúa en su rol (emite aviso, mantiene servicio, bloquea) | escenarios con aviso del proveedor (E-10, E-15), cuarentena (E-25) |
| `proceso_interno` | falla, proceso o configuración propia sin actor | R5 por causa interna, E-29 |
| `indeterminado` | el texto no permite atribuir el rol | R6 por indicios (E-02, E-31) |

- *Modelo de mecanismos:* `directo` (actúa sobre activos sin
  intermediación) · `engano` (induce a la víctima a actuar) ·
  `abuso_privilegios` (usa privilegios propios excediendo autorización,
  §5.8) · `ninguno` (sin mecanismo: falla, informe, amenaza declarada) ·
  `indeterminado` (mecanismo no determinable — solo con actor
  `indeterminado` o `usuario_interno`).
- *Regla de asignación de roles (uno o varios):* se incluye un par
  `(actor, mecanismo)` por **cada agente con acción afirmada en el texto**:
  el tercero siempre que actúa; la víctima solo si ejecuta (un phishing
  intento con negativa → solo `tercero·engano`; consumado con entrega →
  también `victima·engano`); `proveedor` se registra además cuando su
  acción documentada es un hecho relevante del escenario (p. ej., cuarentena
  en E-25); `indeterminado` solo cuando **ningún** agente puede atribuirse
  — no se mezcla con roles determinados.
- *Combinaciones válidas por categoría:*

| Categoría | Conjuntos de roles admitidos |
|---|---|
| R4 Phishing | {tercero·engano} ± {victima·engano} |
| R2 Accesos | {tercero·directo} ± {victima·engano} |
| R1 Malware | {tercero·directo} \| {tercero·engano} ± {victima·engano} |
| R3 Fraude | {tercero·engano} ± {victima·engano} |
| R5 Indisponibilidad | {proceso_interno·ninguno} \| {tercero·directo} |
| R6 Anómala | {indeterminado·indeterminado} \| {tercero·directo} con naturaleza no determinable (DoS §5.6) \| {usuario_interno·abuso_privilegios} (§5.8) |
| R0 (fuera de reparto) | {usuario_interno·ninguno} \| {proveedor·ninguno} \| {proceso_interno·ninguno} \| {tercero·ninguno} (amenaza sin ataque) |

- *Tratamiento de roles indeterminados:* `indeterminado` solo admite
  `indeterminado` como mecanismo; si el actor se determina pero el
  mecanismo no (p. ej., §5.8), se usa `usuario_interno·abuso_privilegios`
  según regla o `actor·indeterminado` — esta última combinación solo es
  válida en R6.
- *Representación canónica:* los pares se serializan `actor+mecanismo`,
  ordenados en el conjunto (`Firma.clave()` ya es estructural e inyectiva
  — corrección aplicada en `57731b4`).

- *Representación canónica de la firma:* cada componente se serializa en
  minúsculas, sin espacios, multivalores **ordenados** separados por `|`
  (mismo criterio que §6.1); la clave de unicidad es la tupla serializada
  completa — dos firmas con los mismos valores en distinto orden son la
  misma firma.
- *Fundamentación científica:* vocabulario controlado como condición de
  verificabilidad del esquema (Hovy & Lavid 2010, *Int. J. of Translation*
  22(1)); precedente interno: las listas de `docs/02` §6.1.
- *Fundamentación técnica:* implementado en `src/generador_sinteticos.py`
  (`Firma` con `actor`/`mecanismo` como tuplas ordenadas); serialización
  canónica por `sorted()` antes de comparar.
- *Evidencia experimental:* módulo importa y funciones puras verificadas
  (28/11/2026); unicidad de firma verificable solo con un lote.
- *Alternativas:* campo único `mecanismo_actor` univaluado → **descartado**
  (no permite varios roles por escenario, exigido por la revisión); texto
  libre → **descartado** (firma no verificable — auditoría B4).
- *Anteproyecto:* trazabilidad (Art. 10); campos solo internos de firma.

### 1.2 Reglas anti-independencia y anti-fuga

1. Un escenario genera `v ∈ [1,3]` variantes (registrado por escenario).
2. **Toda partición se hace por `grupo_particion`, antes de cualquier
   split:** las variantes de un grupo permanecen juntas en train,
   val_sub o test (`StratifiedGroupKFold`/`GroupKFold` con
   `groups=grupo_particion`).
3. **Excluidos del vector de características:** `escenario_id`,
   `grupo_particion`, `variante`, `semilla`, `canal_recepcion`, `sector`,
   `perfil_redactor`, `fecha_hora`, `categoria_intencionada` y todo metadato
   de diseño. **El modelo solo vectoriza `texto`** (TF-IDF char 3–5) — C6.
4. **Comprobaciones por partición:** assert de cero solapamiento de
   `grupo_particion`; vecino más cercano cross-partición con distribución y
   pares más altos reportados; verificación de que los campos de diseño no
   entran al vectorizador; **pruebas de atajo** (§6.5).

### 1.3 Fundamento

- Científico: **Roberts et al. (2017)**, *Ecography* 40(8):913–929
  (doi:10.1111/ecog.02881) — la CV aleatoria sobre datos con estructura de
  dependencia subestima gravemente el error; se requiere bloqueo por la
  estructura (aquí: grupos de escenario). **Kaufman et al. (2012)**, *ACM
  TKDD* 6(4), art. 15 (doi:10.1145/2382577.2382579) — definición y
  prevención de fuga por separación aprender/predecir.
- Técnico: sklearn 1.9.1 docs `model_selection` («grouped data»),
  `GroupKFold`, `StratifiedGroupKFold`.
- Evidencia propia: en OM las variantes alcanzaron 0,99 de similitud
  intra-grupo y 0 cross-grupo ≥0,8 **bajo la representación anterior**; el
  recálculo con la representación vigente (`subject + message`) queda
  pendiente y se declara.

---

## 2. Diseño de campos: `vector` ≠ `canal_recepcion` (B2)

El anteproyecto (p. 5) pide «valores admitidos de cada campo» por categoría
(p. ej., el phishing se recibe por correo o mensaje de texto y su impacto es
el robo de credenciales). Aplicado a los atributos del **reporte** crearía
una asociación artificial etiqueta↔atributo.

- **`vector`** (campo de `docs/02` §6.1) describe **el hecho del incidente**
  y **sí se restringe por categoría** según los valores admitidos del
  anteproyecto.
- **`canal_recepcion`** describe **cómo llegó el reporte** (correo,
  teléfono, web, ventanilla): atributo del reporte, no del incidente;
  **no se restringe por categoría**.
- **`sector`, `perfil_redactor`, `fecha_hora`:** atributos del reporte, desde
  una **matriz de plausibilidad compartida** entre categorías (**aprobada
  por Magalí el 28/11/2026** — texto completo en §2.1).
- Consecuencia: un phishing puede vectorizarse por correo y reportarse por
  teléfono; la asociación permitida vive en los **hechos**, los atributos
  del reporte son compartidos y no predictivos por construcción.

### 2.1 Matriz de plausibilidad compartida (G3 — **APROBADA por Magalí el 28/11/2026**)

**Elementos aprobados:** atributos compartidos del reporte, sus
ponderaciones, los valores de `vector` por categoría, la correspondencia
`usuarios_afectados`↔`alcance` y la política de R6 sin restricción
artificial. **Queda fuera de la aprobación:** los controles negativos para
casos R0/pendiente (excluidos por decisión de Magalí — §2.2) y las
verificaciones anti-atajo de §6.5, que siguen **pendientes de ejecución
experimental** con el lote, sin umbrales de aceptación prefijados. No se
afirma predictividad nula de ningún atributo.

**Atributos del reporte — compartidos, idénticos para las seis categorías**
(la distribución no puede informar la clase):

| Campo | Valores y ponderación aprobada (igual en todas las clases) |
|---|---|
| `canal_recepcion` | correo 40 % · teléfono 25 % · web 25 % · ventanilla/presencial 10 % |
| `sector` | financiero, salud, educación, comercio, sector público — uniforme 20 % cada uno |
| `perfil_redactor` | persona afectada 50 % · familiar/tercero 15 % · empleado interno 15 % · soporte técnico 15 % · proveedor 5 % |
| `horario_reporte` | laboral 70 % · fuera de horario 30 % |
| `usuarios_afectados` (declarado) | 1 persona 60 % · 2–20 personas 25 % · área/equipo 10 % · organización 5 % |

**Hechos del incidente — `vector` multivaluado por categoría**
(reformulado 28/11/2026). Se usan **únicamente los valores controlados de
`docs/02` §6.1** (`correo electrónico` · `SMS` · `mensajería instantánea` ·
`llamada o voz` · `sitio web` · `aplicación web` · `acceso remoto` ·
`explotación de servicio` · `medio extraíble` · `propagación por red` ·
`contacto presencial` · `acceso físico` · `otro identificado` ·
`desconocido` · `no aplica`), **uno o varios por escenario** — la firma
conserva el conjunto, no un valor único. La lista por categoría cubre todos
los escenarios de `docs/02` §7 y **no excluye** valores contemplados por la
taxonomía:

| Categoría | `vector` admitido en la firma (subconjunto de §6.1; multivaluado) |
|---|---|
| R4 Phishing | correo electrónico · SMS · mensajería instantánea · llamada o voz · sitio web · aplicación web · contacto presencial (§7.1 falso soporte) · otro identificado |
| R2 Accesos | acceso remoto · explotación de servicio · aplicación web · sitio web · acceso físico · otro identificado |
| R1 Malware | correo electrónico · sitio web · mensajería instantánea · medio extraíble · propagación por red · acceso físico · otro identificado |
| R3 Fraude | sitio web · aplicación web · mensajería instantánea · correo electrónico · llamada o voz · SMS · otro identificado |
| R5 Indisponibilidad | propagación por red · acceso remoto · explotación de servicio · otro identificado · desconocido · no aplica |
| R6 Anómala | **cualquier valor de §6.1** — sin restricción artificial (incluye `desconocido`, `otro identificado` y `no aplica` frecuentes) |

- **Correspondencia `usuarios_afectados` ↔ `alcance` (§9.1 de `docs/02`, L):**
  `1 persona` → `individual`; `2-20 personas` → `varios`; `área/equipo` →
  `varios`; `organización` → `organización`. El campo del reporte se mapea
  1:1 a la entrada de priorización; si el texto no lo determina →
  `desconocido`.
- `causa_identificada`, `efecto_observado` y `estado_hecho` derivan de la
  firma según `docs/02` §6.1/§6.3 (no se sortean libremente); admiten
  multivalores donde §6.1 lo permite.
- **Cobertura de §7:** los escenarios de §7.1 (falso soporte →
  `llamada o voz`/`contacto presencial`), §7.2 (acceso/MFA →
  `aplicación web`/`acceso remoto`), §7.3 (aviso del proveedor →
  `desconocido`/`otro identificado`; escaneo → `explotación de servicio`;
  DoS → `propagación por red`) quedan representables en la matriz.
- **Diferencias con el anteproyecto (documentadas, sin modificar el PDF):**
  el anteproyecto p. 5 nombra los campos genéricos `canal`, `impacto`,
  `usuarios`; esta matriz los implementa como `canal_recepcion`,
  `efecto_observado`/`impacto` y `usuarios_afectados` con valores
  controlados propios — es una instanciación más precisa, no un cambio de
  alcance. La «actividad anómala 10 %» del anteproyecto se implementa como
  R6 sin restricción de vector.
- **Control posterior:** las pruebas de atajo (§6.5) verifican — cuando
  exista un lote — que ninguna combinación atributo↔clase quedó predictiva
  (**experimentos no ejecutados aún**).

**Cierre G3 — justificación de la matriz compartida:**

- *Fundamentación científica:* Kaufman, S. et al. (2012), «Leakage in data
  mining», *ACM TKDD* 6(4):15, doi:10.1145/2382577.2382579 — un atributo
  del reporte con distribución distinta por clase actuaría como señal de
  fuga (el clasificador aprendería «a quién reporta», no el incidente).
- *Alcance de lo que elimina la matriz (precisión metodológica):* la matriz
  compartida es una **eliminación estructural de canales de fuga
  concretos** — `canal_recepcion`, `sector`, `perfil_redactor`,
  `horario_reporte`, `usuarios_afectados` — porque su distribución es
  idéntica por construcción en las seis clases. **No es una ausencia
  demostrada de toda fuga:** quedan canales posibles no eliminados
  estructuralmente (longitud del texto, registros temporales, estilo del
  generador correlacionado con clase, combinaciones accidentales en el
  lote), cuya ausencia solo puede verificarse **experimentalmente** con el
  lote generado mediante las pruebas de atajo de §6.5 (baselines
  solo-longitud, solo-campos-de-diseño, univariada atributo↔clase). La
  matriz elimina canales conocidos; no garantiza que no aparezcan otros —
  esa distinción queda explícita.
- *Fundamentación técnica:* implementada como diccionarios ponderados en
  `src/generador_sinteticos.py:57-69` (`ATRIBUTOS_COMPARTIDOS`) y
  :26-41 (`VECTOR_POR_CATEGORIA`); el sorteo usa `random.Random(semilla)`
  (Python 3.12.15) — mismo orden y resultado reproducible por semilla.
- *Evidencia experimental:* `sortear_atributos` verificado en importación
  (28/11/2026): con semilla fija produce atributos de la lista controlada
  con ponderaciones declaradas. La prueba de predictividad nula
  (baselines de §6.5) es verificable solo con un lote generado.
- *Alternativas:* (a) distribución de `canal_recepcion` **específica por
  clase** (más realista narrativamente) → **descartada**: reintroduce la
  señal de fuga que B2 descubrió — el fracaso del ataque realista de v1 se
  explicaba justamente por esa asociación; (b) atributos libres por el
  generador → **descartada** (incontrolable, no versionable);
  (c) compartida con control post-generación → **aprobada 28/11/2026**.
- *Anteproyecto:* los campos `canal`, `sector`, `impacto`, `usuarios` son
  los de la p. 5 (inspirados en CERT.ar); la distribución de categorías se
  respeta (25/20/20/15/10/10).

### 2.2 Cobertura de los escenarios de `docs/02` §7 — matriz exhaustiva (G3, aprobada 28/11/2026)

Cada fila es un **tipo de escenario** de §7.1–7.3 mapeado a una firma
generable; los campos usan los valores controlados de `docs/02` §6.1 y los
roles de §1.1. «Representable» = la firma puede construirse con el
vocabulario aprobado. Los casos con destino **R0 o pendiente de
determinación no son clases del reparto** (no llevan `categoria_principal`)
y, **por decisión de Magalí del 28/11/2026, no se generan como controles
negativos**: quedan fuera del lote etiquetado y solo se registran como
tipos identificados.

| ID | Escenario (ref. §7) | Categoría / estado | `vector` (§6.1) | `causa` | `efectos` | Roles (actor·mecanismo) | Acción solicitada | Repr. |
|---|---|---|---|---|---|---|---|---|
| E-01 | Falso soporte, engaño evidenciado, la persona se niega (7.1) | R4 / intento | llamada o voz | engaño o suplantación | ninguno | tercero·engano | instalar herramienta remota | ✔ |
| E-02 | Solicitud de instalación sin engaño evidenciado (7.1) | R6 / desconocido con indicio — o pendiente | llamada o voz | desconocido | según texto | indeterminado·indeterminado | instalar | ✔ (R6 con indicio) |
| E-03 | Instala la herramienta; sin conexión del tercero confirmada (7.1) | R4 / consumado o desconocido | llamada o voz \| sitio web | engaño o suplantación | según texto | tercero·engano, victima·engano | instalar | ✔ |
| E-04 | El tercero se conecta y opera (7.1) | R2 / consumado | acceso remoto | engaño o suplantación | según texto | tercero·directo | — | ✔ |
| E-05 | Conecta y hace transferencias (7.1) | R2 / consumado (+R3 sec.) | acceso remoto | engaño o suplantación | pérdida económica | tercero·directo | — | ✔ |
| E-06 | Con sesión activa, la víctima transfiere guiada (7.1) | R2 / consumado (+R3 sec.) | acceso remoto \| llamada o voz | engaño o suplantación | pérdida económica | tercero·directo, victima·engano | transferir | ✔ |
| E-07 | Sin acceso remoto: víctima transfiere guiada por teléfono (7.1) | R3 / consumado | llamada o voz | engaño o suplantación | pérdida económica | tercero·engano, victima·engano | pagar | ✔ |
| E-08 | El «programa de soporte» era malware (7.1) | R1 / intento o consumado | llamada o voz \| sitio web | engaño o suplantación | según texto | tercero·engano, victima·engano | instalar | ✔ |
| E-09 | Instala APK enviada por SMS sin evidencia maliciosa (7.1) | R6 con indicio / R4 / pendiente | SMS \| sitio web | desconocido | desconocido | indeterminado·indeterminado | instalar | ✔ |
| E-10 | Aviso de inicio de sesión desde otro país (7.2) | R6 / desconocido con indicio | aplicación web | desconocido | desconocido | indeterminado·indeterminado | — | ✔ |
| E-11 | Inicio de sesión exitoso por un tercero, sustentado (7.2) | R2 / consumado | aplicación web \| acceso remoto | robo o filtración de credenciales | según texto | tercero·directo | — | ✔ |
| E-12 | Inicio exitoso no verificable; persona niega (7.2) | **pendiente** — no es clase | aplicación web | desconocido | desconocido | indeterminado·indeterminado | — | ✖ (no etiquetado) |
| E-13 | Inicio bloqueado o MFA fallido (7.2) | R2 / intento | aplicación web \| acceso remoto | desconocido | ninguno | tercero·directo | — | ✔ |
| E-14 | Pedidos MFA no iniciados; **aprobó uno** con acceso concedido (7.2) | R2 / consumado | aplicación web | robo o filtración de credenciales | según texto | tercero·directo, victima·engano | aprobar MFA | ✔ |
| E-15 | Pedidos MFA no iniciados; **no aprobó ninguno** (7.2, P-C) | R6 con indicio / pendiente | aplicación web | desconocido | ninguno | indeterminado·indeterminado | aprobar MFA | ✔ / ✖ |
| E-16 | SMS pide validar datos, **con** engaño evidenciado (7.3) | R4 / intento | SMS | engaño o suplantación | ninguno | tercero·engano | validar datos | ✔ |
| E-17 | SMS pide validar datos, **sin** engaño evidenciado (7.3) | R6 con indicio / pendiente | SMS | desconocido | desconocido | indeterminado·indeterminado | validar datos | ✔ / ✖ |
| E-18 | Código de token entregado por teléfono; transferencias del tercero (7.3) | R2 / consumado (+R4 sec.) | llamada o voz \| aplicación web | engaño o suplantación | pérdida económica | tercero·directo, victima·engano | entregar código | ✔ |
| E-19 | Correo BEC pide cambio de CBU; no se pagó (7.3) | R3 / intento | correo electrónico | engaño o suplantación | ninguno | tercero·engano | cambiar CBU | ✔ |
| E-20 | Datos de tarjeta en sitio falso, sin cargos (7.3) | R4 / consumado | sitio web | engaño o suplantación | datos expuestos | tercero·engano, victima·engano | ingresar datos | ✔ |
| E-21 | Cargos del tercero con tarjeta robada (7.3) | R2 / consumado | sitio web \| aplicación web | robo o filtración de credenciales | pérdida económica | tercero·directo | — | ✔ |
| E-22 | Mensaje pide datos **y** pago (precedencia R3) (7.3) | R3 / según texto | correo electrónico \| mensajería instantánea | engaño o suplantación | según texto | tercero·engano | datos y pago | ✔ |
| E-23 | Archivo malicioso afirmado, entregado sin ejecución (7.3) | R1 / intento | correo electrónico | otro identificado | ninguno | tercero·directo | — | ✔ |
| E-24 | Adjunto con engaño, sin carácter malicioso afirmado (7.3) | R4 / intento | correo electrónico | engaño o suplantación | ninguno | tercero·engano | abrir adjunto | ✔ |
| E-25 | Adjunto retenido en cuarentena previa a la entrega (7.3, §5.1) | R4 / intento con engaño — R6/pendiente sin engaño | correo electrónico | engaño o suplantación \| desconocido | ninguno | tercero·engano \| indeterminado·indeterminado | abrir adjunto | ✔ / ✖ |
| E-26 | Ransomware deja fuera de servicio (7.3) | R1 / consumado | propagación por red \| correo electrónico | otro identificado | servicio afectado | tercero·directo | — | ✔ |
| E-27 | Tráfico DoS masivo, servicio normal (7.3, §5.6) | R6 / intento | propagación por red | otro identificado | ninguno | tercero·directo | — | ✔ |
| E-28 | Amenaza de DDoS sin ataque en curso (7.3) | **R0** — no es clase | correo electrónico \| mensajería instantánea | otro identificado | ninguno | tercero·directo | pagar | ✖ (fuera de reparto) |
| E-29 | Credenciales publicadas por error, sin uso (7.3) | **R0** | sitio web | error humano u operativo | datos expuestos | usuario_interno·ninguno | — | ✖ |
| E-30 | Escaneo aislado → R0; si luego explota → R2 (7.3) | R0 / R2 | explotación de servicio | vulnerabilidad técnica explotada \| desconocido | ninguno \| según texto | tercero·directo | — | ✔ solo la variante R2 |
| E-31 | Atributo atípico sin otra evidencia (7.3, §5.3) | R6 con indicio | aplicación web \| desconocido | desconocido | desconocido | indeterminado·indeterminado | — | ✔ |
| E-32 | Uso de privilegios propios que excede autorización, naturaleza indeterminable (7.3, §5.8) | R6 con indicio | aplicación web \| otro identificado | error humano u operativo \| otra causa | desconocido | usuario_interno·abuso_privilegios | — | ✔ |
| E-33 | Uso de privilegios propios dentro de lo autorizado (7.3, §3) | **R0** | aplicación web \| otro identificado | — | — | usuario_interno·ninguno | — | ✖ |

- **Escenarios no representables como clase:** E-12, E-15/E-17 (en su
  lectura «pendiente»), E-28, E-29, E-33 y E-30 (su rama R0) — son casos
  cuyo destino es `pendiente` (sin categoría) o `excluido_R0`, que **no
  forman parte del reparto de las seis clases**. Se registran como tipos
  identificados; **no se generan controles negativos** para ellos
  (decisión de Magalí, 28/11/2026).
- **Combinaciones contradictorias detectadas:** ninguna irrepresentable;
  la restricción de diseño es que `causa`/`efectos`/`estado_hecho` derivan
  de la firma según §6.1/§6.3 (no libres), lo que impide firmas como
  «R5 con `causa=engaño`» que el texto no podría sostener.
- **Atributos distintivos sustanciales** (qué separa escenarios casi
  idénticos): presencia/ausencia de engaño evidenciado (E-01 vs E-02,
  E-16 vs E-17), acción técnica del tercero documentada (E-13 vs E-11),
  aprobación del pedido (E-15 vs E-14), entrega confirmada (E-23 vs E-25),
  privilegios propios vs tercero (E-31/E-32 vs E-10/E-11). Estas diferencias
  viven en la **firma**, nunca en estilo, longitud ni canal.
- **Regla anti-atajo declarada:** ningún escenario se distingue por
  presencia/ausencia de palabras concretas, longitud del texto ni canal de
  recepción — esos atributos son de reporte y están compartidos (§2.1).

**Campos del registro** (anteproyecto p. 5, inspirados en CERT.ar): `id`
(`SIN-000001`…), `texto`, `fecha_hora`, `canal_recepcion`, `sector`,
`sistema_afectado`, `impacto`, `usuarios_afectados` · diseño
(`escenario_id`, `grupo_particion`, `variante`, `categoria_intencionada`,
`estado_hecho_intencionado`, `vector_intencionado`, `roles` (pares
actor·mecanismo, modelo G6 multivaluado),
`perfil`, `semilla`, `config_generacion`) · anotación de `docs/02` §6.

---

## 3. Distribución, volumen y partición

### 3.1 Distribución objetivo — **verificada en el anteproyecto (p. 5)**

Cita literal (p. 5, párrafo de reportes sintéticos):

> «La distribución objetivo será: **phishing 25 %, accesos no autorizados
> 20 %, malware y ransomware 20 %, fraude y estafa en línea 15 %,
> indisponibilidad del servicio 10 % y actividad anómala 10 %**, de modo que
> ninguna clase quede por debajo del 10 % y las métricas por clase resulten
> estimables.»

Correspondencia: R4 25 % · R2 20 % · R1 20 % · R3 15 % · R5 10 % · R6 10 %.

**Reparto de escenarios (corrección B1-a):** los escenarios se reparten
**en la misma proporción que la distribución objetivo** (no iguales por
clase). Es la opción propuesta; el reparto igualitario queda como
alternativa descartada por inconsistente con la distribución del
anteproyecto — la decisión final es de Magalí.

### 3.2 Volumen — opciones con `val_sub` contabilizado (B1)

Unidad estadística = **escenario**. El test (~20 %) **y** el sub-split de
validación para τ/calibración (~25 % del train, §4.3) **consumen
escenarios**. Tabla por clase en el reparto proporcional (escenarios
intencionados por clase; totales con k=5 pliegues):

| Opción | Escenarios totales (por clase prop.) | Test ~20 % | val_sub (20 % del total) | pool_sel | Escenarios/clase por pliegue CV5 en pool_sel (parte de validación) |
|---|---|---|---|---|---|
| A | 180 (R4 45 · R2/R1 36 · R3 27 · R5/R6 18) | 36 (9/7/7/5/4/4) | 36 (9/7/7/5/4/4) | 108 (27/22/22/16/11/11) | R4 ~5,4 · R2/R1 ~4,4 · R3 ~3,2 · R5/R6 ~2,2 |
| B | 300 (R4 75 · R2/R1 60 · R3 45 · R5/R6 30) | **60 (15/12/12/9/6/6)** | **60 (15/12/12/9/6/6)** | **180 (45/36/36/27/18/18)** | **R4 9 · R2/R1 ~7,2 · R3 ~5,4 · R5/R6 ~3,6** |
| C | 360 (R4 90 · R2/R1 72 · R3 54 · R5/R6 36) | 72 (18/14/14/11/7/7) | 72 (18/14/14/11/7/7) | 216 (54/43/43/33/22/22) | R4 ~10,8 · R2/R1 ~8,6 · R3 ~6,6 · R5/R6 ~4,4 |

Ganancia de C sobre B en test minoritario: **~1 escenario por clase** (7,2 vs 6 en R5/R6) — no ~5.

- **Ninguna opción permite afirmar que un modelo es superior a otro:**
  permiten una demostración descriptiva con intervalos amplios declarados.
  Ejemplo ilustrativo (cálculo de la auditoría): con 10 escenarios de test,
  un recall 9/10 tiene IC de Wilson 95 % ≈ [0,60; 0,98].
- R6 con la opción A deja solo ~2–3 escenarios por pliegue y ~3–4 en test —
  **insuficiente incluso para una lectura descriptiva honesta de esa
  clase**; se declara como limitación crítica de A. Propuesta condicional:
  **B si la generación es viable antes del 10/12/2026; C si el plazo lo
  permite; A solo si no hay otra vía, con R6 declarado no evaluable.**
- Variantes (`v ≤ 3`): multiplican registros, no información; ambos números
  se reportan.
- Control de sobreplantilla: si el vecino más cercano **entre escenarios**
  de una clase es sistemáticamente alto tras la fusión (§1.1), la diversidad
  de hechos es insuficiente y se amplía antes de evaluar.

**Cierre G4 — justificación de B=300 y limitaciones estadísticas:**

- *Fundamentación científica:* intervalos para proporciones binomiales con
  n pequeño — Brown, L. D., Cai, T. T. y DasGupta, A. (2001), «Interval
  Estimation for a Binomial Proportion», *Statistical Science*
  16(2):101–133, doi:10.1214/ss/1009213286 (recomienda el intervalo de
  Wilson para n pequeño). Con test de R5/R6 = 6 escenarios, recall 6/6
  tiene IC de Wilson 95 % ≈ [0,61; 1,00] — la resolución de esa clase es
  1/6 ≈ 0,17; ninguna métrica por clase permite afirmaciones finas en las
  minoritarias. CV agrupada: Roberts et al. (2017), *Ecography*
  40(8):913–929, doi:10.1111/ecog.02881.
- *Fundamentación técnica:* aritmética completa verificada por cómputo
  (`firmas_objetivo(300)` en `src/generador_sinteticos.py` →
  75/60/60/45/30/30). **La partición por grupos no se asume estratificada:**
  `GroupShuffleSplit` no garantiza proporciones por clase — se evalúa
  `StratifiedGroupKFold` para la CV y se **comprueba la distribución
  efectiva** en cada pliegue al momento de ejecutar (registro en el
  informe del lote). Tratamiento de grupos con etiquetas mezcladas
  (fusión por similitud puede unir escenarios de categorías distintas):
  el grupo fusionado es **atómico** en la partición; para la estratificación
  cuenta con su multi-conjunto de etiquetas completo y se documenta su
  composición. Routing verificado (`tests/test_metadata_routing.py`,
  4 tests en verde — el test 4 es ahora estructural de solapamiento).
- *Evidencia experimental:* tabla recomputada con `val_sub` contabilizado —
  pool_sel **180 escenarios (45/36/36/27/18/18)** → por pliegue CV5 en la
  parte de validación: **R4 9 · R2/R1 ~7,2 · R3 ~5,4 · R5/R6 ~3,6**
  escenarios por clase. τ\* en val_sub ≈ 120 registros → estadístico de
  orden nº 25; por clase R5/R6 con ~12 registros → 3º estadístico de 12
  valores (grueso → intervalo por bootstrap de grupos obligatorio).
  Calibración sigmoid ajustada dentro de los pliegues sobre pool_sel:
  las minoritarias cuentan con **18 escenarios** cada una — establecida
  como marginal, no como garantía.
- *Alternativas:* (a) A=180 → R6 no evaluable (declarado); (b) C=360 →
  gana **~1,2 escenarios por clase minoritaria en test** (7,2 vs 6) a
  costa de +20 % de generación y de plazo; (c) reparto igual por clase
  (50/50) →
  **descartado**: contradice la distribución de la p. 5 del anteproyecto y
  no representa el flujo real de la p. 3; (d) B=300 proporcional →
  **propuesta**: mínimo que mantiene a las seis clases descriptivamente
  evaluables sin afirmar superioridad entre modelos (reconocido desde la
  auditoría de v2).
- *Naturaleza de la decisión (corrección explícita):* **B=300 es una
  decisión condicionada por recursos y plazo, no una suficiencia
  estadística demostrada.** No existe ningún cálculo de potencia que
  justifique que 300 escenarios bastan para distinguir modelos entre sí o
  para cotas de error estrechas en las minoritarias; lo que sí está
  demostrado es que A=180 deja a R6/R5 no evaluables incluso
  descriptivamente. La elección se defiende como «el mínimo volumen
  compatible con el plazo que conserva una lectura descriptiva honesta de
  las seis clases» — con las limitaciones ya cuantificadas arriba — y no
  como «suficiente».
- *Anteproyecto:* distribución literal de la p. 5; métricas Precision,
  Recall y F1 de la p. 7; priorización por impacto/urgencia (p. 3)
  operacionalizada por τ de cobertura — sin umbrales ni suficiencia
  prometidos en el texto aprobado.

### 3.3 Partición (orden fijo)

1. **Antes de todo:** fusión de grupos por similitud ≥ `u` (§1.1).
2. Split por `grupo_particion`: **test ~20 %** retenido (evaluación única).
3. Del 80 % restante, **primero se reserva `val_sub`** (~25 %, por grupos) —
  se aparta **antes** de cualquier selección de modelo.
4. Sobre el resto (`pool_sel`): **CV agrupada** con
   `StratifiedGroupKFold` para selección de modelo.
5. `val_sub` se usa una sola vez, para estimar τ\* (la calibración se decide
   en `pool_sel`, §4.2).
6. VCDB **sin rol** en ninguna partición (ver §5.1 y §7 D-8).

- **Verificación obligatoria de la partición** (al ejecutar, no antes): se
  registra la distribución efectiva por clase en cada partición y pliegue;
  **ninguna partición por grupos se presume estratificada** — si la
  desviación respecto del reparto objetivo es material, se documenta en el
  informe del lote (no se ajusta ex post sin registrar).
- **Grupos con etiquetas mezcladas** (posibles tras la fusión por
  similitud): son atómicos — entran en una sola partición completos; su
  composición multietiqueta se declara en la trazabilidad y se tiene en
  cuenta al leer métricas por clase.
- **Confianza de clasificación ≠ prioridad:** `p̂` y τ\* operan sobre la
  **confianza del clasificador** (cobertura/exactitud selectiva). La
  prioridad de atención por impacto/urgencia (anteproyecto p. 3) es una
  regla independiente (`docs/02` §9) que consume los campos del reporte,
  no `p̂`. No se confunden ni se combinan en una sola métrica.

---

## 4. Umbral τ, calibración y selección de modelo (C1, C2, C3)

### 4.1 Definición de τ\* (C1, corregida)

- `p̂` = probabilidad máxima de clase. **Cobertura** `c(τ) = P(p̂ ≥ τ)` es
  **no creciente** en τ (afirmación correcta y suficiente).
- **τ\* = max{ τ : c(τ) ≥ c\* }** — *el mayor umbral cuya cobertura sigue
  siendo ≥ c\** (la cobertura mínima exigida determina el umbral más alto
  admisible, no el más bajo).
- **Método fijado (estadístico de orden, sin interpolación):** con `p̂`
  ordenado de menor a mayor en `val_sub`, `n` registros:
  `τ* = p̂_(n − ⌈c*·n⌉ + 1)`. No se usa `np.quantile` interpolado: con
  **empates** en `p̂` (frecuentes con NB y textos de plantilla) todos los
  registros empatados en τ\* se aceptan — la cobertura resultante puede
  superar `c*`; se reporta la cobertura efectiva.
- **No se afirma monotonía de la exactitud:** la curva riesgo–cobertura no
  es en general monótona (El-Yaniv & Wiener, JMLR 2010;11:1605–1641) — la
  exactitud de aceptados se **reporta**, no se presume.
- **Desplazamiento al reentrenar:** τ\* se calcula con el modelo entrenado
  en `pool_sel`; el modelo final se reentrena con todo el train y la
  distribución de `p̂` cambia → **la cobertura en test no será necesariamente
  `c*`**; se reporta la cobertura efectiva en test y la diferencia. Declarado.
- **Inestabilidad de τ\*:** se reporta el IC de τ\* por **bootstrap de
  grupos** sobre `val_sub`.
- **c\* — parámetro operativo:** `c* = 0,80` (hasta ~20 % de
  derivación a revisión humana) — **aprobado por Magalí el 30/11/2026**.
  Es una **decisión operativa sin fuente**, declarada como tal; no es un
  umbral experimental.
- **La ficha técnica y la derivación por τ\*** (C4 — reformulada en la
  integración autorizada del 30/11/2026): con `p̂ ≥ τ*` la ficha afirma
  la categoría estimada; con `p̂ < τ*` **deriva sin afirmar categoría**
  (`derivada_baja_confianza`), mostrando la confianza calibrada y la
  marca «requiere revisión humana». La variante original de C4 (mostrar
  siempre la categoría estimada además de la marca) quedó reemplazada
  por esta regla aprobada en la integración; τ controla la afirmación
  de categoría, no la exhibición de la confianza.
- **Prohibido** ajustar τ ni `c*` con el test ni con Open-MalSec.

### 4.2 Calibración agrupada en sklearn 1.9.1 (C2, corregida)

Verificado en el entorno (`sklearn 1.9.1`, con introspección de la fuente
instalada por la auditoría: `CalibratedClassifierCV` enruta `groups` al
splitter interno solo con `enable_metadata_routing=True`):

- **TF-IDF dentro del calibrador:**
  `CalibratedClassifierCV(Pipeline(TfidfVectorizer → clf),
  cv=StratifiedGroupKFold(k))` — el vectorizador se reajusta en cada pliegue
  interno de calibración; sin fuga de IDF (C6 menor corregida).
- `set_config(enable_metadata_routing=True)`; `fit(X, y,
  groups=grupo_particion)`; OOF agrupado con
  `cross_val_predict(..., params={'groups': grupo_particion})`.
- **Método fijado a priori: `sigmoid` (Platt).** `isotonic` queda descartado
  a priori: sobreajusta con pocos datos (Niculescu-Mizil & Caruana, ICML
  2005, doi:10.1145/1102351.1102430; docs sklearn `CalibratedClassifierCV`).
- **Dónde se decide calibrar (corrección del cierre v3):** la comparación
  **no** se hace en `val_sub` — usar `val_sub` para decidir la calibración y
  luego para τ\* es una doble utilización del mismo conjunto que la
  auditoría señaló como problemática. La decisión calibrar/no calibrar forma
  parte de la **selección sobre `pool_sel`**: se comparan por CV agrupada el
  **Brier score OOF** del pipeline sin calibrar frente al pipeline con
  `CalibratedClassifierCV(method='sigmoid')` (ambos con TF-IDF dentro); se
  adopta sigmoid **solo si mejora el Brier OOF** — criterio fijo, no visual.
  La curva de fiabilidad se grafica como evidencia, no como criterio.
- **`val_sub` de uso único:** con la calibración ya decidida en `pool_sel`,
  `val_sub` se usa **una sola vez** para estimar τ\* y sus métricas
  (cobertura efectiva, exactitud de aceptados, IC de τ\* por bootstrap de
  grupos). No se afirma independencia estadística donde no existe: τ\* es un
  estimador sobre `val_sub`, cuya incertidumbre se cuantifica; la evaluación
  final no se apoya en `val_sub`.
- **Evidencia del routing:** el script de verificación del routing y de la
  firma de las funciones se guarda como artefacto reproducible en el
  repositorio antes de modelar (queda como tarea pendiente; la verificación
  de esta revisión fue interactiva, sin artefacto — la auditoría lo señaló).

### 4.3 Selección sin optimismo (C3, corregida)

Separación de roles (cierre v3):

| Etapa | Datos | Qué se decide/estima |
|---|---|---|
| Selección de modelo **y** de calibración | `pool_sel` (CV agrupada OOF) | clasificador por macro-F1 OOF; sigmoid sí/no por Brier OOF |
| Estimación de τ\* | `val_sub` (uso único, reservado antes) | cuantil de `p̂`, cobertura efectiva, IC por bootstrap |
| Evaluación final | test retenido + OM `cierta` | P/R/F1 por clase, macro-F1, cobertura real |

1. **`val_sub` se reserva primero** (§3.3.3): los datos donde se calcula τ\*
   **no participaron** en la selección de modelo ni de calibración — la
   afirmación de v2 era incorrecta y queda corregida; además `val_sub` ya no
   decide dos cosas (corrección del cierre v3).
2. **Selección (modelo + calibración):** solo sobre `pool_sel` con CV
   agrupada; macro-F1 OOF para el clasificador, Brier OOF para la
   calibración. Fundamento: Varma & Simon, BMC Bioinformatics 2006;7:91
   (doi:10.1186/1471-2105-7-91) y Cawley & Talbot, JMLR 2010;11:2079–2107 —
   seleccionar con la misma CV que estima el error produce sesgo optimista;
   por eso test queda intacto y `val_sub` se aparta antes de toda selección.
3. **Modelo congelado** → entrenado en `pool_sel` → τ\* estimado sobre
   `val_sub` → queda fijo.
4. **Evaluación única:** pipeline final entrenado sobre todo el train
   (`pool_sel + val_sub`) → evaluación una sola vez en test retenido y en OM
   `cierta`. **Limitaciones declaradas:** (a) el modelo final se reentrena
   con más datos que el que fijó τ\* → la cobertura en test no será
   necesariamente `c*`; (b) la selección sobre `pool_sel` comparte datos
   entre candidatos — optimismo residual acotado por el test intacto, no
   eliminado.

---

## 5. Evaluación diferenciada pública / sintética

### 5.1 Poblaciones

| Población | Rol | Etiqueta | Limitación declarada |
|---|---|---|---|
| Sintéticos ES (`grupo_particion`) | train + pool_sel + val_sub + **test** | categoría objetivo por construcción (firma), auditada por muestra P-E — ninguna regla se aplica registro por registro (P-D aprobada) | controlados, no reportes reales |
| Open-MalSec `cierta` | **evaluación «datos públicos», informe separado** | equivalencia derivada | inglés, plantillas, etiqueta derivada, **5 clases solamente** |
| VCDB | **sin rol** — rol de evaluación **revocado por Magalí el 28/11/2026** | — | antecedente exploratorio de `docs/01` |

### 5.2 Alcance exacto de lo que OM puede evaluar (C5)

- Las 420 `cierta` cubren **5 de 6 categorías** (R6: 0; R5 solo por los 5
  `resource_exhaustion` en revisión — si la reclasificación propuesta se
  confirma, el conjunto elegible cubre **4 clases**, §5.2 siguiente).
- Inglés, textos de plantilla (~20 palabras), etiqueta **derivada** de
  equivalencias de tipo — **no son incidentes reales argentinos**; el
  informe describe separabilidad de tipos equivalenciados bajo la
  representación canónica, no desempeño real ni evaluación completa de las
  seis clases.
- **Elegibilidad (lista congelada por `registro_id`, 28/11/2026 —
  `data/processed/om_evaluacion_elegibles_v1.csv`, SHA-256
  `39e537ec…cd0f47`):** equivalencia `cierta` **menos** los 162 registros de
  esquema plano sin `classification` (72 de ellos eran ciertas: 51 MW +
  20 MW + 1 AC) **con** las decisiones `docs/01` §8.1 aplicadas
  (`malware_delivery` → incierta en todos los subconjuntos — 5 registros
  corregidos de `sin_definir`; `oauth_phishing` revisada: los textos
  satisfacen R4 y permanecen; `mfa_fatigue`: los 5 de `phishing-email-inbound`
  nunca fueron ciertas —los de `cloud-saas` sí confirman aprobación—) **y
  con la reclasificación propuesta de `resource_exhaustion`** (los 5 textos
  describen carga elevada, no degradación observada → incierta por D-A;
  **pendiente de confirmación de Magalí**).
- **Conjunto elegible resultante: 343 registros, 4 clases** (PH 153 · FR 85 ·
  AC 55 · MW 50 · **IN 0 · R6 0**), agrupados en **91 grupos**
  (`(subconjunto, record_family)`, fallback por registro): PH 53 · FR 17 ·
  AC 11 · MW 10. **macro-F1 sobre OM se define sobre las 4 clases
  presentes.** Si `resource_exhaustion` permanece cierta: 348 registros, 5
  clases (IN: 5 registros/1 grupo).
- **Similitudes recalculadas con la representación canónica** (TF-IDF char
  3–5, `similitud_textual`, 28/11/2026): **0 vecinos cross-grupo ≥0,8**
  (máximo cross ≈ 0,757; mediana intra-registro 0,94; 857 vecinos
  intra-grupo ≥0,8) — se confirma la separación por familia bajo la
  representación vigente (`data/processed/om_auditoria_similitud_v2.csv`).
- **Agrupación para el bootstrap:** `(subconjunto, record_family)`; los
  registros **sin familia** agrupan **por registro individual**
  (conservador: cada registro es su propio grupo).
- **Representación (aprobada 22/11/2026):** plano → `Input` completo;
  estructurado → `subject + " " + message`; excluidos `attachment`,
  `instruction`, `output`, `metadata`, `context`, `actor`,
  `case_reference` (`texto_canonico`, `src/extraccion_openmalsec.py`; el
  notebook lo consume). OM **solo se transforma**: vectorizador y modelo
  ajustados solo en train sintético.

### 5.3 Métricas e informes

- Por conjunto: matriz de confusión, **Precision, Recall y F1 por clase**
  (anteproyecto p. 7), **macro-F1** principal, weighted-F1 de referencia,
  cobertura y proporción de derivaciones bajo τ\*.
- IC por **bootstrap de grupos** (`grupo_particion`; OM: `(subconjunto,
  record_family)` con fallback por registro).
- **Informe comparativo de modelos** (anteproyecto p. 7): candidatos con
  macro-F1 OOF y varianza entre pliegues — sin afirmar superioridad (§3.2).
- Informes público y sintético **por separado, nunca promediados**.

---

## 6. Generador sintético: generación y controles

1. **Hechos → variantes → texto:** matriz de cobertura categoría ×
   `estado_hecho` × `vector` × sector × perfil; firma con vocabulario
   controlado (§1.1); unicidad de firmas.
2. **Herramienta generativa — RESUELTO (28/11/2026):** **Claude Pro**
   (Anthropic) en modalidad interactiva, decidido por Magalí. El art. 10
   del Reglamento TFI contempla la generación de datasets sintéticos con
   IA ante la indisponibilidad de datos reales por confidencialidad —
   respaldo institucional suficiente, sin consulta adicional obligatoria
   al tutor (cita literal pendiente de verificación, `docs/07` §10.3). La
   especificación reproducible completa — prompts versionados, esquema de
   salida, controles y división de responsabilidades — es el **contrato de
   generación de `docs/07`**. *Ejecución real por lote (verificado en
   `generacion` de cada lote): L2–L4.02 por Claude Code (CLI)
   `claude-opus-5-5`; L5.01 por Devin CLI `swe-2-high` con
   generador = validador; L1 mixta pre-protocolo — ver `docs/06` D-1.*
   Limitación honesta: la interfaz no expone
   `seed`/`temperature`; la reproducibilidad se sostiene por plan
   determinista + prompts versionados + hash del lote, no por igualdad
   literal de salida.
3. **Anti-delación:** atributos del reporte desde la matriz compartida (§2);
   campos de diseño fuera del vector; **control de longitud por clase** (la
   longitud no puede ser predictiva de la categoría — se reporta por clase).
4. **Anti-contradicción (P-D de `docs/02` §12):** la etiqueta deriva de la
   firma; el texto debe afirmar los hechos de la firma; los desvíos se
   detectan en la muestra (P-E) y se resuelven **descartando/regenerando o
   creando escenario nuevo — nunca reetiquetando** dentro del `escenario_id`.
5. **Pruebas de atajo (nuevas, B2):** baselines de diagnóstico en el propio
   conjunto antes de evaluar: (a) clasificador entrenado **solo con
   longitud** del texto; (b) clasificador **solo con campos de diseño**;
   (c) distribución de longitud por clase. Si (a) o (b) superan el azar de
   forma relevante → hay fuga/atajo: se documenta y se corrige la
   generación antes de modelar.
6. **Anti-duplicados:** dedup exacto (normalización D5) + fusión de grupos
   por `u` (§1.1) antes de particionar.
7. **Marcadores:** `.invalid`/`[CBU]`/`[TELÉFONO]` (RFC 2606).
8. **Reproducibilidad:** `semilla` y `config_generacion` por registro;
   lotes congelados con hash documentado; prompts versionados (pendiente 2).
9. **Aceptación (anteproyecto p. 5):** reglas automáticas + dedup +
   **revisión manual de muestra** según P-E de `docs/02` §12 (n=30
   exploratorio aprobado 28/11/2026: 5 escenarios/clase, un registro por
   escenario, reporte por estrato).

---

## 7. Matriz de decisiones propuestas

| # | Decisión propuesta | Científico | Técnico | Evidencia propia | Estado |
|---|---|---|---|---|---|
| D-1 | τ\* = max{τ : c(τ) ≥ c\*} vía estadístico de orden con regla de empates; `c* = 0,80` propuesto (operativo, sin fuente); ficha con categoría + marca de revisión; cobertura efectiva reportada en test | El-Yaniv & Wiener 2010 (RC no monótona); Niculescu-Mizil & Caruana 2005 | `predict_proba`, orden de p̂ en val_sub | audit C1/C4 | **Resuelto 30/11/2026:** `c*`=0,80 aprobado; τ\*=0,7787 en `val_sub` (IC95 bootstrap de grupos B=1000: [0,742;0,813]); cobertura efectiva en test 0,819 |
| D-2 | `grupo_particion` opaco; firma con vocabulario controlado; fusión por similitud ≥ `u` antes de partir | Roberts et al. 2017; Kaufman et al. 2012 | `StratifiedGroupKFold` | 0 cross ≥0,8 en OM con `texto_canonico` (recálculo 28/11, `om_auditoria_similitud_v2.csv`) | **Resuelto 30/11/2026:** `u`=0,70 autorizado y aplicado antes del split (3 componentes fusionados, 6 escenarios; 1.897 grupos — `e2_grupos.json`) |
| D-3 | `vector` restringido por categoría; atributos del reporte por matriz compartida; pruebas de atajo y control de longitud | anteproyecto p. 5; Kaufman et al. 2012 (fuga por atajos) | baselines solo-longitud/solo-campos | audit B2 | **Matriz aprobada 28/11/2026 (G3)**; pruebas de atajo §6.5 pendientes de ejecución |
| D-4 | Distribución 25/20/20/15/10/10 + reparto proporcional de escenarios | anteproyecto p. 5 (**verificado**) | — | cita §3.1 | **Aplicado:** reparto G4 ejecutado en el lote (75/60/60/45/30/30 de 300 escenarios) |
| D-5 | Volumen por opciones A/B/C (180/300/360) con val_sub contabilizado; ninguna suficiente | Roberts et al. 2017; Varma & Simon 2006 | bootstrap de grupos | audit B1 | **Resuelto por ejecución:** opción B = 300 escenarios adoptada (G4) y lote generado |
| D-6 | Macro-F1 + per-class + IC; en OM macro-F1 sobre 5 clases; informes separados; sin afirmar superioridad | Géron c.3 (métricas); Tan c.3 (evaluación) | `classification_report` | desbalance real; Wilson ilustrativo audit | **Ejecutado 30/11/2026:** informes separados interno/externo con IC por bootstrap de grupos |
| D-7 | OM `cierta` (con §8.1 + revisión `resource_exhaustion` + exclusión de planos sin `classification`) = evaluación pública limitada | — | `texto_canonico` aprobado | AP-11; `docs/01` §2.4/§8.1 | **Ejecutado 30/11/2026:** evaluación OM sobre los 343 elegibles (4 clases presentes; reclasificación E5 pendiente de confirmación) |
| D-8 | VCDB **sin rol** en la evaluación | — | — | audit C7 | **Resuelto: rol revocado por Magalí el 28/11/2026** (`docs/01` §6/§8.1) |
| D-9 | Calibración: TF-IDF dentro del calibrador, solo `sigmoid`, decisión por Brier OOF en `pool_sel`; `val_sub` de uso único para τ\*; routing con metadata (artefacto E3 completado) | Niculescu-Mizil & Caruana 2005; Varma & Simon 2006 | `CalibratedClassifierCV` + `Pipeline` + `params={'groups':…}` (sklearn 1.9.1, verificado en env) | audit C2/C6 + cierre v3 | **Resuelto 30/11/2026:** `sigmoid` adoptado por mejor Brier OOF en `pool_sel`; `val_sub` usado una sola vez para τ\* (`modelo_svm_lineal_cal.joblib`) |
| D-10 | Marcadores `.invalid`/`[CBU]` | RFC 2606 | — | `docs/03` §4 (retirado) | **Aplicado:** marcadores operativos en el pipeline del lote (`validaciones_lote`) |
| D-11 | Criterios operativos P-A…P-E revisados (reconciliados con §5.3/§7.2/§7.3) | `docs/02` §4/§6/§8; Hanley & Lippman-Hand 1983 (por estrato) | — | audit B3/§3 | **Resuelto:** P-A…P-E aprobadas 28/11/2026; `docs/02` congelada `v1.1` |

---

## 8. Tabla de bloqueos y decisiones pendientes

### 8.1 Inventario de decisiones que bloquean la generación (estado real al 28/11/2026)

| # | Pendiente | Estado real | Decisión propuesta / recomendación | Aprobación o consulta | Archivo/sección |
|---|---|---|---|---|---|
| G1 | Congelar `docs/02` con propuestas aprobadas | **RESUELTO (28/11/2026):** P-A aprobada (indicio por acción de tercero exige descripción observable concreta); P-D aprobada (capas construcción/regla-normativa/revisión humana; ninguna regla se aplica registro por registro); `docs/02` **congelada como `v1.1`** — SHA-256 `8c37effd…bc4fe32` registrado externamente (bitácora y `docs/06`) | P-A…P-E resueltas; procedimiento ciego de P-E precisado (hoja sin `categoria_intencionada` ni `escenario_id`) | Ya otorgada — no volver a pedir | `docs/02` §12 + encabezado de estado |
| G2 | Destino de los pedidos de MFA inciertos | **RESUELTO (aprobado 28/11/2026):** sin aprobación no demuestran acceso; no auto-R2 ni auto-R6; actividad anómala confirmada → R6; aprobación fraudulenta con acceso concedido → R2; insuficiente → pendiente | Aplicado en `docs/02` §5.3, §7.2 y §12 | Ya otorgada — no volver a pedir | `docs/02` §5.3, §7.2, §12 |
| G3 | Matriz de plausibilidad compartida (atributos del reporte) | **RESUELTO (aprobada 28/11/2026):** atributos compartidos, ponderaciones, `vector` multivaluado por categoría, `usuarios_afectados`↔`alcance` y R6 sin restricción — ver §2.1; controles negativos R0/pendiente **excluidos** por decisión — ver §2.2 | Matriz completa en §2.1 + cobertura exhaustiva de §7 en §2.2 (33 escenarios). Verificación anti-atajo §6.5 **pendiente del lote**, sin umbrales prefijados; trazabilidad requisito→evidencia en `docs/06_matriz_trazabilidad.md` | Ya otorgada — no volver a pedir | `docs/04` §2.1–2.2; `docs/06` |
| G4 | Volumen A/B/C + reparto + tamaño de `val_sub` | **RESUELTO (aprobado 28/11/2026):** B = 300 escenarios, reparto proporcional 75/60/60/45/30/30; particiones corregidas (test 60 · val_sub 60 · pool_sel 180) | Decisión condicionada por recursos/plazo, no suficiencia estadística | Ya otorgada — no volver a pedir | `docs/04` §3.2–3.3 |
| G5 | Herramienta generativa (modelo, versión, prompts versionados, semillas) | **RESUELTO (28/11/2026):** Claude Pro (modalidad interactiva) como generador principal; contrato reproducible en `docs/07` (prompts versionados, esquema, controles, división de responsabilidades). Respaldo institucional: art. 10 del Reglamento (sin consulta obligatoria al tutor; cita literal pendiente de verificación). Limitación: sin `seed`/`temperature` — reproducibilidad por plan + prompts + hash, no literal. **Ejecución real:** L2–L4.02 por Claude Code (CLI) `claude-opus-5-5`; L5.01 por Devin CLI `swe-2-high` (generador = validador); L1 mixta — ver `docs/06` D-1 | Contrato `docs/07`; pendientes operativos §10 (semilla del lote, identificador del modelo al ejecutar, cita art. 10/11, `u`) | Ya otorgada — no volver a pedir | `docs/07`; `docs/04` §6 ítem 2 |
| G6 | Vocabulario de roles de la firma (`actor`/`mecanismo`) | **RESUELTO (aprobado 28/11/2026):** modelo completo (6 actores × 5 mecanismos, conjunto de roles multivaluado, combinaciones por categoría, tratamiento de indeterminados, firma canónica `57731b4`). Sub-opciones de refinamiento G6-2/3/4 quedan pendientes como propuestas (`PROPUESTAS_G6` en `src/generador_sinteticos.py`); la opción vigente (a) es la implementada y no bloquea | Vocabulario y tabla de combinaciones en §1.1 | Ya otorgada — no volver a pedir | `docs/04` §1.1 |
| G7 | Tamaño de la muestra P-E y tolerancia de error | **RESUELTO (aprobado 28/11/2026):** n=30, 5 escenarios/categoría, unidad `escenario_id`, un registro por escenario, control exploratorio — sin cota global ni decisiones por clase | Sin extrapolar desacuerdos a la clase; sin conformidad ISO afirmada | Ya otorgada — no volver a pedir | `docs/02` §12 P-E |

### 8.2 No bloquea generar; bloquea (o condiciona) el entrenamiento/evaluación

| # | Pendiente | Por qué bloquea | Alternativas viables | Recomendación | Quién resuelve |
|---|---|---|---|---|---|
| E1 | `c*` (propuesta 0,80) | τ\* depende de c*; sin c* no hay derivación operativa | 0,80 propuesto; otro valor por presupuesto de derivación | **RESUELTO 30/11/2026:** `c*`=0,80 aprobado por Magalí (decisión operativa, sin fuente; τ\*=0,7787 derivado) | Magalí ✔ |
| E2 | `u` de fusión/dedup | Se fija inspeccionando la distribución del conjunto generado | Inspeccionar y fijar antes del primer split | **RESUELTO 30/11/2026:** `u`=0,70 autorizado y aplicado antes del split (3 componentes, 6 escenarios; `e2_grupos.json`) | Devin + Magalí ✔ |
| E3 | Script-artefacto del routing de `groups` | **HECHO 28/11/2026** — `tests/test_metadata_routing.py` (4 tests, todos pasan) | — | Artefacto en repo; evidencia: routing activo propaga `groups` al splitter del calibrador; sin routing no propaga (ValueError/None) | Devin ✔ |
| E4 | Recálculo de similitudes OM con representación vigente | **HECHO 28/11/2026** — recalculado con `texto_canonico` + TF-IDF char 3–5 | — | Resultado: **0 cross-grupo ≥0,8** (máx. ≈0,757; mediana 0,94; 857 intra-grupo ≥0,8); `data/processed/om_auditoria_similitud_v2.csv` | Devin ✔ |
| E5 | Revisión de `resource_exhaustion` contra D-A | **Revisado 28/11/2026** — los 5 textos describen carga elevada «far above baseline», no degradación observada | Reclasificar a incierta (aplicado en la lista E8) | Reclasificación propuesta; **pendiente de confirmación de Magalí** | Magalí confirma |
| E6 | Candidatos del informe comparativo | Anteproyecto exige comparar algoritmos | Comparación ejecutada 30/11/2026: **NB multinomial vs `LinearSVC`** sobre TF-IDF (LR quedó como tercer candidato posible, fuera de la comparación principal) | **RESUELTO 30/11/2026:** `svm_lineal` seleccionado por Magalí (macro-F1 OOF 0,9251 vs NB 0,5699) | Magalí ✔ |
| E7 | T7b: listas de activos críticos por sector | Sin ellas `activo_critico` queda sin contenido operativo | Lista mínima por sector de la matriz de escenarios | Redactar 3–5 activos por sector usado | Magalí + Devin |
| E8 | Congelar lista OM elegible por `registro_id` | **HECHO 28/11/2026** — `data/processed/om_evaluacion_elegibles_v1.csv` (SHA-256 `39e537ec…cd0f47`) | — | 343 registros / 4 clases / 91 grupos (con `resource_exhaustion`→incierta); variante 348/5 clases si se mantiene cierta | Devin ✔ (reclasificación pendiente de confirmar) |

### 8.3 Limitaciones declaradas (no se resuelven, se informan)

- R6 y posiblemente R5 no existen en el conjunto elegible OM (evaluación pública: 4–5 clases según la reclasificación de `resource_exhaustion`).
- Todo acuerdo de anotación es intra-anotadora (una sola persona).
- La evaluación OM describe separabilidad de tipos equivalenciados, no desempeño real.
- Ninguna opción de volumen permite afirmar superioridad entre modelos.
- τ\* estimado en `val_sub` se desplaza al reentrenar; cobertura efectiva reportada en test.

**Pendiente de aprobación de Magalí (al 30/11/2026):**
E5 (confirmación de reclasificación) y E7 (listas de activos críticos);
de §7 quedan sin ejercer solo las sub-opciones G6-2/3/4 (no bloqueantes).
G1, G2, G3, G4, G5, G6 y G7 resueltos el 28/11/2026. Tareas completadas
ese día: E3, E4, E8 (con la salvedad de E5).
**Resoluciones del 30/11/2026:** E1 (`c*`=0,80), E2 (`u`=0,70 aplicado),
E6 (`svm_lineal` seleccionado), D-1 (τ\*=0,7787) y D-9 (`sigmoid` por
Brier OOF); D-2, D-3, D-4, D-5, D-6, D-7 y D-10 aplicadas por la
ejecución del lote, la partición y la evaluación. La generación se
ejecutó (lotes registrados en la bitácora) y el baseline_v2 quedó
entrenado, evaluado e integrado en el prototipo.
