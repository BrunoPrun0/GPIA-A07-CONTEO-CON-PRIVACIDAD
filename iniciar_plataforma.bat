@echo off
REM Inicia la plataforma local de conteo en http://localhost:8000 con doble clic.
REM La primera vez crea .venv e instala las librerias (necesita Python 3.13 e internet).
REM Usa el primer Python que tenga las versiones de plataforma\requirements.txt.
REM UCN_PYTHON fuerza un Python; UCN_SIN_NAVEGADOR=1 no abre el navegador.
setlocal
title Conteo de personas UCN
cd /d "%~dp0"
if exist "plataforma\servidor.py" goto buscar
echo No encuentro la plataforma. Si abriste esto desde un .zip, extrae primero toda la carpeta.
goto error

:buscar
set "PY=%UCN_PYTHON%"
if defined PY goto iniciar
for %%P in (".venv" "..\pruebasYOLO\.venv" "..\..\pruebasYOLO\.venv") do call :probar "%%~P\Scripts\python.exe"
if defined PY goto iniciar

echo.
echo  Primera vez en este equipo: se instalaran las librerias.
echo  Necesita internet y puede tardar varios minutos. No cierres esta ventana.
echo.
set "BASE="
py -3.13 -c "" >nul 2>nul && set "BASE=py -3.13"
if not defined BASE python -c "import sys; sys.exit(sys.version_info[:2] != (3, 13))" >nul 2>nul && set "BASE=python"
if defined BASE goto instalar
echo Falta Python 3.13. Instalalo desde https://www.python.org/downloads/ y vuelve a abrir este archivo.
goto error

:instalar
if not exist ".venv\Scripts\python.exe" %BASE% -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fallo
".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info[:2] != (3, 13))" 2>nul
if not errorlevel 1 goto librerias
echo La carpeta .venv no sirve para este programa. Borrala y vuelve a abrir este archivo.
goto error
:librerias
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r plataforma\requirements.txt
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" plataforma\verificar_entorno.py
if errorlevel 1 goto fallo
set "PY=.venv\Scripts\python.exe"
echo.
echo  Instalacion lista. Las proximas veces abrira directo.

:iniciar
echo.
echo  Iniciando la plataforma. El navegador se abrira solo cuando este lista.
echo  Deja esta ventana abierta mientras la uses; para salir, cierrala.
echo.
if not defined UCN_SIN_NAVEGADOR start "" /min powershell -NoProfile -Command "for($i=0; $i -lt 180; $i++){ try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:8000/ | Out-Null; Start-Process http://localhost:8000; break } catch { Start-Sleep 1 } }"
"%PY%" plataforma\servidor.py
if errorlevel 1 goto error
exit /b 0

:probar
if defined PY exit /b 0
if not exist "%~1" exit /b 0
"%~1" plataforma\verificar_entorno.py >nul 2>nul
if not errorlevel 1 set "PY=%~1"
exit /b 0

:fallo
echo.
echo No se pudo completar la instalacion. Revisa internet y el espacio en disco, y vuelve a abrir este archivo.
:error
echo.
pause
exit /b 1
