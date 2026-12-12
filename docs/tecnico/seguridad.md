# Seguridad

> Estado: **Aprobado**. Documenta los mecanismos de autenticación,
> autorización, sesiones, transporte y manejo de secretos **tal como están
> implementados**.

## 1. Modelo de autenticación

```mermaid
flowchart TB
    subgraph Cliente["Navegador"]
        C1[Cookie carne_sesion<br/>HttpOnly · SameSite=Strict]
        C2[Cookie carne_rt<br/>opcional]
        C3[Cookie carne_oidc_tx<br/>state/nonce/PKCE binding · temporal]
    end
    subgraph Backend["FastAPI (deps.py)"]
        JWT[Valida JWT<br/>JWKS RS256 / HS256 dev]
        SES[Sesión viva en Redis<br/>sesion:&lt;sid&gt; → sub/rol/jti]
        CUENTA[cuentas.activa?<br/>+ rol]
    end
    subgraph Datos["PostgreSQL"]
        TAB[cuentas + titulares]
    end

    C1 --> JWT
    JWT --> SES
    SES --> CUENTA
    CUENTA --> TAB
    C2 -.->|renovar| SES
```

| Símbolo | Significado |
|---|---|
| `[Texto]` | Capa del sistema |
| `-->` | Validación en cadena |
| `-.->` | Uso secundario |

**Doble credencial aceptada** (BFF):

1. `Authorization: Bearer <jwt>` — valida firma (JWKS/HS256), `aud`, `iss`,
   `jti` no revocado **y** sesión viva en Redis.
2. Cookie `carne_sesion` — contiene solo `sid`; los datos se leen de Redis.

Ambas exigen que `cuentas.sub` exista y `activa=true` → la autorización
final es por **rol** en cada endpoint.

## 2. Cookies y transporte

| Cookie | Contenido | Flags |
|---|---|---|
| `carne_sesion` | `sid.f` (el `sid` es la llave en Redis) | `HttpOnly`, `Secure` (solo en `APP_ENV_MODE=INTERNET`), `SameSite=Strict`, `Path=/`, `Max-Age=8h` |
| `carne_rt` | refresh token del IdP, solo si el proveedor lo entrega | mismos flags |
| `carne_oidc_tx` | binding opaco de la transacción OIDC | `HttpOnly`, `Secure` en INTERNET, `SameSite=Strict`, `Path=/api/v1/sesion`, TTL corto |

- **`HttpOnly`**: el JS del frontend no puede leerla → mitiga robo por XSS.
- **`SameSite=Strict`**: no viaja en requests cross-site → mitiga CSRF.
- **`Secure`**: solo se marca en modo INTERNET (en la VPN/intranet con cert
  autofirmado el navegador podría rechazarla; por eso va por `APP_ENV_MODE`).
- **TLS obligatorio**: nginx termina HTTPS; el redirect 80→443 evita tráfico
  claro.
- En el despliegue Campus no se emite `carne_rt`: `AUTH_REFRESH_ENABLED=false`
  porque el IdP no anuncia refresh token. El indicador de reautenticación que
  usa el frontend tras un error o cierre solo vive en `localStorage` y no
  contiene tokens, `sub` ni `code_verifier`.

### Caché de la PWA: riesgo pendiente

`frontend/vite.config.js` registra una ruta Workbox `NetworkFirst` para
`/api/*` (solo GET por defecto), con timeout de red de 5 s y retención de
5 min. Esto incluye respuestas autenticadas como `/api/v1/mi-expediente` y
`/api/v1/sesion/actual`. La caché se identifica por URL, no por la cookie de
sesión, y el cierre de sesión en `App.jsx` no la purga. En un dispositivo
compartido o al cambiar de cuenta, Workbox puede devolver datos cacheados de
otra sesión si la red tarda o no responde. El comportamiento offline de
lecturas autenticadas **no debe usarse con datos personales reales hasta
limitar la caché o purgarla por sesión**.

## 3. Autorización — RBAC + aislamiento por titular

| Capa | Mecanismo | Dónde |
|---|---|---|
| Roles | `exigir_staff`, `exigir_admin`, `exigir_roles(*roles)` | `core/deps.py` |
| Titular propio | `titular_del_actor` resuelve `titular_id` desde `cuentas`, **nunca del body** (RN-25) | `core/deps.py` |
| Campos | `PATCH /titulares/{tid}` rechaza campos no editables por el rol → `ERR_CAMPO_BLOQUEADO` | `routers/titulares.py` |
| Servicios | `servicio_actual` valida `Bearer` contra `clientes_servicio` (Argon2id) | `core/deps.py` |

Roles: `ESTUDIANTE`, `DOCENTE`, `EMPLEADO` (solo lo suyo) · `ENCARGADO`
(staff: gestión de trámites) · `ADMINISTRADOR` (+ `/entorno`, `/bitacora`).

## 4. Sesiones centralizadas y revocación

- La sesión vive en **Redis** (`sesion:<sid>` → `{sub, rol, jti}`, TTL 8 h).
- `jti` revocados se guardan aparte → un access token concreto muere aunque
  la sesión siga viva.
- `POST /sesion/cierre` borra la sesión, revoca el jti, elimina
  `carne_sesion`, `carne_rt` y `carne_oidc_tx`, y responde `Cache-Control:
  no-store` → **efecto inmediato en cualquier nodo**. Solo devuelve
  `idp_logout_url` si el proveedor lo configura; Campus no ofrece logout
  global. El frontend marca la próxima autenticación y solicita
  `prompt=login` para cambiar de cuenta.
