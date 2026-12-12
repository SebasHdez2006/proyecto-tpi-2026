# Arquitectura del sistema (tal como está construida)

> Estado: **Aprobado**. Describe la arquitectura **implementada**, no la
> objetivo de Fase 0 (`curso/fase0/arquitectura.md` documenta el diseño de
> referencia; aquí se explica cómo funciona de verdad cada pieza).

## 1. Vista de componentes

```mermaid
flowchart TB
    U[Usuario<br/>PWA en smartphone/desktop]
    subgraph Red["Red de la VPN UES (10.77.0.0/16)"]
        NG[Nginx :9443<br/>TLS + estáticos + proxy /api]
    end
    subgraph Host["Equipo del coordinador (Docker)"]
        A1[app1:8000<br/>FastAPI + NODE_ID=app1]
        A2[app2:8000<br/>FastAPI + NODE_ID=app2]
        A3[app3:8000<br/>FastAPI + NODE_ID=app3]
        RD[(Redis 7<br/>sesiones + rate limit + AOF)]
        PG[(PostgreSQL 16<br/>12 tablas + volumen)]
    end
    IDP[IdP OIDC Campus<br/>10.77.1.10:8444 · CA Campus]
    EXT[APIs otros equipos<br/>Colecturía · Biblioteca · Catálogos]

    U -->|HTTPS| NG
    NG -->|round-robin :8000| A1
    NG --> A2
    NG --> A3
    A1 --> RD
    A2 --> RD
    A3 --> RD
    A1 --> PG
    A2 --> PG
    A3 --> PG
    A1 -.->|canje code→token| IDP
    A2 -.-> IDP
    A3 -.-> IDP
    Cluster2[A1/A2/A3] -.->|REST + Bearer| EXT
```

| Símbolo | Significado |
|---|---|
| `[Texto]` | Servicio/proceso |
| `[(Texto)]` | Almacén de datos |
| `-->` | Tráfico principal (HTTPS, SQL, Redis) |
| `-.->` | Integración saliente configurable |
| `subgraph` | Frontera: red VPN / host Docker |

**Regla de oro**: los nodos de aplicación son **stateless**. Todo el estado
compartido vive en PostgreSQL (datos) o Redis (sesiones). Por eso el
balanceo es round-robin simple **sin sticky sessions** — cualquier nodo
atiende cualquier petición en cualquier orden.

## 2. Ciclo de vida de una petición autenticada

```mermaid
sequenceDiagram
    participant N as Navegador (PWA)
    participant G as Nginx :9443
    participant A as App (app1/2/3)
    participant R as Redis
    participant P as PostgreSQL

    N->>G: GET /api/v1/mi-expediente<br/>Cookie: carne_sesion=sid.f
    G->>A: proxy_pass (round-robin)
    A->>A: rate_limit? (INCR rl:api:ip en Redis)
    A->>R: GET sesion:<sid> → {sub, rol, jti}
    alt sesión viva
        R-->>A: datos de sesión
        A->>P: SELECT cuenta+titular (rol, titular_id)
        P-->>A: Actor{kind=usuario, rol, cuenta_id}
        A-->>N: 200 + datos del expediente
    else sin sesión / expirada
        R-->>A: (vacío)
        A-->>N: 401 ERR_TOKEN_REVOCADO (formato error único)
    end
```

Puntos clave:

- **La cookie `carne_sesion` no contiene datos del usuario**: solo el `sid`
  (y un sufijo `.f`). Los datos reales (`sub`, `rol`, `jti`) viven en Redis.
- **Autorización en dos capas**: `deps.py` resuelve el `Actor` (quién eres)
  y los routers exigen roles (`exigir_staff`, `exigir_admin`, `exigir_roles`)
  o resuelven el titular desde la cuenta (RN-25: `titular_id` nunca viene
  del cuerpo de la petición).
- **Idempotencia**: `POST /carnes` y `POST /cartas-egresado` aceptan
  `idempotency_key` (UUID único en BD) → reintentos no duplican trámites.

