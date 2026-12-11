# Modelo de amenazas (Threat Model — STRIDE ligero)

> Estado: **En revisión**. Análisis STRIDE sobre la arquitectura **real**
> (`arquitectura.md`, `seguridad.md`). No pretende exhaustividad
> corporativa: cubre los activos críticos del proyecto y mapea cada
> amenaza a su control implementado o riesgo residual aceptado.

## 1. Activos críticos

| Activo | Sensibilidad | Dónde vive |
|---|---|---|
| Datos personales del titular (nombre, DUI, dirección, teléfono, correo) | 🔴 Personal | `titulares`, `datos_academicos` |
| Fotografías de personas | 🔴 Personal/biométrico-adjacente | `fotografia_archivos` (binario) |
| Sesiones y credenciales | 🔴 | Redis (`sesion:*`, `rl:*`), cookies |
| Secretos de integración (`*_API_TOKEN`, `AUTH_CLIENT_SECRET`, `CARNE_QR_HMAC_SECRET`) | 🔴 | `deploy/env/.env`, `secrets/` |
| Integridad de trámites (carnés, cartas, bitácora) | 🟠 | PostgreSQL |
| Disponibilidad del servicio | 🟠 | Todo el stack |

## 2. Amenazas STRIDE por componente

### 2.1 Navegador / PWA

| Amenaza | STRIDE | Control implementado | Residual |
|---|---|---|---|
| Robo de sesión por XSS | S / I | Cookie `HttpOnly` + `SameSite=Strict` + CSP `default-src 'self'` | ⚠️ CSP no estricta de scripts (aceptado, `seguridad.md` §9) |
| CSRF | T | `SameSite=Strict` en cookies | Bajo |
| Caché de datos sensibles offline / cambio de cuenta | I | Workbox aplica `NetworkFirst` a los GET de `/api/*`, incluidas rutas autenticadas; cachea por URL y no la purga al cerrar sesión | ⚠️ Alto hasta limitarla o borrarla por sesión; no usar con datos reales en dispositivos compartidos |
| Suplantación de carné físico | S | QR firmado HMAC-SHA256 (`CARNE_QR_HMAC_SECRET`) + `/verificacion` | Bajo |

### 2.2 Nginx (borde)

| Amenaza | STRIDE | Control | Residual |
|---|---|---|---|
| Tráfico en claro | I | TLS 1.2/1.3 obligatorio, redirect 80→443, HSTS | Cert autofirmado en PoC ⚠️ |
| Clickjacking / MIME sniffing | T | `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy` | Bajo |
| DoS por fuerza bruta | D | Rate limit en app (no en nginx) | ⚠️ nginx no limita; la app sí (login 5/min, API 30/s) |
| Acceso desde un nginx comprometido a datos internos | E | Postgres/Redis no publicados al host, pero nginx comparte la red Docker `backend` con apps y datos | ⚠️ nginx comprometido tiene conectividad de red a los servicios de datos; separar nginx del segmento backend |

### 2.3 Apps FastAPI

| Amenaza | STRIDE | Control | Residual |
|---|---|---|---|
| Acceso no autorizado | E | RBAC por rol + `titular_del_actor` (titular_id nunca del body, RN-25) + `activa` en cada request | Bajo |
| Enumeración de usuarios | I | Errores genéricos + formato único con `request_id` | Bajo |
| IDOR (ver datos ajenos) | I | Aislamiento por `titular_id` resuelto server-side; staff explícito | Bajo |
| Inyección SQL | T | SQLAlchemy parametrizado + restricciones DDL | Bajo |
| Ataques a integraciones | S/E | Tokens por servicio, timeouts, reintentos solo GET, `verify` TLS en INTERNET | ⚠️ `verify=False` en INTRANET (deliberado para CA interna) |
| Suplantación de servicio | S | `Bearer svc_...` con hash Argon2id en `clientes_servicio` | Bajo |
| Manipulación de trámites | T | Idempotency keys, CHECKs DDL, bitácora append-only (trigger), `creado_por`/`ip_origen` | Bajo |
| Abuso de subida de archivos | D | `FOTO_MAX_MB`, formatos JPG/PNG, checksum SHA-256 | Bajo |

### 2.4 Redis y PostgreSQL

