@echo off
rem ============================================================
rem TPI115 - Monitor (doble clic)
rem Lanza el panel monitor/ via `ops monitor`: contenedor efimero
rem en la red backend -> http://localhost:8090 (se abre el navegador).
rem Requiere el stack arriba (ops up) y Python en el PATH.
rem Para detenerlo:  docker stop tpi115-monitor
rem ============================================================
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo Python no esta en el PATH. Instalalo o ejecuta: py -3 ..\ops.py monitor
    pause
    exit /b 1
)
python "%~dp0..\ops.py" monitor %*
if errorlevel 1 pause
