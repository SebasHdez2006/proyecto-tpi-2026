# Proyecto TPI115 2026 — Aplicación web

Aplicación web según la guía TPI115: **PWA instalable**, **3 nodos de
aplicación** detrás de un balanceador con TLS, **sesiones centralizadas en
Redis**, **PostgreSQL centralizado** y **un solo código con dos despliegues**
(internet / intranet, cambiando solo la configuración).

> **Corte operativo 12-dic-2026:** la guía consolidada del despliegue, las
> integraciones REAL/STUB, la prueba reciente de Colecturía y el guion de
> defensa están en [`docs/ESTADO-ACTUAL.md`](docs/ESTADO-ACTUAL.md).

## Stack

| Capa | Tecnología |
|---|---|
| Frontend | React + Vite + vite-plugin-pwa + Bootstrap |
| Backend | Python + FastAPI (`/api/v1`, OpenAPI en `/api/docs`) |
| Frontal | Nginx (TLS, round-robin → app1/app2/app3, estáticos PWA) |
| Sesiones | Redis |
| Datos | PostgreSQL + SQLAlchemy + Alembic |
| Identidad | OIDC — issuer configurable (externo / Keycloak intranet) |

## Levantar la PoC (local)

Camino corto — un solo comando para todo (detalle en
[`docs/procedimientos/20-automatizacion-operativa.md`](docs/procedimientos/20-automatizacion-operativa.md)):

```sh
python scripts/ops.py init --plantilla example  # .env STUB + secretos locales
python scripts/ops.py up --build --dev          # levanta y espera a /health
python scripts/ops.py migrate
python scripts/ops.py seed --si         # datos de prueba
python scripts/ops.py test              # build + vitest + contraste + pytest + smoke
python scripts/ops.py --help            # backup, restore, health, logs, readiness, integracion…
```

Equivalente manual:

```sh
cp deploy/env/.env.intranet deploy/env/.env    # o .env.internet
docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.intranet.yml up -d --build
```

Abrir `https://localhost` (aceptar el cert autofirmado o generar uno con
mkcert — ver `deploy/certs/README.md`).

Verificar:

```sh
curl -k https://localhost/api/v1/info      # repetir: node_id rota app1/app2/app3
curl -k https://localhost/api/v1/health    # redis + postgres
```

Migraciones:

```sh
docker compose -f deploy/docker-compose.yml exec app1 alembic upgrade head
```

## Cambio de entorno

El mismo código cambia de despliegue copiando el `.env` correspondiente y el
override de compose. Nada en el código fuente depende del entorno.

| Variable | Qué controla |
|---|---|
| `APP_ENV_MODE` | `INTRANET` ↔ `INTERNET` (cookies `Secure`, verificación TLS saliente) |
| `APP_ENTORNO` | `DESARROLLO`/`PRUEBAS` ↔ `PRODUCCION` (en prod se apaga el STUB) |
| `INTEGRACION_MODO` | `STUB` ↔ `REAL` (APIs externas simuladas o reales) |
| `AUTH_*` / `IDENTIDAD_API_URL` | Issuer, JWKS, client_id/secret y redirect del IdP OIDC |
| `DATABASE_URL` / `REDIS_URL` | Servidores de datos |
| `CORS_ALLOWED_ORIGINS` | Orígenes permitidos (otros equipos) |

## Desarrollo local sin Docker

```sh
# backend (requiere Redis y Postgres accesibles; ver env vars)
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload

# frontend
cd frontend && npm install && npm run dev
```

## Arranque del servidor — launcher

`launcher/` es una GUI de escritorio (tkinter, **sin dependencias**) que
hace el encendido completo del sistema con un botón — automatiza el
procedimiento 17:

```sh
python launcher/app.py        # o doble clic en launcher/Arrancar-Servidor.bat
```

- **Modo INTERNET** (activo desde dic-2026 en `PRUEBAS`): el stack corre
  tras el proxy del ecosistema — URL oficial
  `https://registro.campus.dpdns.org:8443` (cert wildcard Let's Encrypt
  válido). El login vigente usa el IdP OIDC Campus; las cuatro cuentas
  activas del grupo 1/3 están vinculadas en la BD por `issuer + sub`, una por
  rol ADMINISTRADOR, DOCENTE, ENCARGADO y ESTUDIANTE. El Keycloak local
  (`:8081`, realm `tpi115`) queda como respaldo INTRANET. La ruta oficial
  solo es accesible desde la VPN; no es exposición pública a internet.
  Colecturía y Catálogos están habilitados en REAL; Biblioteca permanece en
  STUB hasta que Grupo 4 confirme disponibilidad e identificadores vigentes.
