# pos_app
Develop a POS app for La Flautería.
# POS La Flautería

Aplicación POS y control de compras de La Flautería, desarrollada con Streamlit.

Consulta la [guía operativa de todas las secciones](docs/manual_operativo.md).

## Ejecutar

En Windows:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

También puedes ejecutar `ABRIR_APP_FLAUTERIA_POS.bat`.

## Desarrollo

- `main`: versión estable.
- `develop`: integración de cambios.
- `feature/*`: cambios individuales.

La carpeta `data/` contiene información operativa local y no debe subirla al repositorio.

## Google Sheets en Streamlit Community Cloud

En local, coloca la llave en `data/google_service_account.json` y define el destino en `data/config_google_sheets.json`; ambos archivos están excluidos de Git. La pestaña de conexión no se muestra en Compras.

```json
{
  "enabled": true,
  "sheet_id_or_url": "https://docs.google.com/spreadsheets/d/tu-sheet-id/edit",
  "worksheet_name": "Compras_Proveedores"
}
```

En **Compras**, cada ticket guarda fecha, proveedor y origen del pago una sola vez; sus productos se capturan en filas separadas y comparten un identificador de ticket. El proveedor se selecciona de una lista editable desde **Diccionario de productos → Diccionario de proveedores**, guardada en `data/catalogo_proveedores_compras.csv`; la lista inicial incluye Agua y Tortillería. Solo se escribe el nombre al elegir Otro. El selector de turno y el campo de Google Sheets se llaman **Colaborador**; las hojas históricas con el encabezado `empleado` cambian de nombre conservando sus datos. Tanto cantidad como costo total se registran en enteros. La unidad sugerida por el diccionario se puede cambiar, y el historial incluye un resumen por proveedor con tickets, total y productos distintos, además del análisis por periodo, proveedor y producto. El equipo predeterminado es Daniela, Judith R, Ana, Judith D, Andrés, Joice y Laura; los equipos personalizados se conservan.

La app conserva un respaldo local en `data/compras_proveedores.csv` y agrega registros a la pestaña de Google Sheets. La hoja no se usa como fuente de lectura: borrar una fila en Google Sheets no borra el respaldo local ni la quita del historial de la app. Para eliminarla también del historial, bórrala desde la tabla de **Compras registradas** y guarda los cambios. Se pueden agregar columnas propias; la sincronización las conserva vacías y escribe los campos de la app según el nombre de sus encabezados. Si se elimina o cambia el nombre de un encabezado requerido por la app, esta agregará el campo requerido al final sin borrar las demás columnas o filas.

En la tabla de **Compras registradas** puedes modificar los campos o borrar filas desde el menú de cada renglón y después pulsar **Guardar cambios**. Al borrar, la app elimina la fila de Google Sheets si existe allí; si la hoja configurada no se puede actualizar, conserva la compra local y muestra el error. Si Google Sheets no está configurado, solo se elimina el registro local. Los cambios manuales hechos directamente en Sheets no se importan a la app. Las compras históricas anteriores al identificador de ticket se cuentan individualmente en el resumen por proveedor.

