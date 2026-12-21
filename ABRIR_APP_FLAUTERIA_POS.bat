@echo off
setlocal EnableExtensions
title La Flauteria - POS Caja Operacion

cd /d "%~dp0"

set LOG=diagnostico_flauteria.txt
set VENV_DIR=venv
set PYTHON_CMD=

echo ============================================================ > "%LOG%"
echo LA FLAUTERIA - POS FIXES LOGO V9 >> "%LOG%"
echo Fecha: %DATE% %TIME% >> "%LOG%"
echo Carpeta: %CD% >> "%LOG%"
echo ============================================================ >> "%LOG%"

echo ============================================================
echo              LA FLAUTERIA - POS FIXES LOGO V9
echo ============================================================
echo.

python --version >> "%LOG%" 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=python
    goto found_python
)

py --version >> "%LOG%" 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=py
    goto found_python
)

echo No encontre Python en esta computadora.
echo Instala Python desde https://www.python.org/downloads/
echo Marca la casilla "Add Python to PATH".
pause
exit /b 1

:found_python
echo Python encontrado.
%PYTHON_CMD% --version
echo Python encontrado: %PYTHON_CMD% >> "%LOG%"

if not exist "%VENV_DIR%\Scripts\python.exe" (
    echo Creando entorno privado de la app...
    %PYTHON_CMD% -m venv "%VENV_DIR%" >> "%LOG%" 2>&1
    if errorlevel 1 (
        echo ERROR: No pude crear el entorno.
        echo Revisa diagnostico_flauteria.txt
        pause
        exit /b 1
    )
)

echo Revisando librerias...
"%VENV_DIR%\Scripts\python.exe" -c "import streamlit, pandas, gspread, google.oauth2" >> "%LOG%" 2>&1
if errorlevel 1 (
    echo Instalando Streamlit y Pandas...
    echo Esto requiere internet solo la primera vez.
    "%VENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip >> "%LOG%" 2>&1
    "%VENV_DIR%\Scripts\python.exe" -m pip install -r requirements.txt >> "%LOG%" 2>&1

    "%VENV_DIR%\Scripts\python.exe" -c "import streamlit, pandas, gspread, google.oauth2" >> "%LOG%" 2>&1
    if errorlevel 1 (
        echo ERROR: No pude instalar Streamlit o Pandas.
        echo Revisa tu internet y mandame diagnostico_flauteria.txt
        pause
        exit /b 1
    )
)

echo.
echo Liberando puerto 8501 si estaba ocupado...
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8501" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%p >nul 2>&1
)
echo Iniciando POS...
echo Espera. No cierres esta ventana.
echo.

start "Servidor La Flauteria POS" /min cmd /c ""%VENV_DIR%\Scripts\python.exe" -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true >> "%LOG%" 2>&1"

echo Esperando a que la app este lista...
set READY=0

for /l %%i in (1,1,30) do (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:8501' -UseBasicParsing -TimeoutSec 2; exit 0 } catch { exit 1 }" >nul 2>&1
    if not errorlevel 1 (
        set READY=1
        goto server_ready
    )
    echo Intento %%i de 30...
    timeout /t 2 >nul
)

:server_ready
if "%READY%"=="1" (
    echo.
    echo App lista. Abriendo navegador...
    start "" "http://localhost:8501"
    echo.
    echo Para celular:
    echo Busca la Network URL en diagnostico_flauteria.txt o en la ventana del servidor.
    echo Debe verse como http://192.168.x.x:8501
    echo.
    echo NO CIERRES ESTA VENTANA.
    pause
    exit /b 0
) else (
    echo ERROR: Streamlit no arranco en el puerto 8501.
    echo Manda diagnostico_flauteria.txt.
    type "%LOG%"
    pause
    exit /b 1
)
