# Tecnologías utilizadas

> Estado: **Aprobado** — describe el stack **tal como está implementado** en el
> código (no el plan de Fase 0). Para la justificación de selección ver
> [`fase0/seleccion-tecnologica.md`](../curso/fase0/seleccion-tecnologica.md).

Este documento explica cada tecnología del sistema: **qué es, cómo se
comporta, para qué se usa y dónde aparece en el proyecto**. La idea rectora
del diseño es *"un solo código, dos despliegues"*: nada en el código fuente
depende del entorno; toda diferencia entre internet e intranet vive en
variables de entorno y overrides de Docker Compose.

## Vista general del stack

```mermaid
flowchart LR
    subgraph Cliente["Cliente (navegador / PWA)"]
        FE[React + Vite<br/>App.jsx + api.js]
    end
    subgraph Borde["Borde HTTPS"]
        NG[Nginx<br/>TLS + estáticos + proxy]
    end
    subgraph Cluster["Clúster de aplicación"]
        A1[app1<br/>FastAPI]
        A2[app2<br/>FastAPI]
        A3[app3<br/>FastAPI]
    end
    subgraph Datos["Datos y estado"]
        PG[(PostgreSQL 16)]
        RD[(Redis 7)]
    end
    subgraph Identidad["Identidad e integraciones"]
        IDP[IdP OIDC<br/>Keycloak / STUB]
        EXT[Colecturía · Biblioteca<br/>· Catálogos]
    end

    FE -->|HTTPS fetch + cookies| NG
    NG -->|round-robin| A1 & A2 & A3
    A1 & A2 & A3 --> PG
    A1 & A2 & A3 --> RD
    A1 & A2 & A3 -.->|canje OIDC / JWT| IDP
    A1 & A2 & A3 -.->|REST + Bearer| EXT
```

| Símbolo | Significado |
|---|---|
| `[Texto]` | Proceso/servicio |
| `[(Texto)]` | Almacén de datos |
| `-->` | Comunicación principal síncrona |
| `-.->` | Integración configurable (IdP, APIs externas) |

---

## 1. Frontend — React 18 + Vite

**Qué es.** React es la librería de UI; Vite es la herramienta de build que
agrupa el código, lo transpila y genera los estáticos optimizados.

**Cómo se comporta en este proyecto.**
- `frontend/src/App.jsx` coordina sesión, navegación y permisos; las vistas
  están separadas por rol bajo `frontend/src/views/` y los componentes
  reutilizables bajo `frontend/src/components/`.
- [`frontend/src/api.js`](../../frontend/src/api.js) es el **único** punto de
  contacto con el backend: una función `request()` central que agrega
  `credentials: 'include'` (las cookies de sesión viajan solas), serializa
  JSON/FormData y convierte errores HTTP en `ApiError` con `error_code`.
- `API_BASE` viene de `VITE_API_BASE` (defecto `/api/v1`) → la misma build
  sirve detrás de nginx sin CORS en producción.
- Estilos en [`styles.css`](../../frontend/src/styles.css) con variables CSS
  para el toggle claro/oscuro.

**Para qué se usa.** Renderizar las vistas por rol (ver
[`manual-usuario.md`](../manuales/usuario.md)): inicio, expediente, foto, carné,
citas, carta; más las vistas de staff (titulares, gestión de fotos, generar
carné, emitir carta) y de admin (entorno, bitácora).

**Cómo encaja.** El build (`npm run build`) produce `frontend/dist/`, que la
imagen de nginx copia y sirve como estáticos. El navegador nunca habla con
uvicorn directamente: todo pasa por nginx (`/api/*` → clúster, resto →
estáticos/PWA).

## 2. PWA — vite-plugin-pwa + Workbox

**Qué es.** Un Service Worker generado automáticamente que permite instalar
la app en el smartphone/desktop y seguir mostrando la interfaz sin conexión.

**Cómo se comporta** ([`frontend/vite.config.js`](../../frontend/vite.config.js)):
- `registerType: 'autoUpdate'`: al publicar una versión nueva, el SW se
  actualiza solo en la próxima visita.
- `navigateFallback: '/index.html'` con `denylist [/^\/api\//]`: la navegación
  funciona offline, pero **las llamadas API nunca se sirven desde caché de
  navegación**.
