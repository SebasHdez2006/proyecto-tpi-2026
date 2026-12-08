# Procedimiento 15 — DevOps: montar el entorno de desarrollo local

> Caso: clonaste el repo (o cambiaste de máquina) y quieres tener el
> sistema corriendo + poder desarrollar y probar. Este manual te deja el
> entorno completo en ~20 min la primera vez.
>
> Para solo **usar** la app desplegada en la VPN (sin desarrollar) no
> necesitas esto — ver [`12-acceso-app.md`](12-acceso-app.md) y
> [`08-nuevo-integrante.md`](08-nuevo-integrante.md).

## 0. Requisitos previos

| Herramienta | Versión | Para qué | Verificar |
|---|---|---|---|
| Git | cualquiera reciente | clone/push del repo | `git --version` |
| Docker Desktop | con Compose v2 | El stack completo (la vía normal) | `docker compose version` |
| Python | **3.12–3.13** recomendado | Tests pytest, seed, monitor | `python --version` |
| Node.js | 20+ | Build/tests del frontend | `node --version` |
| k6 | opcional | Prueba de carga PNF-01 | `k6 version` |
| mkcert | opcional | Cert local de confianza (PWA sin advertencia) | `mkcert -version` |

> ⚠️ **Python 3.14**: funciona, pero `psycopg[binary]==3.2.3` (pin de
> `backend/requirements.txt`) no tiene wheel para cp314 — pip intenta
> compilar o falla. Si usas 3.14, instala una versión compatible para los
> tests (`pip install "psycopg[binary]>=3.2.10"`) o mejor usa Python 3.13.

## 1. Clonar el repo

```sh
git clone https://github.com/SebasHdez2006/proyecto-tpi-2026.git
cd proyecto-tpi-2026
```

> Si GitHub pide auth: login con tu cuenta o SSH. El repo es del equipo —
> pide acceso al coordinador si clonas y te da 404.

## 2. Archivos de configuración (`.env`)

Los `.env` **no se versionan** (secretos). Hay que crearlos a mano:

### 2a. `deploy/.env` — interpolación de compose (OBLIGATORIO)

```ini
HTTP_PORT=8080
HTTPS_PORT=9443
DOMAIN=10.77.2.10.nip.io
VITE_IDP_AUTHORIZE_URL=http://10.77.2.10:8081/realms/tpi115/protocol/openid-connect/auth
VITE_IDP_CLIENT_ID=carne-pwa
VITE_IDP_REDIRECT_URI=
```

> Sin este archivo compose usa `HTTPS_PORT=443` por defecto → choca con
> `vpnserver_x64` local. Copia los valores del equipo del coordinador o de
> `secrets/credenciales.md` si lo tienes.

### 2b. `deploy/env/.env` — variables de los contenedores

```sh
cp deploy/env/.env.intranet deploy/env/.env
```

Luego completar los secretos (están marcados con `<...>`):

| Variable | Dónde conseguirla |
|---|---|
| `POSTGRES_PASSWORD` | `secrets/credenciales.md` §5 (o la que uses local) |
| `DATABASE_URL` | `postgresql+psycopg://app_user:<clave>@postgres:5432/tpi115` |
| `AUTH_CLIENT_SECRET` | `secrets/credenciales.md` §4 (Keycloak local `carne-pwa`) |
| `CARNE_QR_HMAC_SECRET` | `secrets/credenciales.md` §8 (o genera uno propio) |
| `SERVICE_API_KEY` | `secrets/credenciales.md` §8 |

> En desarrollo propio puedes **generar secretos nuevos** — no hace falta
> usar los del equipo (la BD es tuya). Solo `POSTGRES_PASSWORD` debe ser
> coherente entre `POSTGRES_PASSWORD` y la parte `<clave>` de `DATABASE_URL`.

## 3. Levantar el stack Docker

```sh
cd deploy
docker compose up -d --build          # nginx + app1/2/3 + postgres + redis
# con IdP Keycloak local (login OIDC de desarrollo):
docker compose --profile idp up -d    # agrega keycloak :8081
```

- [ ] `docker compose ps` → todo `Up` (postgres/redis `healthy`)
- [ ] `curl -k https://localhost:9443/api/v1/health` → `{"status":"ok"}`
- [ ] `curl -k https://localhost:9443/api/v1/info` → rota `app1/app2/app3`

## 4. Esquema y datos de prueba

```sh
cd ..   # raíz del proyecto

# 4a. Esquema (Alembic — baseline crea las 12 tablas + grants)
docker compose -f deploy/docker-compose.yml exec app1 alembic upgrade head

# 4b. Seed de datos (DESTRUCTIVO: TRUNCATE — solo PRUEBAS/DESARROLLO)
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
```

El seed genera ~1500 titulares, cuentas de prueba (`estudiante_test`,
`encargado_test`, `admin_test`, `estudiante_load_*`), franjas/citas, carnés
y escribe credenciales de servicio en `database/secrets/` (gitignored).

