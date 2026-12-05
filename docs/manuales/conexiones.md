# Manual de conexiones — cómo conectarse, paso a paso

> Todas las vías por las que se puede llegar al sistema, **cómo se hacen**
> y qué se necesita en cada caso. Hoy el sistema corre en modo **INTRANET**
> (solo dentro de la VPN del grupo); el modo **INTERNET** está documentado
> como el camino futuro (§4) — mismo código, solo cambia la configuración.
>
> Complementos: [`despliegue.md`](despliegue.md) (operación del stack),
> [`../procedimientos/12-acceso-app.md`](../procedimientos/12-acceso-app.md)
> (todas las URLs y troubleshooting), [`../procedimientos/05-entornos-intranet-internet.md`](../procedimientos/05-entornos-intranet-internet.md)
> (qué cambia entre modos), [`../procedimientos/01-integracion-docente.md`](../procedimientos/01-integracion-docente.md)
> (recursos pendientes del docente).

## Mapa de conexiones

```
                        ┌─────────────────────────────────────┐
                        │   PC coordinador 10.77.2.100        │
                        │   (servidor Docker)                 │
                        │                                     │
  Internet público ────►│  ❌ NO HAY RUTA (modo INTRANET)     │
                        │                                     │
  VPN HUB_GRUPO2 ──────►│  nginx :9443/:8080 ──► app1/2/3     │
  (10.77.2.x)           │                     ──► postgres    │
                        │                     ──► redis       │
                        │                     ──► keycloak:8081│
                        └─────────────────────────────────────┘
```

El mismo mapa en Mermaid:

```mermaid
flowchart LR
    subgraph Clientes["Quién se conecta"]
        PC["PC del integrante<br/>(Windows + SoftEther)"]
        MOVIL["Teléfono<br/>(VPN móvil → PWA)"]
        COORD["PC coordinador<br/>(localhost, sin VPN)"]
        OTROS["Otros sistemas campus<br/>(Colecturía, Biblioteca…)"]
        PUB["Internet público<br/>(futuro — no desplegado)"]
    end
    subgraph Red["VPN HUB_GRUPO2 — 10.77.2.x"]
        NGX["nginx :9443 (TLS)<br/>:8080 → redirect"]
        APPS["app1 · app2 · app3 :8000"]
        DATOS["postgres :5432 · redis :6379"]
        KC["keycloak :8081 (perfil idp)"]
    end
    PC -->|"VPN SoftEther"| NGX
    MOVIL -->|"VPN SoftEther"| NGX
    COORD -->|"sin VPN"| NGX
    OTROS -->|"API Bearer svc_…"| APPS
    PUB -.->|"sin ruta hoy"| NGX
    NGX --> APPS
    APPS --> DATOS
    APPS -.->|"canje OIDC"| KC
```

| Quién se conecta | Desde dónde | Vía | Estado |
|---|---|---|---|
| Integrante del grupo | Su PC / laptop | VPN SoftEther → `https://10.77.2.100:9443` | ✅ hoy |
| Integrante del grupo | Su teléfono | VPN SoftEther móvil → misma URL → PWA | ✅ hoy |
| Coordinador / admin | El propio PC servidor | `https://localhost:9443` (sin VPN) | ✅ hoy |
| Otro sistema (Colecturía…) | Dentro de la red campus | API `Bearer svc_…` | ✅ hoy |
| Docente / cualquier internet | Fuera de la VPN | `https://<dominio>/` | ❌ futuro (§4) |

---

## 1. INTRANET — conexión de un integrante del grupo (la de todos los días)

Es la conexión principal: **VPN primero, app después**. Sin VPN no hay ruta
a `10.77.2.x` — la app no existe para internet público.

### Paso 1 — Instalar el cliente SoftEther (una sola vez)

1. Descargar **SoftEther VPN Client** desde el sitio oficial de SoftEther
   (versión Windows; hay clientes para Android/iOS/macOS/Linux).
2. Instalar con los valores por defecto.
3. Abrir **SoftEther VPN Client** → menú **Virtual Adapter → New Virtual
   Network Adapter** → nombre `VPN` → OK.
   > Sin el adaptador virtual no hay interfaz `10.77.x.x` aunque la
   > conexión diga "conectado".

### Paso 2 — Crear la conexión a la VPN del grupo

