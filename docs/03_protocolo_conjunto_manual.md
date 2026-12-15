# 03 · Protocolo del conjunto manual de evaluación en español — **RETIRADO**

> **Estado: RETIRADO el 28/11/2026 por autorización expresa de la autora.**
> El protocolo del conjunto manual de 230 casos deja de ser un requisito
> metodológico activo de Cibertriaje. Quedan retiradas todas sus dependencias:
> los estratos de 180 casos principales, 30 casos límite y 20 fuera de alcance;
> la doble anotación ciega con espera mínima de siete días; el cálculo de
> acuerdo y kappa de Cohen; la adjudicación y el congelamiento de etiquetas de
> este conjunto; los hashes y controles específicos de sus archivos; el rol de
> «P2» como conjunto de evaluación manual de uso único (§8); y el orden de
> trabajo de §3 (redactar el manual antes de diseñar el generador).
>
> **Ninguna parte de este documento constituye un requisito vigente.**
> El contenido se conserva íntegro únicamente como antecedente histórico y
> trazabilidad de la decisión (registrada en la bitácora interna de desarrollo,
> no publicada, entrada 2026-11-28). No se creó nunca ningún archivo ni ningún caso de este conjunto.
>
> La evaluación del prototipo vuelve a regirse exclusivamente por el
> anteproyecto aprobado: **evaluación diferenciada del desempeño sobre datos
> públicos y datos sintéticos** (AP-10), sin conjunto manual obligatorio.

**Versión del protocolo:** 1 (2026-10-25, UTC).
**Estado:** protocolo diseñado. **Todavía no se redactó ningún caso ni se creó ningún archivo de datos.** *(Documento retirado — ver encabezado.)*
**Guía de anotación:** `docs/02_taxonomia_y_reglas_de_etiquetado.md`, versión congelada (§3).
**Reemplaza** el protocolo preliminar de `docs/01_fuentes_y_datasets.md` §7.

**Marcas:**
- **[F]** respaldado por una fuente verificable.
- **[O]** observado o comprobado.
- **[P]** decisión propia de Cibertriaje.
- **[?]** pendiente.

---

## 1. Propósito y alcance

- Es el **conjunto de prueba final con reportes en español** (P2). Mide el rendimiento del prototipo con textos **redactados sin el generador** de datos sintéticos.
- **Todos los casos son hipotéticos.** No es una muestra de incidentes reales y no describe ningún incidente identificable.
- **Los resultados obtenidos con este conjunto no demuestran el rendimiento del prototipo con incidentes reales argentinos** (§10).

## 2. Composición [P]

| Estrato | Casos | Etiqueta | Cómo se evalúa |
|---|---:|---|---|
| **Principal** | **180** (30 por categoría) | Una de las seis categorías | Métricas principales |
| **Casos límite** | **30** | Una de las seis categorías, según la regla R | Por separado de los 180 |
| **Fuera de alcance** | **20** | `excluido_R0` | Por separado; se informa qué recibe cada caso (categoría o derivación a revisión) |
| **Total** | **230** | | |

- **Clases equilibradas en el estrato principal.** No reproducen la frecuencia real de las categorías, que se desconoce.
- **Los casos límite** se inspiran en los escenarios resueltos de `docs/02` §7. **[?]** Su distribución entre categorías y escenarios no está fijada; se decide y se registra antes de redactar.
- **Los casos fuera de alcance** usan tipos de R0. **[?]** Su distribución entre tipos se decide y se registra antes de redactar.
- **Nunca se incluyen**, en ningún estrato: grooming, casos con menores, contenido sexual ni discurso de odio. Esos tipos pertenecen a R0, pero no se redactan.
- **Diversidad dentro de cada categoría:** se alternan el sector, el canal, el perfil de quien reporta, el largo del texto, la completitud de la información y el `estado_hecho`. Se controla con una **matriz de cobertura** que se completa a medida que se redacta. No es un diseño factorial completo.

### Sobre el tamaño

