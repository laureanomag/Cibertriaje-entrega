# Cibertriaje — Manual de usuario

> Versión editable y PDF, con índice y numeración: `entrega_tfi/editables/03_Manual_de_Usuario.docx` y `entrega_tfi/pdf/03_Manual_de_Usuario.pdf`. La instalación se explica en `MANUAL_INSTALACION.md`.

## 1. Antes de empezar

### 1.1. Qué es Cibertriaje

Cibertriaje te ayuda a organizar reportes de incidentes de ciberseguridad. Cuando cargás un reporte escrito con palabras comunes, el sistema genera una **ficha** con:

- una **categoría estimada**: el tipo de incidente que probablemente describe el reporte;
- la **confianza** de esa estimación;
- una **prioridad de atención orientativa**;
- **indicadores y señales** que encontró en el texto;
- un espacio para tu **revisión**.

### 1.2. Qué puede hacer y qué no

| Cibertriaje puede | Cibertriaje no puede |
|---|---|
| Estimar a qué tipo de incidente corresponde un reporte | Confirmar que un incidente ocurrió |
| Ordenar los reportes según una prioridad orientativa | Decidir por vos qué hacer con un caso |
| Señalar datos del texto: enlaces, correos, pedidos de pago y otros | Investigar equipos, bloquear cuentas o responder automáticamente |
| Abstenerse cuando no tiene suficiente confianza | Reemplazar a una persona responsable |
| Guardar tus observaciones sobre cada caso | Detectar amenazas nuevas que no conoce |

**La decisión final siempre es tuya.** Por eso toda ficha aparece como «Pendiente de revisión humana».

### 1.3. Las seis categorías

| Código | Categoría | Ejemplo típico |
|---|---|---|
| R1 | Malware y ransomware | Un antivirus detectó un archivo malicioso; los archivos aparecieron cifrados. |
| R2 | Accesos no autorizados | Alguien ingresó a una cuenta ajena e hizo cambios o movimientos. |
| R3 | Fraude y estafa en línea | Engañaron a una persona para que pagara o transfiriera dinero. |
| R4 | Phishing | Un mensaje falso pidió claves o datos, o pidió instalar algo. |
| R5 | Indisponibilidad del servicio | Un sistema dejó de funcionar o anda muy lento, sin malware de por medio. |
| R6 | Actividad anómala sin clasificar | Hay un indicio concreto de algo raro, pero no se puede saber qué es. |

### 1.4. Requisitos para usarlo

- Un navegador actualizado (Chrome, Edge, Firefox o Safari), en computadora o celular.
- La **dirección** de la aplicación, que te indica la persona responsable. Normalmente es `http://localhost:8000` en el mismo equipo, o una dirección del tipo `http://192.168.x.x:8000` en la red local.
- El **token de acceso**, si te lo piden. Lo entrega la persona responsable por un canal aparte.

La instalación y la puesta en marcha no forman parte de este manual: se explican en el *Manual de instalación y ejecución*.

## 2. Acceder al sistema

1. Abrí la dirección de la aplicación en el navegador.
2. Si el sistema requiere token, aparece la ventana **«Conexión con la API y autenticación»** (Captura 1).
3. En **«Token de acceso (encabezado X-Demo-Token)»**, escribí el token que recibiste. El botón del ojo permite ver lo que escribiste.
4. No modifiques la **«Dirección base de la API (FastAPI)»**: ya viene completa.
5. Hacé clic en **«Guardar y usar API»**. La bandeja se carga con los reportes guardados.

![Captura 1. Ventana de conexión y token. El token se muestra enmascarado.](../entrega_tfi/capturas/cap_02_conexion_token.png){width=70%}

**Importante:** el token se conserva durante la sesión de la pestaña: no hace falta reingresarlo en cada recarga, pero se borra al cerrar la pestaña o al abrir otra. Para volver a esta ventana en cualquier momento, usá el botón **«Configuración»** del encabezado; en el celular se llama **«Token»**.