## 3. Flujo de login (BFF + sesión centralizada)

```mermaid
sequenceDiagram
    participant N as Navegador
    participant G as Nginx
    participant A as Backend
    participant I as IdP OIDC Campus
    participant R as Redis
    participant P as PostgreSQL

    N->>I: redirect authorize (code_challenge S256 + state)
    I-->>N: redirect ?code=...&state=...
    N->>A: POST /api/v1/sesion {code, code_verifier, redirect_uri?}
    A->>I: POST /token (grant authorization_code + client_secret)
    I-->>A: {access_token} (sin refresh en Campus)
    A->>P: SELECT cuentas WHERE sub=...
    A->>R: SET sesion:<sid> {sub,rol,jti} EX 28800
    A->>P: UPDATE cuentas.ultimo_acceso_en
    A-->>N: Set-Cookie: carne_sesion=sid.f
    N->>A: requests siguientes con cookie
```

- **Hoy (OIDC real Campus)**: `IDENTIDAD_API_URL` apunta al endpoint Campus
  (`https://10.77.1.10:8444/oidc`); el frontend hace authorize+PKCE y el
  backend canjea el `code` en `/token` con `client_secret_basic` +
  `redirect_uri`. La CA Campus se monta en los tres nodos.
- **Fallback STUB** (solo si `IDENTIDAD_API_URL` está vacío y
  `APP_ENTORNO≠PRODUCCION`): el "código" ES el identificador
  (`estudiante_test`, `ST24001`…) y el backend firma un JWT HS256 de
  desarrollo — con IdP configurado ese camino queda inalcanzable.
- **Renovación**: Campus no entrega refresh token, por lo que
  `AUTH_REFRESH_ENABLED=false` y no se llama al grant de refresh. En el
  respaldo Keycloak/STUB se conserva el camino de renovación documentado.
  `POST /sesion/cierre` borra la sesión, revoca el jti y elimina las cookies
  locales → efecto inmediato en cualquier nodo. Como Campus no ofrece logout
  global, el siguiente login con otra cuenta añade `prompt=login`.

## 4. Balanceo y resiliencia

```mermaid
flowchart LR
    N[Nginx upstream app_cluster] -->|req 1| A1[app1]
    N -->|req 2| A2[app2]
    N -->|req 3| A3[app3]
    N -->|req 4| A1
    N -.->|si app2 falla:<br/>error/timeout/502/503| A3[otro nodo]
```

- Estrategia: **round-robin** (default de nginx). `least_conn` está
  documentado como alternativa en el propio `nginx.conf`.
- `proxy_next_upstream error timeout http_502 http_503`: si un nodo no
  responde, nginx reintenta en otro **sin que el cliente note nada**.
- nginx envía `X-Forwarded-For`/`X-Real-IP` y los apps corren uvicorn con
  `--proxy-headers`: el rate-limit por IP y la `ip_origen` de la bitácora
  registran la IP real del cliente, no la del contenedor nginx.
- El middleware más externo (`consumo_middleware`) registra cada petición
  en `consumo_api` — quién consume la API, endpoint, status y duración —
  de forma best-effort y en segundo plano (ver `observabilidad.md` §3).
- Comprobación empírica: `GET /api/v1/info` devuelve `node_id`
  (`app1`/`app2`/`app3`) rotando; `tests/load/nodes.js` (k6) lo mide.

## 5. PWA y comportamiento offline

```mermaid
flowchart TB
    subgraph SW["Service Worker (Workbox)"]
        NF[NavigateFallback → index.html<br/>denylist: /api/*]
        RC[RuntimeCaching /api/*<br/>NetworkFirst 5s, 50 entradas, 5min]
    end
    subgraph App["App.jsx"]
        V[Renderiza vistas]
        API[api.js → fetch /api/v1]
    end
    SW --> App
    API -->|online| NG[Nginx → clúster]
    API -->|offline + caché fresca| RESP[Respuesta cacheada]
    API -->|offline sin caché| ERR[ApiError → UI muestra error]
```

