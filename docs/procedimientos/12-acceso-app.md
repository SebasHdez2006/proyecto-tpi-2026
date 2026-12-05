# Procedimiento 12 — Todas las formas de acceder a la app

> Caso: necesitas entrar a la aplicación — desde la VPN del grupo, desde el
> propio servidor, en modo desarrollo, o te preguntas cómo será el acceso
> público (internet). Este manual reúne **todas las vías de acceso** según
> el escenario.
>
> Estado actual: **modo INTRANET** — la app solo es alcanzable dentro de la
> VPN del grupo (o en el propio equipo servidor). El modo INTERNET es
> referencia futura (§5).

## 0. Tabla rápida — todas las URLs

| # | URL | Desde dónde | Estado |
|---|---|---|---|
| 1 | `https://10.77.2.100:9443` | Cualquier equipo con VPN `HUB_GRUPO2` | ✅ **La oficial** |
| 2 | `http://10.77.2.100:8080` | Ídem — redirige a :9443 | ✅ |
| 3 | `https://localhost:9443` | El propio equipo servidor (sin VPN) | ✅ |
| 4 | `http://localhost:8080` | Ídem — redirige a :9443 | ✅ |
| 5 | `https://10.77.2.100.nip.io:9443` | VPN (dominio provisional) | ⚠️ evaluado, no oficial |
| 6 | PWA instalada | Teléfono con VPN — icono "Carné UES" | ✅ |
| 7 | `http://localhost:5173` | Dev frontend (Vite) | ✅ dev |
| 8 | `http://localhost:4173` | Preview del build (`dist/`) | ✅ dev |
| 9 | `http://localhost:8001` | API cruda app1 (solo con `.dev.yml`) | ⚠️ tests |
| 10 | `https://<dominio>/` | Público — **futuro INTERNET** | ❌ no desplegado |

Las mismas vías como grafo de acceso:

```mermaid
flowchart LR
    subgraph origen["Desde dónde entras"]
        VPN["Equipo con VPN<br/>HUB_GRUPO2 → IP 10.77.2.x"]
        SRV["El propio servidor<br/>(localhost)"]
        DEVM["Dev local<br/>(sin Docker)"]
        PUB["Internet público<br/>(futuro INTERNET)"]
    end
    VPN -->|":9443 · :8080→redirect"| NGX["nginx :9443<br/>estáticos PWA + /api"]
    SRV -->|":9443 · :8080"| NGX
    DEVM -->|":5173 vite dev"| VITE["Vite dev server"]
    DEVM -->|":4173 preview dist"| PREV["vite preview"]
    DEVM -->|":8001 solo con .dev.yml"| API1["app1 API cruda"]
    PUB -.->|"sin ruta hoy"| NGX
    NGX -->|"round-robin"| APPS["app1 · app2 · app3 :8000"]
    VITE --> APPS
    PREV --> APPS
```

---

## 1. Acceso por la VPN del grupo (INTRANET — el de hoy)

### Requisitos

1. **Cliente SoftEther VPN** instalado
   (`C:\Program Files\SoftEther VPN Client`).
2. Conexión al servidor `vpn-ues.vpnazure.net:443`, hub `HUB_GRUPO2`,
   con un usuario `g2_*` del grupo (ver `secrets/credenciales.md` §2).
3. Al conectar recibes IP `10.77.2.x` por DHCP — la app vive en `.100`
   (el equipo del coordinador).

### URLs

- **App**: `https://10.77.2.100:9443`
- **Redirect**: `http://10.77.2.100:8080` → lleva a :9443 automáticamente
- **Verificar que sigues llegando**: `curl -k https://10.77.2.100:9443/api/v1/health`

### El certificado autofirmado

El cert se generó con `CN=localhost` + SAN `localhost`/`127.0.0.1`
(**no incluye `10.77.2.100`**) → el navegador avisa "no seguro". Es
esperado y se acepta **una vez por dispositivo**:

- **Chrome/Edge**: click en "Avanzado" → "Continuar a … (no seguro)".
- **Firefox**: "Aceptar el riesgo y continuar".
- **Teléfono (Chrome/Safari)**: mismo flujo; si no deja, abrir en
  navegador normal (no en la PWA).