- El tamaño se eligió por **viabilidad** dentro del plazo del proyecto (5 de diciembre de 2026).
- **El tamaño elegido no garantiza un margen de error específico para las métricas del clasificador.** La precisión real depende de los resultados obtenidos y de la métrica.
- Las métricas se informan **con intervalos de confianza calculados sobre los resultados**. El método de cada intervalo se fija antes de evaluar y se documenta.

## 3. Independencia y orden de trabajo [P]

1. **El conjunto se redacta y se congela antes** de diseñar los prompts, las plantillas y los ejemplos del generador de datos sintéticos.
2. **Antes de anotar**, se congela la guía de `docs/02` (SHA-256 del archivo) y su versión se anota en cada registro.
3. **Sin herramientas generativas** para redactar, parafrasear o corregir el estilo de los textos. Solo se admite la corrección ortográfica básica.
4. **Inspiración:** descripciones **públicas** de modalidades de ataque y fraude (por ejemplo, avisos del BCRA o de bancos, CERT.ar, ESET y [G]), **parafraseadas, sin copiar texto**. Se usan modalidades generales, no incidentes concretos. En cada registro se anota la fuente como referencia general.
5. **Si una persona colabora voluntariamente**, puede redactar o anotar una parte; se registra. **No es un requisito.**
6. **Si algún paso no se cumple en este orden**, se registra el orden real y se declara como limitación.

## 4. Privacidad [P]

- **Ningún dato personal real:** sin nombres, DNI, CUIT, CBU, correos, teléfonos, direcciones ni direcciones IP reales.
- **Ninguna organización real nombrada** ni incidente identificable. Se usan descriptores genéricos (por ejemplo, "un banco", "un hospital provincial").
- **Marcadores:**
  - dominios y correos con el dominio de primer nivel `.invalid`, reservado para nombres que no deben resolver [F: RFC 2606];
  - números de cuenta, tarjeta o teléfono reemplazados por marcadores entre corchetes (`[CBU]`, `[TELÉFONO]`, etc.).
- **La misma convención de marcadores** debe aplicarse a los datos sintéticos y al preprocesamiento del prototipo. Si no, el modelo podría aprender el marcador como señal de la fuente.

## 5. Campos de cada registro [P]

| Grupo | Campos | Quién lo ve al anotar |
|---|---|---|
| **Entrada** (lo que recibe el prototipo) | `id` (`MAN-0001`…), `fecha_hora` (ficticia), `canal`, `sector` (financiero, salud, educación, comercio, sector público), `sistema_afectado`, `texto` | Sí |
| **Priorización** | `activo_critico`, `servicio_afectado`, `datos_o_dinero_comprometidos`, `alcance`, `en_curso` (cada uno admite `desconocido`; `docs/02` §9) | Sí |
| **Diseño** (se guarda aparte) | `categoria_intencionada`, `estrato` (principal, límite, fuera de alcance), `escenario_referencia` (`docs/02` §7, si corresponde), `perfil_redactor` (víctima, mesa de ayuda, analista, alerta automática), `fuente_inspiracion`, `fecha_redaccion`, `redactor` | **No** |
| **Anotación** (una por pasada) | `categoria_principal`, `estado_hecho`, `categorias_secundarias`, `vector`, `causa_identificada`, `efecto_observado`, `regla_aplicada`, `evidencia_textual`, `version_guia`, `fecha_anotacion` | — |
| **Adjudicación** | `etiqueta_final`, `estado_hecho_final`, `motivo_adjudicacion` | — |

