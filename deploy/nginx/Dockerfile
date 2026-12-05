FROM node:22-alpine AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ARG VITE_API_BASE=/api/v1
ARG VITE_CDN_BASE_URL=/
ARG VITE_IDP_AUTHORIZE_URL=
ARG VITE_IDP_CLIENT_ID=
ARG VITE_IDP_REDIRECT_URI=
ENV VITE_API_BASE=$VITE_API_BASE VITE_CDN_BASE_URL=$VITE_CDN_BASE_URL \
    VITE_IDP_AUTHORIZE_URL=$VITE_IDP_AUTHORIZE_URL \
    VITE_IDP_CLIENT_ID=$VITE_IDP_CLIENT_ID \
    VITE_IDP_REDIRECT_URI=$VITE_IDP_REDIRECT_URI
RUN npm run build

FROM nginx:alpine
RUN apk add --no-cache openssl
# nginx.conf es plantilla: el entrypoint oficial la envsubst-a a
# /etc/nginx/conf.d/default.conf usando las variables de entorno del contenedor
# (p.ej. HTTPS_PORT). Nunca contiene ${VAR} sin definir en runtime.
COPY deploy/nginx/nginx.conf /etc/nginx/templates/default.conf.template
COPY deploy/nginx/docker-entrypoint.sh /docker-entrypoint.d/99-tls.sh
RUN chmod +x /docker-entrypoint.d/99-tls.sh
COPY --from=frontend-build /build/dist /usr/share/nginx/html
EXPOSE 80 443