**Vista de demostración.** En la misma ventana existe la opción **«Explorar vista de demostración (sin servidor)»**. Muestra ejemplos ficticios para recorrer la interfaz, con una franja que lo aclara. No guarda nada y no permite cargar reportes reales. Para salir, tocá **«Volver a conexión real con la API»**.

## 3. La pantalla principal

La pantalla principal se llama **Centro de triaje** y tiene tres zonas (Captura 2):

1. **Recepción de reporte** (arriba): para cargar reportes.
2. **Bandeja de atención** (abajo a la izquierda): la lista de reportes, ordenada por prioridad.
3. **Panel de la ficha** (a la derecha): muestra la ficha del reporte que seleccionás.

En el encabezado están los botones **«Historial»**, para ver todos los reportes en orden cronológico, y **«Configuración»**, para la conexión y el token.

![Captura 2. Centro de triaje: recepción de reporte, bandeja de atención y panel de la ficha.](../entrega_tfi/capturas/cap_01_pantalla_principal.png){width=100%}

## 4. Cargar un reporte individual

1. En **«Recepción de reporte»**, escribí o pegá el texto del reporte. Es el **único dato obligatorio**. El contador indica cuántos caracteres usaste; el máximo es 5.000.
2. Si conocés más información, tocá **«Datos adicionales (opcional)»** (Captura 3). Se despliegan dos grupos de campos:
   - **Campos de contexto para prioridad.** Son los que determinan la prioridad (sección 6.2):
     - Activo crítico involucrado: Sí / No / Desconocido.
     - Servicio afectado: Sí / No / Desconocido.
     - Datos o dinero comprometidos: Sí / No / Desconocido.
     - Alcance estimado: Individual / Múltiple / Área / Organización / Desconocido.
     - Incidente en curso: Sí / No / Desconocido.
   - **Campos descriptivos (texto libre):** canal de ingreso, sector o área, sistema afectado, impacto observado y usuarios afectados. Se muestran en la ficha, pero **no cambian** la prioridad.
3. Tocá **«Procesar reporte»**.

![Captura 3. Recepción de reporte con los datos adicionales desplegados.](../entrega_tfi/capturas/cap_03_datos_adicionales.png){width=100%}

**Si no conocés un dato, dejalo en «Sin especificar» o elegí «Desconocido».** No respondas «No» si no estás seguro: un dato desconocido hace que el sistema muestre el rango de prioridades posibles, mientras que un «No» puede bajar la prioridad de un caso grave.

Cuando el reporte se registra, ocurren tres cosas (Captura 4):

- aparece el aviso **«Reporte registrado correctamente»** con el identificador de la ficha (por ejemplo, `REP-…`);
- la ficha se abre en el panel de la derecha;
- desde el aviso podés tocar el identificador para abrir la ficha, o **«Ver en la bandeja (quita filtros y búsqueda)»** para ubicarla resaltada en la lista. El aviso se cierra con la ✕.

![Captura 4. Reporte registrado: aviso con el identificador y ficha abierta. En esta captura, la respuesta del servidor se simuló para no modificar la base de demostración.](../entrega_tfi/capturas/cap_08_reporte_registrado.png){width=100%}

## 5. Cargar varios reportes (carga múltiple)

1. Tocá **«Carga múltiple»**, arriba a la derecha de la recepción (Captura 5).
2. Elegí el formato:
   - **TXT:** un archivo de texto con **un reporte por línea**, guardado en codificación UTF-8. Las líneas vacías se ignoran.
   - **JSON:** pegá el contenido o usá **«Cargar archivo .json»**. Estructura: `{"reportes":[{"texto":"Reporte 1"},{"texto":"Reporte 2"}]}`. Cada reporte puede incluir también los campos opcionales.
3. Tené en cuenta los límites: **hasta 100 reportes** por lote, **5.000 caracteres** por reporte y **100 KB** por archivo TXT.
4. Tocá **«Procesar lote»**.

![Captura 5. Panel de carga múltiple, con las opciones TXT y JSON.](../entrega_tfi/capturas/cap_09_carga_multiple.png){width=100%}

