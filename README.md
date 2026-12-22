# pos_app
Develop a POS app for La Flautería.
# POS La Flautería

Aplicación POS y control de compras de La Flautería, desarrollada con Streamlit.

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
