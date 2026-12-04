# 02 · Taxonomía y reglas de etiquetado

**Versión de la guía:** `v1.1` (**congelada el 28/11/2026** tras la aprobación de P-A y P-D).
**Fecha de redacción:** 2026-10-25 (UTC).
**Origen:** la especificación aprobada por la autora durante la etapa de diseño, con sus correcciones sucesivas (D1 a D8, D-A a D-D, tensión 1 y la precisión final de D1). Este documento **la transcribe sin agregar criterios nuevos**. Lo que no se pudo reconstruir con certeza, o lo que presenta una contradicción, quedó en la §11 como **pendiente de confirmación**.

**Estado:**
- La guía se usa para anotar los datos de Cibertriaje y para revisar las equivalencias de las fuentes (`docs/01_fuentes_y_datasets.md`). El protocolo del conjunto manual (`docs/03_protocolo_conjunto_manual.md`) fue **retirado el 28/11/2026** por autorización de Magalí y ya no es un requisito activo.
- **Congelada el 28/11/2026 como `v1.1`** (G1 cerrado: P-A, P-B, P-C, P-D y P-E aprobadas). El SHA-256 de este archivo se registra **fuera de él** — en `docs/bitacora_desarrollo.md`, `docs/04` §8.1 y `docs/06` — porque escribirlo aquí invalidaría el propio hash. La versión se anota en cada registro (`version_guia`). Cualquier cambio posterior crea una versión nueva (`v1.2`, `v2`…), con la lista de cambios.
- **Las pruebas automáticas de la matriz de prioridad (T1 a T9) están implementadas y pasan** en `tests/test_priorizacion.py` (§9.5).
- **Actualización 2026-11-22:** incorpora las decisiones metodológicas aprobadas (el estado de cada punto queda en §11). La guía sigue siendo `v1` (borrador): **no está congelada**.
- **Actualización 2026-11-28 (cierre G1):** incorpora las decisiones aprobadas el 28/11/2026 (P-A, P-B, P-C, P-D y P-E de §12; pedidos de MFA §5.3 y §7.2; `ambiguo` obligatorio §6.1). Se corrige el encabezado de §12, se añade el punto P14 a §11 (`estado_revision`) y se precisa el procedimiento ciego de P-E (la hoja de anotación no muestra `categoria_intencionada` ni `escenario_id`). Con las cinco propuestas aprobadas, la guía queda **congelada como `v1.1`** — su SHA-256 se registra externamente (ver el punto anterior).

**Marcas:**
- **[F]** respaldado por una fuente verificable.
- **[O]** observado en los datos inspeccionados.
- **[P]** decisión propia de Cibertriaje. **No es una definición oficial.**
- **[?]** pendiente de verificar o de confirmar.

