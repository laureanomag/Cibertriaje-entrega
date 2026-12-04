# Taxonomía de phishing e ingeniería social — Cibertriaje

**Estado:** vigente (01/12/2026). **Ámbito:** la capa de **análisis
textual determinista** (`src/relaciones.py`) que enriquece la ficha del
reporte. **No es** taxonomía del clasificador ni de la etiqueta: la
categoría sigue siendo R1–R6 (`docs/02` §6) y estas dimensiones solo
describen el engaño para el analista. Todo valor afirmado exige
evidencia textual o revisión humana; lo no determinado queda vacío.

## 1. Dimensiones del engaño

No todas las formas de phishing son conceptos del mismo tipo. La ficha
las representa en **dimensiones separadas** para no mezclarlas:

| Dimensión | Qué describe | Valores |
|---|---|---|
| `modalidades` | **Forma reconocida del vector** de engaño | `email_phishing`, `smishing`, `vishing`, `llamada_automatizada`, `quishing`, `mensajeria` (phishing por mensajería), `redes_sociales` (phishing en redes sociales), `phishing_en_persona` |
| `canal` | Medio genérico de entrega | `correo`, `sms`, `llamada_voz`, `mensajeria`, `redes_sociales`, `qr`, `presencial` |
| `recurso` | **Destino** al que se dirige a la víctima — distinto del canal de contacto (fase 2) | `sitio_falso`, `app_falsa`, `cuenta_perfil_falso`, `qr` |
| `estrategia_segmentacion` | Grado de focalización del envío | `phishing_masivo`, `spear_phishing`, `whaling` |
| `tecnicas` | Mecanismo técnico o maniobra empleada | `enlace_fraudulento`, `adjunto_malicioso`, `malware_como_carga`, `clone_phishing`, `pharming`, `angler_phishing`, `bec`, `consent_phishing`, `aitm` |
| `suplantacion` | A quién o a qué imitó el engaño | `entidad_financiera`, `proveedor_servicio`, `soporte_interno`, `superior_jerarquico`, `institucion_publica`, `plataforma_marca`, `contacto_conocido` |
| `objetivo` | Qué busca provocar el atacante | `revelar_credenciales`, `revelar_datos`, `ejecutar_pago`, `ejecutar_accion` |
| `accion_solicitada` | Acción concreta pedida a la víctima | `seguir_enlace`, `verificar_datos`, `descargar_archivo`, `responder_info`, `escanear_qr`, `realizar_pago`, `otorgar_permisos` |
| `informacion_buscada` | Activo/dato concreto buscado | `credenciales`, `codigo_verificacion`, `datos_financieros`, `datos_personales`, `acceso_sesion`, `dinero_pago` |
| `resultado_observado` | Qué pasó con la víctima (solo lo afirmado) | `entrego_informacion`, `pago_realizado`, `descarga_ejecucion`, `acceso_tercero`, `sin_interaccion` |
| `indicios` | Señales débiles **sin** evidencia suficiente | `llamada_mencionada`, `adjunto_mencionado`, `url_sospechosa`, `transferencia_mencionada` |

Todas las dimensiones son **multivaluadas**; lista vacía equivale a
`no_determinado`. Cada valor queda respaldado por `evidencia`
(fragmentos del texto por dimensión) o por revisión humana.

**Estado `orientativo`** (fase 2, decisión A): cuando solo se detecta
una modalidad o un recurso sin demás evidencia, el bloque se muestra
con `estado: "orientativo"` — posible caso para revisión, **no**
confirmación de phishing. El análisis nunca afirma engaño a partir de
la sola presencia de un canal o destino.

**Canal ≠ recurso** (fase 2, decisión B): el *canal* es el medio de
contacto (correo, SMS, llamada, mensajería, presencial); el *recurso*
es el destino al que se dirige a la víctima (sitio web falso, app
que imita la real, cuenta/perfil falso, QR). `sitio web`/`app web`
del metadato de vector corresponden a recurso, no a canal. El QR
puede figurar en ambas dimensiones según la evidencia.

## 2. Definiciones

### 2.1 Modalidades (forma del vector)