- `runtimeCaching` con estrategia **NetworkFirst** para `/api/*`: intenta la
  red 5 s; si falla, sirve la respuesta cacheada (50 entradas, 5 min de vida).
  Es decir: la app abre y muestra datos recientes sin internet, pero nunca
  "inventa" respuestas viejas para escrituras.
- Manifest: nombre "Carné Institucional — UES", `display: standalone`, íconos
  192/512/maskable → instalable en Android/iOS/desktop.

**Para qué se usa.** La guía exige PWA instalable y operación básica offline;
aquí cumple: el shell carga sin red y las lecturas recientes se cachean.
Las escrituras (citas, fotos) requieren conexión — la cola offline de
escrituras es una mejora pendiente, no está implementada.

## 3. Backend — Python 3.12 + FastAPI + Uvicorn

**Qué es.** FastAPI es el framework ASGI; Uvicorn es el servidor que lo
ejecuta. Cada nodo corre el mismo código.

**Cómo se comporta.**
- [`backend/app/main.py`](../../backend/app/main.py): app FastAPI con OpenAPI en
  `/api/docs`, CORS por `CORS_ALLOWED_ORIGINS`, y dos middlewares:
  - `request_id_middleware`: genera/propaga `X-Request-ID` y agrega cabeceras
    de seguridad (`nosniff`, `DENY` framing, CSP, Referrer-Policy).
  - `rate_limit_middleware`: ventana fija en Redis — **5 logins/min por IP**
    (`POST /sesion`) y **30 req/s por IP** el resto; si Redis cae, no bloquea
    (fail-open deliberado).
- Handlers de excepción uniformes: `ApiError` → `{error_code, mensaje,
  detalle, request_id, fecha}`; 404/405/422/500 mapeados al mismo formato.
  Catálogo completo en [`core/errors.py`](../../backend/app/core/errors.py).
- Configuración por [`core/config.py`](../../backend/app/core/config.py):
  `pydantic-settings` lee variables de entorno (case-insensitive) — **ningún
  valor de entorno está hardcodeado**.
- Estructura: `api/v1/router.py` agrega siete routers (`health`, `info`,
  `sesion`, `titulares`, `documentos`, `admin` y `ofrecidas`); `core/deps.py` tiene la
  autenticación/autorización; `services/` tiene sesión-Redis, cliente Redis,
  integraciones externas y utilidades (bitácora, QR, etc.).

**Para qué se usa.** Toda la lógica de negocio: sesión OIDC, titulares,
fotos, carnés, cartas, citas, catálogos y administración.

**Cómo encaja.** Tres contenedores idénticos (`app1`, `app2`, `app3`) con
`NODE_ID` distinto. Son **stateless**: no guardan sesión en memoria — por eso
nginx puede balancear sin sticky sessions.

## 4. Persistencia — SQLAlchemy 2 + Alembic + PostgreSQL 16

**Qué es.** SQLAlchemy es el ORM; PostgreSQL el motor relacional; Alembic el
herramienta de migraciones.

**Cómo se comporta.**
- Modelos declarativos en
  [`backend/app/models/domain.py`](../../backend/app/models/domain.py) — 12
  tablas (ver [`base-de-datos.md`](base-de-datos.md)).
- [`backend/app/db/session.py`](../../backend/app/db/session.py): `Session` por
  petición vía `Depends(get_db)`; cada router recibe `db` inyectada.
- **Esquema**: `database/schema/schema_v2.sql` es el DDL canónico (CHECKs,
  triggers, índices). Alembic tiene el baseline `0001_esquema_v2` y la
  migración `0002_consumo_api`; se aplican con `alembic upgrade head` dentro
  de un contenedor app (`python scripts/ops.py migrate`). El seed de prueba
  se ejecuta por separado con `seed_data_v2.py`.
- La app se conecta como `app_user` (mínimo privilegio: DML pero no DDL ni
  gestión de `clientes_servicio` — verificado por tests ST-16).

**Para qué se usa.** Todo el estado durable: titulares, cuentas, trámites,
fotos (binario en `fotografia_archivos`), carnés, cartas, citas, bitácora.