- **[?]** Los campos de priorización necesitan definiciones operativas antes de asignarlos (`docs/02` §11, P7).
- `vector` y `causa_identificada` quedaron fijados en `docs/02` §6.1 (P1 resuelto). Al anotar: se registran **todos** los valores documentados explícitamente en el reporte, en el orden de la lista y **sin inferirlos de la categoría**; varios valores en una misma celda se separan con `|` (convención de P2). `desconocido` = el campo corresponde pero la información no alcanza; `no aplica` = el campo no corresponde al caso. Los reportes pendientes de determinación no reciben `no aplica` por defecto ni valores forzados. Ejemplos: SMS que conduce a un sitio web → `vector = SMS|sitio web`; correo con adjunto → `correo electrónico`; RDP documentado → `acceso remoto`; engaño más error de configuración → `causa_identificada = engaño o suplantación|error de configuración`.
- `efecto_observado` quedó fijado en `docs/02` §6.1 (P2 resuelto). Al anotar: se registran **todos** los efectos concretos expresamente respaldados por el reporte; `ninguno` solo cuando la ausencia de efectos esté expresamente establecida; `desconocido` cuando no haya información suficiente; **no se infieren efectos por la categoría del incidente ni por suposiciones**. Varios valores en una misma celda se separan con `|`, en el orden de la lista controlada (por ejemplo `pérdida económica|servicio afectado`, `pérdida económica|datos expuestos|servicio afectado`, `ninguno`, `desconocido`). La celda vacía **no** se usa para representar ninguno de estos estados.

**Archivos previstos** (todos en `data/manual/`, fuera de Git; **ninguno creado todavía**):

| Archivo | Contenido |
|---|---|
| `manual_v1_textos.csv` | Entrada y priorización, en orden aleatorio |
| `manual_v1_diseno.csv` | Campos de diseño |
| `manual_v1_anotacion_1.csv` | Primera anotación |
| `manual_v1_anotacion_2.csv` | Segunda anotación |
| `manual_v1_final.csv` | Etiquetas adjudicadas |

## 6. Congelamiento y versiones [P]

1. **Congelamiento de los textos:** antes de la primera anotación, se calcula el SHA-256 de `manual_v1_textos.csv` y de `manual_v1_diseno.csv`.
2. **Congelamiento de las etiquetas:** después de la adjudicación y **antes de cualquier evaluación de modelos**, se calcula el SHA-256 de `manual_v1_final.csv`.
3. **Solo los hashes** se registran en `docs/` y en la bitácora del proyecto (la bitácora todavía no existe). El contenido no entra en el repositorio.
4. **Después de evaluar, el conjunto no se modifica.** Si hay que corregir algo, se crea una versión nueva (`v2`) y **se informan los resultados de las dos versiones**.

## 7. Revisión humana (D7) [P]

1. Se redactan **todos** los casos, se mezclan en orden aleatorio (con una semilla registrada) y se separan los campos de diseño.
2. **Primera anotación** de los 230 casos, con la guía congelada y sin ver los campos de diseño.
3. **Segunda anotación de los 230 casos, al menos 7 días después de terminar la primera**, a ciegas respecto de las etiquetas de la primera pasada **y** de la categoría intencionada. Se usa un orden aleatorio distinto.
4. **Si no se cumple el intervalo de 7 días**, se registra el intervalo real y se declara la limitación.
5. **Se informa:**
   - el acuerdo entre las dos pasadas: porcentaje de acuerdo y kappa de Cohen, con su intervalo de confianza, **sin un umbral fijo de aceptación**;
   - la concordancia entre la categoría intencionada y la anotada, por estrato;
   - el número de casos que la regla R no resolvió.
6. **Adjudicación** (según `docs/02` §8):
   - si la regla R resuelve la diferencia → `etiqueta_final`, con el motivo;
   - si no la resuelve → el caso queda sin etiqueta adjudicada; **no se descarta** y se evalúa también en un subconjunto aparte;
   - si las discrepancias se repiten en un mismo tipo de caso → versión nueva de la guía y reanotación de esos casos.
7. **Si un texto no transmite la categoría que se quiso redactar**, se corrige el texto **antes del congelamiento de las etiquetas**; la corrección se registra. Nunca después de evaluar.

**Limitaciones:**
- Quien redacta conoce la categoría intencionada; ocultar los campos de diseño **no elimina su memoria** del caso. El intervalo de 7 días la atenúa, pero no la anula.
- El acuerdo de una misma persona en dos momentos **no sustituye** al acuerdo entre anotadores independientes.

