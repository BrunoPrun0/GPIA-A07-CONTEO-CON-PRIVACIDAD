@echo off
REM Inicia la plataforma local de conteo en http://localhost:8000
REM Usa el entorno de pruebasYOLO (el .venv de este proyecto apunta a otro usuario y no funciona).
cd /d "%~dp0"
REM abre el navegador unos segundos después, cuando el modelo ya cargó
start "" /min cmd /c "timeout /t 10 >nul & start http://localhost:8000"
"%~dp0..\pruebasYOLO\.venv\Scripts\python.exe" plataforma\servidor.py
pause