**Cómo encaja.** Un solo PostgreSQL centralizado; los 3 nodos comparten la
misma base → cualquier nodo atiende cualquier petición sin replicación.

## 5. Sesiones y caché — Redis 7

**Qué es.** Redis es un almacén clave-valor en memoria; aquí actúa como
**almacén central de sesiones** y como backend del rate limiting.

**Cómo se comporta** ([`services/session_store.py`](../../backend/app/services/session_store.py)):
- Al crear sesión se guarda `sesion:<sid>` en Redis con `{sub, rol, jti}` y
  TTL de `SESSION_TTL_SECONDS` (8 h por defecto).
- `jti` revocados se guardan aparte (`PREFIJO_SESION_JTI`) para invalidar
  access tokens concretos sin tumbar la sesión.
- El rate limiter hace `INCR rl:<tipo>:<ip>` + `EXPIRE` por ventana.
- Persistencia: contenedor con `--appendonly yes` (AOF) → las sesiones y
  contadores sobreviven reinicios del contenedor (no del volumen borrado).

**Para qué se usa.** Resolver el requisito "sin sticky sessions": la sesión
vive en Redis, no en el proceso → app1 puede crearla y app3 renovarla.

**Cómo encaja.** Los 3 nodos comparten `REDIS_URL`; si Redis cae, las rutas
que lo necesitan responden 503 (`ERR_SESIONES_NO_DISPONIBLE`) salvo el
rate-limit, que falla abierto.

## 6. Borde — Nginx

**Qué es.** Servidor web/proxy reverso; aquí es el **único punto de entrada**.

**Cómo se comporta** ([`deploy/nginx/nginx.conf`](../../deploy/nginx/nginx.conf)):
- `:80` → redirect 301 a `https://$host:${HTTPS_PORT}/`.
- `:443` → TLS con cert de `deploy/certs/` (autofirmado por defecto;
  el archivo es **plantilla envsubst**: `${HTTPS_PORT}` se sustituye al
  arrancar — necesario porque el `vpnserver_x64` local ocupa el 443 del host,
  por eso la app usa 9443).
- `upstream app_cluster`: round-robin (default) hacia `app1:8000`,
  `app2:8000`, `app3:8000`; `proxy_next_upstream` reintenta en otro nodo si
  uno falla con error/timeout/502/503.
- Sirve los estáticos del build de React (incl. `sw.js`, manifest, íconos).
- `/api/` → proxy a los nodos con `client_max_body_size 6m` (cubre el tope
  de foto `FOTO_MAX_MB`=5MB sin responder 413 en HTML); el resto →
  estáticos con fallback a `index.html` (SPA).

**Para qué se usa.** TLS terminado en un solo lugar, balanceo visible para la
PoC, PWA instalable y health checks implícitos por `proxy_next_upstream`.

## 7. Identidad — OIDC / Keycloak (con modo STUB)

**Qué es.** OAuth 2.0 + OpenID Connect: el IdP autentica al usuario y emite
JWT; nuestra API solo valida.

**Cómo se comporta** ([`routers/sesion.py`](../../backend/app/api/v1/routers/sesion.py)
+ [`core/deps.py`](../../backend/app/core/deps.py)):
- Flujo BFF: el frontend redirige al IdP → vuelve con `?code=` → el backend
  canjea `code`+`code_verifier` en `{IDENTIDAD_API_URL}/token` con
  `client_secret` (**el secreto nunca llega al navegador**).
- El access token se valida por **JWKS** (`AUTH_JWKS_URL`, RS256) o — en STUB
  sin JWKS — HS256 con `AUTH_CLIENT_SECRET`.
- Además del JWT se exige **sesión viva en Redis** (`sid`/`jti`) → cerrar
  sesión o revocar tiene efecto inmediato.
- `cuentas.sub` mapea el `sub` del IdP a un titular/rol interno.
- **Modo STUB** (`INTEGRACION_MODO=STUB` + `APP_ENTORNO≠PRODUCCION`): si no
  hay `IDENTIDAD_API_URL`, el "código" es el propio identificador
  (`estudiante_test`, `ST24001`…) y se emite un JWT HS256 de desarrollo.
  Prohibido en producción por diseño.

