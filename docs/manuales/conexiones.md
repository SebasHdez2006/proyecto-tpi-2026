# Manual de conexiones — cómo conectarse, paso a paso

> Todas las vías por las que se puede llegar al sistema, **cómo se hacen**
> y qué se necesita en cada caso. El sistema corre en modo **INTERNET +
> PRUEBAS** (dic-2026): la URL oficial es
> `https://registro.campus.dpdns.org:8443` — el proxy reverso del
> ecosistema (`10.77.0.3`, cert `*.campus.dpdns.org` válido) reenvía a
> nuestro nginx. **Sigue requiriendo VPN**: las IPs `10.77.x.x` son
> privadas — lo que cambió es la configuración de la app, no la
> exposición. El acceso directo `https://10.77.2.10:9443` queda como
> fallback.
>
> Complementos: [`despliegue.md`](despliegue.md) (operación del stack),
> [`../procedimientos/12-acceso-app.md`](../procedimientos/12-acceso-app.md)
> (todas las URLs y troubleshooting), [`../procedimientos/05-entornos-intranet-internet.md`](../procedimientos/05-entornos-intranet-internet.md)
> (qué cambia entre modos), [`../procedimientos/01-integracion-docente.md`](../procedimientos/01-integracion-docente.md)
> (la configuración Campus ya está activa; los pendientes restantes son de
> preparación para PRODUCCION y exposición pública).

## Mapa de conexiones

```
                        ┌─────────────────────────────────────┐
                        │   Proxy reverso del ecosistema      │
   VPN (cualquier hub)─►│   10.77.0.3 :8443                   │
   red plana 10.77/16   │   TLS *.campus.dpdns.org (LE)       │
                        │        │ registro.campus.dpdns.org   │
                        └────────┼────────────────────────────┘
                                 ▼
                        ┌─────────────────────────────────────┐
                        │   PC coordinador 10.77.2.10        │
                        │   (servidor Docker)                 │
                        │                                     │
   Acceso directo ─────►│  nginx :9443/:8080 ──► app1/2/3     │
   10.77.2.10:9443      │                     ──► postgres    │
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
    end
    subgraph Red["VPN / red plana 10.77.0.0/16"]
        PROXY["Proxy ecosistema 10.77.0.3<br/>registro.campus.dpdns.org:8443"]
        NGX["nginx :9443 (TLS)<br/>:8080 → redirect"]
        APPS["app1 · app2 · app3 :8000"]
        DATOS["postgres :5432 · redis :6379"]
        KC["keycloak :8081 (perfil idp)"]
    end
    PC -->|"VPN SoftEther"| PROXY
    MOVIL -->|"VPN SoftEther"| PROXY
    OTROSGRUPO["Cualquier equipo 10.77.x.x<br/>(otros grupos)"] -.->|"misma URL"| PROXY
    COORD -->|"sin VPN"| NGX
    PC -->|"directo :9443"| NGX
    PROXY -->|"→ 10.77.2.10:9443"| NGX
    OTROS -->|"API Bearer svc_…"| APPS
    NGX --> APPS
    APPS --> DATOS
    APPS -.->|"canje OIDC"| KC
```

| Quién se conecta | Desde dónde | Vía | Estado |
|---|---|---|---|
| Cualquier equipo de la malla | VPN (cualquier hub `10.77.x.x`) | `https://registro.campus.dpdns.org:8443` (proxy, cert válido) | ✅ **oficial** |
| Integrante del grupo | Su PC / laptop | VPN SoftEther → `https://10.77.2.10:9443` directo | ✅ fallback |
| Integrante del grupo | Su teléfono | VPN SoftEther móvil → URL oficial → PWA | ✅ hoy |
| Coordinador / admin | El propio PC servidor | `https://localhost:9443` (sin VPN) | ✅ hoy |
| Otro sistema (Colecturía…) | Dentro de la red campus | API `Bearer svc_…` (idealmente por `*.campus.dpdns.org:8443`) | ✅ hoy |
| Docente / cualquier internet público | Fuera de la VPN | — | ❌ sin ruta (el proxy es IP privada) |

---

## 1. Conexión de un integrante del grupo (la de todos los días)