Al terminar, el **«Resumen de carga múltiple»** informa (Captura 6):

- **Reportes creados:** las fichas nuevas.
- **Duplicados:** los reportes idénticos dentro del mismo lote, que se registran una sola vez.
- **Rechazados:** los reportes que no se pudieron procesar, con la **línea** y el **motivo**. Por ejemplo, una línea con más de 5.000 caracteres.

También aparece el aviso de registro con los identificadores creados. Si son más de seis, indica «+N más».

![Captura 6. Resumen de una carga múltiple y aviso con los identificadores. En esta captura, la respuesta del servidor se simuló para no modificar la base de demostración.](../entrega_tfi/capturas/cap_10_resumen_lote.png){width=100%}

Los reportes cargados por TXT no llevan campos de prioridad, así que su prioridad se muestra como un rango.

## 6. Interpretar la ficha

Al seleccionar un reporte en la bandeja se abre su ficha (Captura 7). En el celular, la ficha se abre a pantalla completa.

![Captura 7. Ficha de un reporte clasificado automáticamente como phishing (R4), con una confianza del 96,8 %.](../entrega_tfi/capturas/cap_04_ficha_clasificada.png){width=100%}

### 6.1. Categoría y confianza

La ficha muestra uno de tres estados:

- **«Clasificado automáticamente»:** el modelo tuvo confianza suficiente —igual o mayor a 74,5 %— y propone una categoría. Es una **estimación**, no una confirmación.
- **«Sin categoría asignada (baja confianza)»:** el modelo no llegó a esa confianza y **no propone categoría** (Captura 8). Se muestra la confianza obtenida, y el caso queda para que lo evalúes vos.
- **«Sin clasificación automática»:** el modelo no estaba disponible al registrar el reporte. La ficha se guardó igual y requiere revisión.

![Captura 8. Ficha derivada por baja confianza: el sistema no afirma una categoría.](../entrega_tfi/capturas/cap_05_ficha_baja_confianza.png){width=100%}

**La confianza indica qué tan seguro está el modelo de su categoría.** No indica la gravedad del incidente ni su prioridad. Un reporte puede tener alta confianza y prioridad baja, o al revés.

La sección **«Categorías evaluadas por el modelo (probabilidad estimada)»** muestra las tres categorías que el modelo consideró más probables. Es información de apoyo; no son categorías asignadas.

### 6.2. Prioridad de atención

La prioridad se calcula a partir de los cinco campos de contexto, no del texto:

- Si los cinco datos se conocen, se muestra un nivel: **Baja, Media, Alta o Crítica**.
- Si falta algún dato, se muestra un **rango** —por ejemplo, «Entre Baja y Crítica»— y la lista de **«Información faltante para precisar la prioridad»**. El nivel superior del rango es el peor escenario posible con lo informado, **no una prioridad confirmada**.

La prioridad combina dos preguntas: ¿qué tan grave es el impacto? (servicio afectado, datos o dinero comprometidos, activo crítico, alcance de toda la organización) y ¿sigue ocurriendo? (incidente en curso).

### 6.3. Otras secciones de la ficha

- **Motivo de la clasificación automática:** explica por qué el modelo asignó o no la categoría.
- **Texto original:** el reporte tal como se cargó.
- **Procedencia y trazabilidad:** identificador, fecha, origen (ingreso individual o carga por lote) y modelo utilizado.
- **Indicadores y señales disponibles:** datos encontrados en el texto, como enlaces, correos, teléfonos, pedidos de pago o credenciales. Son **coincidencias del texto, no hechos confirmados**, y a veces pueden ser poco pertinentes.
- **Señales de phishing (referencia orientativa):** cómo se describe el engaño (canal, técnica, entidad suplantada, qué se pidió). Cada dato muestra entre comillas el fragmento del texto en que se basa.
- **Categorías relacionadas (vínculos no asignados):** otras categorías que aparecen en el texto junto con la principal (**«Coocurrencia textual»**) o que vinculó una persona (**«Confirmada por el analista»**). **No son la categoría asignada.**

