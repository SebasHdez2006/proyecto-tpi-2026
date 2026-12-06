@echo off
rem TPI115 - Registra las tareas programadas de Windows (proc. 20):
rem   TPI115-Arranque : al iniciar sesion, levanta el stack con la configuracion
rem                     guardada del launcher y se queda como watchdog.
rem   TPI115-Respaldo : respaldo diario (02:00) con rotacion de 14.
rem Uso:  Instalar-Tareas.bat            instala o actualiza
rem       Instalar-Tareas.bat /quitar    elimina ambas tareas
setlocal
rem REPO = raiz del proyecto (dos niveles arriba de este .bat)
for %%I in ("%~dp0..\..") do set "REPO=%%~fI"

rem --- /quitar: elimina ambas tareas y sale ---
if /i "%~1"=="/quitar" (
    schtasks /Delete /TN "TPI115-Arranque" /F
    schtasks /Delete /TN "TPI115-Respaldo" /F
    exit /b 0
)

rem pythonw (sin consola) es el interprete de las tareas; debe estar en PATH.
where pythonw >nul 2>nul
if errorlevel 1 (
    echo pythonw no esta en el PATH. Instala Python 3.10+ marcando "Add to PATH".
    pause
    exit /b 1
)
rem El arranque automatico necesita la config del launcher (puertos/modos).
if not exist "%REPO%\launcher\config.json" (
    echo Falta launcher\config.json: abre el launcher una vez y pulsa INICIAR TODO.
    pause
    exit /b 1
)

rem Tarea 1: al iniciar sesion, espera 1 min y arranca el stack + watchdog
rem (app.py --auto --watchdog levanta con la ultima config y vigila /health).
schtasks /Create /F /TN "TPI115-Arranque" /SC ONLOGON /DELAY 0001:00 ^
    /TR "pythonw \"%REPO%\launcher\app.py\" --auto --watchdog"
rem Tarea 2: respaldo diario a las 02:00 conservando los ultimos 14.
schtasks /Create /F /TN "TPI115-Respaldo" /SC DAILY /ST 02:00 ^
    /TR "pythonw \"%REPO%\scripts\ops.py\" backup --conservar 14"
echo.
echo Tareas registradas. Registro del arranque: launcher\auto.log
echo Recuerda activar en Docker Desktop: Settings ^> General ^> "Start Docker Desktop when you sign in".
pause
