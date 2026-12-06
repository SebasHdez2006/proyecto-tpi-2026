# deploy/ — Despliegue con Docker Compose

Un solo `docker-compose.yml` + overrides por entorno (`.intranet.yml`,
`.internet.yml`, `.dev.yml`). La diferencia internet/intranet vive **solo**
en variables de entorno — nunca en el código.

## Los DOS archivos `.env` (no confundirlos)

| Archivo | Quién lo lee | Para qué |
|---|---|---|
| `deploy/.env` | **docker compose** (interpolación `${VAR}`) | Puertos publicados (`HTTP_PORT`, `HTTPS_PORT`), `DOMAIN` del nginx y build args `VITE_*` del frontend. Plantilla: `deploy/.env.example` |
| `deploy/env/.env` | **Los contenedores** (`env_file`) | Configuración de la app: `APP_ENV_MODE`, `APP_ENTORNO`, `INTEGRACION_MODO`, `DATABASE_URL`, `REDIS_URL`, `AUTH_*`, `IDENTIDAD_API_URL`, timeouts de integración, aranceles. Plantillas: `deploy/env/.env.intranet` / `.env.internet` |

> El nombre `env/` es histórico: es el directorio de **environment files de
> los contenedores**, no un entorno "dev". El `deploy/.env` de la raíz de
> compose es el que controla puertos y dominio.

## Levantar

```sh
cd deploy
cp env/.env.intranet env/.env        # config de contenedores (o .env.internet)
# deploy/.env ya existe con puertos/DOMAIN del grupo; ajustar si hace falta
docker compose up -d --build
```

Overrides:

```sh
# Acceso local en el propio servidor (sin VPN)
docker compose -f docker-compose.yml -f docker-compose.intranet.yml up -d

# Modo dev: expone app1 en :8001, Postgres :55432, Redis :57379 (para seed/tests)
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# IdP Keycloak local de pruebas (login OIDC real sin esperar al campus)
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
```

## Piezas

- `nginx/` — imagen frontal: nginx + frontend compilado + `nginx.conf`
  (plantilla envsubst) + `docker-entrypoint.sh` (genera cert autofirmado si
  no hay `certs/server.crt|key`).
- `certs/` — certificados TLS. `mkcert-rootCA.pem` sí se versiona (los
  compañeros la instalan); `server.crt`/`server.key` son gitignored.
- `env/` — `env_file` de los contenedores (`.env` activo gitignored,
  `.env.example`/`.env.intranet`/`.env.internet` versionados).

Detalle completo: `docs/manuales/despliegue.md` y `docs/procedimientos/`.
