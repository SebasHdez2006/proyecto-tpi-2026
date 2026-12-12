# Manual de despliegue y operación

> Estado: **Aprobado**. Guía para levantar, operar y actualizar el sistema.
> El despliegue **realizado** en la VPN del grupo está en
> [`vpn/DESPLIEGUE-VPN.md`](../vpn/DESPLIEGUE-VPN.md); aquí está el procedimiento
> general.

## 1. Requisitos

| Requisito | Detalle |
|---|---|
| Docker Desktop | En ejecución (engine + compose v2) |
| VPN conectada | Para acceso del grupo: hub `HUB_GRUPO2` → IP `10.77.2.10` |
| Puerto 443 del host | **Ocupado por `vpnserver_x64` local** → usar 9443 (ver §4) |
| Puertos a publicar | `HTTP_PORT` (8080) y `HTTPS_PORT` (9443) |

## 2. Estructura del despliegue

```
deploy/
  docker-compose.yml        # stack base: nginx + app1/2/3 + redis + postgres
  docker-compose.dev.yml    # override dev: expone app1 en :8001 para tests
  docker-compose.intranet.yml / .internet.yml / .dev.yml
  .env                      # puertos y DOMAIN para compose (gitignored)
  env/.env                  # env_file de los contenedores (gitignored)
  nginx/
    nginx.conf              # plantilla con ${HTTPS_PORT} (envsubst)
    Dockerfile              # nginx + envsubst + estáticos del frontend
  certs/                    # cert TLS (autofirmado si faltan)
```

**Dos `.env` distintos** (no confundir):

| Archivo | Quién lo lee | Para qué |
|---|---|---|
| `deploy/.env` | Docker Compose (interpolación) | `HTTP_PORT`, `HTTPS_PORT`, `DOMAIN` |
| `deploy/env/.env` | Los contenedores (`env_file`) | `DATABASE_URL`, `REDIS_URL`, `AUTH_*`, `INTEGRACION_MODO`, etc. |

Stack en ejecución (los overrides `dev`/`intranet`/`internet` solo cambian
puertos, `DOMAIN` y `env_file`):

```mermaid
flowchart TB
    subgraph host["Equipo coordinador — Docker Desktop"]
        NGX["nginx<br/>:8080→301 · :9443 TLS<br/>estáticos PWA + /api proxy"]
        subgraph back["red backend (sin puertos al host)"]
            A1["app1:8000"] --- A2["app2:8000"] --- A3["app3:8000"]
            RDS[("redis:6379")]
            PG[("postgres:5432")]
            KC["keycloak:8080<br/>perfil idp, respaldo INTRANET"]
        end
        VOL[("volúmenes:<br/>postgres-data · redis-data")]
    end
    EXT(("VPN HUB_GRUPO2<br/>10.77.2.x")) -->|"HTTPS :9443"| NGX
    NGX -->|"round-robin"| A1 & A2 & A3
    A1 & A2 & A3 --> RDS
    A1 & A2 & A3 --> PG
    PG -.->|"persiste"| VOL
    RDS -.->|"persiste"| VOL
    CAMPUS(("IdP OIDC Campus<br/>10.77.1.10:8444/oidc"))
    A1 & A2 & A3 -.->|"canje OIDC oficial"| CAMPUS
    A1 & A2 & A3 -.->|"respaldo INTRANET"| KC
```

## 3. Puesta en marcha

> **Entorno activo:** conservar `deploy/env/.env` privado con la configuración
> `INTERNET`+`PRUEBAS` y el IdP Campus. No copiar encima la plantilla
> `.env.intranet`/`.env.internet` sin comparar antes; el respaldo INTRANET está
> en `deploy/env/.env.intranet-backup`.

```sh
cd deploy
# deploy/.env ya debe tener HTTP_PORT=8080, HTTPS_PORT=9443, DOMAIN=<fqdn>
# deploy/env/.env ya debe contener los valores privados del entorno elegido
docker compose up -d --build
```

Esto levanta 6 contenedores: `nginx`, `app1`, `app2`, `app3`, `redis`,
`postgres`. Las imágenes se construyen en multi-stage (frontend se compila
dentro de la imagen de nginx).

### Migraciones y datos

El esquema se aplica con `ops migrate` desde la raíz del repositorio (o con
Alembic dentro de un contenedor de la app):

```sh
# Desde la raíz del repositorio:
python scripts/ops.py migrate
# Datos de prueba (destructivo: TRUNCATE)
python scripts/ops.py seed --si
```

Equivalente manual solo para la migración (desde `deploy/`):

```sh
docker compose exec app1 alembic upgrade head
```