> En `https://localhost:9443` **no hay advertencia** — el cert sí cubre
> `localhost`. Por eso en el propio servidor se entra sin sustos.

### Si la IP del servidor cambió

La IP `.100` la asigna el SecureNAT del hub por DHCP; al reconectar la VPN
puede cambiar. Verificar y usar la nueva:

```bat
ipconfig | findstr "10.77"     :: tu IP de VPN
```

La IP **del servidor** (`.100`) se consulta desde el propio equipo con
Docker (`ipconfig` en la máquina coordinadora) — si cambió, la URL pasa a
ser `https://10.77.2.NUEVA:9443` y hay que avisar al grupo.

### Dominio provisional (evaluado)

`https://10.77.2.100.nip.io:9443` resuelve a la IP (el DNS de la VPN
resuelve dominios externos) — pero el cert sigue autofirmado, así que
**no aporta** sobre la IP directa. Queda como opción si se quiere una URL
"bonita" temporal.

### Instalar como app (PWA)

En el teléfono con VPN conectada: abrir `https://10.77.2.100:9443` →
"Agregar a pantalla de inicio" / "Instalar app". El icono "Carné UES"
abre la app a pantalla completa; funciona offline para lecturas en caché
(ver `manuales/usuario.md` §8).

## 2. Acceso en el propio equipo servidor (sin VPN)

El equipo `10.77.2.100` **es esta misma PC** — con Docker Desktop arriba,
el stack responde en localhost sin necesidad de VPN:

| URL | Notas |
|---|---|
| `https://localhost:9443` | La app completa (nginx + estáticos + balanceo). **Sin advertencia de cert** (SAN incluye localhost) |
| `http://localhost:8080` | Redirect → :9443 |
| `https://localhost/api/v1/...` | Solo si `HTTPS_PORT=443` — con 9443 usar el puerto explícito |

> Ojo: `vpnserver_x64` local ocupa el **443** del host — por eso la app
> publica en **9443**, no en 443. Si ese proceso se detiene se podría
> usar `HTTPS_PORT=443` para una URL limpia.

### API directa de un nodo (solo con override dev)

```sh
cd deploy
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
# app1 queda publicada en http://localhost:8001 (FastAPI crudo, sin nginx)
```

Sirve para pruebas de carga (`tests/load/nodes.js` con k6) y debug —
**no** es una vía de usuario (sin frontend, sin balanceo, HTTP plano).
El mismo override expone Postgres en `55432` y Redis en `56379` para
correr el seed/tests desde el host.

## 3. Desarrollo del frontend contra el deploy

Para trabajar en `frontend/` sin levantar el stack local, el dev server
de Vite puede apuntar a la API desplegada (CORS ya permite
`http://localhost:5173` — está en `CORS_ALLOWED_ORIGINS`):

```sh
cd frontend
VITE_API_BASE=https://10.77.2.100:9443/api/v1 npm run dev
# → http://localhost:5173  (aceptar el cert autofirmado una vez)
```

O contra el preview del último build:

```sh
npm run build && npm run preview   # → http://localhost:4173
# con la misma variable VITE_API_BASE si se quiere pegarle al deploy
```

> Sin `VITE_API_BASE`, `/api/v1` es relativo y el dev server no tiene
> proxy → las llamadas fallan. Alternativa: levantar el stack Docker
> local y entrar por `https://localhost:9443` (recomendado para probar
> cambios de backend también).

## 4. Servicios internos de la misma infraestructura (contexto)

Dentro de la VPN también viven los servicios del ecosistema campus — no
son "la app" pero comparten el acceso:

| Servicio | URL | Para qué |
|---|---|---|
| DNS admin Technitium | `https://dns.campus.dpdns.org:5380` | Zona DNS interna (pendiente: registro A del dominio definitivo) |
| IdP Keycloak campus | `https://idp.campus.dpdns.org:8443` | OIDC institucional — realm `campus` (pendiente docente, proc. 01) |
| App referencia docente | `https://registro.campus.dpdns.org:8443` | App de referencia del ecosistema |

Y en local, el perfil `idp` del compose levanta un **Keycloak de pruebas
YA EN USO** (es el IdP real del login actual):