## 8. Separación entre entrenamiento, validación y prueba [P]

| Conjunto | Contenido | Para qué se usa |
|---|---|---|
| **Entrenamiento** | Sintéticos propios en español; en el experimento complementario M5, Open-MalSec con equivalencias ciertas | Ajustar los modelos |
| **Validación** | Validación cruzada agrupada **dentro** del entrenamiento y un conjunto fuera de distribución de desarrollo | Elegir el modelo, el umbral τ y la alternativa A, B o C |
| **Prueba final** | P1 sintéticos reservados · **P2 este conjunto manual** · P3 VCDB (con y sin control de resúmenes duplicados) · P4 fuera de distribución | Evaluar **una sola vez** la alternativa elegida |

**Reglas para que la prueba final sea independiente de las decisiones de ajuste:**
- P2 **no se usa** para elegir modelos, hiperparámetros, τ, la alternativa A, B o C, las reglas de prioridad, ni para diseñar prompts o plantillas.
- P2 **se carga solo en el notebook de evaluación final**, después de fijar todas esas decisiones.
- **Cada acceso a P2** (lectura de los archivos, cálculo de métricas) se registra en la bitácora con fecha y motivo.
- Si se informan A, B y C sobre la prueba por transparencia, **esos resultados no cambian la elección**.

## 9. Prevención de duplicados y contaminación [P]

1. **Dentro del conjunto manual**, antes de congelar los textos:
   - duplicados exactos con la normalización del notebook 02 (minúsculas y espacios colapsados);
   - similitud con el vecino más cercano (coseno TF-IDF de n-gramas de caracteres de 3 a 5, el mismo método del notebook 02);
   - los pares más parecidos se revisan a mano y se reescriben si son variantes del mismo caso. **[?]** El umbral de revisión se fija inspeccionando la distribución y se documenta.
2. **Entre el conjunto manual y los datos sintéticos**, después de generarlos:
   - se mide la similitud de cada sintético con el conjunto manual;
   - **los sintéticos demasiado parecidos se sacan del entrenamiento**; el conjunto manual no se toca;
   - **[?]** el umbral se fija inspeccionando la distribución y se documenta.
3. **Los textos del conjunto manual nunca se incluyen** en prompts, plantillas ni ejemplos de pocos casos (*few-shot*) del generador.
4. **Contaminación por autoría:** la misma persona redacta la prueba, diseña la taxonomía y diseña el generador. Se mitiga con el orden temporal (§3) y **se declara como limitación**.

## 10. Limitaciones de representatividad

Van a la memoria del TFI:
- **Casos hipotéticos**, redactados en su mayoría por una sola persona: reflejan su registro de español y su conocimiento del dominio.
- **Inspirados solo en fuentes públicas:** no cubren modalidades que no estén documentadas públicamente.
- **Clases equilibradas por diseño**, que no reproducen la frecuencia real de las categorías (desconocida).
- **Sin organizaciones ni sectores reales:** los campos de contexto y de priorización son ficticios.
- **Conclusión válida:** el resultado mide el desempeño **con reportes hipotéticos redactados según este protocolo**. **No demuestra el rendimiento con incidentes reales argentinos.**

## 11. Almacenamiento

- `data/manual/` queda fuera de Git por la regla `data/*` del `.gitignore` [O: comprobado con `git check-ignore`]. No se modificó el `.gitignore`.
- **Riesgo:** como no está en Git, no hay respaldo automático. Conviene mantener una copia privada fuera del repositorio; la ubicación la decide la autora.

## 12. Pendientes antes de redactar [?]

1. Resolver los puntos ⚠ de `docs/02` §11 (P3, P4, P5 y P7) y congelar la guía.
2. Fijar la distribución de los 30 casos límite y de los 20 fuera de alcance.
3. Crear la bitácora del proyecto, donde se registran los hashes y los accesos a P2.