- Campus no ofrece logout global: al cerrar sesión se revoca la sesión local,
  se limpian las cookies y el siguiente intento con otra cuenta fuerza el
  formulario del IdP mediante `prompt=login`. El navegador del equipo de
  prueba debe confiar en `deploy/certs/campus-ca.crt`; la CA mkcert del
  acceso directo a la app es independiente.
- **Modo INTRANET**: respaldo — verifica Docker → conecta la VPN (vpncmd)
  → detecta la IP `10.77.2.x` real → reescribe los `.env` afectados con
  backup `.bak` → `compose up -d --profile idp` (`--build` solo si cambian
  los `VITE_*`) → health checks con reintentos. Botones extra: **Detectar
  IP**, **Regenerar cert** (mkcert) y **Actualizar Keycloak** (redirect
  URIs por Admin API) para cuando la IP VPN cambia.

- Pestañas **Operación** (estado, logs, migrar, respaldo/restauración,
  pruebas, watchdog) e **Integración** (readiness para REAL, conformidad de
  contrato, ensayo con mock): los mismos comandos de `scripts/ops.py`.
- `python launcher/app.py --auto --watchdog`: arranque desatendido para el
  Programador de tareas (`scripts/windows/Instalar-Tareas.bat`).

Los campos se guardan en `launcher/config.json` (gitignored).

## CI

`.github/workflows/ci.yml` corre en cada push/PR: build + vitest + contraste +
regresión UI (Playwright), `pytest tests/api`, y el stack completo en Compose
(migraciones, seed, `pytest tests/unit`, APIs ofrecidas, smoke, backup).

## Monitor CRUD

`monitor/` es un panel web **local** (FastAPI + SPA en `http://localhost:8090`)
para gestionar cuentas y objetos de la base de datos sin pasar por la app:
CRUD por tabla, sync de usuarios OIDC del IdP, alta manual de cuentas,
generador de sesiones para las pruebas k6 y la **vista ◔ Consumo** (quién
consume la API, por IP/ruta/nodo — tabla `consumo_api`). Requiere la
credencial del usuario **migrador** — nunca se expone. Guía completa:
[`docs/procedimientos/16-monitor-crud.md`](docs/procedimientos/16-monitor-crud.md).

Con el stack Docker arriba, la vía recomendada es un comando (también hay
botón en el launcher y `scripts/windows/Monitor.bat`):

```sh
python scripts/ops.py monitor     # contenedor efímero en la red del stack → :8090
# o manual:
pip install -r monitor/requirements.txt
MONITOR_DATABASE_URL=postgresql://tpi115:<clave>@localhost:55432/tpi115 \
REDIS_URL=redis://localhost:57379/0 \
python monitor/app.py
```

## Despliegue en el servidor VPN del grupo (HUB_GRUPO2)

La app se sirve desde el equipo del coordinador conectado a la VPN
SoftEther (`vpn-ues.vpnazure.net:443`, hub `HUB_GRUPO2`). El servidor usa
IP **fija** `10.77.2.10` dentro del rango reservado `10.77.2.2–99`; los
clientes reciben DHCP en `10.77.2.100–253` — plan del grupo en
[`docs/vpn/PLAN-IP-FIJAS-GRUPO2.md`](docs/vpn/PLAN-IP-FIJAS-GRUPO2.md)
(`10.77.2.10`). Requisitos en el equipo: Docker Desktop
en ejecución y el adaptador VPN conectado.

```sh
cd deploy
docker compose up -d --build
```

- `deploy/.env` (raíz de compose) define `HTTP_PORT=8080`, `HTTPS_PORT=9443`
  y `DOMAIN`. **No confundir** con `env/.env`, que es el `env_file` de los
  contenedores. Sin `deploy/.env`, compose usa `HTTPS_PORT=443` por defecto
  y choca con `vpnserver_x64` local.
- nginx publica `8080→80` (redirect 301) y `9443→443` (TLS). El 443 del host
  está ocupado por el servidor SoftEther local del equipo.
- `nginx.conf` es plantilla: `${HTTPS_PORT}` se sustituye por envsubst al
  arrancar el contenedor (ver `deploy/nginx/Dockerfile`).
