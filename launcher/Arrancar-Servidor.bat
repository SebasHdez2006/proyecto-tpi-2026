@echo off
rem TPI115 - Arrancador del servidor (doble clic)
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo Python no esta en el PATH. Instalalo o ejecuta: py -3 app.py
    pause
    exit /b 1
)
python app.py
if errorlevel 1 pause
