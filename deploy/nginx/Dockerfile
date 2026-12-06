# ============================================================================
# Dockerfile — imagen frontal: compila el frontend React+Vite y lo sirve con
# nginx junto con la configuración de balanceo (nginx.conf como plantilla).
#
# Multi-stage:
#   Stage 1 (frontend-build): node:22-alpine compila frontend/ -> dist/
#   Stage 2 (nginx:alpine):    sirve dist/ + proxy /api/ + TLS
#
# Las variables VITE_* se hornean en el bundle en tiempo de build (el
# navegador no puede leer env vars del servidor). Por eso los ARGs llegan
# desde docker-compose.yml -> build.args -> deploy/.env.
# ============================================================================

# --- Stage 1: build del frontend -------------------------------------------
FROM node:22-alpine AS frontend-build
WORKDIR /build
# package*.json primero para aprovechar la caché de capas de Docker:
# `npm ci` solo se repite si cambian las dependencias, no en cada build.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# ARG/ENV VITE_*: Vite solo incrusta las variables que empiezan por VITE_
# en el bundle del cliente. Vacío = la app usa sus defaults (login STUB).
ARG VITE_API_BASE=/api/v1
ARG VITE_CDN_BASE_URL=/
ARG VITE_IDP_AUTHORIZE_URL=
ARG VITE_IDP_CLIENT_ID=
ARG VITE_IDP_REDIRECT_URI=
# Tope de foto que valida el frontend (espejo de FOTO_MAX_MB del backend;
# si difieren, el servidor sigue siendo la autoridad — esto es solo UX).
ARG VITE_FOTO_MAX_MB=5
ENV VITE_API_BASE=$VITE_API_BASE VITE_CDN_BASE_URL=$VITE_CDN_BASE_URL \
    VITE_IDP_AUTHORIZE_URL=$VITE_IDP_AUTHORIZE_URL \
    VITE_IDP_CLIENT_ID=$VITE_IDP_CLIENT_ID \
    VITE_IDP_REDIRECT_URI=$VITE_IDP_REDIRECT_URI \
    VITE_FOTO_MAX_MB=$VITE_FOTO_MAX_MB
# vite build -> genera dist/ con index.html + assets hasheados + sw.js (PWA).
RUN npm run build

# --- Stage 2: nginx + estáticos ---------------------------------------------
FROM nginx:alpine
# openssl lo usa docker-entrypoint.d/99-tls.sh para generar el cert
# autofirmado si deploy/certs/ no tiene server.crt|key.
RUN apk add --no-cache openssl
# nginx.conf es plantilla: el entrypoint oficial de la imagen nginx
# (docker-entrypoint.d) la envsubst-a a /etc/nginx/conf.d/default.conf
# usando las variables de entorno del contenedor (p.ej. HTTPS_PORT).
# Nunca debe contener ${VAR} que no exista en runtime.
COPY deploy/nginx/nginx.conf /etc/nginx/templates/default.conf.template
# Script propio que corre ANTES del envsubst (prefijo 99- lo ordena después
# de los scripts por defecto 10-): genera los certificados TLS si faltan.
COPY deploy/nginx/docker-entrypoint.sh /docker-entrypoint.d/99-tls.sh
RUN chmod +x /docker-entrypoint.d/99-tls.sh
# Estáticos compilados del stage 1 -> raíz web de nginx.
COPY --from=frontend-build /build/dist /usr/share/nginx/html
EXPOSE 80 443