**Para qué se usa.** Login institucional real cuando el IdP esté disponible;
hoy el STUB permite probar todo el flujo sin él.

**Estado.** El modo activo `INTERNET`+`PRUEBAS` usa el IdP OIDC Campus
(`https://10.77.1.10:8444/oidc`) para el login. Las cuatro cuentas activas del
grupo 1/3 están vinculadas por `issuer + sub` a cuentas locales con los roles
ADMINISTRADOR, DOCENTE, ENCARGADO y ESTUDIANTE. El Keycloak local (`:8081`,
realm `tpi115`) queda como respaldo INTRANET — ver
[`integraciones.md`](integraciones.md).

Campus no ofrece refresh token ni logout global. El cierre revoca la sesión
Redis y limpia cookies; el siguiente intento con otra cuenta añade
`prompt=login`. La CA del IdP (`deploy/certs/campus-ca.crt`) es distinta de
la CA mkcert utilizada por el certificado directo de nginx.

## 8. Integraciones externas — STUB / REAL

**Qué es.** APIs de otros equipos (Colecturía solvencias, Biblioteca multas,
catálogos, Proceso de grado, Colecturía cuota) consumidas por REST + Bearer.

**Cómo se comporta** ([`services/externals.py`](../../backend/app/services/externals.py)):
- `INTEGRACION_MODO=STUB`: responde desde `database/stubs/stubs_map.json` —
  escenarios deterministas por identificador (`solvente`, `deuda_matricula`,
  `deuda_mensualidad`, `multa_pendiente`, `timeout`). El archivo se **recarga
  por mtime**: el seed puede regenerarlo sin rebuild (montado como volumen).
- `INTEGRACION_MODO_REAL` activa servicios seleccionados aunque el modo
  global siga en `STUB`; actualmente Biblioteca está forzada a REAL por
  `https://biblioteca.campus.dpdns.org:8443/api/v1`. La validación e2e con
  `EST-001`/`EST-002` quedó como evidencia histórica y sus fixtures deben
  reconfirmarse.
- `REAL`: `httpx` con `timeout=INTEGRACION_TIMEOUT_MS` (5 s) y reintentos
  solo en GET (`INTEGRACION_REINTENTOS_GET=2`); POST nunca reintenta.
- Cada sistema tiene su `*_API_URL` + `*_API_TOKEN` en `.env`.
- Credenciales de servicio entrantes (otros equipos → nosotros) se validan
  como Bearer contra `clientes_servicio` con hash **Argon2id** (ver
  [`seguridad.md`](seguridad.md)).

**Para qué se usa.** Demostrar el consumo de APIs de otros equipos (INT-01,
INT-02) y exponer las nuestras (INT-05/08: cuota, datos académicos, vigencia).

## 9. Contenedores — Docker + Docker Compose

**Qué es.** Empaquetado reproducible de cada servicio.

**Cómo se comporta** ([`deploy/docker-compose.yml`](../../deploy/docker-compose.yml)):
- `nginx`: build propio (`deploy/nginx/Dockerfile` = nginx oficial +
  `envsubst` de la plantilla de conf + estáticos del frontend compilados en
  multi-stage).
- `app1/2/3`: build de `backend/Dockerfile`; `NODE_ID` distinto vía anchor
  YAML; `STUBS_MAP_PATH` apunta al volumen montado.
- `redis`/`postgres`: imágenes oficiales con healthchecks; datos en volúmenes
  `deploy_postgres-data` y `deploy_redis-data` → sobreviven `down`/`up`.
- Dos `networks`: `frontend` y `backend`. En el `docker-compose.yml` actual,
  nginx está conectado a **ambas**; las apps, Postgres y Redis están en
  `backend`. Postgres/Redis no publican puertos al host, pero nginx sí puede
  alcanzar esa red. La separación documentada como “nginx aislado de datos”
  aún requiere ajustar la composición de redes.
- Overrides por entorno: `docker-compose.intranet.yml`, `.internet.yml`,
  `.dev.yml` — el mismo `up` cambia de configuración sin tocar código.

**Para qué se usa.** Reproducir el clúster completo (6 contenedores) en una
sola máquina — el equipo del coordinador en la VPN.