## 7. Bandeja de atención e historial

### 7.1. Bandeja de atención

- Está ordenada por **prioridad**: primero los casos con el nivel máximo posible más alto y, ante empate, los más antiguos. Por eso, un reporte recién cargado puede no aparecer primero.
- Columnas: **ID**, **Categoría**, **Prioridad**, **Estado / Revisión** y **Fecha**. En el celular se ve como una lista (Captura 12).
- Para abrir una ficha, tocá la fila.
- El botón con las flechas circulares (**«Actualizar bandeja»**) vuelve a pedir los datos al servidor.

### 7.2. Historial

El botón **«Historial»** muestra todos los reportes guardados **del más reciente al más antiguo** (Captura 9). Para volver, usá **«Volver al Centro de triaje»**.

![Captura 9. Historial de fichas persistidas, en orden cronológico.](../entrega_tfi/capturas/cap_11_historial.png){width=100%}

### 7.3. Buscar y filtrar

- Usá el buscador **«Buscar por ID, categoría o texto…»**.
- Tocá **«Filtros»** para filtrar por estado de clasificación, categoría, prioridad y lote u origen (Captura 10).
- **«Limpiar filtros»** quita todos los filtros. El pie de la lista indica **«Mostrando X de Y reportes»**.

![Captura 10. Bandeja con los filtros desplegados.](../entrega_tfi/capturas/cap_12_filtros_busqueda.png){width=100%}

Si un filtro oculta un reporte que acabás de cargar, usá **«Ver en la bandeja»** en el aviso de registro o **«Limpiar filtros»**.

## 8. Revisión humana

La sección **«Revisión humana»** está al final de la ficha (Captura 11). El estado siempre es «Pendiente de revisión humana»: el sistema registra tu trabajo, pero no tiene una opción para dar por cerrada la revisión.

![Captura 11. Sección de revisión humana: observaciones del analista y relaciones entre categorías.](../entrega_tfi/capturas/cap_06_revision_humana.png){width=100%}

### 8.1. Guardar observaciones

1. Escribí tus notas en **«Observaciones del analista»**.
2. Tocá **«Guardar observaciones»**. Aparece la confirmación «Observaciones guardadas en la ficha».
3. **Al guardar, el texto reemplaza las observaciones anteriores.** Si querés conservar lo anterior, incluilo en el texto nuevo.
4. Si el campo está vacío o solo tiene espacios, no se guarda nada y aparece «Escribí una observación para guardarla…». Las observaciones anteriores no se pierden.

### 8.2. Eliminar observaciones

1. El botón **«Eliminar observaciones»** aparece solo si la ficha ya tiene observaciones guardadas.
2. Te pide confirmación: **«Confirmar eliminación»** o **«Cancelar»**.
3. Si confirmás, aparece «Observaciones eliminadas de la ficha».

### 8.3. Registrar relaciones entre categorías

Usá esta función cuando, al revisar el caso, encontrás que el incidente también se vincula con otra categoría. Por ejemplo, un phishing después del cual hubo un acceso a la cuenta.

1. En **«Relaciones humanas entre categorías (R1–R6)»**, elegí la **Categoría**. Solo aparecen las que todavía no vinculaste.
2. Si querés, escribí el **«Vínculo (opcional)»**, es decir, el motivo o la relación que observaste.
3. Tocá **«Agregar»**. Aparece «Relación humana con Rx registrada», la relación se agrega a la lista y el selector pasa a la siguiente categoría disponible.
4. Cuando vinculaste las seis, se indica «Todas las categorías R1–R6 ya están vinculadas en esta ficha».

Una relación agregada no se puede quitar desde la interfaz. Las relaciones que registrás aparecen como «Confirmada por el analista», separadas de las que detecta el sistema.

## 9. Uso desde el celular

Todas las funciones están disponibles en el celular. La bandeja se muestra como una lista (Captura 12) y la ficha se abre a pantalla completa, con la revisión humana al final (Captura 13). Para cerrar la ficha, tocá **«Cerrar»**.