La cadena actual contiene `0001_esquema_v2` (baseline con el DDL canónico)
y `0002_consumo_api`. El seed está separado de las migraciones y borra
datos existentes; úsalo solo en PRUEBAS/DESARROLLO.

## 4. Puertos y el conflicto del 443

El host del coordinador corre `vpnserver_x64` (SoftEther Server local) que
**ocupa el 443**. Por eso:

- `deploy/.env`: `HTTP_PORT=8080`, `HTTPS_PORT=9443`.
- nginx publica `8080→80` (redirect) y `9443→443` (TLS).
- `nginx.conf` es **plantilla**: `${HTTPS_PORT}` lo sustituye `envsubst` al
  arrancar el contenedor (ver `deploy/nginx/Dockerfile`), así el redirect
  `http://host:8080` apunta a `https://host:9443` y no al 443 ocupado.

> Si el `vpnserver_x64` local no se usa, se puede detener y poner
> `HTTPS_PORT=443` para una URL limpia sin `:9443` — pero no es necesario.

## 5. Variables de entorno clave (`deploy/env/.env`)

| Variable | Valor actual | Para qué |
|---|---|---|
| `APP_ENV_MODE` | **`INTERNET`** (desde dic-2026) | `INTRANET` desactiva cookies `Secure` y la verificación TLS saliente. Respaldo INTRANET en `env/.env.intranet-backup` |
| `APP_ENTORNO` | `PRUEBAS` | `PRODUCCION` desactiva el modo STUB (prohibido aún: faltan APIs reales) |
| `APP_FQDN` | `registro.campus.dpdns.org` | Dominio público del proxy del ecosistema |
| `NODE_ID` | `app1/2/3` | Identificador del nodo (vía compose) |
| `DATABASE_URL` | `postgresql+psycopg://app_user:***@postgres:5432/tpi115` | Conexión app→BD |
| `REDIS_URL` | `redis://redis:6379/0` | Sesiones + rate limit |
| `INTEGRACION_MODO` | `STUB` | `REAL` para llamar APIs verdaderas |
| `INTEGRACION_MODO_REAL` | `CATALOGOS,COLECTURIA` | Servicios en REAL aunque el modo global sea STUB (integración gradual por grupo) |
| `BIBLIOTECA_API_URL` | `https://biblioteca.campus.dpdns.org:8443/api/v1` | En INTERNET la URL por IP `10.77.4.10:9443` falla verify TLS — usar siempre el dominio del ecosistema |
| `IDENTIDAD_API_URL` / `AUTH_*` | IdP OIDC Campus (`https://10.77.1.10:8444/oidc`) | Cliente activo; cuatro cuentas locales vinculadas por `issuer + sub` |
| `COLECTURIA_API_*` | URL y token privados configurados | Colecturía REAL por VPN; no copiar el token a documentación |
| `PROCESO_GRADO_API_*` | vacío | INT-05 es una API ofrecida por nosotros; no hay llamada saliente activa |
| `CORS_ALLOWED_ORIGINS` | incluye `https://registro.campus.dpdns.org:8443` + IPs de respaldo | Orígenes permitidos |
| `FOTO_MAX_MB`, `RATE_*`, `CARNE_*`, `ARANCEL_*` | defaults | Reglas de negocio |
| `CARNE_QR_HMAC_SECRET` | `***` | Firma del QR — valor en `secrets/credenciales.md` §8 |
| `SERVICE_API_KEY` | `***` | Fallback dev — valor en `secrets/credenciales.md` §8 |

## 6. Certificados TLS

`deploy/certs/`:

- Si no hay cert, el entrypoint de nginx **genera uno autofirmado** → el
  navegador muestra advertencia (aceptable una vez por dispositivo).
- Recomendado para desarrollo local: **mkcert** (CA local de confianza).
- Para el acceso **directo por IP** (`10.77.2.10:9443`) el cert interno
  (autofirmado/mkcert) sigue siendo el que usa nginx — el navegador pide
  aceptarlo una vez.
- La URL oficial `registro.campus.dpdns.org:8443` **no usa estos certs**:
  el TLS lo termina el proxy reverso del ecosistema (`10.77.0.3`) con el
  wildcard Let's Encrypt `*.campus.dpdns.org`. Por eso no hizo falta
  instalar cert propio ni `docker-compose.internet.yml`.

## 7. Operación diaria

```sh
# Estado
docker compose -f deploy/docker-compose.yml ps

# Logs
docker compose logs -f app1        # o app2/app3/nginx/postgres/redis

# Reiniciar un nodo (prueba de resiliencia)
docker compose restart app2        # nginx sigue balanceando a app1/app3

# Verificar
docker compose exec nginx wget -qO- https://localhost/api/v1/info
curl -k https://localhost:9443/api/v1/health
```