- [ ] Reiniciar apps para que tomen los datos frescos:
  ```sh
  cd deploy && docker compose restart app1 app2 app3 && cd ..
  ```
- [ ] Login de humo: abrir `https://localhost:9443` → `estudiante_test` → entra

## 5. Tests

```sh
# Suite API (FastAPI + TestClient, sin infraestructura — ~5 min por
# reintentos de conexión a Redis local; es normal)
python -m pip install pytest httpx
python -m pytest tests/api -v          # 11 tests

# Suites de capa de datos (ST-11..17) — requieren la BD del stack arriba
TEST_DATABASE_URL=postgresql://app_user:<clave>@localhost:5432/tpi115 \
TEST_MIGRADOR_DATABASE_URL=postgresql://tpi115:<clave>@localhost:5432/tpi115 \
python -m pytest tests/unit -v
# NOTA: postgres no publica 5432 al host por defecto — o publicas el puerto
# en compose, o corres pytest dentro de un contenedor de la red.

# Frontend
cd frontend && npm install && npx vitest run   # 21 tests
npm run build                                # verifica que compila
```

## 6. Monitor CRUD (herramienta de soporte)

Panel fuera de la app para gestionar cuentas/objetos directo en la BD y
ver el consumo de la API — ver `monitor/README.md` y proc. 16 para detalle.

```sh
# Recomendado (stack arriba): contenedor efímero en la red del stack
python scripts/ops.py monitor        # → http://localhost:8090 (abre navegador)
# También: botón "Panel monitor" del launcher o scripts/windows/Monitor.bat
```

Vía manual (requiere Postgres/Redis publicados al host o en la red Docker):

```sh
pip install -r monitor/requirements.txt

MONITOR_DATABASE_URL=postgresql://tpi115:<clave-migrador>@localhost:5432/tpi115 \
REDIS_URL=redis://localhost:6379/0 \
python monitor/app.py
# → http://localhost:8090
```

> Postgres/Redis no publican puertos al host en el compose actual — por eso
> `ops monitor` es la vía recomendada: corre dentro de la red Docker y solo
> publica `127.0.0.1:8090`. Es **solo local** — nunca exponerlo.

## 7. Desarrollo con hot-reload

### Backend

```sh
cd backend && pip install -r requirements.txt
# Apuntar a los contenedores: postgres/redis NO tienen puerto publicado,
# así que lo más simple es levantar un postgres+redis locales o publicar
# los puertos. Alternativa: desarrollar contra el stack y probar con curl.
uvicorn app.main:app --reload --port 8000
```

### Frontend

```sh
cd frontend && npm install
# frontend/.env (gitignored): apuntar al stack docker
#   VITE_API_BASE=https://localhost:9443/api/v1
npm run dev      # → http://localhost:5173 (CORS ya permite :5173)
```

> `VITE_API_BASE` vacío (`/api/v1`) solo funciona detrás de nginx — el dev
> server de Vite no tiene proxy configurado.

## 8. Problemas frecuentes

| Problema | Solución |
|---|---|
| `docker compose up` falla por puertos | `HTTPS_PORT=443` chocando con `vpnserver_x64` → verifica que existe `deploy/.env` con `HTTPS_PORT=9443` |
| `alembic upgrade head` dice "role app_user does not exist" | El DDL exige que `app_user` exista — el seed/install del compose lo crea; si montaste postgres vacío, corre el init del repo o crea el rol a mano |
| Seed falla con `APP_ENTORNO` | El seed exige `APP_ENTORNO=PRUEBAS` o `DESARROLLO` — nunca corre en PRODUCCION (es destructivo) |
| `pip install -r backend/requirements.txt` falla en psycopg | Python 3.14 sin wheel → usa Python 3.13 o `pip install "psycopg[binary]>=3.2.10"` |
| Tests unitarios se saltan todos | `TEST_DATABASE_URL` no definida o postgres sin puerto publicado → ver §5 nota |
| Login OIDC local no redirige | Falta el perfil `idp` de compose o `VITE_IDP_*`/`AUTH_*` del `.env` — ver `scripts/oidc/keycloak_setup.py` para provisionar el realm |
| Puerto 8090 ocupado | `docker stop tpi115-monitor` y reintentar `ops monitor`; o `MONITOR_PORT=8091 python monitor/app.py` (vía manual) |

## 9. Checklist de entorno listo

- [ ] `git clone` + rama `main` al día
- [ ] `deploy/.env` creado (puertos 8080/9443)
- [ ] `deploy/env/.env` creado desde `.env.intranet` + secretos
- [ ] `docker compose up -d --build` → todo healthy
- [ ] `alembic upgrade head` → esquema creado
- [ ] Seed `APP_ENTORNO=PRUEBAS` → datos de prueba
- [ ] `https://localhost:9443` → login `estudiante_test` funciona
- [ ] `pytest tests/api` + `vitest run` verdes
- [ ] (Opcional) monitor en `:8090`, k6 disponible