**Fuentes citadas:**
- **[G]** Guía de la Disposición 3/2023 (Anexo I, IF-2023-69993929-APN-SSTI#JGM, BO 35205, 6/7/2023), citada por la numeración impresa de sus páginas. Es obligatoria solo para el sector público. La Disposición 3/2023 fue publicada en el Boletín Oficial el 06/07/2023 y entró en vigencia desde esa fecha, conforme a su artículo 2. En la consulta realizada el 22/11/2026, la Disposición continúa incluida en el apartado de normativa de ciberseguridad de Argentina.gob.ar. No se localizó una derogación o sustitución expresa posterior en las fuentes oficiales consultadas. Esta comprobación documental no constituye una certificación jurídica independiente de su vigencia actual.
- **[RSIT]** taxonomía RSIT publicada en MISP, versión 1003.
- **[V-A]** definiciones de las acciones de VERIS (`verisframework.org/actions.html`).
- **[V-E]** valores admitidos por el esquema VERIS (`verisc-enum.json`).
- **[AP]** el anteproyecto aprobado.
- **[CERT.ar]** RFC 2350 del CERT.ar. Referencia técnica y contextual: **no se copian sus taxonomías ni se amplía el alcance**.
- **[NIST]** NIST SP 800-61 Rev. 3 (2025). Referencia técnica y contextual, en los mismos términos.
- **[FIRST]** FIRST CSIRT Services Framework v2.1. Referencia técnica y contextual, en los mismos términos.
- **[INCIBE]** Instituto Nacional de Ciberseguridad de España (INCIBE), *Guía nacional de notificación y gestión de ciberincidentes*, aprobada por el Consejo Nacional de Ciberseguridad el 21/02/2020 (`https://www.incibe.es/sites/default/files/contenidos/guias/doc/guia_nacional_notificacion_gestion_ciberincidentes.pdf`). Referencia complementaria para los tipos de incidentes.
- La tabla de correspondencia contextual con [CERT.ar], [INCIBE] y [NIST] está en §3.1.

---

## 1. Principio general

- **[F]** Cuando un incidente encaja en varios tipos, [G] indica que *"se clasificará según aquel que mejor se ajuste a la situación acontecida que motiva el reporte"* (§4, p. 3).
- **[P]** Cibertriaje operacionaliza ese principio con la **regla R** (§4): un orden de precedencia fijo y documentado. Su justificación es la **reproducibilidad**. **R no es una regla oficial**, y [G] no establece este orden.
- **[P]** Se etiqueta **lo que afirma el texto**, no lo que se supone que pasó.

## 2. Las seis categorías [P]

Las definiciones son del proyecto y se apoyan en los tipos de [G] de la §3.

| Categoría | Definición operacional | Excluye → adónde va |
|---|---|---|
| **Phishing** | Suplantación o engaño para que la víctima **revele** credenciales, códigos o datos (incluidos los de pago), **o ejecute una acción inducida** (por ejemplo, instalar o usar una herramienta), **sin que el texto establezca la presencia de malware** | Uso posterior de esos datos por un tercero → Accesos. Código cuyo carácter malicioso afirma el texto → Malware (§5.1). Pedido de ejecutar un pago → Fraude. Pedido de instalar un programa de acceso remoto → §7.1 |
| **Accesos no autorizados** | **Consumado:** el texto atribuye a un tercero **al menos una acción** hecha con el acceso, las credenciales, los instrumentos o el equipo de la víctima, incluido el control remoto. **Intento:** el texto describe **acciones técnicas directas** de un tercero sobre cuentas o sistemas **que no le pertenecen** (§5.3) | Un atributo atípico sin otra evidencia (ubicación, horario, dispositivo) → R6. Uso **legítimo** de privilegios propios → R0. Uso **deliberado y anómalo** de privilegios propios, con indicios suficientes → R6 (§5.8) |
| **Malware y ransomware** | Código **cuyo carácter malicioso afirma el texto**, **entregado a la víctima, presente en un equipo o sistema, o ejecutado** (§5.1) | Software legítimo usado en una estafa o un ataque → se clasifica por las acciones hechas con él (R2 o R3). Adjunto o archivo recibido **sin que el texto afirme su carácter malicioso** → se evalúa según la evidencia de engaño (§7.3) |
| **Fraude y estafa en línea** | Engaño para que la víctima **ejecute un pago o entregue** dinero o bienes, **se haya concretado o no** | Revelar datos → Phishing. Operación hecha por un tercero sobre el equipo o la cuenta → Accesos |
| **Indisponibilidad del servicio** | **Degradación o caída observada**, sin malware como causa, sea cual sea la causa | Ransomware → Malware. DoS sin degradación confirmada → R6 (D-A). Mantenimiento programado → R0 |
| **Actividad anómala sin clasificar** | Posible evento de seguridad **cuya naturaleza no se determina** (`ambiguo = sí`); también los casos que esta guía destina expresamente a esta categoría (DoS sin degradación, §5.6; atributo atípico sin otra evidencia, §5.3) | Tipos fuera de alcance → R0. Reporte que no permite saber si hubo un evento → pendiente de determinación, sin categoría (§4) |

## 3. Trazabilidad con la Guía

- La criticidad oficial de cada tipo sale de [G] §5.1.1, pp. 7–8 [F].
- Las equivalencias con [RSIT] están verificadas en su *machinetag* [F].
- **La asignación de cada tipo a una categoría es [P].**

| Categoría | Tipos de [G] (criticidad oficial) | [RSIT] |
|---|---|---|
| Phishing | Phishing (Alto); Suplantación o Ingeniería social cuando se busca que la víctima revele datos (Medio) | `fraud:phishing`, `masquerade`, `social-engineering` |
| Accesos | Explotación de vulnerabilidades, Fuerza bruta, Compromiso de equipo/sistema, Acceso y Modificación no autorizados (Alto); Compromiso de cuenta (Medio) | `intrusion-attempts:*`, `intrusions:*`, `information-content-security:unauthorised-*` |
| Malware | Malware, Ransomware, C&C (Alto); Botnet (Medio) | `malicious-code:*` |
| Fraude | Suplantación cuando se busca que la víctima pague (Medio). [G] llama a la clase *"Indicio de fraude"* (§4, p. 5). **[?] [G] no tiene un tipo específico para estafas entre particulares** | `fraud:masquerade` |
| Indisponibilidad | DoS/DDoS, Sabotaje, Interrupciones (Alto); Configuración errónea (Medio). Solo con degradación observada. [G] define el DoS por su *objetivo* (§4, p. 4); **la divergencia es intencional** (D-A) | `availability:*` |
| Actividad anómala | Ataque desconocido (Alto); Otros: *"no puedan ser clasificados"* (Bajo, §4, p. 5) | `other:*` |
| **R0 (excluido)** | SPAM, Manifestación de odio, Abuso sexual infantil o contenido sexual, Escaneo aislado (D2), Robo físico, Pérdida de datos por hardware, Uso no autorizado de recursos, Derechos de autor, Activo vulnerable, APT; extorsión sin ataque en curso (D3); **exposición accidental de información sin acción de un tercero** ([G] *Revelación de información*); **uso legítimo de privilegios propios** | — |

**[O, sobre la tabla]** Cinco de las seis categorías agrupan tipos con distinta criticidad oficial. Por eso **la categoría no es una entrada de la priorización** (§9).

- El uso **deliberado y anómalo** de privilegios propios, con indicios suficientes, **no** entra en R0: se evalúa como R6 con `ambiguo = sí`. El criterio de «indicios suficientes» está en §5.8.

### 3.1 Correspondencia contextual con CERT.ar, INCIBE y NIST

Correspondencia **conceptual y contextual, no equivalencia normativa**: ninguna de estas fuentes prescribe las categorías R0–R6 de Cibertriaje, y no se copian ni adoptan automáticamente sus taxonomías.

| Cibertriaje | CERT.ar / referencia INCIBE | NIST SP 800-61 Rev. 3 | Relación |
|---|---|---|---|
| R0 — Fuera de alcance (excluido) | Sin correspondencia directa | Criterios de declaración de incidentes, DE.AE-08 | R0 es una decisión de alcance de Cibertriaje, no un tipo de incidente |
| R1 — Malware | Código dañino: sistema infectado, distribución de malware | Ransomware, despliegue de malware y análisis de eventos adversos | Correspondencia conceptual directa |
| R2 — Accesos no autorizados (intrusión) | Intento de intrusión, intrusión, compromiso de cuentas y aplicaciones | Toma de cuentas, acceso no autorizado y análisis de incidentes | Correspondencia conceptual directa |
| R3 — Fraude | Fraude: uso no autorizado de recursos y otras modalidades | Fraude financiero como consecuencia de phishing y compromiso de cuentas | Correspondencia parcial; NIST no establece una categoría general equivalente de fraude |
| R4 — Phishing (ingeniería social / engaño) | Ingeniería social, suplantación y phishing | Phishing como vector o actividad dentro de ejemplos de incidentes | Correspondencia conceptual, con diferencias de clasificación |
| R5 — Indisponibilidad del servicio | DoS, DDoS, sabotaje e interrupciones | Denegación de servicio y afectación de disponibilidad | Correspondencia conceptual directa |
| R6 — Evento indeterminado | Sin equivalencia directa; no confundir con «Otros» | Análisis de eventos adversos y validación preliminar | Correspondencia funcional, no equivalencia de categoría |

**Divergencias declaradas:**

- **Phishing:** INCIBE lo ubica dentro de Fraude. Cibertriaje lo clasifica en R4 cuando el hecho corresponde a engaño para obtener información o inducir una acción, y reserva R3 para maniobras fraudulentas conforme a sus reglas propias. Es una adaptación metodológica deliberada.
- **R0 y R6:** no son categorías ordinarias de incidentes. R0 representa exclusión confirmada del alcance; R6 representa indicios suficientes de un posible evento cuya naturaleza no puede determinarse. No equivalen a «Otros» de INCIBE.
- **Impacto y peligrosidad:** INCIBE y NIST distinguen clasificación, impacto y evaluación de riesgo. Esto respalda mantener independientes la categoría y la prioridad de Cibertriaje.

**Fundamentación:** [CERT.ar] (RFC 2350) describe el servicio y la taxonomía de referencia de CERT.ar, basada en INCIBE; la guía de INCIBE [INCIBE] se usa como referencia complementaria para los tipos de incidentes; [NIST] aporta conceptos de análisis, validación, categorización y priorización.

## 4. Regla R [P]

Se aplica en orden. **Gana el primer paso cuya condición se cumple**, siempre sobre lo que **afirma** el texto.

| Paso | Condición | Resultado |
|---|---|---|
| **R0** | Tipo de la lista de exclusión (§3) — incluidos la exposición accidental sin tercero y el uso legítimo de privilegios propios —, o un hecho que no es de seguridad; mantenimiento programado | **Excluir** del entrenamiento; puede ir al conjunto de casos fuera de alcance |
| **R1** | Código **cuyo carácter malicioso afirma el texto**: **entrega confirmada** a la víctima, **presencia** en un equipo o sistema, o **ejecución** — aunque no se haya ejecutado (§5.1) | Malware y ransomware |
| **R2** | Un tercero **realizó al menos una acción** con el acceso, las credenciales, los instrumentos o el equipo de la víctima, incluida la sesión remota (consumado), **o** hay **acciones técnicas directas** de un tercero sobre cuentas o sistemas **que no le pertenecen** (intento) (§5.3) | Accesos no autorizados |
| **R3** | Engaño para que la víctima pague o entregue bienes, consumado o no | Fraude y estafa en línea |
| **R4** | Suplantación o engaño para que la víctima revele datos **o ejecute una acción inducida**, con evidencia del engaño, **sin que el texto establezca la presencia de malware** | Phishing |
| **R5** | Degradación o caída observada, sin malware | Indisponibilidad del servicio |
| **R6** | **Posible evento de seguridad cuya naturaleza no se determina** (`ambiguo = sí`); también los casos que esta guía destina expresamente a esta categoría (DoS sin degradación, §5.6; atributo atípico sin otra evidencia, §5.3) | Actividad anómala sin clasificar |

**Por qué R1 va primero:** se apoya en la contención del equipo afectado que [G] ubica en el triaje: *"se aislará el equipo de la red"* (§6.3, p. 16). Es un argumento de apoyo, no una regla de [G].

- **Caso sin evidencia suficiente de evento — criterio aprobado (cierra el pendiente P9 de §11):** se distinguen tres situaciones:
  - **Fuera de alcance confirmado** → R0.
  - **Indicios de un posible evento de seguridad cuya naturaleza no se determina** → R6 con `ambiguo = sí`.
  - **La información disponible no permite determinar si ocurrió un evento de seguridad** → el reporte queda **pendiente de determinación, sin categoría** (tratamiento en §6.1). La mera presencia de una solicitud o de un archivo **no** es por sí sola evidencia suficiente de incidente.

## 5. Criterios auxiliares [P]

### 5.1 Software legítimo frente a código malicioso

- **[F]** VERIS define el malware como *"any malicious software, script, or code run on a device that alters its state or function"* [V-A], y al mismo tiempo incluye **`Adminware`** entre los valores de `action.malware.variety` [V-E].
- **[P] Cibertriaje se aparta de VERIS en este punto.** R1 exige que el texto **afirme el carácter malicioso** del código. Cuenta como evidencia cualquiera de estas cosas:
  - detección por una herramienta de seguridad;
  - comportamiento malicioso descrito (cifrado, robo de datos, interceptación de SMS, superposición de pantallas, ocultamiento);
  - que el texto lo identifique como malware, troyano, APK falsa o ransomware.
- **Entrega, presencia y ejecución son estados distintos** (criterio aprobado):
  - **Entrega:** el archivo alcanzó un entorno bajo control de la víctima y quedó disponible o almacenado allí.
  - **Presencia:** el código se encuentra en un equipo o sistema. Puede coincidir con una entrega confirmada.
  - **Ejecución:** el código efectivamente corrió.
  - No se usa «presente o se ejecutó» como si ambos fueran equivalentes.
- **Bordes de la entrega** (criterio aprobado):
  - **Cuarentena previa a la entrega:** no se considera malware entregado.
  - **Entrega confirmada sin ejecución:** corresponde R1; no hace falta demostrar apertura ni ejecución.
  - **Entrega seguida de cuarentena:** se considera entrega confirmada si hay evidencia de disponibilidad previa en el entorno de la víctima.
  - **Correo entregado sin el adjunto disponible:** no se considera confirmada la entrega del malware.
  - **Información insuficiente:** no se infiere la entrega; se aplican las reglas vigentes de clasificación y de `estado_hecho`, sin inventar evidencia.
- **El software legítimo** (un programa comercial de acceso remoto, una utilidad del sistema) **no es R1**, aunque se haya usado para delinquir. Se etiqueta por **las acciones** que se hicieron con él.
- **Si el texto no permite saber si el programa es legítimo o malicioso**, no se aplica R1: se evalúan R2 y R3.
  - Si hay **indicios de un posible evento de seguridad cuya naturaleza no se determina** → R6 con `ambiguo = sí`.
  - Si el texto **no permite determinar si hubo un evento** → pendiente de determinación, sin categoría (§4); no se fuerza R0 ni R6.
  - `ambiguo = sí` se reserva al primer supuesto: marca la naturaleza indeterminada, no cualquier incertidumbre.
- **Motivo:** un programa legítimo controlado por un tercero se trata con medidas sobre el **acceso**; un código malicioso, con la contención del **equipo** ([G] §6.3, p. 16).

### 5.2 D1: quién ejecutó las acciones sobre el equipo o la cuenta

1. **Si un tercero usó el acceso o controló la sesión y ejecutó acciones → Accesos no autorizados (R2)**, aunque la víctima también haya sido engañada o haya sufrido una pérdida económica. **Establecer una sesión remota** sobre el equipo de la víctima **cuenta como acción del tercero**.
2. **Si la víctima ejecutó la operación por engaño y no hay evidencia de que un tercero haya operado el equipo o la cuenta → Fraude y estafa (R3).**
3. **Si corresponde R2 y además hubo engaño:** Fraude va como categoría secundaria solo si el texto cumple la condición de R3 (§6.2); la pérdida económica se registra en `efecto_observado`.

**Es una decisión operativa propia de Cibertriaje, no una regla oficial.** Se apoya en el principio general de [G] §4, p. 3, pero **[G] no establece este criterio ni este orden**.

### 5.3 Intento, uso efectivo y atributos

- **El criterio es la acción, no el atributo.** La ubicación, el horario o un dispositivo nuevo son atributos de un evento y, **por sí solos, no determinan ninguna categoría**.
- Para aplicar R2 hace falta evidencia de una **acción atribuible a un tercero**: por ejemplo, un inicio de sesión exitoso cuya realización por un tercero esté sustentada por la evidencia disponible, operaciones, cambios o intentos técnicos directos. **La sola negación de la persona reportante no demuestra la intervención de un tercero.**
- Como **intento** cuenta una **acción técnica directa** de un tercero sobre una cuenta o sistema ajenos, **documentada y con atribución sustentable en el texto**. Basta un único acto si está registrado y su naturaleza permite identificarlo como acción técnica directa: un intento de autenticación documentado en los registros del servicio, una explotación dirigida al sistema y registrada, un intento de acceso remoto documentado, un restablecimiento de contraseña no iniciado por la persona y registrado en el servicio. **La cantidad de intentos no es requisito.**
- **No bastan por sí solos:** una alerta automática sin información del evento subyacente; una ubicación geográfica atípica; un aviso de inicio de sesión cuya naturaleza no pueda verificarse; una solicitud de restablecimiento de contraseña mencionada sin evidencia de que efectivamente ocurrió.
- **Pedidos de MFA no iniciados (criterio aprobado el 28/11/2026):** las solicitudes de MFA repetidas sin aprobación **no demuestran acceso no autorizado y no se clasifican automáticamente como R2 ni como R6**. Si la persona **aprobó** alguno y hay evidencia de que se concedió el acceso → se evalúa R2 (consumado). Si hay **actividad anómala confirmada** más allá de los pedidos → se aplican las reglas vigentes de R6. Con **evidencia insuficiente** → el caso conserva la incertidumbre según las reglas de etiquetado (pendiente de determinación, §4).
- Cuando la única evidencia es lo que declara quien reporta, se registra en `evidencia_textual` y la ficha lo muestra como un hecho **declarado, no verificado**.

### 5.4 Mecanismo pedido a la víctima

- Se le pide **revelar** credenciales, códigos o datos (incluido el número de tarjeta) → R4.
- Se le pide **ejecutar una transferencia o un pago**, o entregar bienes o activos → R3.
- Se le pide **ejecutar una acción inducida por engaño** (por ejemplo, instalar o usar una herramienta): si el texto **evidencia el engaño** → R4. Si solo consta la solicitud, sin engaño evidenciado ni acción técnica del tercero → se evalúan los indicios: posible evento sin naturaleza determinable → R6 con `ambiguo`; si no permite saber si hubo evento → pendiente de determinación, sin categoría (§4).
- Los cargos posteriores hechos por un tercero con esos datos → R2 (por D1).
- **La instalación hecha por la víctima no constituye por sí sola evidencia de acceso remoto ni de un intento técnico de conexión, y no implica R2.**
  - Si el reporte documenta que un tercero **indujo la instalación mediante engaño** → R4, aunque no se confirme una conexión remota.
  - R2 **intento** exige evidencia de una **acción técnica directa del tercero** orientada al acceso, aunque no haya tenido éxito (§5.3).
  - R2 **consumado** exige evidencia suficiente de una **sesión remota establecida** o de acciones realizadas por el tercero mediante ese acceso.

### 5.5 Extorsión (D3)

- Si hay un ataque en curso, se clasifica por ese ataque (por ejemplo, ransomware → R1; DDoS con degradación → R5).
- La amenaza sola, sin evidencia de ataque → **R0**, al conjunto separado de casos fuera de alcance.
- La extorsión **no es R3**, porque R3 exige engaño, no intimidación.

### 5.6 Denegación de servicio sin degradación (D-A, versión estricta)

- Un DoS o DDoS identificado **sin degradación confirmada** no se clasifica como Indisponibilidad. Si el texto no permite asignar otra categoría, va a **R6**, con `estado_hecho = intento`, y el intento se registra como evidencia.
- **Es una decisión operativa propia de Cibertriaje**, que diverge de la definición de DoS por su objetivo de [G] (§4, p. 4).

### 5.7 Escaneo y reconocimiento (D2)

- El escaneo o reconocimiento **aislado** → R0.
- Si después hay una explotación descrita en el texto → R2.

### 5.8 Uso de privilegios propios

- El uso **legítimo** de privilegios propios, dentro de las funciones autorizadas, **no es R6 ni R2**: va a R0 (uso legítimo de privilegios propios, §3).
- Una **anomalía aislada** —horario, volumen de actividad, ubicación— **no demuestra por sí sola** un uso indebido (los atributos no determinan categoría, §5.3).
- Para considerar un **posible uso indebido** se exigen **indicios técnicos concretos y contextualizados** de acciones que excedan las autorizaciones o el alcance funcional correspondiente.
- Si existen **indicios suficientes de un posible evento** cuya naturaleza no puede determinarse → **R6 con `ambiguo = sí`** (§4).
- Si **no puede determinarse si ocurrió un evento** → pendiente de determinación, sin categoría (§4, §6.1).
- **La utilización de una cuenta no demuestra por sí sola que su titular haya ejecutado la acción:** no se atribuye responsabilidad personal sin evidencia suficiente.
- Si el reporte permite clasificar el incidente en otra categoría (R1–R5), **no se fuerza R6** por el mero hecho de que intervengan privilegios propios.

## 6. Campos de anotación [P]

### 6.1 Lista de campos

| Campo | Valores | Nota |
|---|---|---|
| `categoria_principal` | una de las seis categorías, o `excluido_R0` | **Único objetivo del clasificador** |
| `estado_hecho` | `intento` / `consumado` / `desconocido` | **No cambia la categoría** (§6.3) |
| `categorias_secundarias` | cero o más de las seis categorías | Regla en §6.2 |
| `vector` | uno o más de `correo electrónico` / `SMS` / `mensajería instantánea` / `llamada o voz` / `sitio web` / `aplicación web` / `acceso remoto` / `explotación de servicio` / `medio extraíble` / `propagación por red` / `contacto presencial` / `acceso físico` / `otro identificado` / `desconocido` / `no aplica` | Medio, canal o vía técnica documentada mediante la cual se produjo el contacto, la introducción del artefacto o el acceso relacionado con el incidente. Reglas comunes debajo de la tabla |
| `causa_identificada` | uno o más de `engaño o suplantación` / `vulnerabilidad técnica explotada` / `robo o filtración de credenciales` / `error de configuración` / `error humano u operativo` / `falla técnica` / `otra causa identificada` / `desconocido` / `no aplica` | Factor causal expresamente identificado en la información disponible del reporte; **no** implica que se haya determinado la causa raíz. Reglas comunes debajo de la tabla |
| `efecto_observado` | cero o más de `pérdida económica` / `datos expuestos` / `servicio afectado`, **o** un valor especial excluyente: `ninguno` / `desconocido` | Se admiten varios efectos concretos simultáneos, sin duplicados y en el orden de la lista. `ninguno` = el reporte establece expresamente que no se observaron efectos; `desconocido` = información insuficiente; ambos excluyentes de los efectos concretos y entre sí; no se asigna `ninguno` por la mera ausencia de información |
| `regla_aplicada` | R0 a R6 | La que decidió la categoría principal |
| `evidencia_textual` | fragmento literal del texto | El que sostiene la regla aplicada |
| `ambiguo` | `sí` / `no` — **obligatorio, sin valor predeterminado silencioso** (decisión 28/11/2026) | Marca solo la indeterminación **del reporte** (§2, fila R6; §8). Nunca se asigna por desacuerdo de anotación — eso es `desacuerdo_revision` (§8) |

- **Reglas comunes de `vector` y `causa_identificada`** (listas aprobadas, P1):
  - Se asignan **uno o varios valores** solo con información **explícita** del reporte; **no se infieren de la categoría** R0–R6.
  - Si el texto documenta varios canales, vías o factores causales, se registran **todos**, sin duplicados y en el orden de la lista; no se elige uno arbitrariamente ni se descartan los restantes.
  - `desconocido`: el campo corresponde, pero la información no permite determinarlo. `no aplica`: el campo no corresponde al caso documentado.
  - Los **reportes pendientes de determinación** (§4) conservan su condición pendiente: no reciben `no aplica` por defecto ni se fuerzan a valores categóricos; se conserva la información original del reporte.
  - En CSV, varios valores se separan con `|`, igual que `efecto_observado` (P2).
  - **Fundamentación:** VERIS [V-E] sirvió de referencia para estructurar los vectores y admitir múltiples valores; [FIRST] para distinguir la identificación inicial del análisis de causa raíz; [NIST] como contexto de gestión y análisis de incidentes. **Las listas son decisiones metodológicas propias de Cibertriaje; ninguna de esas fuentes las prescribe.**
  - **Ejemplos:** un SMS que conduce a un sitio web → `vector = SMS|sitio web`; correo con archivo adjunto → `vector = correo electrónico`; acceso remoto documentado mediante RDP → `vector = acceso remoto`; engaño y error de configuración identificados → `causa_identificada = engaño o suplantación|error de configuración`; incidente identificado sin información sobre la vía → `desconocido`; caso confirmado donde no corresponde un vector de ataque → `no aplica`.

**No los predice el modelo:** ninguno de estos campos salvo `categoria_principal`. La prioridad la calcula una regla (§9); el estado de revisión es parte del flujo de trabajo.

- **Reportes pendientes de determinación** (§4): se conservan con su información original y el **motivo de indeterminación**; **no** reciben `categoria_principal` y **no** se usan como ejemplos etiquetados para entrenamiento supervisado ni para evaluar el clasificador mientras no exista una clasificación fundamentada. Podrán revisarse si aparece información adicional. Su manejo en el flujo de trabajo queda sujeto a los valores de `estado_revision` (pendientes, §11 P14).

### 6.2 Categorías secundarias

- Una categoría se registra como secundaria **solo si el texto también cumple la condición de su paso** (R1 a R5), además de la condición de la categoría principal.
- Fraude solo es secundaria si el texto describe un engaño para que la víctima **pague o entregue bienes** (condición de R3).
- El engaño usado únicamente para obtener acceso **no** justifica Fraude como secundaria: se registra en `causa_identificada` (y el canal, en `vector`).
- **[P] Resuelto:** la degradación o caída **causada por malware** no se registra como secundaria Indisponibilidad (R5 exige «sin malware»): va en `efecto_observado = servicio afectado` y `servicio_afectado = sí`.

### 6.3 Qué significa `estado_hecho` en cada categoría

| Categoría | `intento` | `consumado` | `desconocido` |
|---|---|---|---|
| Phishing | Evidencia del engaño, sin que la víctima haya entregado información ni realizado la acción solicitada | La víctima entregó información o realizó la acción inducida. **No implica** afirmar compromiso de cuenta, uso de credenciales ni pérdida económica | Engaño confirmado; el texto no permite determinar si la víctima interactuó o cumplió lo solicitado |
| Accesos | Una **acción técnica directa** de un tercero sobre una cuenta o sistema ajenos, **documentada y con atribución sustentable en el texto**, sin éxito confirmado (por ejemplo, un intento de autenticación en los registros del servicio, una explotación registrada o bloqueada, un restablecimiento de contraseña no iniciado y registrado). Basta un único acto documentado. **Los pedidos de MFA no iniciados y no aprobados no son intento por sí solos:** incierto según la evidencia (§5.3) | Un tercero realizó una acción con el acceso **sustentada por la evidencia disponible**: inicio de sesión exitoso cuya realización por un tercero esté sustentada — la sola negación de la persona no basta —, cambios, envíos, operaciones, lectura o descarga de datos, **sesión remota establecida** | El texto afirma actividad de un tercero, pero no permite distinguir si tuvo éxito |
| Malware | **Entregado o presente sin ejecución confirmada.** Ejemplos: adjunto disponible en el buzón o archivo almacenado en el equipo, aunque posteriormente haya sido bloqueado o puesto en cuarentena | Ejecutado. Que el texto lo llame «malware» no demuestra por sí sola la ejecución | El texto afirma que hay malware, pero no si se ejecutó |
| Fraude | Maniobra fraudulenta evidenciada (pedido de pago o de cambio de CBU, oferta falsa, correo BEC), sin que se haya concretado la operación buscada | Se concretó una operación no autorizada o una transferencia de bienes o fondos como consecuencia del engaño | Maniobra fraudulenta identificada; no hay información suficiente para establecer si se concretó la operación |
| Indisponibilidad | — | Siempre consumado (la degradación o caída está observada) | — |
| Actividad anómala | Por ejemplo, DoS sin degradación (§5.6) | — | Cuando el texto no permite saberlo |

- `estado_hecho = desconocido` se asigna cuando existe información suficiente para identificar el incidente y su categoría, pero la evidencia disponible no permite determinar si se alcanzó el resultado que distingue un intento de un hecho consumado. **La falta de información no se interpreta como evidencia de que el hecho no se consumó.**

**Un correo BEC o un pedido de cambio de CBU no demuestran por sí solos que se haya hecho un pago:** sin pago confirmado, es Fraude con `estado_hecho = intento` y `efecto_observado = ninguno`.

## 7. Escenarios resueltos por la especificación [P]

Son **descripciones de escenarios hipotéticos** que fijan cómo se aplica la regla. **No son datos de ningún conjunto de entrenamiento ni de evaluación** ni deben copiarse como tales.

### 7.1 Falso soporte técnico

| Escenario | Categoría / estado | Secundarias | Efecto | Regla |
|---|---|---|---|---|
| Piden instalar un programa de acceso remoto **y el texto evidencia el engaño** para inducir la instalación; la persona se niega | Phishing / intento | — | ninguno | R4 |
| Solo consta una solicitud de instalación, **sin engaño evidenciado ni acción técnica del tercero** | Con indicios de posible evento sin naturaleza determinable → Anómala / desconocido, `ambiguo = sí`; sin evidencia suficiente de que hubo evento → pendiente de determinación (§4) | — | según el texto | R6 / pendiente |
| Lo instala, pero el texto no confirma que el tercero se haya conectado | Con engaño inductor evidenciado → Phishing: `intento` si no se confirma que la víctima instaló; `consumado` si hay evidencia de que la víctima instaló la herramienta como consecuencia del engaño — acredita solo que se concretó la acción inducida, **no** demuestra conexión remota, acceso ni acciones del tercero —; `desconocido` si el engaño se confirma pero no hay información suficiente para determinar si la instalación se realizó. La instalación por la víctima **no implica R2** ni evidencia de acceso remoto. Sin engaño evidenciado ni acción técnica del tercero → con indicios de posible evento sin naturaleza determinable → Anómala / desconocido, `ambiguo = sí`; si no puede determinarse si hubo evento → pendiente de determinación (§4) | — | según el texto | R4 / R6 / pendiente |
| El tercero se conecta y opera el equipo o la cuenta; el engaño buscaba solo la conexión | Accesos / consumado | — | según el texto | R2 |
| El tercero se conecta, opera y hace transferencias; además había pedido a la víctima pagar un "servicio técnico" | Accesos / consumado | Fraude (se cumple R3) | pérdida económica | R2 |
| Con la sesión remota activa, la víctima hace ella misma la transferencia a pedido del falso soporte | Accesos / consumado (la sesión remota es una acción del tercero) | Fraude (se cumple R3) | pérdida económica | R2 |
| Sin acceso remoto: la víctima, guiada por teléfono, transfiere | Fraude / consumado | — | pérdida económica | R3 |
| El "programa de soporte" era en realidad malware (detectado, o con comportamiento malicioso descrito) | Malware / **intento si solo consta entregado o presente**; consumado si el texto afirma la ejecución | Accesos, si además el tercero operó la cuenta o el equipo | según el texto | R1 |
| Instala una APK enviada por SMS, sin evidencia de comportamiento malicioso ni de acciones de un tercero | Con indicios de posible evento sin naturaleza determinable → Anómala / desconocido, `ambiguo = sí`; con engaño inductor evidenciado → R4; la mera presencia del archivo no es evidencia suficiente | Phishing solo si se cumple R4 | desconocido | R6 / R4 / pendiente |

### 7.2 Inicios de sesión y MFA

| Escenario | Categoría / estado | Regla |
|---|---|---|
| Aviso de inicio de sesión desde otro país; la persona no sabe si fue ella | Anómala / desconocido, `ambiguo = sí` | R6 |
| Inicio de sesión **exitoso registrado**, con evidencia que sustenta su realización por un tercero; la persona afirma que no fue ella | Accesos / consumado | R2 |
| Aviso de inicio de sesión **exitoso** cuya naturaleza no puede verificarse; la persona afirma que no fue ella, sin otra evidencia | **Pendiente de determinación según la evidencia disponible** (§5.3): la negación sola no demuestra la intervención de un tercero | — |
| Inicio de sesión **bloqueado** o con MFA fallido; la persona afirma que no fue ella | Accesos / intento | R2 |
| Muchos pedidos de MFA que la persona no inició; **aprobó uno** con evidencia de acceso concedido | Accesos / consumado | R2 |
| Muchos pedidos de MFA que la persona no inició; **no aprobó ninguno** | **No demuestran acceso no autorizado; no se clasifican como R2 ni R6 automáticamente** (aprobado 28/11/2026): con actividad anómala confirmada → R6; con evidencia insuficiente → pendiente de determinación | R6 / pendiente |

### 7.3 Otros casos límite

| Escenario | Resultado | Regla |
|---|---|---|
| SMS que pide validar datos **con evidencia de engaño o suplantación**; la persona no ingresó nada | Phishing / intento | R4 |
| SMS que pide validar datos, **sin evidencia de engaño ni suplantación** | Con indicios de posible evento sin naturaleza determinable → Anómala, `ambiguo = sí` (R6); sin evidencia suficiente de que hubo evento → pendiente de determinación (§4) | R6 / pendiente |
| Código del token entregado por teléfono y transferencias hechas por un tercero | Accesos / consumado; secundaria Phishing; efecto pérdida económica | R2 |
| Correo BEC que pide cambiar el CBU; no se pagó | Fraude / intento | R3 |
| Datos de tarjeta ingresados en un sitio falso, sin cargos | Phishing / consumado (datos entregados) | R4 |
| Cargos hechos por un tercero con una tarjeta robada | Accesos (tercero que usa un instrumento de la víctima, D1) | R2 |
| Mensaje que pide a la vez datos y un pago | Fraude, por precedencia | R3 |
| Archivo cuyo carácter malicioso afirma el texto, con **entrega confirmada** (por ejemplo, recibido por correo) y sin ejecución confirmada | Malware / intento | R1 |
| Adjunto o archivo recibido con engaño, **sin que el texto afirme su carácter malicioso** | Phishing / intento | R4 |
| Adjunto malicioso retenido en **cuarentena previa a la entrega**, o correo entregado **sin el adjunto disponible** | Entrega no confirmada (§5.1); con engaño evidenciado → Phishing / intento; sin engaño → criterios de §4 | §5.1 / R4 / R6 / pendiente |
| Ransomware que deja fuera de servicio un sistema | Malware / consumado; la caída se registra en campos, no como secundaria (§6.2) | R1 |
| Tráfico de denegación de servicio masivo; el servicio funciona con normalidad | Anómala / intento | R6 |
| Amenaza de DDoS si no pagan, sin ataque en curso | Excluido (fuera de alcance) | R0 |
| Credenciales publicadas por error, sin uso | Excluido; [G]: *Revelación de información* (inciso b de R0, §3) | R0 |
| Escaneo aislado; si después hay una explotación | R0; R2 | R0 / R2 |
| Atributo atípico (ubicación, horario, dispositivo) sin otra evidencia | Anómala, `ambiguo = sí` | R6 |
| Uso de privilegios propios con indicios técnicos concretos de exceder la autorización, sin naturaleza determinable | Anómala, `ambiguo = sí` | R6 (§5.8) |
| Uso de privilegios propios dentro de las funciones autorizadas | Excluido (uso legítimo) | R0 (§3) |

## 8. Ambigüedad y desacuerdos (D7) [P]

1. Cada etiqueta registra `regla_aplicada` y `evidencia_textual`.
2. **Doble anotación temporal por la misma persona:** se vuelve a anotar a ciegas, después de un intervalo y sin ver las etiquetas anteriores. Se informa el acuerdo con su intervalo de confianza, **sin un umbral fijo**. *(Su aplicación al conjunto manual según `docs/03` §7 quedó retirada el 28/11/2026 junto con ese protocolo.)*
3. **Adjudicación de las discrepancias** (actualizado por la decisión aprobada del 28/11/2026 — P-B):
   - si la regla las resuelve → se corrigen;
   - si no → `desacuerdo_revision = sí` con su motivo, en el **registro de revisión** del caso (no es un campo de la etiqueta: describe el proceso, no el reporte), y el caso va al subconjunto de adjudicación que se evalúa aparte — **sin** recibir `ambiguo` por ese motivo;
   - si se repiten en un mismo tipo de caso → se ajusta la regla (versión nueva de esta guía) y se reanotan esos casos.
   - `ambiguo` solo se marca cuando el **reporte** es intrínsecamente indeterminado (§2, fila R6), con valor obligatorio `sí`/`no` — nunca por omisión ni como consecuencia del desacuerdo.
4. **Solo R0 excluye casos.** Un caso ambiguo no se descarta.
5. **Distinto de `ambiguo`:** el reporte pendiente de determinación (§4) no es un caso ambiguo: no recibe categoría y se conserva aparte (§6.1).

**Limitación:** el acuerdo de una misma persona en dos momentos **no sustituye** al acuerdo entre anotadores independientes.

## 9. Priorización [P]

**Regla propia del proyecto. No es un estándar oficial y no equivale a la criticidad de [G].** Se inspira en los factores que menciona [G]: criticidad del activo (§5.1.1, p. 7), impacto (§5.1.2, p. 9) y urgencia (§5.1, p. 6). Sus niveles se llaman **"prioridad de atención"** (Baja, Media, Alta, Crítica) para no confundirlos con la criticidad oficial, donde "Crítico" corresponde solo a APT. No usa ponderaciones.

**Estado:** especificada y verificada analíticamente (§9.4). **Las pruebas automáticas T1–T9 están implementadas y pasan** en `tests/test_priorizacion.py` (§9.5).

### 9.1 Entradas

| Campo | Valores conocidos | Orden |
|---|---|---|
| A = `activo_critico` | no, sí | no < sí |
| S = `servicio_afectado` | no, sí | no < sí |
| D = `datos_o_dinero_comprometidos` | no, sí | no < sí |
| L = `alcance` | individual, varios, organización | individual < varios < organización |
| C = `en_curso` | no, sí | no < sí |

- Cada campo admite además `desconocido`: **324 entradas posibles**, de las cuales **48 están completas**.
- **La categoría no es una entrada.**
- **Sobre `alcance`:** en esta versión, `individual` y `varios` **producen siempre el mismo impacto**; solo `organización` lo modifica. El campo se conserva por su valor descriptivo. **No se afirma que ampliar el alcance siempre aumente la prioridad**; la regla solo garantiza que no la disminuye.
- **[P] Definiciones operativas** (propuesta, sujeta a aprobación). Cada campo se completa **solo con información explícita del texto o del formulario**; si el texto no lo dice, vale `desconocido`; **no se infieren de la categoría predicha ni de otro campo**:
  - **A = `activo_critico`:** `sí` si el texto indica que el activo figura en la lista de **activos críticos del sector** — definida por configuración externa con criterio de confidencialidad, integridad y disponibilidad (archivo pendiente); `no` si afirma lo contrario.
  - **S = `servicio_afectado`:** `sí` si afirma degradación, caída o interrupción del servicio; `no` si la niega.
  - **D = `datos_o_dinero_comprometidos`:** `sí` si afirma exposición de datos o pérdida de dinero o bienes; `no` si la niega.
  - **L = `alcance`:** `organización` si afirma afectación de toda o parte sustancial de la organización; `varios` si afirma varias personas o activos; `individual` si un solo activo o persona.
  - **C = `en_curso`:** `sí` si afirma actividad maliciosa o su efecto directo en curso; `no` si consta que concluyó.
- **[?]** El contenido de las listas de activos críticos por sector sigue pendiente: es una configuración externa por sector, no parte de esta guía (§11).

### 9.2 Definición (entradas completas)

- **AF** (afectación confirmada) = (S = sí) ∨ (D = sí).
- **EX** (exposición) = (A = sí) ∨ (L = organización).
- **Impacto I:** Bajo si no hay AF ni EX; Medio si hay exactamente una; Alto si hay ambas.
- **Urgencia U:** Alta si C = sí; Normal si C = no.

| I \ U | Normal | Alta |
|---|---|---|
| Bajo | Baja | Media |
| Medio | Media | Alta |
| Alto | Alta | Crítica |

### 9.3 Con datos desconocidos

1. **Comp(x):** cada `desconocido` se reemplaza por todos sus valores (como máximo, 48 completaciones).
2. **P_min(x) y P_max(x):** mínimo y máximo de P sobre Comp(x), con el orden Baja < Media < Alta < Crítica. I y U se informan del mismo modo, como rango. **La enumeración es la definición.**
3. Si P_min = P_max, la prioridad está determinada aunque falten datos.
4. **Presentación (D-B):** *"Prioridad posible: P_min – P_max. Máximo posible: P_max (no confirmado). Falta: …"*. El caso queda marcado para revisión. **No se asume ningún valor por defecto.**
5. **Orden de la cola:** P_max (de mayor a menor), luego P_min (de mayor a menor), luego fecha de ingreso, luego identificador.

### 9.4 Verificación analítica

**Proposición:** con cada condición valiendo 1 si se cumple y 0 si no, para toda entrada completa el índice de P (Baja = 0 … Crítica = 3) es **AF + EX + C**.

**Demostración:** el índice de I es AF + EX y el de U es C. En las 6 celdas de la matriz, el índice de P coincide con la suma de ambos:

| Celda | Prioridad | Índice | I + U |
|---|---|---|---|
| (Bajo, Normal) | Baja | 0 | 0 + 0 |
| (Bajo, Alta) | Media | 1 | 0 + 1 |
| (Medio, Normal) | Media | 1 | 1 + 0 |
| (Medio, Alta) | Alta | 2 | 1 + 1 |
| (Alto, Normal) | Alta | 2 | 2 + 0 |
| (Alto, Alta) | Crítica | 3 | 2 + 1 |

Cada entrada completa cae en exactamente una celda, así que la equivalencia vale para las 48. ∎

**Tabla de verdad de las 48 entradas completas**, calculada con las reglas de §9.2 (no con la fórmula). B = Baja · M = Media · Al = Alta · Cr = Crítica.

| A, L \ (S, D, C) | no,no,no | no,no,sí | no,sí,no | no,sí,sí | sí,no,no | sí,no,sí | sí,sí,no | sí,sí,sí |
|---|---|---|---|---|---|---|---|---|
| no, individual (EX = 0) | B | M | M | Al | M | Al | M | Al |
| no, varios (EX = 0) | B | M | M | Al | M | Al | M | Al |
| no, organización (EX = 1) | M | Al | Al | Cr | Al | Cr | Al | Cr |
| sí, individual (EX = 1) | M | Al | Al | Cr | Al | Cr | Al | Cr |
| sí, varios (EX = 1) | M | Al | Al | Cr | Al | Cr | Al | Cr |
| sí, organización (EX = 1) | M | Al | Al | Cr | Al | Cr | Al | Cr |

- **Conteo:** Baja 2 · Media 12 · Alta 22 · Crítica 12 · total 48. Los cuatro niveles son alcanzables.
- **Monotonía:** AF, EX y C son funciones booleanas no decrecientes de sus campos; su suma también. P no decrece cuando un campo sube, pero **no es estrictamente creciente** (pasar de `individual` a `varios` no cambia P).

### 9.5 Pruebas automáticas (ejecutadas)

**Estado 2026-11-28:** T1–T9 están implementadas en `tests/test_priorizacion.py` y pasan dentro de la suite (`pytest tests/`).

- **T1:** las 324 entradas producen un resultado válido. ✅ `test_t1_las_324_entradas_producen_resultado_valido`
- **T2:** las 48 entradas completas coinciden con la tabla de §9.4, transcrita a mano en la prueba. ✅ `test_t2_las_48_entradas_coinciden_con_tabla_de_verdad`
- **T3:** determinismo, al repetir el cálculo y al cambiar el orden de los campos. ✅ `test_t3_determinismo_y_orden_de_campos`
- **T4:** los cuatro niveles son alcanzables. ✅ `test_t4_cuatro_niveles_alcanzables_y_conteo`
- **T5:** en entradas completas, si una es mayor o igual que otra campo por campo, su P también lo es. ✅ `test_t5_monotonia_entradas_completas`
- **T6:** con el mismo conjunto de campos desconocidos y los conocidos mayores o iguales, P_min y P_max son mayores o iguales. ✅ `test_t6_monotonia_con_mismos_desconocidos`
- **T7:** si x′ completa algún desconocido de x, el rango de x′ queda contenido en el de x. ✅ `test_t7_inclusion_al_completar_desconocido`
- **T8:** en toda entrada completa, P_min = P_max. ✅ `test_t8_entradas_completas_tienen_rango_colapsado`
- **T9:** el orden de la cola es el de §9.3 y es estable entre ejecuciones. ✅ `test_t9_orden_de_la_cola_y_estabilidad`

La verificación de §9.4 es analítica y **no reemplaza** a estas pruebas; ahora ambas conviven. Ninguna de ellas valida la utilidad operativa de la matriz.

## 10. Tensiones y limitaciones documentadas

| # | Tensión | Tratamiento |
|---|---|---|
| 1 | La matriz trata AF, EX y la urgencia como igual de importantes (equivale a contarlas) | Decisión del proyecto; no hay fuente para otra ponderación |
| 2 | La clase 6 es heterogénea y de alcance acotado: comprende posibles eventos de seguridad cuya naturaleza no se determina y los supuestos expresamente asignados a ella por la guía, como DoS sin degradación y atributos atípicos sin otra evidencia | Se vigila con la F1 de la clase 6 y la confusión entre Indisponibilidad y Anómala |
| 3 | Clasificar como Accesos los cargos con una tarjeta robada (D1) extiende el concepto de "acceso" de [G] | Limitación documentada |
| 4 | [G] define el DoS por su objetivo; Cibertriaje, por el efecto (D-A) | Divergencia intencional |
| 5 | Cibertriaje no considera malware al software legítimo, a diferencia de VERIS (`Adminware`) | Decisión documentada (§5.1) |
| 6 | La declaración de la persona reportante se conserva como evidencia textual de lo informado, pero no demuestra por sí sola la intervención de un tercero | R2 consumado exige evidencia que sustente la atribución; un aviso no verificable queda pendiente de determinación (§7.2) |
| 7 | Contar la sesión remota **establecida** como acción del tercero puede clasificar como Accesos un caso en que la víctima hizo todo lo demás | La ficha muestra Fraude como secundaria (si se cumple R3) y la pérdida económica como efecto |
| 8 | El contraste con un profesional previsto en [AP] puede no concretarse | Se informa al tutor (D8) |
| 9 | `insuficiente` es un **estado de información**, no una séptima categoría; el reporte cuya información disponible no permite determinar si ocurrió un evento de seguridad no se asigna por defecto a R0 ni a R6 | Resuelto: queda **pendiente de determinación, sin categoría**, con su información original y el motivo de indeterminación (§4, §6.1) |

Las tensiones del protocolo de comparación de modelos (optimismo por elegir el clasificador base sobre los mismos pliegues, cinco pliegues) no son parte de esta guía.

## 11. Pendientes de confirmación [?]

Puntos que la especificación no resolvía o en los que había una contradicción. **Actualización 2026-11-22:** cada punto queda marcado como **resuelto** por decisión aprobada o **pendiente**. Los abiertos siguen pendientes.

| # | Punto | Estado |
|---|---|---|
| P1 | `vector` y `causa_identificada` sin lista cerrada | **Resuelto:** listas controladas aprobadas y multivaluadas en §6.1, con reglas comunes de asignación |
| P2 | `efecto_observado`: ¿uno o varios valores? | **Resuelto:** multivaluado; los valores especiales `ninguno` y `desconocido` son excluyentes de los efectos concretos y entre sí (§6.1) |
| P3 | Exposición accidental y uso de privilegios propios en R0 | **Resuelto (T2):** incisos agregados a §3; el uso deliberado-anómalo con indicios va a R6 |
| P4 | Archivo malicioso solo recibido | **Resuelto (T3):** §5.1 distingue entrega/presencia/ejecución; entrega confirmada → R1; engaño sin malicia afirmada → R4 (§7.3) |
| P5 | Indisponibilidad como secundaria de ransomware | **Resuelto (T4):** la caída va a `efecto_observado`/`servicio_afectado`, no a secundaria (§6.2) |
| P6 | `estado_hecho = desconocido` en Phishing y Fraude | **Resuelto:** definidos en §6.3 con la regla transversal de `desconocido` |
| P7 | Definiciones de los campos de priorización | **Resuelto en criterio (T7a):** completar solo con información explícita y `desconocido` cuando falte. **Pendiente de validación:** las definiciones operativas redactadas en §9.1 [P]. **Pendiente (T7b):** contenido de las listas de activos críticos por sector |
| P8 | Vigencia de [G] en Infoleg | **Resuelto en cuanto a la comprobación documental:** entrada en vigencia confirmada desde el 06/07/2023; continúa publicada en el registro oficial consultado el 22/11/2026; no se localizó derogación o sustitución expresa. No constituye certificación jurídica independiente de vigencia actual. |
| P9 | Reporte que no permite determinar si hubo un evento de seguridad | **Resuelto:** queda **pendiente de determinación, sin categoría**, con información original y motivo de indeterminación; no se usa como ejemplo etiquetado (§4, §6.1) |
| P10 | «Instaló sin conexión remota confirmada» (§7.1) | **Resuelto:** la instalación por la víctima no implica R2; con engaño inductor evidenciado → R4; sin engaño ni acción técnica → criterio de P9 (§5.4, §7.1) |
| P11 | «Indicios suficientes» para el uso deliberado-anómalo de privilegios propios | **Resuelto:** indicios técnicos concretos y contextualizados de acciones que exceden la autorización o el alcance funcional (§5.8) |
| P12 | Borde de «entrega confirmada»: ¿recepción o cuarentena en el servidor de correo cuenta como entrega? | **Resuelto:** entrega = el archivo alcanzó un entorno bajo control de la víctima y quedó disponible; cuarentena previa y adjunto no disponible no cuentan (§5.1) |
| P13 | Ubicación de la tabla de correspondencia CERT.ar (RFC 2350) / NIST SP 800-61 Rev. 3 | **Resuelto documentalmente:** matriz contextual incorporada en §3.1; no modifica las categorías ni las reglas de Cibertriaje |
| P14 | Lista de valores de `estado_revision` (flujo de trabajo de revisión) | **Pendiente:** es un campo del flujo de trabajo, no de la etiqueta; esta guía no fija su lista de valores. En el prototipo la ficha nace con «pendiente de revisión humana» (`src/triaje.py`, `ESTADO_REVISION_PENDIENTE`); los estados posibles del flujo (revisado, adjudicado…) quedan por definir con el diseño del circuito de revisión |

## 12. Propuestas de la revisión metodológica (2026-11-28)

**Estado: P-A, P-B, P-C, P-D y P-E fueron RESUELTAS por aprobación de Magalí el 28/11/2026** (cada sección lleva su marca). Todas están aplicadas en las secciones que indica cada una. Esta sección responde a las observaciones B3 de la revisión metodológica del 28/11/2026 y su cierre habilitó el congelado de la guía como `v1.1`.

### P-A · Criterio operativo para distinguir R6 de «pendiente de determinación» — **RESUELTO (aprobado 28/11/2026)**

La guía (§4) distingue los dos estados pero no fija el umbral observable entre ambos. **Decisión aprobada por Magalí el 28/11/2026** (revisada tras la auditoría de v2):

- **R6** exige **al menos un indicio observable** de un posible evento de seguridad, entendido como:
  1. **artefacto técnico documentado**: registro del servicio (inicio de sesión, bloqueo, pedido de MFA registrado), detección de una herramienta de seguridad, **o aviso del proveedor que contiene datos del evento** (por ejemplo, identificador de sesión, hora, origen, recurso afectado). Frontera explícita con lo pendiente: un aviso **sin datos del evento subyacente** (una alerta automática que solo dice «actividad inusual») **no** es indicio observable — es lo que §5.3 ya declara insuficiente;
  2. **acción descrita atribuible a un tercero, con descripción observable y suficientemente concreta**: el texto debe permitir responder **qué se hizo** y **sobre qué activo, cuenta o recurso** (por ejemplo, «se conectaron y descargaron los contactos», «restablecieron la contraseña del correo sin que la persona lo pidiera», «instalaron un programa que después cifró los archivos»). La atribución se exige *descrita*, no demostrada: si el texto describe la acción pero su naturaleza no puede determinarse, cumple este punto. **Una declaración genérica de sospecha («creo que me hackearon», «algo raro pasó con mi cuenta», «me parece que alguien entró») no es indicio observable** — es una declaración sin soporte verificable y el caso queda **pendiente de determinación** (§4), coherente con §5.3 («la sola negación de la persona reportante no demuestra la intervención de un tercero»);
  3. **atributo atípico** en los términos de §5.3 (ubicación, horario, dispositivo): **por sí solo ya es un indicio observable** — esta es la regla vigente (§2, fila R6; §5.3; §7.2, aviso desde otro país; §7.3) y P-A **no la modifica**.
- **Pendiente de determinación**: el texto **no establece que ocurrió evento alguno**: solo hay una solicitud, una declaración sin soporte verificable, o la mera presencia de un archivo o aviso sin información del evento subyacente.
- Regla resumida: **indicio observable + naturaleza indeterminable → R6 con `ambiguo = sí`**; **sin indicio observable → pendiente de determinación, sin categoría** (§4, §6.1).
- **Alcance frente a la guía vigente (revisado):** P-A **consolida** el criterio implícito de §4, §5.3, §5.8, §7.2 y §7.3; no cambia el destino de ninguna fila de §7. La única precisión nueva es la frontera entre «aviso con datos del evento» (indicio) y «aviso sin información del evento» (no indicio).
- **Tres capas de etiqueta que P-A no confunde (precisión metodológica, 28/11/2026):**
  1. **Etiqueta por construcción:** la `categoria_intencionada` del diseño del escenario sintético — dato de diseño, no etiqueta del registro;
  2. **Etiqueta por regla:** la que asigna R al texto redactado (P-D) — la única que cuenta;
  3. **Etiqueta por revisión:** la reanotación exploratoria de la muestra P-E y la adjudicación formal §8.3 — controles, no generadores de etiqueta.
  P-A solo define el umbral observable que decide si un texto puede llevar R6; no crea ni modifica etiquetas por sí mismo.
- **Fundamento:** operacionaliza lo ya decidido en §4 (P9) y §5.8 («indicios técnicos concretos y contextualizados») con un umbral observable explícito, necesario para generar escenarios R6 sintéticos verificables (`docs/04` §6). Evidencia propia: en Open-MalSec R6 no tiene ninguna equivalencia `cierta`, así que los escenarios R6 solo pueden construirse sintéticamente — sin este criterio no son verificables. Pendiente de validación con casos de ejemplo antes de aprobarse.

### P-B · `ambiguo` es propiedad del reporte, no del desacuerdo de anotación — **RESUELTO (aprobado 28/11/2026)**

**Decisión aprobada por Magalí el 28/11/2026:** se aprueba la **separación conceptual** entre `ambiguo` (propiedad del reporte) y `desacuerdo_revision` (propiedad del proceso de revisión). Aplicada en §6.1 (`ambiguo` obligatorio, `sí`/`no`, **sin valor predeterminado silencioso**) y en §8 ítem 3 (el desacuerdo no resuelto se registra como `desacuerdo_revision = sí` con su motivo, en el registro de revisión del caso — **no** en la etiqueta). El texto que describía esta separación como propuesta queda sustituido por esta decisión.

- `ambiguo` marca **exclusivamente** la propiedad intrínseca del reporte: un posible evento de seguridad cuya naturaleza no se determina (§2, fila R6).
- `desacuerdo_revision` registra el desacuerdo entre anotaciones que la regla no resuelve, con su motivo, y el caso va al subconjunto de adjudicación (§8.3) **sin** recibir `ambiguo` por ese motivo.
- **Tabla de verdad R6 × `ambiguo` (aprobada):**

| Situación | Categoría | `ambiguo` |
|---|---|---|
| Indicios de posible evento cuya naturaleza no se determina | R6 | sí |
| DoS identificado sin degradación (§5.6) — la naturaleza **sí** se determina (es un DoS); la guía lo destina a R6 | R6 | **no** |
| Atributo atípico sin otra evidencia (§5.3) | R6 | sí |
| Uso de privilegios propios con indicios, naturaleza indeterminable (§5.8) | R6 | sí |
| Desacuerdo de anotación no resuelto por la regla | la que decida la adjudicación | **no** (`desacuerdo_revision = sí`) |

- **Consistencia con la definición de R6 (verificada):** §2 (:48) ya es dual — «naturaleza no se determina (`ambiguo = sí`); también los casos que esta guía destina expresamente» (DoS §5.6, atributo atípico §5.3). La tabla la operacionaliza sin contradicción.
- **Fundamento científico (corregido):** la separación conceptual que respalda esta decisión está descrita por Hovy, E. y Lavid, J. (2010), «Towards a 'Science' of Corpus Annotation», *International Journal of Translation* 22(1) — que distingue la ambigüedad intrínseca del fenómeno de la variabilidad de codificación entre anotadores. El diseño concreto de los campos `ambiguo`/`desacuerdo_revision` es **decisión metodológica propia de Cibertriaje**; ni Hovy & Lavid ni Tan et al. prescriben estos campos ni se les atribuye ninguna regla concreta de este proyecto.
- **Fundamento técnico:** `desacuerdo_revision` vive en el registro de revisión (junto a `estado_revision`, §11 P14), no en el esquema de etiqueta de §6.1; es aditivo y no modifica listas controladas.
- **Evidencia experimental:** **no hay** — no existen anotaciones con desacuerdo registrado (no hubo doble anotación tras el retiro del conjunto manual). La tabla de verdad solo será verificable con el primer lote revisado.
- **Nota:** quedan eliminadas dos afirmaciones del cierre anterior que no tenían soporte: que `ambiguo` «define el subtipo de R6 que el clasificador debe aprender» (el campo no es un objetivo del modelo — solo `categoria_principal` lo es, §6.1) y que la mezcla «contamina la clase objetivo» (afirmación de efecto sin evidencia medida).

### P-C · Destino operativo de los pedidos de MFA inciertos — **RESUELTO (aprobado 28/11/2026)**

**Decisión aprobada por Magalí el 28/11/2026:**

- Solicitudes de MFA repetidas sin aprobación **no demuestran acceso no autorizado**: no se clasifican automáticamente como R2 ni como R6.
- Actividad anómala confirmada → aplicar las reglas vigentes de R6.
- Aprobación fraudulenta **con evidencia de acceso concedido** → evaluar R2.
- Evidencia insuficiente → conservar la incertidumbre según las reglas de etiquetado (pendiente de determinación, §4).

Aplicado en §5.3 (viñeta de pedidos de MFA) y §7.2 (fila de MFA sin aprobación). Las lecturas alternativas que se habían documentado aquí quedan **descartadas por la decisión aprobada**; se conserva el registro en la bitácora (entradas 28/11/2026).

### P-D · Registro cuyo texto no representa la categoría prevista — **RESUELTO (aprobado 28/11/2026)**

Aplica sobre todo a la generación sintética (`docs/04`): el generador produce registros con una `categoria_intencionada` (categoría **objetivo por construcción**); la categoría válida es la que **correspondería por la regla R sobre el texto redactado**, nunca la intención del diseño. **Decisión aprobada por Magalí el 28/11/2026** (revisada tras la auditoría de v2 y reformulada el mismo día):

- **Nunca se reetiqueta dentro de un `escenario_id`:** cambiar la etiqueta de una variante crea escenarios con etiquetas mezcladas que rompen la agrupación. Si el texto no representa la categoría intencionada, hay dos únicas opciones:
  1. **descartar la variante y regenerarla** con los mismos hechos;
  2. si el desvío es informativo, **crear un escenario nuevo** con una firma de hechos nueva (nuevo `escenario_id`) y la categoría que corresponda por regla — con `regla_aplicada` y `evidencia_textual`.
- **Qué categoría porta cada registro del lote (sin aplicación automática de R):** no existe un motor automático de reglas y no se propone crearlo; **ninguna regla se aplica registro por registro**. Cada registro porta la `categoria_intencionada` de su firma como **categoría objetivo por construcción**, bajo el supuesto arquitectónico de que el texto afirma los hechos de la firma (la correspondencia firma→texto es determinista en su diseño, §6 de `docs/04`). Si el texto no sostiene esos hechos, la categoría por construcción es incorrecta y el registro se corrige según la regla anti-reetiquetado anterior — nunca cambiando la etiqueta dentro del escenario.
- **Verificación humana por muestreo (P-E):** la única verificación de que el texto representa la firma la hace la anotadora (**Magalí**) sobre la **muestra de revisión de P-E** (n=30, un registro por escenario), no sobre todos los registros — el control exhaustivo no es viable (~360–600 anotaciones) y no se exige. Si la muestra revela desvíos en un escenario, se investiga ese escenario y sus variantes (P-E aprobada: sin extrapolar a la clase). El desvío detectado en la muestra se registra en la trazabilidad del lote.
- **`validar_lote` comprueba estructura, no semántica:** verifica firma única por escenario, coherencia de variantes, deduplicación exacta, ids opacos, marcadores `.invalid` y consistencia de `grupo_particion`; **no lee el texto ni comprueba que represente la firma**. No existe validación semántica automática texto↔etiqueta y no se propone crearla.
- **Tres capas (precisión metodológica, reformulada 28/11/2026):**
  - **Categoría objetivo por construcción** (`categoria_intencionada`): dato de diseño que porta cada registro del lote; sirve para estratificar la muestra P-E y auditar la matriz.
  - **Categoría por regla** (criterio normativo): la que R asignaría al texto; **no se computa ni se aplica sobre los registros** — solo se ejerce cuando una persona revisa un texto concreto contra la guía.
  - **Categoría interpretada mediante revisión humana**: existe solo para los registros de la muestra P-E (reanotación ciega) y los casos adjudicados (§8.3); es la única verificación empírica de que el texto sostiene la firma.
- **Limitación y consecuencias (declaradas):** los registros no muestreados portan la categoría por construcción **sin verificación individual**, y P-E es un control exploratorio que no acota el error del lote. Consecuencias: (a) el entrenamiento usará **etiquetas por construcción auditadas por muestra**, no etiquetas verificadas una a una — el ruido de clase residual no está acotado por este control; (b) las métricas del experimento se interpretan como rendimiento sobre **etiquetas de construcción**, no sobre un oro verificado: un desvío texto↔firma no detectado en la muestra aparecería como error del clasificador, no del lote; (c) ambas limitaciones se reportan explícitamente en el informe del lote y del experimento.
- **Fundamento:** la categoría válida debe ser función de lo que afirma el texto (§1, principio general), no de la intención del generador — forzar la intención introduce etiquetas incorrectas sistemáticas (ruido de clase, Tan et al., cap. 3). Evidencia propia pendiente: el control solo podrá medirse cuando exista un primer lote generado.

### P-E · Revisión manual de una muestra (aceptación de lotes) — **RESUELTO (aprobado como control exploratorio, 28/11/2026)**

El anteproyecto (p. 5) exige validar los datos «mediante reglas automáticas, eliminación de duplicados y **revisión manual de una muestra**». **Decisión aprobada:** n=30, **cinco escenarios por categoría**, unidad de muestreo `escenario_id`, **un registro por escenario**, tratado como **control exploratorio de calidad** — sin cota global de error del 10 %, sin decisiones estadísticas por categoría sobre cinco observaciones, y sin extrapolar un desacuerdo a toda la clase (se investiga el escenario afectado y sus variantes). No se afirma conformidad con ISO 2859-1 ni ISO 2859-2 (no hay plan de aceptación formalmente definido). **Diseño (aprobado con estas restricciones):**

- **Qué se compara (desacuerdo):** la `categoria_intencionada` del diseño frente a la **reanotación ciega** de la muestra contra esta guía. La reanotación es ciega por procedimiento: la anotadora recibe una **hoja de anotación con `registro_id`, el texto y los campos del reporte — sin `categoria_intencionada`, sin `escenario_id` y sin orden por estrato** — y anota contra esta guía; la comparación contra la intención se hace **después** de la reanotación, reuniendo por `registro_id`. Un desacuerdo es intención ≠ reanotación que la regla no resuelve.
- **Dimensionado por tasa de error tolerable** (regla de tres de Hanley y Lippman-Hand, JAMA 1983;249(13):1743–1745): con **cero** errores observados en `n` registros revisados de **un mismo estrato o una muestra aleatoria simple**, la cota superior del 95 % es ≈ `3/n` — aplicable por estrato, no a la muestra estratificada completa (ver corrección en el paquete de cierre al final de esta sección: la cota global del lote estratificado **no** es `3/30`). El «5 por clase» de v2 queda descartado (con n=5 y cero errores la cota por estrato es ≈ 45 %).
- **Estratificación:** la muestra se reparte por clase para cubrir las minoritarias (R5/R6 al 10 %), con un mínimo por clase que también se fija con la tolerancia.
- **Acción ante un desacuerdo (corregido):** se **investiga el escenario afectado y sus variantes** (¿el texto representa la firma? ¿la regla decide otra cosa?) y se corrige según P-D (descartar/regenerar o escenario nuevo) — **sin extrapolar el desacuerdo a toda la clase ni estimar una tasa por clase con cinco observaciones**. La adjudicación formal corresponde a §8.3 con `desacuerdo_revision = sí` (P-B aprobada).
- **Limitación declarada:** la reanotación es de **la misma persona** (acuerdo intra-anotadora): no mide desacuerdo inter-anotador ni sustituye la revisión por un segundo anotador. Esta limitación queda documentada en el informe del lote.
- **Fundamento:** requerido literalmente por el anteproyecto (p. 5); dimensionado con fundamento estadístico verificado (Hanley & Lippman-Hand 1983); muestreo estratificado por clase para las minoritarias.

**Paquete de cierre P-E — decisión aplicada 28/11/2026** (las restricciones de la decisión ya figuran en el encabezado de esta sección; lo siguiente documenta el respaldo):

- **Corrección metodológica (revisión del cierre anterior):** la muestra propuesta (5 escenarios por cada una de 6 categorías) es **estratificada por clase, no una muestra aleatoria simple de una población binomial**. Por lo tanto, la regla de tres `3/30 ≈ 10 %` **no** constituye una cota global válida del lote: esa regla corresponde a un único muestreo binomial. Se elimina esa afirmación y se reemplaza por el análisis siguiente.
- **Diseño (propuesto, sin cambiar n):** n = 30, estratificado: 5 escenarios por cada una de las 6 categorías, un registro por escenario, sorteo con `random.Random(semilla)` sobre `escenario_id` de cada estrato. Se mantiene como **control exploratorio** — no hay evidencia que obligue a modificarlo; su fuerza inferencial se declara limitada a continuación.
- **Qué se reporta y cómo:**
  - *Resultado descriptivo:* desacuerdos observados por estrato y en total (p. ej., «0 desacuerdos en 5 PH, 1 en 6 R6»). Es un dato, sin inferencia.
  - *Estimación por categoría:* con n_h = 5 por estrato y cero desacuerdos observados, la cota superior unilateral 95 % por categoría (Clopper–Pearson) es `1 − 0,05^(1/5) ≈ 45 %` — **casi no informativa por clase**; se reporta honestamente como «no se observaron desacuerdos en la muestra de 5».
  - *Estimación global (si se presenta):* requiere método de ponderación estratificado, `p̂ = Σ_h (N_h/N) · p̂_h` con N_h = registros del lote por clase. Con cero desacuerdos en todos los estratos, una cota global conservadora y verificable es la **suma ponderada de cotas simultáneas por estrato** (Bonferroni, α/6 por estrato → nivel conjunto ≥ 95 %): `Σ_h (N_h/N) · [1 − (0,05/6)^(1/5)]` ≈ `Σ w_h · 0,62` ≈ **62 %** sobre la tasa de error del lote. Es una cota de diseño muy débil y se reporta como tal — no como «el lote tiene pocos errores».
  - *Inferencia:* no se afirma nivel de error real del lote ni equivalencia con ningún plan de aceptación normado. Si Magalí fija una tolerancia operativa distinta, se dimensiona `n_h` por estrato con el mismo cálculo.
- **Respaldo científico:** Hanley & Lippman-Hand (1983), *JAMA* 249(13):1743–1745 (cota con cero eventos — aplicada **por estrato**, que es donde el supuesto binomial vale); Clopper–Pearson para la cota exacta por estrato; Brown, Cai & DasGupta (2001), *Stat. Sci.* 16(2):101–133, doi:10.1214/ss/1009213286 (intervalos para proporciones con n pequeño — Wilson al reportar estimaciones puntuales con ≥1 desacuerdo). **Analogía conceptual (no conformidad):** el esquema se inspira en el muestreo de aceptación por atributos de ISO 2859-1:2026, pero **no se afirma conformidad** con esa norma — exigiría definir AQL, plan (n, Ac) y curva característica, que este control no pretende.
- **Respaldo técnico:** sorteo reproducible con `random.Random(semilla)` (Python 3.12.15); dos artefactos separados — **hoja de anotación ciega** (`registro_id`, `texto`, campos del reporte; sin `categoria_intencionada` ni `escenario_id` ni orden por estrato) y **CSV de comparación post-reanotación** (`registro_id, escenario_id, categoria_intencionada, categoria_reanotada, desacuerdo, motivo`) — + bitácora; hash SHA-256 del lote con `hashlib` antes de la revisión.
- **Evidencia experimental:** **no existe aún** — exige un lote generado. Verificado hoy: mecanismo de sorteo estratificado y hash (funciones del esqueleto `src/generador_sinteticos.py`, importadas y ejecutadas con semilla fija el 28/11/2026).
- **Alternativas consideradas:** (a) cota global `3/n` sobre la muestra estratificada → **descartada por inválida** (mezcla estratos bajo un supuesto binomial único); (b) muestra aleatoria simple de 30 → descartada: deja las minoritarias (R5/R6 ≈ 10 %) con ~3 escenarios esperados y sujetas a azar; (c) n por estrato para cota ≤5 % por clase → ~60 por clase = 360: no viable; (d) n = 30 estratificado exploratorio con reporte honesto por estrato → **aprobada 28/11/2026** con las restricciones del encabezado.
- **Coherencia con el anteproyecto:** cumple literalmente «revisión manual de una muestra» (p. 5) como control de calidad del proceso generativo — no es evaluación de modelos ni anotación de datos nuevos.