- **Datos persisten** en volúmenes `deploy_postgres-data` y
  `deploy_redis-data` → `down`/`up` no los borra.
- `stubs_map.json` se monta en vivo → regenerar con el seed **sin rebuild**.

## 8. Actualizaciones

```sh
cd deploy
git pull                            # o copiar los cambios
docker compose build --parallel app1 app2 app3 nginx
docker compose up -d --no-deps app1 app2 app3 nginx
```

- **Frontend/backend**: rebuild de las imágenes propias de app1/app2/app3 y
  de nginx (el frontend queda horneado en nginx); downtime de segundos. Los
  datos persisten.
- **`stubs_map.json`**: se actualiza sin rebuild (volumen montado).
- **Esquema de BD**: después de desplegar código con una migración nueva,
  ejecutar `python scripts/ops.py migrate` (o `alembic upgrade head` dentro
  de un app). No uses el seed como actualización de esquema: es destructivo.
- **Recomendación**: durante la ventana de pruebas de la VPN, evitar
  cambios — cada rebuild son minutos de indisponibilidad para los demás
  grupos.

## 9. Acceso — URL oficial y fallback

> Todas las vías de acceso (proxy del ecosistema, VPN directa, localhost,
> dev server, PWA) están consolidadas en
> [`procedimientos/12-acceso-app.md`](../procedimientos/12-acceso-app.md),
> y la guía paso a paso de conexión en
> [`conexiones.md`](conexiones.md).

- **App (oficial)**: `https://registro.campus.dpdns.org:8443` — proxy
  reverso del ecosistema → `10.77.2.10:9443`, cert válido. Cualquier
  equipo de la malla VPN `10.77.0.0/16` llega.
- **App (directa)**: `https://10.77.2.10:9443` (aceptar cert autofirmado
  una vez) — fallback si el proxy falla.
- **HTTP→HTTPS**: `http://10.77.2.10:8080` redirige a `:9443`
- **Health**: `https://registro.campus.dpdns.org:8443/api/v1/health`

La IP `10.77.2.10` es **fija** (esquema docente dic-2026) — la URL ya no
cambia al reconectar la VPN.

## 10. Troubleshooting

| Síntoma | Causa | Solución |
|---|---|---|
| `up` falla por puerto | `vpnserver_x64` ocupa 443 | `HTTPS_PORT=9443` en `deploy/.env` |
| Redirect va al 443 | `nginx.conf` sin envsubst | Verificar que el contenedor use la plantilla (Dockerfile) |
| 502 Bad Gateway | Apps no arrancaron | `docker compose logs app1` — falta `.env` o BD no lista |
| `/health` degraded | Redis/Postgres caídos | `docker compose ps` + `logs postgres`/`redis` |
| Login siempre 403 | `cuentas.sub` no existe o inactiva | Verificar seed / `cuentas` en BD |
| STUB no responde escenarios | `stubs_map.json` viejo | Reejecutar seed o revisar `STUBS_MAP_PATH` |
| PWA no instala | SW no registrado | Verificar `sw.js` 200 en `/` y HTTPS válido |
| Sesión no persiste entre nodos | Redis caído o URLs distintas | `redis-cli ping` dentro del contenedor; `REDIS_URL` compartida |
| 413 al subir foto | `client_max_body_size` de nginx por defecto (1m) | Debe ser `6m` en `location /api/` de `nginx.conf` (cubre `FOTO_MAX_MB`=5MB) |
| App lenta en balanceo | Un nodo saturado | El balanceador está en round-robin; `least_conn` es una alternativa que requiere cambiar `nginx.conf` y reconstruir nginx |

## 11. Checklist post-despliegue

- [ ] `docker compose ps` → 6 contenedores `healthy`/`running`
- [ ] `curl -k https://localhost:9443/api/v1/info` → rota `app1/app2/app3`
- [ ] `curl -k https://localhost:9443/api/v1/health` → `{"status":"ok"}`
- [ ] `curl -s -o /dev/null -w '%{redirect_url}' http://localhost:8080/` → `:9443`
- [ ] Navegador confía en `deploy/certs/campus-ca.crt` y el login OIDC Campus funciona con las cuentas disponibles; STUB solo si `IDENTIDAD_API_URL` está vacío
- [ ] PWA instala y `sw.js`/`manifest` responden 200
- [ ] Desde otro equipo VPN: `https://registro.campus.dpdns.org:8443` accesible (oficial) y `https://10.77.2.10:9443` (directa)