- **Offline**: el shell (HTML/JS/CSS/íconos) carga siempre; los GET de
  `/api/*` se sirven de caché si tienen <5 min (NetworkFirst). La regla
  incluye rutas autenticadas; Workbox cachea por URL, no por cookie, y el
  logout no vacía esa caché. Es un pendiente de seguridad: no usar datos
  personales reales ni perfiles compartidos hasta limitarla o purgarla.
- ** Escrituras** (citas, fotos, trámites): requieren conexión — no hay cola
  de escrituras offline implementada (mejora pendiente documentada).
- `autoUpdate`: nueva versión del SW se activa en la próxima visita.

## 6. Topología de despliegue (VPN del grupo)

```mermaid
flowchart TB
    subgraph Internet["Cualquier equipo con la VPN conectada"]
        PC[PC/celular del grupo<br/>o del docente]
    end
    subgraph SoftEther["vpn-ues.vpnazure.net (140.84.162.54:443)"]
        HUB[HUB_GRUPO2<br/>SecureNAT clientes DHCP 10.77.2.100-253]
    end
    subgraph PCCoord["Equipo coordinador (10.77.2.10)"]
        direction TB
        subgraph Docker["Docker Desktop"]
            NG2[Nginx :8080/:9443]
            A1[app1] --- A2[app2] --- A3[app3]
            RD2[(Redis)] --- PG2[(Postgres)]
        end
    end
    PC -->|SoftEther client| HUB
    HUB -->|L3| PCCoord
    PC -->|"https://registro.campus.dpdns.org:8443"| PROXY["Proxy ecosistema<br/>10.77.0.3 (Caddy)<br/>TLS *.campus.dpdns.org"]
    PROXY -->|"→ :9443"| NG2
    PC -.->|"fallback directo :9443 (cert interno)"| NG2
```

- El **servidor VPN del aula** (`vpn-ues.vpnazure.net`) es infraestructura de
  la UES; nuestro equipo es **cliente** del hub `HUB_GRUPO2`.
- El **servidor SoftEther local** (`vpnserver_x64`, PID del host) ocupa el
  443 → nginx publica en 8080/9443.
- Detalle completo del montaje: [`vpn/DESPLIEGUE-VPN.md`](../vpn/DESPLIEGUE-VPN.md).

## 7. Fronteras y confianza

| Frontera | Qué cruza | Control |
|---|---|---|
| Navegador ↔ Nginx | HTTPS + cookies `SameSite=Strict` | TLS, cabeceras de seguridad |
| Nginx ↔ apps | HTTP interno `:8000` | Comparten la red Docker `backend` |
| Apps ↔ PostgreSQL | SQLAlchemy | Usuario `app_user` mínimo privilegio |
| Apps ↔ Redis | Protocolo Redis | Red `backend`, sin auth; nginx también está conectado a esa red |
| Apps ↔ IdP | canje OIDC / JWKS | `client_secret` en BFF, nunca en navegador |
| Apps ↔ APIs externas | REST + `Bearer <api_key>` | Timeout 5 s, reintentos solo GET |
| Servicios externos ↔ nosotros | `Authorization: Bearer svc_...` | Hash Argon2id en `clientes_servicio` |

## 8. Decisiones estructurales (por qué así)

| Decisión | Motivo |
|---|---|
| 3 nodos stateless + Redis | RNF: balanceo visible y sesión compartida sin sticky |
| Postgres centralizado | ACID para trámites (carnés, cartas, citas con cupo) |
| Cookie de sesión en vez de JWT en cada request | Revocación inmediata al cerrar sesión |
| BFF (backend canjea el code) | `client_secret` jamás en el navegador (OIDC confidential) |
| STUB/REAL por `.env` | Un solo código para internet/intranet/pruebas |
| Nginx como único | TLS en un punto, estáticos + proxy + fallback SPA |
| `schema_v2.sql` + Alembic `0001_esquema_v2` | El DDL es la fuente de verdad (triggers/CHECKs que Alembic no expresa); la migración baseline lo ejecuta literal y las siguientes versiones evolucionan el esquema |