En SoftEther VPN Client: **Add VPN Connection** (doble clic) y llenar:

| Campo | Valor |
|---|---|
| Setting Name | `VPN UES` (o el que prefieras) |
| Host Name | `vpn-ues.vpnazure.net` |
| Port Number | `443` |
| Virtual Hub Name | **`HUB_GRUPO2`** ← el hub del grupo, no otro |
| User Name | tu usuario `g2_*` (p.ej. `g2_david_rivas`) |
| Password | tu clave VPN |

> Las credenciales `g2_*` las reparte el coordinador del grupo; la clave
> del **hub** (para administrar) está en `secrets/credenciales.md` §2 —
> el usuario normal solo necesita su `g2_*`.

### Paso 3 — Conectar y verificar la IP

1. Doble clic en `VPN UES` → esperar "Connection completed".
2. Verificar que te asignó IP del rango del grupo:
   ```bat
   ipconfig | findstr "10.77"
   :: debe mostrar una IP 10.77.2.x  (rango .100–.200)
   ```
   - Si `ipconfig` **no** muestra `10.77.2.x` → revisa el Virtual Hub
     (debe ser `HUB_GRUPO2`; cada hub tiene su propio segmento).
   - Si no conecta → servidor caído o credenciales malas (ver
     `../procedimientos/04-modificar-la-red.md` y `../manuales/riesgos.md` §2).

### Paso 4 — Abrir la app

```
https://10.77.2.100:9443
```

- El navegador mostrará **"No es seguro"** por el certificado autofirmado
  (el cert cubre `localhost`, no la IP). Es normal: **Avanzado →
  Continuar** una vez por dispositivo.
- Alternativas equivalentes: `https://10.77.2.100.nip.io:9443`,
  `https://registro-g2.duckdns.org:9443`.
- `http://10.77.2.100:8080` también funciona — nginx redirige a :9443.

> **Si `10.77.2.100` no responde**: el PC del coordinador reconectó la VPN
> y el DHCP le dio otra IP. La URL nueva es `https://10.77.2.<nueva>:9443`
> — se verifica con `ipconfig` en el equipo servidor y se avisa al grupo
> (`../manuales/riesgos.md` §2.4).

### Paso 5 — Iniciar sesión (OIDC)

1. Botón **"Iniciar sesión con tu cuenta institucional"**.
2. El navegador salta al **Keycloak local** (`http://10.77.2.100:8081`,
   realm `tpi115`) — pides usuario y clave del realm.
3. Keycloak devuelve a la app ya autenticado.
4. Tu rol decide qué ves: ESTUDIANTE ve solo su expediente; ENCARGADO y
   ADMINISTRADOR operan sobre cualquier titular (buscándolo en
   "Titulares").

> Cuentas OIDC de prueba: `oidc.estudiante` / `oidc.encargado` /
> `oidc.admin` — claves en `secrets/credenciales.md` §4.
> Si Keycloak no responde, el login STUB (identificador del titular)
> funciona como respaldo — `../manuales/demo/03-plan-b.md` §2.

### Verificación rápida de que todo el camino funciona

```bat
:: 1. VPN conectada?
ipconfig | findstr "10.77.2"

:: 2. La app responde? (desde el mismo equipo, con VPN)
curl -k https://10.77.2.100:9443/api/v1/health     :: {"status":"ok"}
curl -k https://10.77.2.100:9443/api/v1/info       :: node_id app1/2/3
```

---

## 2. INTRANET — desde el PC del coordinador (el servidor mismo)

El equipo `10.77.2.100` **es la máquina donde corre Docker**. No necesita
VPN para entrar a sí mismo:

| URL | Notas |
|---|---|
| `https://localhost:9443` | App completa — **sin advertencia de cert** (el SAN sí cubre localhost) |
| `http://localhost:8080` | Redirect → :9443 |

> **Por qué 9443 y no 443**: este PC ejecuta **dos** roles SoftEther —
> el *cliente* (usuario `g2_david_hernandez`, da la IP .100) y un
> *servidor* local (`vpnserver_x64`) que **ocupa el puerto 443** del
> host. Por eso nginx publica en `HTTPS_PORT=9443`. Si ese proceso se
> detiene, se puede liberar el 443 (`../manuales/riesgos.md` §6.3).

En este equipo también corre el **Keycloak** del login OIDC:

| URL | Qué es |
|---|---|
| `http://10.77.2.100:8081` | Consola admin de Keycloak (`/admin`) — realm `tpi115` |
| `http://localhost:8081` | Ídem desde el propio servidor |

La consola admin pide `admin` + la clave bootstrap
(`secrets/credenciales.md` §4); los usuarios del realm los crea
`scripts/oidc/keycloak_setup.py`.

---

## 3. INTRANET — desde el teléfono (PWA)

1. Instalar el **cliente SoftEther VPN** en el teléfono (Play Store /
   App Store) y crear la misma conexión: `vpn-ues.vpnazure.net:443`,
   hub `HUB_GRUPO2`, tu `g2_*`.
2. Conectar la VPN en el teléfono.
3. Abrir `https://10.77.2.100:9443` en el navegador → aceptar el cert.
4. **Instalar la PWA**: "Agregar a pantalla de inicio" / "Instalar app" →
   ícono **"Carné UES"** que abre a pantalla completa.
5. La PWA funciona **offline para lecturas** (caché NetworkFirst ~5 min);
   las escrituras requieren conexión (ver `usuario.md` §8).

> El teléfono y el PC pueden estar conectados a la **misma VPN a la vez** —
> cada uno recibe su propia IP `10.77.2.x` y ambos llegan a `.100`.

---

## 4. Otras conexiones dentro de la infraestructura

### APIs de servicio (otros sistemas del campus)

Sistemas como Colecturía/Biblioteca consultan la app **sin sesión de
usuario**, con credencial de servicio:

```sh
curl -k https://10.77.2.100:9443/api/v1/estudiantes/ST24001/cuota-mensual \
  -H "Authorization: Bearer svc_<servicio>_<sufijo>"
```

- Credenciales `svc_*` generadas por el seed →
  `database/secrets/service_credentials.local.txt` (gitignored).
- Sin Bearer válido → `401`; credencial revocada → `401`.
- Endpoints disponibles: `cuota-mensual`, `solvencia`, `multas`,
  `datos-academicos`, `carnes/{codigo}/vigencia` — ver `tecnico/api.md`.

### Servicios del ecosistema campus (comparten la VPN, no son la app)

| Servicio | URL | Estado |
|---|---|---|
| DNS Technitium (admin) | `https://dns.campus.dpdns.org:5380` | ✅ dentro de la VPN |
| Keycloak institucional | `https://idp.campus.dpdns.org:8443` | ✅ realm `campus` (pendiente integración) |
| App de referencia docente | `https://registro.campus.dpdns.org:8443` | ✅ referencia del ecosistema |

Estos se alcanzan **solo con la VPN conectada** — el DNS `10.77.0.2`
(Teknitium) resuelve la zona `campus.dpdns.org` y también dominios
externos (verificado con nip.io/DuckDNS).

---

## 5. INTERNET — el modo futuro (aún no desplegado)

Hoy **no existe acceso público**: la app vive en `10.77.2.x`, red privada
de la VPN. Para exponerla a internet se necesita que el docente entregue
los recursos del ecosistema (solicitados — proc. `01`):

| Recurso | Para qué |
|---|---|
| Subdominio `registro-g2.campus.dpdns.org` + registro DNS | URL pública con nombre |
| Certificado TLS válido para ese dominio | Sin advertencia de "no seguro" |
| Cliente OIDC en el IdP institucional (`campus`) | Login real con usuarios del campus |
| APIs reales de Colecturía/Biblioteca/Progrado | `INTEGRACION_MODO=REAL` |

### Cómo quedaría la conexión (paso a paso cuando llegue)

**Cualquier persona con internet** → `https://registro-g2.campus.dpdns.org`
→ nginx :443 → app — sin VPN, sin IP privada.

La migración es **100% configuración, cero código**:

1. **DNS**: registro `A` del subdominio → IP pública del servidor (vía API
   Technitium o panel del docente).
2. **Certificado**: instalar `server.crt`/`server.key` reales en
   `deploy/certs/` (el entrypoint solo genera autofirmado si faltan).
3. **`deploy/.env`**: `DOMAIN=registro-g2.campus.dpdns.org`,
   `HTTPS_PORT=443` si el 443 queda libre.