| Amenaza | STRIDE | Control | Residual |
|---|---|---|---|
| Sesiones robadas | S/I | Solo red Docker interna, sin auth | ⚠️ sin autenticación Redis (aceptado: no publicado al host) |
| Pérdida de datos | D | Volúmenes Docker + respaldo proc. 09; AOF en Redis | Postgres es SPOF ⚠️ (aceptado en alcance) |
| Manipulación de bitácora | T | Trigger append-only (UPDATE/DELETE prohibidos) | Bajo |
| Exposición de credenciales DB | S | `app_user` mínimo privilegio; `DATABASE_URL` solo en `.env` gitignored | Bajo |

### 2.5 IdP / identidad

| Amenaza | STRIDE | Control | Residual |
|---|---|---|---|
| Robo de `client_secret` | S | Solo en backend (BFF), nunca en frontend ni git | Bajo |
| Tokens sin firma válida | S | Validación JWKS RS256 + `iss`/`aud`/`exp`/`jti` | Bajo (HS256 solo en STUB/DESARROLLO ⚠️) |
| Sesión SSO persistente tras logout | S | RP-Initiated Logout con `id_token_hint` | Bajo |
| IdP caído | D | Login imposible → plan B documentado (riesgos.md §4, proc. 02) | ⚠️ dependencia externa |

### 2.6 VPN / red del grupo

| Amenaza | STRIDE | Control | Residual |
|---|---|---|---|
| Acceso no autorizado a la red | E | VPN SoftEther con credenciales del hub `HUB_GRUPO2` | Credenciales en gestor del equipo (no en docs) |
| Escucha en la VPN | I | SoftEther cifra el túnel; HTTPS extremo a extremo encima | Bajo |
| Servidor del grupo expuesto a internet | E | Todo sigue en red privada `10.77.0.0/16`; la ruta `registro.campus.dpdns.org:8443` es un proxy interno (IP privada `10.77.0.3`), no internet público | ✅ verificado dic-2026 |

## 3. Riesgos residuales aceptados (consciente)

| # | Riesgo | Justificación / mitigación futura |
|---|---|---|
| R-A1 | ~~Cert TLS autofirmado~~ **resuelto en la URL oficial** | El acceso por `registro.campus.dpdns.org:8443` usa el wildcard Let's Encrypt del proxy; el autofirmado solo queda en el fallback directo `10.77.2.10:9443` |
| R-A2 | Redis sin autenticación | Solo red Docker interna; no publicado al host ni a la VPN |
| R-A3 | `verify=False` TLS saliente | Ya no aplica en el modo activo (`APP_ENV_MODE=INTERNET` → `verify=True`); el respaldo INTRANET lo reactiva solo si se vuelve atrás |
| R-A4 | JWT HS256 en modo STUB | Solo DESARROLLO/PRUEBAS; inalcanzable con IdP real |
| R-A5 | Rate-limit fail-open | Disponibilidad > rate-limit si Redis cae (decisión documentada) |
| R-A6 | Cookies `Secure` | **Activo** en `APP_ENV_MODE=INTERNET` — solo viajan por HTTPS (la URL oficial ya lo es) |
| R-A7 | Postgres/Redis/nginx = SPOF | Alcance académico; mejora opcional: Sentinel/réplica (fase0/arquitectura.md) |
| R-A8 | Datos personales en PoC | Minimización: solo lo necesario para el dominio; política en `docs/politicas/privacidad-datos.md` |
| R-A9 | Caché PWA de GET autenticados | `NetworkFirst` almacena por URL y no se limpia al logout; acotar a respuestas públicas o limpiar/particionar por sesión antes de usar datos reales |
| R-A10 | Red Docker compartida con nginx | nginx puede alcanzar Redis/Postgres por `backend`; corregir la membresía de redes y verificar que solo apps/monitor accedan a los datos |

## 4. Trazabilidad

| Este modelo | Documento de controles |
|---|---|
| Autenticación, autorización, sesiones, cookies, rate-limit, secretos | [`seguridad.md`](seguridad.md) |
| Integridad de trámites y bitácora | `seguridad.md` §8 + `base-de-datos.md` |
| Riesgos operativos (caídas, VPN, DNS, pérdida de datos) | [`../manuales/riesgos.md`](../manuales/riesgos.md) |
| Recuperación y respaldo | [09-respaldo-y-restauracion.md](../procedimientos/09-respaldo-y-restauracion.md) |
