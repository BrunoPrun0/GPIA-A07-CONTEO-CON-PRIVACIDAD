@echo off
REM Inicia la plataforma local de conteo en http://localhost:8000
REM Busca un Python con las dependencias: .venv propio, luego el de pruebasYOLO (uno o dos niveles arriba),
REM y si no hay ninguno usa el "python" del sistema. Se puede forzar con la variable UCN_PYTHON.
cd /d "%~dp0"
set "PY=%UCN_PYTHON%"
if not defined PY if exist "%~dp0.venv\Scripts\python.exe" "%~dp0.venv\Scripts\python.exe" -c "import flask" 2>nul && set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY if exist "%~dp0..\pruebasYOLO\.venv\Scripts\python.exe" set "PY=%~dp0..\pruebasYOLO\.venv\Scripts\python.exe"
if not defined PY if exist "%~dp0..\..\pruebasYOLO\.venv\Scripts\python.exe" set "PY=%~dp0..\..\pruebasYOLO\.venv\Scripts\python.exe"
if not defined PY set "PY=python"
echo Usando: %PY%
REM abre el navegador unos segundos después, cuando el modelo ya cargó
start "" /min cmd /c "timeout /t 10 >nul & start http://localhost:8000"
"%PY%" plataforma\servidor.py
pause
