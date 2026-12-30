# Manual operativo de La Flautería POS

Este manual describe el funcionamiento actual de las secciones de la aplicación, dónde se guarda la información y qué revisar cuando una sincronización no se completa.

Las fechas y horas generadas por la aplicación usan la zona horaria de Ciudad de México.

## Acceso y colaborador

En la versión web, inicia sesión con una cuenta incluida en `app_access.allowed_emails` de Streamlit Secrets. En el menú lateral, selecciona el colaborador que está usando la aplicación. Ese nombre se guarda como responsable en los registros que lo requieren; no es una cuenta individual ni un permiso distinto.

## Secciones de la aplicación

### Ventas / POS

Permite armar pedidos con productos activos del catálogo, seleccionar modificadores, agregar notas, indicar cliente o referencia, tipo de pedido y forma de pago. **Continuar venta** guarda el pedido y muestra una vista previa del ticket del cliente y el de cocina.

- Los pedidos se guardan en `data/pedidos.csv`; esta sección no los sincroniza con Google Sheets.
- La vista previa del ticket no imprime directamente en una impresora. Si se requiere entregar un ticket impreso, este POS no sustituye por sí solo el flujo de impresión de Kyte.
- Los productos, precios, categorías y modificadores se administran desde **Configuración**.

### Fidelización

**Para qué sirve:** registrar y consultar visitas de clientes usando su número de teléfono; el nombre es opcional.

Captura el teléfono y pulsa **Consultar cliente** para ver sus visitas de la semana actual (de lunes a hoy), del mes actual y la fecha de su primera visita registrada. Usa **Registrar visita** para guardar una nueva visita; se conserva el último nombre no vacío asociado al teléfono. El teléfono debe tener entre 10 y 15 dígitos; se ignoran espacios y signos de formato.