```sh
cd deploy
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
# → http://10.77.2.100:8081  (credenciales admin en secrets/credenciales.md §4; realm tpi115, cliente carne-pwa)
```

> El Keycloak local mapea **`8081:8080`** (8080 lo ocupa nginx `HTTP_PORT`) y
> `KC_HOSTNAME=http://10.77.2.100:8081` para que el `iss` sea estable.
> Usuarios de prueba: `oidc.estudiante`/`oidc.encargado`/`oidc.admin`
> (claves en `scripts/oidc/keycloak_setup.py`). Verificación:
> `python scripts/oidc/test_oidc_e2e.py`.

## 5. Acceso INTERNET (futuro — no desplegado aún)

Cuando el docente entregue dominio + cert + IdP (proc. `01`), el acceso
público será:

| URL prevista | Notas |
|---|---|
| `https://registro-g2.campus.dpdns.org/` | Subdominio pedido al docente — cert válido, puerto 443 limpio |
| `https://app.ejemplo.com/` | Placeholder del override `.internet.yml` (`DOMAIN`) |

### Qué cambia para llegar ahí (todo config, cero código)

1. `deploy/certs/server.crt|key` → cert real (Let's Encrypt / CA campus).
2. `deploy/.env` → `DOMAIN=<fqdn>`, `HTTPS_PORT=443` (si el 443 queda libre).
3. `deploy/env/.env` → `APP_ENV_MODE=INTERNET`, `APP_ENTORNO=PRODUCCION`,
   `INTEGRACION_MODO=REAL`, `AUTH_*`/`IDENTIDAD_API_URL` del IdP real,
   tokens de Colecturía/Biblioteca/Catálogos, `CORS_ALLOWED_ORIGINS`.
4. `docker compose -f docker-compose.yml -f docker-compose.internet.yml up -d --build`.

> En `PRODUCCION` el modo STUB queda **prohibido**: sin IdP y APIs reales
> la app responde 503 a propósito. Detalle completo en proc. `05`.

Mientras tanto, **no hay acceso por internet público** — la app solo vive
en la VPN del grupo y en el localhost del servidor.

## 6. Troubleshooting de acceso

| Síntoma | Causa | Solución |
|---|---|---|
| "No se puede acceder" / timeout | VPN desconectada o usuario `g2_*` inválido | Reconectar SoftEther; verificar usuario/clave (proc. 04) |
| La IP `.100` ya no responde | El servidor reconectó VPN y cambió de IP | `ipconfig` en el equipo coordinador → nueva URL §1 |
| Advertencia de cert | Autofirmado (SAN no cubre `10.77.2.100`) | Aceptar una vez por dispositivo (§1) |
| En `localhost:9443` también advierte | Raro — el cert sí cubre localhost | Verificar que `deploy/certs/` tenga el cert generado por el entrypoint |
| `http://…:8080` no redirige | nginx no levantó o puerto cambiado | `docker compose ps` + `logs nginx`; verificar `HTTP_PORT` en `deploy/.env` |
| 502 Bad Gateway | Apps arrancando o caídas | Esperar ~30 s tras recreate; `docker compose ps` + `logs app1` |
| PWA no instala | SW no registrado / cert no aceptado del todo | Aceptar el cert en el navegador normal primero, luego instalar |
| Dev server no pega a la API | Falta `VITE_API_BASE` | §3 — exportar la variable antes de `npm run dev` |
| Quiero entrar sin VPN desde otro equipo | No hay ruta a `10.77.2.x` | Solo VPN `HUB_GRUPO2` o pedir IP fija en el hub (proc. 04 §2) |

## 7. Checklist "¿por dónde entro?"

- **Soy del grupo, en mi casa/oficina** → VPN `HUB_GRUPO2` → `https://10.77.2.100:9443`
- **Estoy en el PC del coordinador** → `https://localhost:9443` (sin VPN)
- **Quiero probar la app en mi teléfono** → VPN en el teléfono → misma URL → instalar PWA
- **Quiero desarrollar el frontend contra datos reales** → `VITE_API_BASE=…:9443/api/v1 npm run dev`
- **Quiero la API cruda / tests de carga** → override `.dev.yml` → `http://localhost:8001`
- **Quiero el modo internet público** → aún no existe — proc. `01` + proc. `05`