## 10. Pruebas — pytest, k6, bash

**Qué es.**
- **pytest + psycopg**: suites `tests/unit/test_st11..st17` que ejercitan el
  DDL directamente (CHECKs, triggers, FK, privilegios de `app_user`) con
  rollback por test — no prueban la API.
- **pytest + httpx**: suites `tests/api/` y `tests/st/` para contratos HTTP
  y aceptación de API.
- **k6**: `tests/load/nodes.js` (distribución del balanceo) y
  `pnf01_concurrencia.js` (30 VUs, cupo de citas atómico, RN-15).
- **bash**: `tests/e2e/smoke_e2e.sh` — flujo E2E contra el stack dev.
- **Playwright local**: `tests/ui/run.mjs` sirve el build con `vite preview`
  y ejecuta las suites `.func.js`; también pueden ejecutarse en MCP.

**Cómo se comporta.** Detalle completo en [`pruebas.md`](pruebas.md).

## 11. VPN — SoftEther VPN Server/Client

**Qué es.** VPN SSL/TLS que crea la red de prueba `10.77.0.0/16` de la UES.

**Cómo se comporta en este proyecto.**
- El equipo del coordinador corre **dos** cosas: el **cliente** VPN
  (`g2_david_hernandez` → hub `HUB_GRUPO2`) que le da la IP `10.77.2.10`, y
  el **servidor** SoftEther local (`vpnserver_x64`) que ocupa el puerto 443 →
  por eso la app publica HTTPS en **9443**.
- La app Docker publica `8080` (redirect) y `9443` (TLS) en la IP VPN fija
  `10.77.2.10`; el resto del grupo entra por
  **`https://registro.campus.dpdns.org:8443`** — el proxy reverso del
  ecosistema (`10.77.0.3`, Caddy) que termina el TLS `*.campus.dpdns.org`
  y reenvía a `10.77.2.10:9443` (fallback directo: `:9443` con cert
  interno).
- El DNS de la VPN (`10.77.0.2`, Technitium) resuelve la zona
  `campus.dpdns.org` (registros puntuales por sistema) y también dominios
  externos → los nombres `*.campus.dpdns.org` ya son los oficiales del
  ecosistema.

**Documentos relacionados.** Guía de la prueba y requisitos del docente en
[`vpn/`](../vpn/); despliegue realizado en
[`vpn/DESPLIEGUE-VPN.md`](../vpn/DESPLIEGUE-VPN.md).

## 12. Librerías de soporte (backend)

| Librería | Uso |
|---|---|
| `pydantic` / `pydantic-settings` | Validación de payloads y configuración por entorno |
| `PyJWT` + `cryptography` | Validación JWT (JWKS RS256 / HS256 dev) |
| `argon2-cffi` | Hash de credenciales de servicio (`clientes_servicio`) |
| `httpx` | Cliente async para IdP y APIs externas (timeouts, reintentos) |
| `psycopg` 3 | Driver PostgreSQL |
| `redis` (py) | Sesiones, jti revocados, rate limiting |
| `Pillow` | Procesamiento/validación de fotos (ver routers/documentos) |
| `segno`/`qrcode` | Generación del QR del carné (firma HMAC) |
| `pytest` + `psycopg` | Suites de capa de datos |

> Las versiones exactas están pineadas en
> [`backend/requirements.txt`](../../backend/requirements.txt) y
> [`frontend/package.json`](../../frontend/package.json).

## Mapa rápido: "¿dónde está X?"

| Quiero… | Archivo |
|---|---|
| Cambiar una URL/puerto/flag | `deploy/env/.env` (+ `deploy/.env` para puertos) |
| Tocar una pantalla | `frontend/src/App.jsx` |
| Añadir un endpoint | `backend/app/api/v1/routers/` + `router.py` |
| Cambiar lógica de auth | `backend/app/core/deps.py` |
| Cambiar el canje OIDC | `backend/app/api/v1/routers/sesion.py` |
| Tocar el balanceo/TLS | `deploy/nginx/nginx.conf` |
| Escenarios STUB | `database/stubs/stubs_map.json` (regenerar con seed) |
| Esquema/datos | `database/schema/schema_v2.sql` + `seed_data_v2.py` |
