# Procedimiento 12 — Todas las formas de acceder a la app

> Caso: necesitas entrar a la aplicación — desde la VPN del grupo, desde el
> propio servidor, en modo desarrollo, o te preguntas cómo será el acceso
> público (internet). Este manual reúne **todas las vías de acceso** según
> el escenario.
>
> Estado actual: **modo INTERNET+PRUEBAS** — la URL oficial es
> `https://registro.campus.dpdns.org:8443/` (proxy reverso del ecosistema
> con cert válido; sigue requiriendo VPN porque las IPs son privadas).
> `https://10.77.2.10:9443` queda como acceso directo por IP dentro de la
> VPN. Detalle en proc. `05`.

## 0. Tabla rápida — todas las URLs

| # | URL | Desde dónde | Estado |
|---|---|---|---|
| 0 | `https://registro.campus.dpdns.org:8443` | VPN `HUB_GRUPO2` (u otro grupo de la red plana) — **proxy del ecosistema, cert válido** | ✅ **La oficial** |
| 1 | `https://10.77.2.10:9443` | Cualquier equipo con VPN `HUB_GRUPO2` — acceso directo, cert autofirmado | ✅ fallback VPN |
| 2 | `http://10.77.2.10:8080` | Ídem — redirige a :9443 | ✅ |
| 3 | `https://localhost:9443` | El propio equipo servidor (sin VPN) | ✅ |
| 4 | `http://localhost:8080` | Ídem — redirige a :9443 | ✅ |
| 5 | `https://10.77.2.10.nip.io:9443` | VPN (dominio provisional) | ⚠️ evaluado, no oficial |
| 6 | PWA instalada | Teléfono con VPN — icono "Carné UES" | ✅ |
| 7 | `http://localhost:5173` | Dev frontend (Vite) | ✅ dev |
| 8 | `http://localhost:4173` | Preview del build (`dist/`) | ✅ dev |
| 9 | `http://localhost:8001` | API cruda app1 (solo con `.dev.yml`) | ⚠️ tests |
| 10 | `https://registro.campus.dpdns.org/` (sin :8443) y `:443` | Reservados en el client OIDC por si el proxy publica también en 443 | ⏳ por confirmar |

Las mismas vías como grafo de acceso:

```mermaid
flowchart LR
    subgraph origen["Desde dónde entras"]
        VPN["Equipo con VPN<br/>HUB_GRUPO2 → IP 10.77.2.x"]
        OTRO["Otro equipo de la red plana<br/>10.77.x.x (otros grupos)"]
        SRV["El propio servidor<br/>(localhost)"]
        DEVM["Dev local<br/>(sin Docker)"]
    end
    PROXY["Proxy reverso del ecosistema<br/>10.77.0.3 · *.campus.dpdns.org"]
    VPN -->|"https://registro.campus.dpdns.org:8443"| PROXY
    OTRO -->|"misma URL"| PROXY
    VPN -->|":9443 directo (fallback)"| NGX["nginx :9443<br/>estáticos PWA + /api"]
    PROXY -->|"→ 10.77.2.10:9443"| NGX
    SRV -->|":9443 · :8080"| NGX
    DEVM -->|":5173 vite dev"| VITE["Vite dev server"]
    DEVM -->|":4173 preview dist"| PREV["vite preview"]
    DEVM -->|":8001 solo con .dev.yml"| API1["app1 API cruda"]
    NGX -->|"round-robin"| APPS["app1 · app2 · app3 :8000"]
    VITE --> APPS
    PREV --> APPS
```

---

## 1. Acceso por la URL oficial del ecosistema (recomendado)

### Requisitos

1. **VPN SoftEther conectada** — cualquiera de los hubs de la UES sirve:
   la red es plana `10.77.0.0/16` (no hace falta `HUB_GRUPO2` específico;
   cualquier grupo de la malla llega al proxy).
2. La URL: **`https://registro.campus.dpdns.org:8443`**

### Por qué esta URL

