@echo off
REM ============================================================
REM  Instalar-Certificado-App.bat
REM  Instala la CA raiz mkcert del proyecto en el almacen de
REM  confianza del usuario actual (CurrentUser\Root).
REM
REM  Para que sirve:
REM    - Quita la advertencia "No es seguro" al entrar por la URL
REM      directa https://10.77.2.10:9443 (cert mkcert).
REM    - NO hace falta para la URL oficial
REM      https://registro.campus.dpdns.org:8443 (cert Let's Encrypt
REM      del proxy del ecosistema, ya es de confianza publica).
REM    - NO instala la CA del IdP Campus. Si el login muestra un error TLS,
REM      instalar deploy\certs\campus-ca.crt en el navegador/almacen de
REM      confianza siguiendo docs\procedimientos\14-*.md.
REM
REM  Que hace:
REM    1. Localiza deploy\certs\mkcert-rootCA.pem (CA local de mkcert,
REM       commiteada en el repo - no es un secreto).
REM    2. La instala en CurrentUser\Root con certutil.
REM    3. Windows muestra un aviso de seguridad: elegir "Si".
REM
REM  Uso: doble clic, o desde cmd. No requiere administrador
REM  (se instala solo para el usuario actual).
REM ============================================================
setlocal

set "ROOT=%~dp0..\.."
set "CA=%ROOT%\deploy\certs\mkcert-rootCA.pem"

if not exist "%CA%" (
    echo [ERROR] No se encontro la CA: %CA%
    echo         Ejecuta este script desde una copia del repo del proyecto.
    pause
    exit /b 1
)

echo Instalando la CA raiz mkcert de la app en el almacen de confianza...
echo.
echo   Origen : %CA%
echo   Destino: Cert:\CurrentUser\Root  (solo tu usuario)
echo.
echo Windows pedira confirmacion ("Desea instalar este certificado?"):
echo elige  SI  para continuar.
echo.

certutil -user -addstore -f Root "%CA%"
if errorlevel 1 (
    echo.
    echo [ERROR] certutil fallo. Revisa que el archivo exista y sea legible.
    pause
    exit /b 1
)

echo.
echo Listo. Verificacion:
echo   curl -s https://10.77.2.10:9443/api/v1/health   (sin -k debe responder)
echo   o en el navegador: https://10.77.2.10:9443 ya no debe avisar.
pause
endlocal