4. **`deploy/env/.env`**: `APP_ENV_MODE=INTERNET` (cookies `Secure` +
   verificación TLS estricta), `APP_ENTORNO=PRODUCCION`,
   `INTEGRACION_MODO=REAL`, `AUTH_ISSUER`/`AUTH_JWKS_URL`/
   `IDENTIDAD_API_URL` del IdP institucional, tokens de las APIs reales,
   `CORS_ALLOWED_ORIGINS=https://registro-g2.campus.dpdns.org`.
5. **Keycloak/IdP**: registrar el cliente `carne-pwa` con redirect URIs
   `https://registro-g2.campus.dpdns.org/` (+ `:9443/` si se mantiene el
   puerto) — en el realm `campus`, no en el `tpi115` local.
6. **Levantar**:
   ```sh
   docker compose -f docker-compose.yml -f docker-compose.internet.yml up -d --build
   ```
7. **Verificar**: `curl https://registro-g2.campus.dpdns.org/api/v1/health`
   (sin `-k` — el cert ya es válido) + login OIDC institucional.

> ⚠️ En `APP_ENTORNO=PRODUCCION` el modo STUB queda **prohibido**: sin IdP
> ni APIs reales la app responde 503 a propósito (es una protección, no un
> bug). Detalle en proc. `05`.

### Diferencias intranet vs internet (resumen)

| Aspecto | INTRANET (hoy) | INTERNET (futuro) |
|---|---|---|
| Alcance | Solo dentro de `HUB_GRUPO2` / localhost | Cualquier internet |
| URL | `https://10.77.2.100:9443` (IP) | `https://registro-g2.campus.dpdns.org` |
| Certificado | Autofirmado/mkcert (advertencia) | Válido (Let's Encrypt / CA campus) |
| Login | Keycloak local `tpi115` (STUB de respaldo) | IdP institucional `campus` |
| Integraciones | `STUB` (`stubs_map.json`) | `REAL` (APIs del campus) |
| Cookies | `Secure` según `APP_ENV_MODE` | `Secure` siempre |
| Puerto | 9443 (443 ocupado por vpnserver local) | 443 limpio |

---

## 6. Troubleshooting rápido de conexión

| Síntoma | Causa probable | Dónde está el detalle |
|---|---|---|
| VPN conecta pero no hay IP `10.77.x.x` | Virtual Hub mal elegido o adaptador no creado | §1 paso 2–3 |
| `10.77.2.100` no responde para todos | IP del servidor cambió / PC apagado / Docker caído | `riesgos.md` §1, §2.4 |
| "No seguro" en el navegador | Cert autofirmado (no cubre la IP) | §1 paso 4 — normal, aceptar una vez |
| En `localhost:9443` no hay advertencia | El cert sí cubre localhost | §2 |
| Login OIDC no vuelve a la app | Redirect URI no registrada / Keycloak caído | `riesgos.md` §4; `proc. 12` §6 |
| Quiero entrar sin VPN desde otro equipo | No hay ruta a `10.77.2.x` | Solo VPN `HUB_GRUPO2` o IP fija (proc. 04 §2) |
| Teléfono no abre la PWA | VPN del teléfono apagada / cert no aceptado | §3 |
| API da 401 con Bearer | Credencial `svc_*` mala o revocada | §4 — `service_credentials.local.txt` |

## Referencias

- [`../procedimientos/12-acceso-app.md`](../procedimientos/12-acceso-app.md) — todas las URLs + troubleshooting extendido
- [`../procedimientos/04-modificar-la-red.md`](../procedimientos/04-modificar-la-red.md) — usuarios VPN, DNS, IP fija, firewall
- [`../procedimientos/05-entornos-intranet-internet.md`](../procedimientos/05-entornos-intranet-internet.md) — diferencias de configuración entre modos
- [`../procedimientos/01-integracion-docente.md`](../procedimientos/01-integracion-docente.md) — recursos pendientes para internet
- [`../manuales/riesgos.md`](riesgos.md) — qué hacer cuando una conexión falla
- [`../vpn/DESPLIEGUE-VPN.md`](../vpn/DESPLIEGUE-VPN.md) — despliegue VPN ya realizado
- [`../vpn/Guia_Prueba_VPN_SoftEther_UES.md`](../vpn/Guia_Prueba_VPN_SoftEther_UES.md) — guía oficial SoftEther de la UES