- El **proxy reverso del ecosistema** (`10.77.0.3`, Caddy) termina TLS con
  el certificado wildcard **Let's Encrypt `*.campus.dpdns.org`** → **sin
  advertencia de certificado** en ningún dispositivo.
- Reenvía a nuestro nginx `10.77.2.10:9443` → misma app, mismo balanceo.
- Es la ruta "registro" que el docente asignó al grupo 2 en la tabla del
  ecosistema (misma familia que `biblioteca.`, `colecturia.`, etc.).

### Verificar

```sh
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # {"status":"ok"}
curl -s https://registro.campus.dpdns.org:8443/api/v1/info     # rota app1/app2/app3
```

> Detalle: en el despliegue oficial el `iss` corresponde al IdP OIDC Campus
> (`https://10.77.1.10:8444`). El Keycloak local (`:8081`, realm `tpi115`)
> queda solo como respaldo INTRANET; no es el proveedor del login oficial.

### Login Campus: confianza TLS y cambio de cuenta

El navegador que inicia sesión debe confiar en `deploy/certs/campus-ca.crt`,
porque el endpoint OIDC Campus usa el certificado de la CA del ecosistema.
Esto es independiente de `deploy/certs/mkcert-rootCA.pem`, que solo elimina
la advertencia del certificado directo de nuestra app por IP.

El flujo vigente mantiene la sesión propia en Redis. Al cerrar sesión se
revoca esa sesión y se eliminan sus cookies; Campus no ofrece logout global.
Por eso la pantalla muestra **Probar con otra cuenta** y el siguiente inicio
envía `prompt=login`. Si el callback falla, la app limpia la sesión y permite
reintentar sin reutilizar el intento anterior.

## 1b. Acceso directo por IP (fallback dentro de la VPN)

### Requisitos

1. **Cliente SoftEther VPN** instalado
   (`C:\Program Files\SoftEther VPN Client`).
2. Conexión al servidor `vpn-ues.vpnazure.net:443`, hub `HUB_GRUPO2`,
   con un usuario `g2_*` del grupo (ver `secrets/credenciales.md` §2).
3. Al conectar recibes IP `10.77.2.x` por DHCP — la app vive en `.10`
   (IP fija del esquema docente).

### URLs

- **App**: `https://10.77.2.10:9443`
- **Redirect**: `http://10.77.2.10:8080` → lleva a :9443 automáticamente
- **Verificar que sigues llegando**: `curl -k https://10.77.2.10:9443/api/v1/health`

### El certificado mkcert (acceso directo)

El cert del nginx directo lo emite **mkcert** con SAN
`10.77.2.10`, `10.77.2.10.nip.io`, `registro-g2.duckdns.org`,
`localhost`, `127.0.0.1` (`deploy/certs/server.crt`). Es de confianza
**solo en los equipos donde se instaló la CA raíz**
(`deploy/certs/mkcert-rootCA.pem`, commiteada en el repo):

- **Instalarla una vez por PC**: `scripts/windows/Instalar-Certificado-App.bat`
  → instala la CA en `Cert:\CurrentUser\Root` (Windows pide confirmar;
  no requiere admin). Después `https://10.77.2.10:9443` abre **sin
  advertencia** en Chrome/Edge/Firefox.
- **Sin instalarla**: el navegador avisa "no seguro" → se acepta **una
  vez por dispositivo** (Avanzado → Continuar). En `curl` de Windows
  hace falta `-k` (schannel no consulta el almacén de mkcert).
- En `https://localhost:9443` **no hay advertencia** — el cert sí cubre
  `localhost`. Por eso en el propio servidor se entra sin sustos.