| Valor | Definición |
|---|---|
| `email_phishing` | Engaño entregado por correo electrónico (ATT&CK T1566, forma base). |
| `smishing` | Engaño por SMS/mensaje de texto (variante de canal; CISA, ENISA). |
| `vishing` | Engaño en el que **la llamada es el vector**: el interlocutor suplanta una entidad o pide credenciales/códigos/datos por voz (ATT&CK T1566.004 Spearphishing Voice). No basta cualquier mención de una llamada. |
| `llamada_automatizada` | Vishing ejecutado por robocall, mensaje de voz o voz grabada/automatizada. |
| `quishing` | Engaño por código QR que dirige a un sitio fraudulento o desencadena la acción. |
| `mensajeria` | Engaño por WhatsApp, Telegram, Messenger u otra plataforma de mensajería (ATT&CK T1566.003, vía servicio). |
| `redes_sociales` | Engaño entregado por redes sociales (ATT&CK T1566.003). |
| `phishing_en_persona` | Engaño entregado presencialmente (carta, folleto, visita). |

### 2.2 Estrategia de segmentación

| Valor | Definición | Regla de evidencia |
|---|---|---|
| `phishing_masivo` | Envío indiscriminado, no dirigido | Solo si el texto declara distribución masiva/genérica («correo masivo», «a todos los clientes», «genérico/sin nombre») |
| `spear_phishing` | Engaño dirigido a individuo, empresa o industria específicos (ATT&CK T1566, definición de spearphishing) | Requiere **personalización sobre la víctima**: su nombre, sus datos, su legajo o datos internos. El nombre del emisor suplantado («cuenta con el nombre del banco») **no** es spear. |
| `whaling` | Spear phishing cuyo **objetivo** es una persona de alto perfil o jerárquica | El cargo debe ser del **destinatario** («le llegó al gerente», «escribieron a la directora»). Un correo «firmado por el rector» es `suplantacion.superior_jerarquico`, no whaling. |

### 2.3 Técnicas y variantes

| Valor | Definición | Regla de evidencia |
|---|---|---|
| `enlace_fraudulento` | El engaño se ejecuta mediante un enlace malicioso/falso (ATT&CK T1566.002) | Evidencia del enlace con función fraudulenta (falso, para verificar/entrar/pagar) |
| `adjunto_malicioso` | El engaño entrega un archivo malicioso (ATT&CK T1566.001) | **Adjunto + evidencia de malicia o ejecución** — el adjunto solo es indicio |
| `malware_como_carga` | El phishing es el vector de entrega de código malicioso | Señal de engaño + señal de malware, o `adjunto_malicioso` ya identificado |
| `clone_phishing` | Réplica de un mensaje legítimo previo con enlace/adjunto sustituido | Evidencia de duplicación («mismo correo de siempre pero…», «versión corregida») |
| `pharming` | Redirección a sitio fraudulento **sin clic de la víctima** (envenenamiento DNS, manipulación de resolución) | Requiere redirección declarada («escribí la dirección correcta y me llevó a otra página»); **nunca** por sola URL sospechosa |
| `angler_phishing` | Suplantación de soporte/cuenta oficial en redes sociales para contactar a la víctima | Soporte/perfil falso en red social que contacta o responde |
| `bec` | Business Email Compromise: suplantación de superior/proveedor/área para inducir pago, transferencia o cambio de datos de pago (CBU/factura) | **Ambos lados obligatorios:** rol organizacional suplantado + pedido económico; la sola mención de transferencia no basta |
| `consent_phishing` | Engaño que busca que la víctima **otorgue permisos** a una aplicación (OAuth consent phishing) | Pedido/aceptación de permisos de app (Microsoft; ATT&CK T1528 como recurso adquirido) |
| `aitm` | Adversary-in-the-Middle: proxy que intercepta credenciales **y sesión/cookies**, habilitando acceso aun con MFA (ATT&CK T1557; T1550.004 uso de cookies robadas) | Evidencia de intercepción de sesión o de acceso «a pesar del 2FA/MFA» |

### 2.4 Resto de dimensiones

- `suplantacion`: entidad/rol que el engaño imita (`superior_jerarquico`
  cubre jefes, gerencia, tesorería, RRHH — el rol típico de BEC).
- `informacion_buscada`: el activo concreto pedido (credenciales,
  código de verificación/token, datos financieros o personales,
  acceso/sesión/permisos, dinero).
