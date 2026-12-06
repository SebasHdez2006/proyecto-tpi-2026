@echo off
rem ============================================================
rem TPI115 - Arrancador del servidor (doble clic)
rem Lanza launcher/app.py (GUI tkinter, solo stdlib).
rem Para arranque desatendido usar la tarea programada que crea
rem scripts\windows\Instalar-Tareas.bat (python app.py --auto).
rem ============================================================
cd /d "%~dp0"
rem Verifica que `python` exista en el PATH antes de intentarlo.
where python >nul 2>nul
if errorlevel 1 (
    echo Python no esta en el PATH. Instalalo o ejecuta: py -3 app.py
    pause
    exit /b 1
)
rem Sin argumentos -> abre la GUI. --auto/--watchdog los usa la tarea.
python app.py
rem Si app.py sale con error, deja la ventana abierta para leer el log.
if errorlevel 1 pause