Es la conexión principal: **VPN primero, app después**. Sin VPN no hay ruta
ni al proxy `10.77.0.3` ni a `10.77.2.x` — la app no existe para internet
público. Sirve **cualquier hub** de la VPN UES (la red es plana
`10.77.0.0/16`), aunque `HUB_GRUPO2` es el del equipo.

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
   :: cliente: debe mostrar una IP 10.77.2.x (DHCP .100–.253)
   ```
   - Si `ipconfig` **no** muestra `10.77.2.x` → revisa el Virtual Hub
     (debe ser `HUB_GRUPO2`; cada hub tiene su propio segmento).
   - Si no conecta → servidor caído o credenciales malas (ver
     `../procedimientos/04-modificar-la-red.md` y `../manuales/riesgos.md` §2).

### Paso 4 — Abrir la app

**URL oficial** (recomendada — cert válido, sin advertencias):

```
https://registro.campus.dpdns.org:8443
```

Pasa por el proxy reverso del ecosistema (`10.77.0.3`) que reenvía a
`10.77.2.10:9443`. Como el cert es el wildcard Let's Encrypt del campus,
**no hay pantalla de "No es seguro"** en ningún dispositivo.

**Fallback directo** (cert mkcert → sin advertencia si instalas la CA raíz
del equipo, ver abajo; si no, aceptar una vez):

```
https://10.77.2.10:9443
```

- `https://registro-g2.duckdns.org:9443` y `https://10.77.2.10.nip.io:9443`
  también sirven (mismo cert mkcert — ambos están en su SAN).