- `POST /sesion/renovar` solo se usa con un proveedor que entregue refresh
  token. En Campus queda deshabilitado; en STUB y en el respaldo Keycloak
  conserva el camino de desarrollo documentado.

## 5. Rate limiting (RNF-07)

Middleware en `main.py`, ventana fija en Redis por IP:

| Endpoint | Límite |
|---|---|
| `POST /api/v1/sesion` (login) | **5/min** por IP |
| Resto de la API | **30 req/s** por IP |

- Claves `rl:login:<ip>` / `rl:api:<ip>` con `EXPIRE` por ventana.
- La IP es la del **cliente real**: nginx envía `X-Forwarded-For` y los
  apps corren uvicorn con `--proxy-headers`. Sin eso la clave sería la IP
  interna del contenedor nginx y el límite sería global para todos.
- **Fail-open**: si Redis no responde, no bloquea (disponibilidad >
  rate-limit en este contexto).
- Exceso → `429 ERR_DEMASIADAS_PETICIONES`.

## 6. Cabeceras de seguridad y request-id

`request_id_middleware` agrega a toda respuesta:

| Cabecera | Valor | Contra |
|---|---|---|
| `X-Request-ID` | UUID propagado | Trazabilidad extremo a extremo |
| `X-Content-Type-Options` | `nosniff` | MIME sniffing |
| `X-Frame-Options` | `DENY` | Clickjacking |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Fuga de URLs |
| `Content-Security-Policy` | `default-src 'self'` | XSS / carga externa |

## 7. Secretos y credenciales

| Secreto | Dónde vive | Nunca en |
|---|---|---|
| `AUTH_CLIENT_SECRET` | `deploy/env/.env` | frontend, git |
| `CARNE_QR_HMAC_SECRET` | `deploy/env/.env` | git — firma el QR del carné |
| `SERVICE_API_KEY` (fallback dev) | `deploy/env/.env` | git |
| `*_API_TOKEN` (Colecturía/Biblioteca/…) | `deploy/env/.env` | git |
| `DATABASE_URL`, `REDIS_URL` | `deploy/env/.env` | git |
| Passwords DB (`tpi115`, `app_user`) | `deploy/env/.env` | git |
| API keys `svc_...` | Solo hash Argon2id en `clientes_servicio`; en claro solo en `database/secrets/service_credentials.local.txt` | git, logs |
| Claves VPN del grupo | Gestor de contraseñas del equipo | git, docs públicas |
| Cert TLS real | `deploy/certs/` (cuando el docente lo entregue) | git (`*.crt/*.key` ignorados) |

**Reglas**:
- `.env` y `database/secrets/` están gitignored; las plantillas por entorno
  (`env/.env.internet`, `.intranet`) **sí** se versionan sin valores reales.
- En `APP_ENTORNO=PRODUCCION` el modo STUB se desactiva → sin IdP real ni
  APIs reales configuradas, el sistema responde 503 en vez de fingir.

## 8. Integridad y auditoría

- **QR del carné**: payload firmado con HMAC-SHA256
  (`CARNE_QR_HMAC_SECRET`) → `GET /carnes/{codigo}/verificacion` detecta
  adulteraciones.
- **Fotos**: `checksum_sha256` del binario en `fotografia_archivos` →
  integridad del archivo almacenado.
- **Bitácora**: `bitacora_auditoria` es **append-only por trigger** (UPDATE/
  DELETE prohibidos a nivel BD) → registro inmutable de acciones sensibles
  (login, emisión de trámites, cambios de estado).
- **Auditoría de datos**: `creado_por`/`modificado_por`/`ip_origen` en las
  tablas de negocio → quién y desde dónde.
- **Consumo de la API**: `consumo_api` registra cada petición (IP de origen,
  ruta, método, status, duración, user-agent) — la escriben los nodos app
  vía middleware, no el monitor. Es observabilidad, no auditoría de negocio:
  no contiene credenciales ni payloads.

## 9. Superficie de ataque — notas honestas

| Punto | Estado | Comentario |
|---|---|---|
| Cert autofirmado | ⚠️ | Aceptable en PoC/VPN; el cert real del docente lo resuelve |
| Redis sin auth | ⚠️ | Solo red Docker interna; no expuesto al host |
| `verify=False` en TLS INTRANET | ⚠️ deliberado | `APP_ENV_MODE=INTRANET` acepta certs de CA interna (step-ca) |
| Caché PWA de GET autenticados | ⚠️ pendiente | Workbox guarda por URL hasta 5 min; no está ligada a la identidad y no se borra al cerrar sesión |
| Segmentación Docker | ✅ | nginx comparte solo la red de borde con app1/2/3; PostgreSQL y Redis quedan en `backend`, accesibles únicamente por los nodos app |
| JWT HS256 dev | ⚠️ | Solo STUB/DESARROLLO; con JWKS real es RS256 asimétrico |
| Rate-limit fail-open | ⚠️ deliberado | Si Redis cae, la API sigue (disponibilidad) |
| Cookies `Secure` off en INTRANET | ⚠️ | El flag solo se marca en INTERNET; en la VPN el canal ya es VPN+cifrado |
| Sin CSP estricta de scripts | ⚠️ | `default-src 'self'` cubre lo básico; la SPA no usa inline |

> Estos puntos son decisiones conscientes para la PoC, no descuidos: cada
> uno está justificado arriba o se resuelve con la configuración real del
> ecosistema cuando el docente entregue cert + IdP.
