#!/bin/sh
# ============================================================================
# docker-entrypoint.d/99-tls.sh — corre dentro del contenedor nginx en cada
# arranque (el entrypoint oficial ejecuta todos los scripts de este directorio
# en orden alfabético; el prefijo 99- lo deja DESPUÉS de los scripts base de
# nginx y ANTES de que arranque el proceso principal).
#
# Qué hace: si deploy/certs/ (montado en /etc/nginx/certs) no tiene
# server.crt/server.key, genera un par autofirmado con openssl para que nginx
# pueda arrancar igual. En producción se montan certificados reales
# (mkcert local, Let's Encrypt en internet, CA interna en intranet).
# ============================================================================
set -e   # cualquier fallo aborta el arranque del contenedor (fail-fast)

CERT_DIR=/etc/nginx/certs
# Solo genera si FALTA alguno de los dos archivos (nunca pisa certs reales).
if [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
    echo "[tls-init] No hay certificados en $CERT_DIR; generando autofirmado para ${DOMAIN:-localhost}"
    mkdir -p "$CERT_DIR"
    # rsa:2048 + SAN con el dominio y localhost/127.0.0.1 para que el cert
    # sirva tanto por IP VPN como por localhost en desarrollo.
    openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
        -keyout "$CERT_DIR/server.key" -out "$CERT_DIR/server.crt" \
        -subj "/CN=${DOMAIN:-localhost}" \
        -addext "subjectAltName=DNS:${DOMAIN:-localhost},DNS:localhost,IP:127.0.0.1"
fi