- `http://10.77.2.10:8080` también funciona — nginx redirige a :9443.
- **Para quitar la advertencia del todo** en la URL directa: ejecutar
  `scripts/windows/Instalar-Certificado-App.bat` una vez — instala la CA
  raíz mkcert (`deploy/certs/mkcert-rootCA.pem`) en el almacén de confianza
  del usuario. Solo afecta a tu usuario, no requiere admin.
  > Alternativa sin instalar nada: usar siempre la URL oficial
  > `registro.campus.dpdns.org:8443` (cert Let's Encrypt, ya confiable).

> **Si `10.77.2.10` no responde** (por la URL directa): el PC del
> coordinador tiene IP fija `10.77.2.10` por el esquema docente — si aun
> así falla, es que el servidor está apagado o Docker cayó
> (`../manuales/riesgos.md` §1, §2). Si el **proxy** `registro.campus.*`
> no responde pero la directa sí, el problema es del ecosistema — avisar
> al docente.

### Paso 5 — Iniciar sesión (OIDC)

1. Botón **"Iniciar sesión con tu cuenta institucional"**.
2. El navegador salta al **IdP OIDC Campus**
   (`https://10.77.1.10:8444/oidc`) — ingresa el correo institucional. La
   CA `deploy/certs/campus-ca.crt` debe estar instalada en el navegador.
3. Campus devuelve a la app ya autenticado.
4. Tu rol decide qué ves: ESTUDIANTE y DOCENTE ven su expediente; ENCARGADO y
   ADMINISTRADOR operan sobre cualquier titular (buscándolo en
   "Titulares").
5. Para cerrar y probar otra cuenta, usa **Salir** y luego **Probar con otra
   cuenta**. El siguiente inicio envía `prompt=login`; Campus no ofrece
   logout global.

> Las cuentas Campus, correos y `sub` están en
> `secrets/identidad-campus-grupo1-3/`; no se versionan.
> Si Campus no responde, el login STUB (identificador del titular)
> funciona como respaldo — `../manuales/demo/03-plan-b.md` §2.

### Verificación rápida de que todo el camino funciona

```bat
:: 1. VPN conectada?
ipconfig | findstr "10.77"

:: 2. La app responde? (URL oficial — sin -k, cert válido)
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   :: {"status":"ok"}
curl -s https://registro.campus.dpdns.org:8443/api/v1/info     :: node_id app1/2/3

:: 3. (fallback) la directa también
curl -k https://10.77.2.10:9443/api/v1/health
```

---

## 2. Desde el PC del coordinador (el servidor mismo)

El equipo `10.77.2.10` **es la máquina donde corre Docker**. No necesita
VPN para entrar a sí mismo:

| URL | Notas |
|---|---|
| `https://localhost:9443` | App completa — **sin advertencia de cert** (el SAN sí cubre localhost) |
| `http://localhost:8080` | Redirect → :9443 |

> **Por qué 9443 y no 443**: este PC ejecuta **dos** roles SoftEther —
> el *cliente* (usuario `g2_david_hernandez`) y un *servidor* local
> (`vpnserver_x64`) que **ocupa el puerto 443** del host. Por eso nginx
> publica en `HTTPS_PORT=9443`. Si ese proceso se detiene, se puede
> liberar el 443 (`../manuales/riesgos.md` §6.3).
>
> La IP `10.77.2.10` es **fija** (esquema docente dic-2026 — DHCP solo
> en rango .100+), así que la URL directa no cambia al reconectar.

En este equipo puede correr un **Keycloak de respaldo INTRANET**; no es el
proveedor del login oficial INTERNET, que usa Campus. Solo se necesitan estas
URLs al activar el perfil `idp`:

| URL | Qué es |
|---|---|
| `http://10.77.2.10:8081` | Consola admin de Keycloak (`/admin`) — realm `tpi115` |
| `http://localhost:8081` | Ídem desde el propio servidor |

La consola admin pide `admin` + la clave bootstrap
(`secrets/credenciales.md` §4); los usuarios del realm los crea
`scripts/oidc/keycloak_setup.py`.

---

## 3. Desde el teléfono (PWA)

1. Instalar el **cliente SoftEther VPN** en el teléfono (Play Store /
   App Store) y crear la misma conexión: `vpn-ues.vpnazure.net:443`,
   hub `HUB_GRUPO2`, tu `g2_*`.
2. Conectar la VPN en el teléfono.
3. Abrir **`https://registro.campus.dpdns.org:8443`** en el navegador —
   **sin advertencia de certificado** (el wildcard del campus es válido).
   (La directa `https://10.77.2.10:9443` también funciona pero pide
   aceptar el autofirmado.)
4. **Instalar la PWA**: "Agregar a pantalla de inicio" / "Instalar app" →
   ícono **"Carné UES"** que abre a pantalla completa.
5. La PWA funciona **offline para lecturas** (caché NetworkFirst ~5 min);
   las escrituras requieren conexión (ver `usuario.md` §8).

> El teléfono y el PC pueden estar conectados a la **misma VPN a la vez** —
> cada uno recibe su propia IP `10.77.2.x` y ambos llegan a `.10` (y a la
> URL del proxy).

---

## 4. Otras conexiones dentro de la infraestructura

### APIs de servicio (otros sistemas del campus)

Sistemas como Colecturía/Biblioteca consultan la app **sin sesión de
usuario**, con credencial de servicio:

```sh
curl -k https://10.77.2.10:9443/api/v1/estudiantes/ST24001/cuota-mensual \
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
| **Nuestra app (ruta asignada)** | `https://registro.campus.dpdns.org:8443` | ✅ proxy → `10.77.2.10:9443` |
| DNS Technitium (admin) | `https://dns.campus.dpdns.org:5380` | ✅ dentro de la VPN |
| IdP OIDC Campus | `https://10.77.1.10:8444/oidc` | ✅ proveedor activo; el navegador necesita `campus-ca.crt` |
| Biblioteca (grupo 4) | `https://biblioteca.campus.dpdns.org:8443` | ⚠️ URL conservada; cliente INT-02 en STUB temporal por 502 y reconfirmación pendiente de IDs |

Estos se alcanzan **solo con la VPN conectada** — el DNS `10.77.0.2`
(Teknitium) resuelve la zona `campus.dpdns.org` y también dominios
externos (nip.io/DuckDNS verificados; hoy se usan los nombres
`*.campus.dpdns.org` del ecosistema).

---

## 5. "INTERNET" — estado actual y camino a exposición real

**Activo desde dic-2026**: la app corre con `APP_ENV_MODE=INTERNET` +
`APP_ENTORNO=PRUEBAS` tras el proxy `registro.campus.dpdns.org:8443`
(cookies `Secure`, verify TLS saliente, cert válido). **Pero el alcance
sigue siendo la VPN**: el proxy es una IP privada `10.77.0.3` y los
nombres `*.campus.dpdns.org` solo resuelven dentro de la red del campus.

### Lo que falta para internet público real

| Recurso | Estado |
|---|---|
| URL con cert válido | ✅ `registro.campus.dpdns.org:8443` (proxy compartido, solo VPN) |
| Cliente OIDC en el IdP Campus | ✅ configurado; cuatro cuentas locales vinculadas por `issuer + sub` |
| Colecturía | ✅ REAL por VPN; prueba bilateral cerrada para PRUEBAS |
| Identidad-cuentas INT-06 | ⏳ faltan contrato, URL y credencial; mantener en STUB |
| Catálogos (INT-07) | ⚠️ URL/credencial y lectura REAL activas; falta migrar los códigos de adscripción de la BD al catálogo oficial |
| Proceso de grado (INT-05) | ✅ API ofrecida por nosotros; falta confirmación del grupo consumidor |
| IP pública / NAT entrante hacia `10.77.2.10` | ❌ infraestructura del docente |
| DNS público del dominio (zona `campus.dpdns.org` en Cloudflare) | ❌ la zona interna es Technitium; la pública la maneja el ecosistema |

### Qué pedirle al docente para exponer el sistema a internet

Solicitud consolidada (para la defensa / correo al docente):

1. **NAT / port-forward** en el router del campus hacia `10.77.2.10:9443`
   (o hacia el proxy `10.77.0.3` si se prefiere terminar TLS ahí).
2. **DNS público**: registro `A`/`CNAME` en la zona pública
   `campus.dpdns.org` (hoy en Cloudflare, según `docs/vpn/DATOS-VPN-ECOSISTEMA-CAMPUS.md`)
   apuntando a la IP pública del NAT — p.ej. `registro-publico.campus.dpdns.org`.
3. **Certificado para el nombre público**: si el proxy/Caddy del ecosistema
   lo emite por HTTP-01/TLS-ALPN necesita que el 80/443 público llegue al
   solver; si se prefiere, emitimos cert propio (mkcert no sirve fuera de
   la VPN — haría falta Let's Encrypt con DNS-01 o cert del ecosistema).
4. **Exposición del IdP y de la app fuera de la VPN**: el cliente OIDC
   actual usa el endpoint Campus por IP privada y la ruta oficial sigue
   limitada a la VPN. Para internet público real habría que publicar el IdP,
   renovar el redirect URI y entregar una CA/certificado confiable.
5. **Decisión de entorno**: `APP_ENTORNO=PRUEBAS` puede salir a internet
   con `INTEGRACION_MODO=STUB`; `PRODUCCION` exige `INTEGRACION_MODO=REAL`
   con las APIs reales de Colecturía/Catálogos/Progrado.

> **Alternativa sin esperar al docente** (demo, no producción): un túnel
> HTTPS público (cloudflared/ngrok) expone la app con cert válido hoy,
> pero el login OIDC seguiría roto desde internet (el IdP emisor es la IP
> privada `10.77.2.10:8081`). Solo sirve para mostrar la PWA/datos.

### Si algún día se expone a internet público (config, cero código)

1. **`deploy/env/.env`**: `APP_ENV_MODE=INTERNET` (ya), `APP_ENTORNO=PRODUCCION`
   (solo cuando todo sea REAL), `INTEGRACION_MODO=REAL` + URLs/tokens,
   `AUTH_*`/`IDENTIDAD_API_URL` del IdP `campus`, `CORS_ALLOWED_ORIGINS`.
2. **Keycloak/IdP**: registrar el cliente con las redirect URIs públicas
   exactas (esquema + host + puerto + path).
3. **Levantar**: `docker compose up -d --build` (o el override
   `.internet.yml` si hay dominio propio).

> ⚠️ En `APP_ENTORNO=PRODUCCION` el modo STUB queda **prohibido**: sin IdP
> ni APIs reales la app responde 503 a propósito (es una protección, no un
> bug). Detalle en proc. `05`.

### Diferencias intranet vs internet (resumen)

| Aspecto | ANTES (INTRANET) | AHORA (INTERNET+PRUEBAS) | Internet público (pendiente) |
|---|---|---|---|
| Alcance | Solo VPN `HUB_GRUPO2` / localhost | Toda la malla VPN `10.77.0.0/16` vía proxy | Cualquier internet |
| URL | `https://10.77.2.10:9443` (IP) | `https://registro.campus.dpdns.org:8443` (oficial) + directa `:9443` | URL pública del dominio |
| Certificado | Autofirmado/mkcert (advertencia) | Let's Encrypt `*.campus.dpdns.org` (proxy) | Ídem o propio |
| Login | Keycloak local `tpi115` (respaldo) | IdP OIDC Campus | IdP Campus publicado |
| Integraciones | `STUB` + Biblioteca REAL por IP (histórico) | `STUB` + Catálogos/Colecturía REAL por VPN | `REAL` (APIs del campus) |
| Cookies | `Secure` off | `Secure` **on** | `Secure` on |
| `APP_ENTORNO` | DESARROLLO/PRUEBAS | PRUEBAS | PRODUCCION |

---

## 6. Troubleshooting rápido de conexión

| Síntoma | Causa probable | Dónde está el detalle |
|---|---|---|
| VPN conecta pero no hay IP `10.77.x.x` | Virtual Hub mal elegido o adaptador no creado | §1 paso 2–3 |
| `registro.campus.dpdns.org:8443` no responde | Proxy del ecosistema caído / DNS interno | Probar la directa `10.77.2.10:9443`; si responde, avisar al docente |
| `10.77.2.10` no responde para todos | PC apagado / Docker caído (la IP ya es fija) | `riesgos.md` §1 |
| "No seguro" en el navegador | Solo por las URLs **directas** `10.77.2.10:9443`, `registro-g2.duckdns.org:9443`, `10.77.2.10.nip.io:9443` (cert mkcert) | Usar la oficial `registro.campus.dpdns.org:8443` — cert válido — o correr `scripts/windows/Instalar-Certificado-App.bat` una vez |
| En `localhost:9443` no hay advertencia | El cert sí cubre localhost | §2 |
| Login OIDC no vuelve a la app | CA Campus no confiada, IdP no alcanzable, callback/redirect rechazado | `riesgos.md` §4; `proc. 12` §6 |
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