![Captura 12. Bandeja de atención en un celular.](../entrega_tfi/capturas/cap_14_celular_bandeja.png){width=38%}

![Captura 13. Ficha abierta en un celular.](../entrega_tfi/capturas/cap_15_celular_ficha.png){width=38%}

## 10. Mensajes y errores

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| «Reporte registrado correctamente» / «N reportes registrados correctamente» | Las fichas se guardaron | Abrí la ficha desde el aviso |
| «Ingresá o pegá el contenido del reporte antes de procesarlo» | El texto está vacío | Escribí el reporte |
| «El texto supera el límite máximo de 5.000 caracteres» | El reporte es demasiado largo | Resumilo o dividilo en dos |
| «Autenticación requerida» (HTTP 401), con el botón «Ingresar token válido» | Falta el token o es incorrecto | Ingresá el token correcto |
| Error HTTP 429 | Hubo demasiados intentos con un token incorrecto desde tu equipo | Esperá un minuto y volvé a intentar con el token correcto |
| «Error de validación en los datos» (HTTP 422) | Algún dato no es válido | Leé el detalle del mensaje y corregí el dato |
| «Contenido demasiado grande» (HTTP 413) | El lote supera los 100 reportes o el archivo los 100 KB | Dividí el lote |
| «Formato no admitido…» | El archivo no es .txt ni .json | Usá uno de esos formatos |
| «El archivo no está codificado en UTF-8 válido» | La codificación del archivo es otra | Guardalo como UTF-8 desde el editor |
| «Conflicto con un registro existente» (HTTP 409) | Se envió dos veces el mismo reporte en el mismo instante | Verificá en la bandeja que ya esté cargado |
| «No se pudo conectar con el servidor» | La aplicación no responde | Ver la sección siguiente |
| «Error interno del servidor» | El servidor no pudo completar la operación | Volvé a intentar; si persiste, avisá a la persona responsable |
| Franja «Vista de demostración activa» | Estás viendo ejemplos, no datos reales | Tocá «Volver a conexión real con la API» |

La Captura 14 muestra cómo se presenta un error al guardar una revisión, y la Captura 15, el aviso cuando no hay conexión con el servidor.

![Captura 14. Mensaje de error al guardar observaciones. En esta captura, el error del servidor se simuló para mostrar cómo se presenta.](../entrega_tfi/capturas/cap_07_error_al_guardar.png){width=100%}

![Captura 15. Aviso de falta de conexión con el servidor.](../entrega_tfi/capturas/cap_13_sin_conexion.png){width=100%}

## 11. Problemas habituales

| Problema | Qué revisar |
|---|---|
| La página no abre | Que la aplicación esté encendida en el equipo que la ejecuta y que la dirección sea correcta. |
| La bandeja no carga y aparece la ventana del token | Ingresá el token. Si cerraste la pestaña o abrís otra, tenés que ingresarlo de nuevo. |
| Un reporte nuevo no aparece arriba de la bandeja | Es normal: la bandeja ordena por prioridad. Buscalo en el **Historial** o usá el aviso de registro. |
| No encuentro un reporte | Revisá que no haya filtros o búsquedas activas y tocá «Limpiar filtros». |
| Desde otro equipo de la red no se accede | Consultá a la persona responsable: el equipo que ejecuta la aplicación tiene que estar configurado para la red local. |
| Cargué el mismo texto dos veces | En momentos distintos, se crean dos fichas. Registralo en las observaciones. |

## 12. Buenas prácticas

- Escribí el reporte con el mayor detalle posible: qué pasó, por qué medio llegó, qué se pidió o qué se hizo, y si sigue ocurriendo.
- Completá los campos de contexto solo con datos que conozcas; si no, usá «Desconocido».
- Tratá la categoría, la prioridad y las señales como **orientaciones** que vos revisás.
- Dejá constancia de tu evaluación en las observaciones.
- No cargues datos personales reales innecesarios ni contraseñas en los reportes.