Las visitas se guardan en `data/visitas_fidelizacion.csv` y en la pestaña `Fidelizacion` del [Google Sheet de fidelización](https://docs.google.com/spreadsheets/d/1D9wTDrSNm2VzshVC2qiuVBUaCQwCT04b1Yn2i4qiDWI/edit?usp=sharing); si la pestaña no existe, la app la crea. La cuenta de servicio debe tener permiso Editor. Si falla la sincronización, la visita queda localmente pendiente y puedes reintentarla con **Sincronizar visitas pendientes**. La fecha de primera visita refleja los registros existentes; no recupera visitas anteriores que no estén en esta pestaña o en el respaldo local.

### Compras

Tiene cuatro pestañas internas:

1. **Registrar compra:** captura fecha, turno, proveedor y origen del pago. Un ticket puede contener varios productos; se agrega una fila por producto y todas comparten un identificador de ticket. Cantidad y costo total se capturan en enteros. Si el proveedor es **Otro**, se escribe su nombre solo para ese registro.
2. **Evidencias:** selecciona la fecha y turno de la compra, toma la foto del ticket con la cámara del dispositivo, revisa la vista previa y súbela a la [carpeta de Drive de evidencias](https://drive.google.com/drive/folders/1EtLLyt804IIhgxMkUTweYc5b04AQAjuG). Los nombres son `AAAAMMDD_primerturno_imagenN` o `AAAAMMDD_segundoturno_imagenN`; las imágenes antiguas con nombre `AAAAMMDD_imagenN` se consideran del primer turno. La carpeta debe estar dentro de una **Unidad compartida** y la cuenta `pos-app-sa@laflauteriastreamlit.iam.gserviceaccount.com` debe ser miembro de la unidad con rol **Colaborador/Contributor**. Una carpeta en **Mi unidad** no sirve como destino para una cuenta de servicio porque no tiene cuota propia de almacenamiento.
3. **Compras registradas:** permite filtrar por fechas y proveedor, ver totales por proveedor, descargar CSV y editar o eliminar filas. Pulsa **Guardar cambios** para aplicar las modificaciones y sincronizarlas cuando sea posible.
4. **Diccionario de productos:** administra los nombres estándar, categorías, unidades habituales y proveedores sugeridos. Las categorías disponibles son producto final, empleados, empaques, mantenimiento, operación, limpieza y utensilio. En el mismo espacio está el **Diccionario de proveedores**; desactivar un proveedor lo oculta del selector sin borrarlo del historial.

Al guardar el diccionario, la app actualiza categorías de compras históricas locales y filas correspondientes de Google Sheets. Si Sheets no está disponible, la app avisa y conserva las categorías locales.

Si la pestaña **Evidencias** o Telegram muestran un error 403, verifica que el enlace abra una carpeta ubicada realmente dentro de **Unidades compartidas** (no un acceso directo a una carpeta de Mi unidad), que la cuenta de servicio aparezca en **Administrar miembros** de esa unidad como **Colaborador/Contributor**, y que **Google Drive API** esté habilitada en el proyecto de Google Cloud asociado a `gcp_service_account.project_id` en Streamlit Secrets. Después de corregir permisos, vuelve a intentar la subida desde la pestaña Evidencias.

Al añadir la columna `turno` a la hoja de compras, la aplicación asignará **Mañana/Tarde** a las compras antiguas que no tengan turno. No hace falta insertar ni rellenar esa columna manualmente; conserva la hoja y sus registros como están.

El origen **Caja registradora** se descuenta automáticamente en el cálculo del corte de caja; **Surtido** no. La compra se conserva localmente en `data/compras_proveedores.csv` y se envía a la hoja de compras configurada. La hoja no se usa como fuente para reconstruir el historial: los cambios hechos directamente en Sheets no se importan a la aplicación. Para editar o eliminar, usa **Compras registradas**.

### Costeo

La sección **Costeo** tiene las pestañas **Costeo de recetas** y **Costeo de productos finales**.

- En **Costeo de recetas**, selecciona Pollo preparado, Tinga, Cochinita, Papa con chorizo, Salsa suiza, Salsa verde de flautas, Birria, Salsa para enchiladas o Totopos. Añade cada ingrediente desde las compras registradas y captura su cantidad en la unidad que muestra el selector. Indica el rendimiento final obtenido (por ejemplo, kg de pollo ya preparado); la aplicación calcula el costo total del lote y el costo por unidad de rendimiento.
- En **Costeo de productos finales**, los grupos son Flautas, Torta de chilaquiles, Enchiladas suizas y enfrijoladas, Birria y quesabirrias, Aguas y Bolis. Cada grupo muestra una tabla con sus productos y el desglose de costos correspondiente. Puedes elegir un producto sugerido o agregar otro nombre. Como ingredientes puedes usar compras registradas y recetas que ya tengan un costeo guardado. Indica cuántas piezas, porciones o litros rindió la preparación y captura el precio de venta; el precio configurado en el catálogo se propone inicialmente cuando existe.
- El costo de un ingrediente comprado usa el costo unitario de la compra más reciente de ese producto y unidad. No se convierten unidades automáticamente: selecciona la unidad de compra correcta y captura cantidades compatibles. Los preparados usan el costo por kg, litro, pieza o porción del último costeo guardado.
- **Guardar costeo e histórico** crea una captura nueva sin sobrescribir las anteriores. El historial muestra rendimiento, costo total, costo por unidad e ingredientes con sus cantidades y costos de esa fecha; en productos finales también guarda precio de venta, utilidad y margen. Las capturas se sincronizan en las pestañas `Costeo_Recetas` y `Costeo_Productos_Finales` del [Google Sheet de costeos](https://docs.google.com/spreadsheets/d/1inF7En_fasyizTKvnNlDBfa-ivSX0f0kiM8hiVjWg8Q/edit), y se respaldan localmente en `data/costeo_recetas_historial.csv`. Comparte el spreadsheet con `client_email` de `gcp_service_account` como Editor. Si falla la sincronización, la app muestra el error y conserva la captura local; ese respaldo puede ser temporal en Streamlit Cloud.

### Consumo interno

La sección tiene dos pestañas. En **Productos finales**, elige la fecha, el colaborador que consumió, el producto, la cantidad y el monto por unidad. El total se estima como cantidad por monto unitario. La tabla mensual muestra el crédito de **$500 por colaborador**, lo consumido y lo disponible; si se excede, el total consumido sigue visible y el disponible queda en cero. Este registro no crea una venta ni modifica caja o inventario. Las ventas internas de productos finales se registran por separado en Kyte con total $0; aparecen en el reporte de ventas, pero no se incluyen en el consumo teórico estimado por sus productos.

En **Preparados e ingredientes**, registra colaborador, fecha, cantidad, unidad y una descripción opcional (por ejemplo, fajitas de pollo). Si eliges un preparado del inventario, como Pollo preparado, el consumo se incorpora al estimado semanal por ventas de **Analytics > Producción vs ventas** y se muestra por separado en la conciliación. Se convierten gramos a kg y ml a litros cuando corresponde. **Otro (sin afectar conciliación)** permite anotar un preparado o ingrediente que todavía no está ligado al catálogo de inventario; ese registro queda en el historial, pero no se suma a Analytics.

Ambas pestañas se respaldan localmente en `data/consumo_interno_productos_finales.csv` y `data/consumo_interno_preparados.csv`, y se sincronizan en `Consumo_Productos_Finales` y `Consumo_Preparados` del [Google Sheet de consumo interno](https://docs.google.com/spreadsheets/d/1nUO2DACkZsEGV7LokJv9b19Arvojyw6PE-y5NYMOxEQ/edit?usp=sharing). Comparte el documento con `client_email` de la cuenta de servicio como Editor. Si falla la sincronización, el registro se conserva localmente y la pestaña permite reintentarla; el respaldo local puede ser temporal en Streamlit Cloud.

### Analytics

**Para qué sirve:** analizar los datos de ventas exportados desde Kyte y compararlos con recetas y producción registrada. No es un reporte de ventas del POS de esta aplicación.

- Analytics carga automáticamente desde la [carpeta de exportaciones de Kyte](https://drive.google.com/drive/folders/18dQOmYOqzDQQj0kG1iusg6jdlzFL_jp2?usp=drive_link) y elige el CSV modificado más recientemente. La carga se actualiza cada cinco minutos. Si Drive no está disponible, usa el único `Sales_*.csv` local en `data/`; también puedes seleccionar **Usar otro CSV de ventas** para reemplazar la carga automática durante esa sesión.
- El CSV debe incluir fecha, `Items Description` y, para calcular ventas en pesos, `Total`. Comparte la carpeta con la cuenta de servicio de la app como Lector.
- Elige **Últimos 7 días**, **Últimos 30 días** o **Fechas específicas**. Se muestran ventas y gastos de Compras por día y, si el periodo cubre una semana o más, también por semana (inicio lunes). Incluye ventas por método de pago, gráficas circulares de gastos por proveedor/producto/categoría, ventas por producto ordenadas por cantidad, componentes de combos, consumo estimado de preparados y comparación contra producción registrada.
- La subpestaña **Utilidad por producto** muestra unidades vendidas, precio al consumidor, costo de producción, utilidad unitaria y total, y margen bruto. En el catálogo editable, cada producto inicia con costo de producción igual al 50% de su precio; al cambiar el precio o costo y guardar, se actualizan las utilidades. Si hay ventas de productos no incluidos en el diccionario, **Agregar productos sin configurar al diccionario** los incorpora inactivos (no aparecen en el POS); captura su precio y costo en la tabla superior. El reporte estima la venta con el precio del diccionario porque el CSV de Kyte no registra el importe por producto; los productos sin precio configurado se excluyen de los totales y se señalan. Los productos con precio variable usan el precio base.
- Los gastos de Compras se toman del respaldo local y, si Google Sheets está configurado, de la hoja de compras. Los registros con el mismo `compra_id` se cuentan una sola vez; si Sheets no está disponible, Analytics advierte y continúa con los datos locales.
- Los combos se desglosan como dos flautas y una bebida. En una descripción como `1xCombo (BKP) - Cochinita - Tinga.`, se cuentan una flauta de cochinita, una de tinga y un agua.
- Los productos o descripciones que no se puedan interpretar aparecen para revisión. Los productos sin receta o con unidades incompatibles se advierten y no reciben una estimación inventada.
- En **Revisar o editar catálogo de gramajes**, completa o corrige la relación entre el producto vendido, el preparado utilizado, cantidad por unidad y unidad de consumo. Verifica los datos antes de guardar: los resultados de consumo y sugerencias dependen directamente de estas recetas.
- El catálogo separa el queso Durangueño de las flautas de queso del manchego usado en chilaquiles, tortas de chilaquiles y enchiladas suizas. También incluye enchiladas suizas y enfrijoladas con 120 g de pollo y 35 g de manchego por porción, y quesabirrias con 40 g de birria y 35 g de manchego.
- Las recetas se guardan en `Catalogo_Gramajes` del Google Sheet de Producción, con respaldo local en `data/catalogo_gramajes_kyte.csv`.

### Producción sugerida

Estima cuánto preparar a partir de las ventas de Kyte y las recetas configuradas. Muestra consumo estimado de los últimos 7 días, promedio diario de los últimos 14 días y producción registrada durante la última semana para comparar la demanda con lo preparado. Se puede cambiar la fecha final del cálculo. No reemplaza el registro real de producción.

### Producción

Registra cantidades enteras o decimales (por ejemplo, `0.5 kg`) de Birria, Pollo preparado, Tinga, Papa con chorizo, Cochinita pibil, Salsa verde para flauta, Salsa suiza, Salsa para enchilada, Carne para enchiladas y Agua.

- Se guarda una fila por fecha en `Produccion_Diaria`, con una columna por preparado.
- Al abrir la sección, los registros antiguos con una fila por fecha y producto se consolidan al formato diario.
- El historial permite editar cantidades o eliminar un día. Usa **Guardar cambios de producción** para actualizar la hoja; la eliminación pide confirmación.
- El respaldo local está en `data/produccion_diaria.csv`. En Analytics, esta producción se compara con el consumo estimado de Kyte.

### Inventario

Registra cuánto hay de los mismos preparados que se capturan en Producción, tanto al **inicio del día** como al **fin del día**. Selecciona la fecha y el momento, captura las cantidades y guarda.

- Inicio y fin se almacenan en una misma fila por fecha, pero en columnas separadas. Guardar un momento conserva el otro.
- Los campos comienzan en `0.00`; revisa las cantidades antes de guardar para no dejar un cero que no represente las existencias reales.
- El historial permite editar cantidades o eliminar el registro diario con confirmación.
- La aplicación crea la pestaña `Inventario` dentro del Google Sheet de Producción cuando la cuenta de servicio tiene permiso de edición. El respaldo local es `data/inventario.csv`.
- Es un registro manual de existencias; no descuenta automáticamente productos cuando se registra una venta.

### Checador de entradas

Registra la hora de entrada y la hora de salida en formularios separados, por colaborador y fecha. Así puedes guardar una sola marcación y completar la otra después; ambas quedan en la misma fila. Los valores iniciales sugeridos son 8:30 a. m. para entrada y 6:00 p. m. para salida. Cuando están ambas horas, la hoja muestra el total de horas trabajadas como número decimal. El selector usa los colaboradores activos de **Configuración → Equipo**. Si se vuelve a guardar una marcación para la misma persona y fecha, se actualiza ese registro, no se crea otro. Ya no se solicita quién realizó la marcación.

Los datos se sincronizan en `Checador_Entradas` del [Google Sheet de asistencia](https://docs.google.com/spreadsheets/d/1WAaasr_NSsA-G2KYZqF11x9yoxVKQmISykfgj_5Ot3k/edit?usp=sharing) y se respaldan localmente en `data/checador_entradas.csv`.

### Mermas

Registra **Merma**, **Sobrante** o **Faltante**, con fecha, producto, unidad, cantidad entera y nota opcional. El catálogo incluye salsas, tortillas y guisos; se puede elegir **Otro** y especificar el producto. El historial es de consulta; actualmente esta sección no ofrece controles para editar o eliminar registros.

Los registros se guardan solo en `data/mermas_sobrantes.csv`.

### Corte de caja

Calcula el efectivo esperado y compara el resultado con el efectivo contado. Selecciona **Mañana/Tarde** o **Noche**; ambos turnos están disponibles todos los días. Antes de cerrar, registra las compras de ese turno o confirma que no hubo compras. La aplicación suma automáticamente solo las compras de ese turno pagadas con **Caja registradora**.

**Efectivo esperado = dinero inicial + venta total - venta con terminal - transferencias - compras de caja registradora.**

Captura montos enteros. El sistema muestra si hay faltante, sobrante o si la caja cuadra, y permite un corte por turno y fecha. Los cortes se guardan en `data/cortes_caja.csv` y en `Cortes_Caja` del [Google Sheet de cortes](https://docs.google.com/spreadsheets/d/1Nzg0R7ZSMpi06B1gJPfwIoNlCXCd26PO8duSrnfvlU0/edit?usp=sharing): una fila por fecha, con el primer grupo de columnas para **Mañana/Tarde** y el segundo para **Noche**. Al conectar la nueva estructura, los cortes existentes pasan al grupo **Mañana/Tarde** y se agregan las columnas de **Noche** sin borrar los valores existentes; no reestructures la hoja manualmente. Si un corte queda pendiente, usa **Reintentar sincronización**. Para eliminar un corte, selecciónalo y confirma; el otro turno de esa fecha se conserva.

Al guardar un corte, la aplicación también puede enviar a Telegram el resumen de ventas, pagos, compras descontadas por proveedor, efectivo esperado y contado, diferencia, turno y nota. Incluye un bloque **Registros del día** con producción, estado de inventario inicial/final, entradas y salidas del checador, pendientes de asistencia y mermas. Al final informa el total de compras pagadas con **Surtido** y el subtotal por proveedor, separado del corte por una línea. Si no hay datos de producción, lo advierte; si sí hay registro y todo está en cero, aclara que puede significar que no hubo producción o que falta completar el registro. Los estados de compras, inventario y asistencia se basan en los registros disponibles; cuando no hay registros de merma, indica **Sin registros**. Si el gasto pagado de caja es mayor que cero y no se encontraron fotos de evidencia, Telegram muestra una alerta. El resumen y sus totales por proveedor se conservan con el corte para que los reintentos mantengan los mismos datos. Adjunta las fotos de evidencias de compras de ese turno y fecha si las hay. Cuando el resumen cabe en el pie de foto, se envía junto con el álbum; si es demasiado largo, se manda como mensaje de texto y las fotos aparte. Si no se pueden leer las evidencias, se manda el resumen de texto y se informa el motivo. Para activarlo, agrega esto en **App settings → Secrets** de Streamlit Cloud, usando el token privado de BotFather y el chat ID del grupo:

```toml
[telegram]
bot_token = "TOKEN_PRIVADO_DEL_BOT"
chat_id = "-5373882755"
```

No compartas ni subas el token a Git. El historial muestra el estado de Telegram; los cortes **Pendientes** ofrecen un botón para reintentar el envío y los **Parciales** permiten reintentar solo las fotos, sin volver a publicar el resumen.

### Gestión de pedidos

Permite consultar los pedidos de una fecha y modificar datos generales, forma de pago, tipo o estado. Para corregir productos, cancela el pedido y vuelve a capturarlo. La cancelación requiere motivo; si quien opera es **Admin**, también pide la contraseña administrativa. Los pedidos permanecen en `data/pedidos.csv`.

### Requisición de compras

Prepara una lista de insumos y cantidades para una fecha futura, con nota general opcional. Solo se guardan renglones con medida mayor a cero. La sección muestra el historial y permite descargarlo como CSV; los datos se guardan localmente en `data/requisiciones_compras.csv`, no en Google Sheets.

### Configuración

Incluye dos pestañas:

- **Productos:** administra el catálogo de Ventas / POS: nombre, categoría, precio, tipo, icono o imagen, estado activo y variantes/modificadores. El apartado **Stock** es solo una vista de referencia; el inventario no está conectado a las ventas.
- **Equipo:** agrega, activa o desactiva colaboradores. La lista se usa en el colaborador del menú lateral y en el checador. Debe quedar al menos un colaborador activo.

El catálogo y sus variantes se guardan localmente en `data/config_productos.csv` y `data/config_variantes.csv`; el equipo se guarda en `data/config_equipo.csv`. Los diccionarios de compras se guardan aparte en `data/catalogo_insumos_compras.csv` y `data/catalogo_proveedores_compras.csv`.

## Google Sheets, Drive y datos locales

| Información | Destino de Google | Respaldo local |
|---|---|---|
| Compras | Hoja configurada como `Compras_Proveedores` | `data/compras_proveedores.csv` |
| Cortes de caja | `Cortes_Caja` del [Sheet de cortes](https://docs.google.com/spreadsheets/d/1Nzg0R7ZSMpi06B1gJPfwIoNlCXCd26PO8duSrnfvlU0/edit?usp=sharing) | `data/cortes_caja.csv` |
| Producción, inventario y recetas | `Produccion_Diaria`, `Inventario` y `Catalogo_Gramajes` del [Sheet de Producción](https://docs.google.com/spreadsheets/d/1W_KzdEWaquXj-0AV18xDzjhVw-n_i9JaDlMo1rVbTO8/edit?usp=sharing) | CSV locales de producción, inventario y recetas |
| Checador | `Checador_Entradas` del [Sheet de asistencia](https://docs.google.com/spreadsheets/d/1WAaasr_NSsA-G2KYZqF11x9yoxVKQmISykfgj_5Ot3k/edit?usp=sharing) | `data/checador_entradas.csv` |
| Ventas POS, mermas y requisiciones | No se sincronizan con Google Sheets | CSV locales de cada sección |
| Ventas de Kyte | CSV en la [carpeta de Drive](https://drive.google.com/drive/folders/18dQOmYOqzDQQj0kG1iusg6jdlzFL_jp2?usp=drive_link) | Fuente consultada por Analytics |

Para las hojas de cálculo, comparte cada documento con el correo `client_email` de la cuenta de servicio como **Editor**. La hoja de compras se define en `google_sheets.sheet_id_or_url` y `google_sheets.worksheet_name` de Streamlit Secrets; para desarrollo local se puede usar `data/config_google_sheets.json`. La carpeta de Kyte se comparte con `pos-app-sa@laflauteriastreamlit.iam.gserviceaccount.com` como **Lector** y debe estar habilitada Google Drive API. En local, las credenciales se configuran fuera del repositorio; en Streamlit Community Cloud se usan **App settings → Secrets**. Nunca subas llaves o secretos a Git.

La carpeta `data/` está excluida del repositorio. En Streamlit Cloud, los CSV locales pueden ser temporales si el entorno se reinicia; las hojas de Google son el respaldo persistente para los módulos que las sincronizan. No todas las secciones leen Sheets como fuente: revisa el comportamiento descrito en cada sección y realiza los cambios desde la app cuando corresponda.

## Rutina diaria sugerida

1. Al abrir, selecciona el colaborador correcto.
2. Registra el inventario de inicio.
3. Durante el día, registra las compras y la producción.
4. Al cierre, registra el inventario final y completa el corte después de confirmar las compras.
5. Revisa Analytics o Producción sugerida cuando el CSV de Kyte y sus recetas estén actualizados.