- En el **teléfono** instalar una CA mkcert es engorroso → usar siempre
  la URL oficial `registro.campus.dpdns.org:8443` (Let's Encrypt).

### Si la IP del servidor cambió

El servidor debe conservar la IP fija `10.77.2.10`; los clientes usan el
rango DHCP `10.77.2.100–253`. Si el adaptador del servidor pierde su IP
fija, verifica el estado y reaplica el plan del grupo:

```bat
ipconfig | findstr "10.77"     :: tu IP de VPN
```

El servidor se consulta desde el propio equipo con Docker (`ipconfig` en la
máquina coordinadora). Si no tiene `10.77.2.10`, reaplica la IP fija según
[`../vpn/PLAN-IP-FIJAS-GRUPO2.md`](../vpn/PLAN-IP-FIJAS-GRUPO2.md); la URL
oficial y el proxy están configurados para `.10`.

### Dominio provisional (evaluado)

`https://10.77.2.10.nip.io:9443` resuelve a la IP (el DNS de la VPN
resuelve dominios externos) — pero el cert sigue autofirmado, así que
**no aporta** sobre la IP directa. Queda como opción si se quiere una URL
"bonita" temporal.

### Instalar como app (PWA)

En el teléfono con VPN conectada: abrir **`https://registro.campus.dpdns.org:8443`**
(cert válido, recomendado) o el fallback `https://10.77.2.10:9443` →
"Agregar a pantalla de inicio" / "Instalar app". El icono "Carné UES"
abre la app a pantalla completa; funciona offline para lecturas en caché
(ver `manuales/usuario.md` §8).

## 2. Acceso en el propio equipo servidor (sin VPN)

El equipo `10.77.2.10` **es esta misma PC** — con Docker Desktop arriba,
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
El mismo override expone Postgres en `55432` y Redis en `57379` para
correr el seed/tests desde el host.

## 3. Desarrollo del frontend contra el deploy

Para trabajar en `frontend/` sin levantar el stack local, el dev server
de Vite puede apuntar a la API desplegada (CORS ya permite
`http://localhost:5173` — está en `CORS_ALLOWED_ORIGINS`):

```sh
cd frontend
VITE_API_BASE=https://registro.campus.dpdns.org:8443/api/v1 npm run dev
# (oficial, cert válido; alternativa fallback: https://10.77.2.10:9443/api/v1)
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
| **Nuestra app (ruta asignada)** | `https://registro.campus.dpdns.org:8443` | Proxy del ecosistema → `10.77.2.10:9443`. Es la URL oficial |
| DNS admin Technitium | `https://dns.campus.dpdns.org:5380` | Zona DNS interna |
| IdP OIDC Campus | `https://10.77.1.10:8444/oidc` | Proveedor activo del login oficial; requiere la CA Campus en el navegador |
| Biblioteca (grupo 4) | `https://biblioteca.campus.dpdns.org:8443` | Cliente INT-02 conservado, pero STUB activo; evidencia e2e con `EST-001`/`EST-002` histórica |
| Otros sistemas | `colecturia.`, `seminario.`, `asignacion.`, `email.`, `catalogos.` `.campus.dpdns.org:8443` | Resto del ecosistema (tabla del docente) |

Y en modo INTRANET, el perfil `idp` del compose levanta un **Keycloak de
respaldo** para pruebas locales:

```sh
cd deploy
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
# → http://10.77.2.10:8081  (credenciales admin en secrets/credenciales.md §4; realm tpi115, cliente carne-pwa)
```

> El Keycloak local mapea **`8081:8080`** (8080 lo ocupa nginx `HTTP_PORT`) y
> `KC_HOSTNAME=http://10.77.2.10:8081` para que el `iss` sea estable. Sus
> usuarios de prueba y claves solo aplican al respaldo INTRANET; ver
> `scripts/oidc/keycloak_setup.py` y `secrets/credenciales.md`.

## 5. Acceso "INTERNET" — estado actual y lo que falta

**Ya activo (dic-2026)**: `APP_ENV_MODE=INTERNET` tras el proxy
`registro.campus.dpdns.org:8443` — cookies `Secure`, verify TLS saliente,
cert público válido. Verificado e2e (proc. `05`, evidencia en
`docs/evidencias/internet_e2e_20261209.md`).

**Matiz importante**: el proxy y las IPs `10.77.x.x` son **privadas** — el
acceso sigue requiriendo la VPN del campus. No hay exposición a internet
público mientras el DNS `campus.dpdns.org` solo resuelva dentro de la VPN.

### Lo que falta para "internet completo"

| Pieza | Estado |
|---|---|
| URL pública con cert válido | ✅ `registro.campus.dpdns.org:8443` (proxy compartido) |
| `APP_ENV_MODE=INTERNET` | ✅ activo |
| IdP OIDC Campus | ✅ cliente configurado y cuatro cuentas locales vinculadas por `issuer + sub` |
| Colecturía (INT-01) | ✅ REAL por VPN; contrato, URL, credencial y prueba bilateral cerrados para PRUEBAS |
| Identidad-cuentas (INT-06) | ⏳ STUB; falta contrato de altas/bajas |
| Catálogos (INT-07) | ⚠️ cliente REAL activo; falta migrar los códigos de adscripción de la BD al catálogo oficial |
| Proceso de grado (INT-05) | ✅ API ofrecida por nosotros; falta confirmación del grupo consumidor |
| Exposición a internet público real | ❌ el proxy es IP privada `10.77.0.3` |

> En `PRODUCCION` el modo STUB queda **prohibido**: sin IdP y APIs reales
> la app responde 503 a propósito. Detalle completo en proc. `05`.

## 6. Troubleshooting de acceso

| Síntoma | Causa | Solución |
|---|---|---|
| "No se puede acceder" / timeout | VPN desconectada | Reconectar SoftEther (cualquier hub de la malla alcanza al proxy) |
| La URL del proxy no responde | Proxy `10.77.0.3` caído o registro DNS movido | Usar fallback directo `https://10.77.2.10:9443` |
| La IP `.10` ya no responde | El servidor reconectó VPN y cambió de IP | `ipconfig` en el equipo coordinador → actualizar el A record del proxy (avisar al docente) |
| Advertencia de cert | Solo por la URL directa `10.77.2.10:9443` (autofirmado) | Usar la URL oficial `registro.campus.dpdns.org:8443` — cert válido, sin advertencia |
| En `localhost:9443` también advierte | Raro — el cert sí cubre localhost | Verificar que `deploy/certs/` tenga el cert generado por el entrypoint |
| `http://…:8080` no redirige | nginx no levantó o puerto cambiado | `docker compose ps` + `logs nginx`; verificar `HTTP_PORT` en `deploy/.env` |
| 502 Bad Gateway | Apps arrancando o caídas (o el proxy sin backend) | Esperar ~30 s tras recreate; `docker compose ps` + `logs app1`; probar también la URL directa |
| PWA no instala | SW no registrado / cert no aceptado del todo | Por la URL oficial no hay advertencia que aceptar; si se usa la directa, aceptarla primero |
| Dev server no pega a la API | Falta `VITE_API_BASE` | §3 — exportar la variable antes de `npm run dev` |
| Quiero entrar sin VPN desde otro equipo | No hay ruta a `10.77.2.x` ni al proxy `10.77.0.3` | Solo VPN (cualquier hub) — el ecosistema completo es intranet |

## 7. Checklist "¿por dónde entro?"

- **Cualquier equipo con VPN (grupo propio u otro de la malla)** → `https://registro.campus.dpdns.org:8443` — cert válido, sin advertencias
- **Fallback / depuración directa** → `https://10.77.2.10:9443` (aceptar cert autofirmado una vez)
- **Estoy en el PC del coordinador** → `https://localhost:9443` (sin VPN)
- **Quiero probar la app en mi teléfono** → VPN en el teléfono → URL oficial → instalar PWA
- **Quiero desarrollar el frontend contra datos reales** → `VITE_API_BASE=https://registro.campus.dpdns.org:8443/api/v1 npm run dev` (o la directa `:9443`)
- **Quiero la API cruda / tests de carga** → override `.dev.yml` → `http://localhost:8001`, o k6 contra la URL oficial
- **Quiero el IdP Campus** → abrir la URL oficial con la CA Campus confiada; el login ya usa el endpoint OIDC Campus. Para el respaldo local, activar el perfil `idp` y usar la configuración INTRANET.