En **Corte de caja**, primero confirma que registraste todas las compras del día. El gasto de caja registradora se calcula sumando las compras de esa fecha cuyo origen de pago es **Caja registradora**; las compras pagadas con **Surtido** no se descuentan. Captura en enteros la venta total, las ventas con terminal y transferencias, y el efectivo contado. La app calcula el efectivo esperado como inicio del día + venta total - terminal - transferencias - compras de caja registradora, y muestra el faltante o sobrante. Los cortes se guardan localmente y se envían a la pestaña `Cortes_Caja` del [Google Sheet de cortes](https://docs.google.com/spreadsheets/d/1Nzg0R7ZSMpi06B1gJPfwIoNlCXCd26PO8duSrnfvlU0/edit?usp=sharing), usando la cuenta de servicio de `gcp_service_account`. Comparte esa hoja con el correo `client_email` de la cuenta de servicio como Editor. Si falla la conexión, el corte queda pendiente y se puede reintentar desde la pestaña. Para eliminar un corte, selecciónalo y confirma; se elimina del CSV local y de Sheets si existía allí. Si no se puede actualizar Sheets, se conserva el corte local y se muestra el error.

## Mermas, checador y producción

La sección **Mermas** registra merma, sobrante o faltante de los productos del catálogo; la cantidad se captura como entero, la unidad aparece antes de la cantidad y **Otro** permite especificar un producto. Los registros de mermas siguen guardándose en el CSV local de la app.

**Checador de entradas** permite registrar entrada y salida por colaborador, con valores iniciales de 8:30 y 18:00. Los datos se guardan en la pestaña `Checador_Entradas` del [Google Sheet de asistencia](https://docs.google.com/spreadsheets/d/1WAaasr_NSsA-G2KYZqF11x9yoxVKQmISykfgj_5Ot3k/edit?usp=sharing); comparte este documento con la cuenta de servicio como Editor. **Producción** captura cantidades enteras o decimales para Birria, Pollo preparado, Tinga, Papa con chorizo, Cochinita pibil, Salsa verde para flauta, Salsa suiza, Salsa para enchilada, Carne para enchiladas y Agua. El historial y la pestaña `Produccion_Diaria` usan una fila por fecha y una columna por preparado; se pueden editar las cantidades o eliminar un día desde el historial, y los cambios se sincronizan con Google Sheets. Los registros históricos en formato fecha-producto se consolidan automáticamente al cargar la pestaña de Producción. Esta hoja y `Catalogo_Gramajes` están en el [Google Sheet de Producción](https://docs.google.com/spreadsheets/d/1W_KzdEWaquXj-0AV18xDzjhVw-n_i9JaDlMo1rVbTO8/edit?usp=sharing), que también debe compartirse con la cuenta de servicio como Editor. Si se agrega un preparado, se añade al catálogo de producción en la app y se crea automáticamente su columna; las fechas anteriores quedan en blanco para ese producto y su receta debe configurarse para incluirlo en los análisis. Si Sheets no está disponible, la app informa que el guardado quedó solo en el almacenamiento local, que en Streamlit Cloud puede ser temporal.

**Consumo interno** tiene registros separados de productos finales y preparados/ingredientes. Los productos finales acumulan el monto de consumo mensual por colaborador frente a su crédito de $500; los preparados ligados al inventario se agregan al consumo teórico de **Analytics > Producción vs ventas**. Los tickets de Kyte con total $0 no suman consumo por sus productos. Los datos se respaldan en `data/consumo_interno_productos_finales.csv` y `data/consumo_interno_preparados.csv`, y se sincronizan en `Consumo_Productos_Finales` y `Consumo_Preparados` del [Google Sheet de consumo interno](https://docs.google.com/spreadsheets/d/1nUO2DACkZsEGV7LokJv9b19Arvojyw6PE-y5NYMOxEQ/edit?usp=sharing).

La sección **Inventario** registra la cantidad de cada preparado al inicio y al final del día. Guarda una fila por fecha en una pestaña `Inventario` del mismo Google Sheet de Producción, permite editar cantidades o eliminar el día, y sincroniza los cambios con Google Sheets.

## Costeo de recetas y productos finales

La sección **Costeo** incluye las subpestañas **Costeo de recetas** (pollo preparado, tinga, cochinita, papa con chorizo, salsas, birria y totopos) y **Costeo de productos finales** (flautas, torta de chilaquiles, enchiladas suizas, enfrijoladas, birria/quesabirrias, aguas y bolis). Los productos finales se presentan en tablas agrupadas con desglose por componente, costo final, precio de venta, utilidad y margen; el precio del catálogo se propone como valor inicial. Los ingredientes comprados usan el costo unitario de la compra más reciente; los productos finales también pueden usar preparados previamente costeados. Cada guardado se sincroniza en `Costeo_Recetas` o `Costeo_Productos_Finales` del [Google Sheet de costeos](https://docs.google.com/spreadsheets/d/1inF7En_fasyizTKvnNlDBfa-ivSX0f0kiM8hiVjWg8Q/edit) y se conserva en `data/costeo_recetas_historial.csv` como respaldo local. Comparte el spreadsheet con `client_email` de `gcp_service_account` como Editor. Si falla la sincronización, la app muestra el error y conserva la captura local; ese respaldo puede ser temporal en Streamlit Cloud. No se realizan conversiones automáticas entre unidades.

## Analytics y producción sugerida de Kyte

Analytics y Producción sugerida leen el único archivo `.csv` de la [carpeta de exportaciones de Kyte](https://drive.google.com/drive/folders/18dQOmYOqzDQQj0kG1iusg6jdlzFL_jp2?usp=drive_link); el contenido se actualiza desde Drive cada cinco minutos. Comparte la carpeta con `pos-app-sa@laflauteriastreamlit.iam.gserviceaccount.com` como Lector y habilita Google Drive API en el proyecto de Google Cloud de la cuenta de servicio. La cuenta también debe tener permiso Editor en el spreadsheet de Producción.

El CSV debe incluir una columna de fecha y `Items Description`. La app muestra un error si no encuentra exactamente un CSV, no puede leer la carpeta, o faltan esas columnas. Interpreta líneas como `1xFlauta - Pollo` y separa los productos y componentes de combos para el análisis. El catálogo inicial solo incorpora los gramajes que se alcanzan a leer en la imagen compartida; faltantes como agua y productos sin receta se reportan y no reciben estimaciones inventadas. Completa o corrige recetas desde **Revisar o editar catálogo de gramajes**. Producción sugerida muestra la demanda estimada de los últimos siete días, el promedio diario de los últimos catorce días y la producción registrada para compararlos.

En la conciliación semanal, cada preparado también muestra las fechas y cantidades de producción mayores que cero.

Analytics incluye **Producción vs ventas**, una conciliación semanal del consumo teórico según recetas contra el consumo inferido de inventario inicial + producción - inventario final. El selector horizontal muestra los nombres **Ventas y gastos** y **Producción vs ventas**. El calendario permite elegir cualquier fecha del periodo disponible y la ajusta al lunes de esa semana, incluso cuando no hubo ventas registradas. Para que un preparado se marque completo, requiere inventario del lunes y domingo y producción registrada para cada día de la semana; los datos faltantes se señalan y no se asumen como cero.

El catálogo de gramajes compartido se puede editar al final de **Producción vs ventas**. Los demás análisis de Analytics y **Producción sugerida** usan esos mismos gramajes guardados.

El producto **Birria** vendido en el reporte consume 40 g del preparado Birria por unidad; las quesabirrias también consideran 40 g. Si se usa un catálogo de gramajes existente en Google Sheets, la receta de Birria se agrega automáticamente si aún no está registrada.

En cada preparado, la conciliación incluye las fechas y cantidades de producción mayores que cero durante la semana seleccionada.

También muestra las fechas, cantidades y unidades de compra de sus insumos principales; cuenta los días de producción y de compra, y calcula su diferencia (días producidos menos días con compra). La comparación de compras aplica a Pollo preparado (pollo), Birria (carne de res), Tinga y Cochinita pibil (carne de cerdo/puerco), y Papa con chorizo (papa y chorizo). En los demás preparados indica **No aplica**; no convierte unidades ni asume que lo comprado se consumió esa misma semana.

La carga automática de Drive prioriza el CSV con la fecha final más reciente en su nombre (por ejemplo, `Sales_20260607_20261229.csv`), no solo su fecha de modificación. Usa **Actualizar CSV de ventas desde Drive** para volver a buscarlo inmediatamente; de lo contrario, la carga cacheada puede tardar hasta cinco minutos en actualizarse.

En Streamlit Community Cloud, abre **App settings → Secrets** y configura ambas secciones. Usa los valores de una llave de cuenta de servicio nueva; no guardes la llave en el repositorio ni la compartas por chat.

```toml
[auth]
redirect_uri = "https://tu-app.streamlit.app/oauth2callback"
cookie_secret = "genera-un-secreto-aleatorio-largo"
client_id = "tu-oauth-client-id"
client_secret = "tu-oauth-client-secret"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"

[app_access]
allowed_emails = ["duena@tu-dominio.com", "cajera@tu-dominio.com"]

[gcp_service_account]
type = "service_account"
project_id = "tu-project-id"
private_key_id = "tu-private-key-id"
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "cuenta@tu-project-id.iam.gserviceaccount.com"
client_id = "tu-client-id"
token_uri = "https://oauth2.googleapis.com/token"

[google_sheets]
enabled = true
sheet_id_or_url = "https://docs.google.com/spreadsheets/d/tu-sheet-id/edit"
worksheet_name = "Compras_Proveedores"
```

Comparte la hoja con `client_email` como Editor. La cuenta de servicio escribe en Sheets; el inicio de sesión Google y `app_access.allowed_emails` limitan quién puede usar la app.

Para habilitar el inicio de sesión, crea un **OAuth client ID** de tipo **Web application** en Google Cloud y agrega `https://laflauteria-pos-app.streamlit.app/oauth2callback` como **Authorized redirect URI**. Esta URI debe coincidir exactamente con `auth.redirect_uri` en Streamlit Secrets. Solo los correos de `app_access.allowed_emails` podrán entrar; al configurar credenciales de despliegue, la app bloquea el acceso hasta que existan ambas secciones.