- La app corre en modo `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS`
  (dic-2026): **URL oficial** `https://registro.campus.dpdns.org:8443`
  vía el proxy reverso del ecosistema (`10.77.0.3` → `10.77.2.10:9443`,
  cert wildcard Let's Encrypt válido, modo INTERNET+PRUEBAS). Fallback
  directo por IP: `https://10.77.2.10:9443` (cert interno autofirmado →
  aceptar la advertencia una vez). Sigue requiriendo VPN: todo es red
  privada `10.77.0.0/16`.
- Datos: Postgres y Redis persisten en volúmenes `deploy_postgres-data` y
  `deploy_redis-data`; `database/stubs/stubs_map.json` se monta en vivo en las
  apps (los escenarios STUB se regeneran con el seed sin rebuild).

Verificación:

```sh
curl -k https://localhost:9443/api/v1/info     # rota app1/app2/app3
curl -k https://localhost:9443/api/v1/health   # redis + postgres
curl -s -o /dev/null -w '%{redirect_url}' http://localhost:8080/   # -> :9443
```

## Migraciones

La cadena Alembic versionada está en `backend/alembic/` — la revisión
`0001_esquema_v2` ejecuta el DDL canónico `database/schema/schema_v2.sql`
incrustado (autocontenida para la imagen Docker) y `0002_consumo_api` añade
la tabla de consumo. El DDL sigue siendo la fuente de verdad para cambios
manuales; el seed genera los datos de prueba (`APP_ENTORNO=PRUEBAS`).

```sh
docker compose -f deploy/docker-compose.yml exec app1 alembic upgrade head
# SQL sin conectar (revisión del DDL generado):
cd backend && alembic upgrade head --sql
```

## Estructura

```
backend/    FastAPI — api/v1 (info, sesion, titulares, documentos, admin, ofrecidas, health), core/config+deps+errors, db, models, services, alembic/
frontend/   React+Vite PWA — App.jsx, api.js, vistas/, components/, i18n/, lib/, styles/
deploy/     nginx (plantilla envsubst), Dockerfile multi-stage, docker-compose + overrides, envs, certs
monitor/    Panel CRUD standalone (:8090) — cuentas/objetos, sync OIDC, tokens k6,
            vista Consumo de la API (proc.16)
launcher/   GUI de arranque del servidor — modos intranet/internet, botón "Iniciar todo" (proc.17)
database/   schema/schema_v2.sql (DDL idempotente), seed/ (seed_data_v2.py + requirements),
            stubs/stubs_map.json (montado en contenedores), secrets/ (gitignored)
docs/       README.md (índice) + tecnico/ (referencia: arquitectura, api, seguridad,
            variables-entorno, inventario, modelo-amenazas, infraestructura-red,
            observabilidad, licencias, adr/) + manuales/ (usuario, conexiones,
            despliegue, riesgos, faq, demo/, integración con sistemas externos,
            api-keys de servicio, APIs ofrecidas) + procedimientos/ (runbooks 01-20)
            + pruebas/ (por rol) + politicas/ + diagrams/ + vpn/ + curso/
tests/      unit/ (pytest datos ST-11..17), api/ (pytest routers FastAPI), e2e/ (smoke E2E),
            load/ (k6), ui/ (Playwright+axe)
scripts/oidc/  Aprovisionamiento y pruebas del IdP Keycloak local
legacy/     versión anterior del proyecto (referencia)
```

## Documentos

- **Índice de toda la documentación**: [`docs/README.md`](docs/README.md)
- Guía del curso: `2026_Guía del proyecto_ desarrollo de una aplicación web.md`
- Convenciones: [`docs/convenciones.md`](docs/convenciones.md) — normas y simbología
- **Stack explicado**: [`docs/tecnico/tecnologias.md`](docs/tecnico/tecnologias.md)
- Arquitectura real: [`docs/tecnico/arquitectura.md`](docs/tecnico/arquitectura.md)
- **Diagramas del sistema**: [`docs/diagrams/`](docs/diagrams/README.md) (C4, UML, DER en Mermaid)
- **ADRs**: [`docs/tecnico/adr/`](docs/tecnico/adr/README.md) — decisiones de arquitectura
- **Changelog**: [`CHANGELOG.md`](CHANGELOG.md) · **Contribuir**: [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Fase 0: [`docs/curso/fase0/`](docs/curso/fase0/) — selección tecnológica, herramientas, arquitectura, PoC
- Etapas 1–5: [`docs/curso/etapas/`](docs/curso/etapas/) — informes del curso
- VPN UES: [`docs/vpn/`](docs/vpn/) — requisitos, guía de prueba, ecosistema campus y despliegue realizado