- `resultado_observado`: solo lo que el texto afirma que ocurrió —
  incluye `sin_interaccion` cuando el texto declara expresamente que
  la víctima no cayó.
- `indicios`: señales contextuales que **no** alcanzan para afirmar
  una modalidad/técnica (llamada mencionada, adjunto presente, URL
  sospechosa, pago mencionado). Se suprimen cuando una identificación
  firme cubre la misma señal.

## 3. Reglas de evidencia (anti-inferencia)

El análisis textual **nunca afirma** sin soporte:

1. `whaling` sin evidencia de que el cargo jerárquico es del
   **destinatario** → no se afirma (el cargo del emisor suplantado va
   a `suplantacion.superior_jerarquico`).
2. `spear_phishing` sin personalización **sobre la víctima** → no se
   afirma (el nombre del emisor suplantado no basta).
2b. `clone_phishing` por sitio/portal parecido o idéntico → no se
   afirma (es typosquat/`recurso: sitio_falso`, no réplica de
   mensaje). `consent_phishing` por mero acceso a una app → no se
   afirma (exige pedido de permisos).
3. `pharming` por sola URL sospechosa → no se afirma (queda `indicio:
   url_sospechosa`).
4. Malware/adjunto malicioso por sola existencia de adjunto → no se
   afirma (queda `indicio: adjunto_mencionado`).
5. BEC por sola mención de transferencia/pago → no se afirma (queda
   `indicio: transferencia_mencionada`).
6. `vishing` por cualquier referencia a una llamada → no se afirma
   (queda `indicio: llamada_mencionada`).

## 4. Fuentes técnicas

- **[G]** *Guía de Notificación y Gestión de Incidentes de
  Ciberseguridad*, Disposición 3/2023 (Dirección Nacional de
  Ciberseguridad, Argentina) — referencia metodológica base del
  proyecto (ya citada en `docs/02`).
- **MITRE ATT&CK Enterprise**: T1566 *Phishing*; T1566.001
  *Spearphishing Attachment*; T1566.002 *Spearphishing Link*;
  T1566.003 *Spearphishing via Service* (mensajería/redes sociales);
  T1566.004 *Spearphishing Voice* (vishing); T1598 *Phishing for
  Information*; T1557 *Adversary-in-the-Middle* (AiTM); T1550.004
  *Web Session Cookie* (uso de cookies robadas); T1539 *Steal Web
  Session Cookie*; T1528 *Steal Application Access Token* (material
  de consent phishing); T1656 *Impersonation* (suplantación/BEC).
- **CISA**: *Avoiding Social Engineering and Phishing Attacks*
  (ST04-014 — definiciones de phishing, vishing, smishing);
  advisories sobre AiTM (p. ej. AA26-204a — Evilginx/robo de sesión
  y cookies, T1557/T1550.004); *Eviction Strategies Tool* (T1506,
  T1557).
- **Microsoft Security**: «From cookie theft to BEC: attackers use
  AiTM phishing sites…» (2022) — descripción operativa de AiTM
  (proxy, robo de contraseña + cookie de sesión, bypass de MFA) y su
  encadenamiento con BEC; documentación de *consent phishing*.
- **ENISA**: *ENISA Threat Landscape* — sector de phishing/smishing/
  vishing como vectores recurrentes de ingeniería social.
- **Cibertriaje `docs/02` §6.1–§6.2**: campos `vector`,
  `causa_identificada`, `efecto_observado` y regla de categorías
  secundarias — la estructura de dimensiones se alinea a esa guía.

## 5. Límites de la detección

- Detección **determinista por patrones léxicos** en español: no
  sustituye el juicio del analista y puede omitir variantes redactadas
  de otra forma (falsos negativos aceptados a cambio de precisión).
- Las dimensiones derivan del **texto del reporte**; un reporte que no
  menciona el canal o el objetivo deja esos campos vacíos
  (`no_determinado`) — no se infieren de la categoría ni entre sí.
- `estrategia_segmentacion` es la dimensión más exigente: la mayoría
  de los reportes reales no declara focalización y queda vacía.
- `pago_realizado` distingue solicitud de ejecución: formas como
  «transferir» (pedido) no marcan resultado; sí lo hacen «transferí»,
  «transfirió», «hice la transferencia», «deposité» — y «no pagué»
  queda excluido por negación.
