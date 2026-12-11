# Inventario de activos y configuración (CMDB-lite)

> Estado: **En revisión**. Registro de **qué existe y dónde corre** el
> sistema: componentes, versiones, puertos, volúmenes y accesos. Para el
> detalle de configuración ver [`variables-entorno.md`](variables-entorno.md)
> y [`arquitectura.md`](arquitectura.md).

## 1. Componentes del despliegue

| Activo | Tecnología / imagen | Puerto (interno → host) | Función | Estado |
|---|---|---|---|---|
| `nginx` | `nginx:alpine` + estáticos PWA (build `node:22-alpine`) | `80→${HTTP_PORT:-8080}` · `443→${HTTPS_PORT:-443}` (real: `9443`) | TLS, estáticos, proxy `/api`, redirect 80→443 | ✅ |
| `app1` | `python:3.12-slim` + FastAPI 0.115.6 / Uvicorn | `8000` (sin publicar en prod; `8001` en dev) | API REST nodo 1 (`NODE_ID=app1`) | ✅ |
| `app2` | idem | `8000` | API REST nodo 2 | ✅ |
| `app3` | idem | `8000` | API REST nodo 3 | ✅ |
| `postgres` | `postgres:16-alpine` | `5432` (sin publicar; `55432` en dev) | 12 tablas + migraciones Alembic | ✅ |
| `redis` | `redis:7-alpine` (`--appendonly yes`) | `6379` (sin publicar; `57379` en dev) | Sesiones, rate-limit, `jti` revocados | ✅ |
| `keycloak` | `quay.io/keycloak/keycloak:26.0.7` (perfil `idp`) | `8080→8081` | IdP OIDC del realm `tpi115` (login actual; el del campus `idp.campus.dpdns.org:8443` está pendiente) | ✅ |
| `monitor` | FastAPI (contenedor efímero `tpi115-monitor` vía `ops monitor`, o host) | `8090` (127.0.0.1) | Panel CRUD de cuentas/objetos + sync OIDC + tokens k6 + vista Consumo (`consumo_api`) | ✅ herramienta |
| `launcher` | tkinter local (host) | — | GUI de arranque del servidor (proc. 17) | ✅ herramienta |
| `vpnserver_x64` | SoftEther VPN Server (host) | `443` + puertos VPN | VPN local del equipo (ocupa el 443 → nginx usa 9443) | ✅ host |

## 2. Volúmenes Docker (persistencia)

| Volumen | Contenido | Respaldo |
|---|---|---|
| `deploy_postgres-data` | Datos de PostgreSQL (trámites, cuentas, bitácora) | Procedimiento 09 |
| `deploy_redis-data` | AOF de Redis (sesiones — **desechable**, se regeneran al re-login) | No aplica |

## 3. Redes Docker

| Red | Miembros | Propósito |
|---|---|---|
| `frontend` | nginx | Red creada por compose; en el YAML actual no conecta nginx con las apps |
| `backend` | nginx, app1/2/3, postgres, redis; keycloak cuando se levanta el perfil `idp` | Apps ↔ datos/IdP; nginx comparte esta red y puede alcanzar los puertos internos de datos |

> **Pendiente de segmentación:** aunque Postgres/Redis no publican puertos
> al host, nginx está unido a `backend`. Para cumplir la separación prevista,
> nginx debe quedar solo en una red de borde y los nodos app deben compartir
> la red de borde y la de datos.

## 4. URLs y accesos

| Acceso | URL | Notas |
|---|---|---|
| App (oficial — proxy ecosistema) | `https://registro.campus.dpdns.org:8443` | Wildcard Let's Encrypt del proxy `10.77.0.3`; VPN requerida (IP privada); **modo INTERNET+PRUEBAS** |
| App (grupo, VPN directa) | `https://10.77.2.10:9443` | Fallback: nginx directo, cert interno autofirmado/mkcert |
| App (localhost servidor) | `https://localhost:9443` | Desde el propio equipo |
| App (dev local) | `https://localhost` / `:8443` según compose | Override `dev` |
| Redirect HTTP | `http://…:8080` → 301 a `:9443` | — |
| API docs | `https://<host>/api/docs` | OpenAPI Swagger UI |
| Health | `/api/v1/health` · `/api/v1/info` · `/nginx-health` | Verificación |
| Keycloak local | `http://10.77.2.10:8081` (admin `/admin`) | Solo perfil `idp`, realm `tpi115` |
| IdP campus (pendiente) | `https://idp.campus.dpdns.org:8443/realms/campus` | Realm institucional — falta client propio |
| Monitor CRUD | `http://localhost:8090` | Solo host |
| Dominios alternos | `10.77.2.10.nip.io`, `registro-g2.duckdns.org` | Provisionales — ya no oficiales |

## 5. Versiones clave del stack

| Capa | Versión |
|---|---|
| Python | 3.12 (`python:3.12-slim`) |
| Node.js (build frontend) | 22 (`node:22-alpine`) |
| FastAPI / Uvicorn | 0.115.6 / 0.32.1 |
| SQLAlchemy / Alembic | 2.0.36 / 1.14.0 |
| PostgreSQL | 16 |
| Redis | 7 |
| nginx | `nginx:alpine` (última estable) |
| Keycloak | 26.0.7 |
| React / Vite | 18.3.1 / 5.4.11 |
| SoftEther VPN | `vpnserver_x64` (servidor UES) |

## 6. Dependencias externas (integraciones)

| Sistema | Dirección | Modo | Credencial |
|---|---|---|---|
| IdP OIDC (Identidad) | `IDENTIDAD_API_URL` | STUB/REAL | `AUTH_CLIENT_SECRET` (BFF) |
| Catálogos | `CATALOGOS_API_URL` | STUB/REAL | — |
| Colecturía | `COLECTURIA_API_URL` | STUB/REAL | `COLECTURIA_API_TOKEN` |
| Biblioteca | `BIBLIOTECA_API_URL` | STUB/REAL | `BIBLIOTECA_API_TOKEN` |
| Proceso de Grado | `PROCESO_GRADO_API_URL` | STUB/REAL | `PROCESO_GRADO_API_TOKEN` |
| APIs ofrecidas (nosotros) | `/api/v1/estudiantes/*`, `/api/v1/carnes/{codigo}/vigencia` | REAL | `svc_...` en `clientes_servicio` (Argon2id) |

## 7. Mantenimiento del inventario

- Al agregar/quitar un servicio: actualizar la tabla §1 **en el mismo
  commit** que el cambio de `docker-compose*.yml`.
- Al cambiar una versión de imagen o dependencia mayor: actualizar §5 y
  [`licencias.md`](licencias.md).
- Los secretos **nunca** van en este documento (solo nombres de
  variables).
