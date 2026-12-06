@echo off
rem TPI115 - Registra las tareas programadas de Windows (proc. 20):
rem   TPI115-Arranque : al iniciar sesion, levanta el stack con la configuracion
rem                     guardada del launcher y se queda como watchdog.
rem   TPI115-Respaldo : respaldo diario (02:00) con rotacion de 14.
rem Uso:  Instalar-Tareas.bat            instala o actualiza
rem       Instalar-Tareas.bat /quitar    elimina ambas tareas
setlocal
set "REPO=%~dp0..\.."
pushd "%REPO%" & set "REPO=%CD%" & popd

if /i "%~1"=="/quitar" (
    schtasks /Delete /TN "TPI115-Arranque" /F
    schtasks /Delete /TN "TPI115-Respaldo" /F
    exit /b 0
)

where pythonw >nul 2>nul
if errorlevel 1 (
    echo pythonw no esta en el PATH. Instala Python 3.10+ marcando "Add to PATH".
    pause
    exit /b 1
)
if not exist "%REPO%\launcher\config.json" (
    echo Falta launcher\config.json: abre el launcher una vez y pulsa INICIAR TODO.
    pause
    exit /b 1
)

schtasks /Create /F /TN "TPI115-Arranque" /SC ONLOGON /DELAY 0001:00 ^
    /TR "pythonw \"%REPO%\launcher\app.py\" --auto --watchdog"
schtasks /Create /F /TN "TPI115-Respaldo" /SC DAILY /ST 02:00 ^
    /TR "pythonw \"%REPO%\scripts\ops.py\" backup --conservar 14"
echo.
echo Tareas registradas. Registro del arranque: launcher\auto.log
echo Recuerda activar en Docker Desktop: Settings ^> General ^> "Start Docker Desktop when you sign in".
pause
