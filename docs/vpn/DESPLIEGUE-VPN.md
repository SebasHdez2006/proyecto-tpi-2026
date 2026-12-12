# Despliegue en la VPN del grupo — registro realizado

> Estado: **Aprobado**. Documenta el despliegue **efectivo** del sistema en el
> servidor VPN SoftEther de la UES (hub `HUB_GRUPO2`), qué se hizo y cómo
> quedó.
> Documentos base del entorno: [`Conexiones_softether_y_requerimientos.txt`](Conexiones_softether_y_requerimientos.txt) ·
> [`Guia_Prueba_VPN_SoftEther_UES.md`](Guia_Prueba_VPN_SoftEther_UES.md) ·
> [`DATOS-VPN-ECOSISTEMA-CAMPUS.md`](DATOS-VPN-ECOSISTEMA-CAMPUS.md).

## 1. Resumen

| Aspecto | Valor |
|---|---|
| Servidor VPN | `vpn-ues.vpnazure.net` / `140.84.162.54:443` (SoftEther) |
| Hub del grupo | `HUB_GRUPO2` |
| IP asignada | **`10.77.2.10` fija** (antes DHCP .100–.200; esquema docente dic-2026 — ver [`PLAN-IP-FIJAS-GRUPO2.md`](PLAN-IP-FIJAS-GRUPO2.md)) |
| URL oficial | **`https://registro.campus.dpdns.org:8443`** — proxy reverso del ecosistema (Caddy `10.77.0.3`) → nuestro nginx, cert Let's Encrypt `*.campus.dpdns.org` válido |
| URL directa (fallback) | `https://10.77.2.10:9443` (cert interno mkcert; confiar en la CA o aceptar advertencia) |
| Redirect | `http://10.77.2.10:8080` → `:9443` |
| Modo app | `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS` (dic-2026) — respaldo INTRANET en `deploy/env/.env.intranet-backup` |
| Stack | nginx + app1/2/3 + redis + postgres (Docker compose) |
| Estado | ✅ Desplegado y verificado (también e2e por la URL del proxy — ver `docs/evidencias/internet_e2e_20261209.md`) |

## 2. Por qué el puerto 9443 y no 443

El equipo del coordinador ejecuta **dos** cosas de SoftEther:

- **Cliente** VPN → `g2_david_hernandez` → hub `HUB_GRUPO2` (IP fija del servidor `.10`; DHCP `.100–.253` es para clientes ordinarios).
- **Servidor** SoftEther local → `vpnserver_x64` (PID del host) → **ocupa el
  443**.

Por eso `deploy/.env` define `HTTPS_PORT=9443` y `HTTP_PORT=8080`. Sin ese
`.env`, compose usaba el default `443` y nginx chocaba con el servidor local.

El `nginx.conf` es **plantilla envsubst** (`${HTTPS_PORT}`) para que el
redirect `http://…:8080` apunte a `https://…:9443` y no al 443 del
vpnserver — bug corregido en el commit `93b3ad7`.

## 3. Usuarios VPN del grupo

Creados en el hub `HUB_GRUPO2` (admin del hub por vpncmd — clave en `secrets/credenciales.md` §2):

| Usuario | Uso |
|---|---|
| `g2_david_hernandez` | Coordinador — da la sesión con IP .100 |
| `g2_david_rivas` | Integrante |
| `g2_kaily_pineda` | Integrante |
| `g2_karen_somoza` | Integrante |

> Las claves no se documentan aquí (ver gestor del equipo).

## 4. Ecosistema `campus.dpdns.org` (descubierto dentro de la VPN)

Al conectar, el DNS de la VPN (`10.77.0.2`, Technitium) resuelve la zona
interna y **también dominios externos**:

| Servicio | Dirección | Qué es |
|---|---|---|
| DNS admin | `dns.campus.dpdns.org:5380` | Technitium DNS Server (panel web) |
| IdP | `10.77.1.10:8444/oidc` | **Campus OIDC** activo; la CA Campus debe estar confiada en el navegador |
| **Nuestra app (ruta asignada)** | `registro.campus.dpdns.org:8443` | Proxy reverso → `10.77.2.10:9443` — el TLS `*.campus.dpdns.org` lo termina el proxy (Caddy en `10.77.0.3`), no nuestro nginx |
| Certificados | `*.campus.dpdns.org` | Wildcard Let's Encrypt válido (la llave privada no es compartible) |

> **Corrección de interpretación (dic-2026)**: `registro.campus.dpdns.org`
> **no** es una app de referencia del docente — es **nuestra ruta asignada**
> (somos el grupo 2 → sistema "registro"/carné). El proxy reverso del
> ecosistema (`10.77.0.3:8443`, Via: Caddy) enruta por nombre a cada
> sistema del grupo; `registro.*` apunta a nuestro stack y se verificó
> e2e (`/api/v1/info` rota app1/2/3, login OIDC completo).

El ecosistema `campus.dpdns.org` dentro de la VPN:

```mermaid
flowchart LR
    subgraph vpn["VPN HUB_GRUPO2 — 10.77.2.0/24"]
        GRUPO["Equipo coordinador<br/>10.77.2.10"]
        OTROS["Clientes del grupo<br/>.100–.253 DHCP"]
    end
    DNS["dns.campus.dpdns.org:5380<br/>Technitium — DNS interno + externos"]
    IDP["IdP OIDC Campus<br/>10.77.1.10:8444/oidc<br/>CA Campus"]
    REG["registro.campus.dpdns.org:8443<br/>NUESTRA app (grupo 2)<br/>proxy 10.77.0.3 → 10.77.2.10:9443"]
    GRUPO --> DNS
    GRUPO --> IDP
    GRUPO --> REG
    REG -->|"Caddy → :9443"| GRUPO
    OTROS -->|"misma URL — red plana 10.77.0.0/16"| REG
```

> **Servidores de otros grupos**: la red es plana `10.77.0.0/16` — cualquier
> `10.77.<grupo>.x` es alcanzable desde `10.77.2.10`. El inventario de IPs
> fijas reportadas por cada grupo está en
> [`PLAN-IP-FIJAS-GRUPO2.md`](PLAN-IP-FIJAS-GRUPO2.md) §8. Primer caso real:
> **Biblioteca (grupo 4)** usa la URL oficial
> `https://biblioteca.campus.dpdns.org:8443/api/v1` para INT-02; en modo
> INTERNET la URL directa `10.77.4.10:9443` falla la verificación TLS.

### Estado de lo pedido al docente (dic-2026)

| # | Pedido | Estado |
|---|---|---|
| 1 | Dominio + DNS | ✅ **Resuelto distinto**: en vez de subdominio propio `registro-g2.*`, el docente asignó la ruta compartida `registro.campus.dpdns.org:8443` — el proxy reverso del ecosistema ya enruta a `10.77.2.10` |
| 2 | Certificado TLS | ✅ **Resuelto**: el wildcard Let's Encrypt `*.campus.dpdns.org` lo termina el proxy (Caddy `10.77.0.3`) — nuestro nginx sigue con cert interno para el acceso directo |
| 3 | Cliente OIDC Campus | ✅ Recibido de Grupo 1/3, configurado y desplegado; el login usa `https://10.77.1.10:8444/oidc` |
| 4 | Usuarios de prueba con sus `sub` | ✅ Cuatro cuentas activas vinculadas por `issuer + sub`; `sub` y correos permanecen en archivos privados |
| 5 | ~~Estabilidad de la IP VPN~~ | ✅ Resuelto por el esquema del docente (dic-2026): IP fija `10.77.2.10` — ver [`PLAN-IP-FIJAS-GRUPO2.md`](PLAN-IP-FIJAS-GRUPO2.md) |

El sistema funciona con **modo INTERNET+PRUEBAS** (`INTEGRACION_MODO=STUB`
con `CATALOGOS` y `COLECTURIA` seleccionados en REAL; Biblioteca permanece
en STUB). La URL REAL conservada de Biblioteca es
`https://biblioteca.campus.dpdns.org:8443/api/v1`. La prueba e2e de INT-02
con `EST-001`/`EST-002` es histórica; los identificadores actuales deben ser
reconfirmados por el grupo 4.

## 5. Verificación realizada

```sh
# Por la URL oficial (proxy del ecosistema — cert válido, sin -k)
curl -s https://registro.campus.dpdns.org:8443/api/v1/info    # rota app1/app2/app3
curl -s https://registro.campus.dpdns.org:8443/api/v1/health  # {"status":"ok"}
# Acceso directo (fallback)
curl -k https://10.77.2.10:9443/api/v1/info
curl -k https://10.77.2.10:9443/api/v1/health
curl -s -o /dev/null -w '%{redirect_url}' http://10.77.2.10:8080/  # -> :9443
```

- Balanceo round-robin verificado (4/4/4 en 12 requests; también rotando a
  través del proxy).
- Login OIDC e2e verificado por la URL del proxy el 09-dic-2026
  (`docs/evidencias/internet_e2e_20261209.md`).
- `/api/v1/health` → redis + postgres ok.
- BD con seed (~1500 titulares, cuentas de prueba, franjas, carnés).
- PWA sirviendo (`manifest.webmanifest`, `sw.js` 200).
- Volúmenes `deploy_postgres-data` / `deploy_redis-data` persisten datos.

## 6. Acceso para el resto del grupo

Cualquier integrante con VPN conectada (cualquier hub de la malla
`10.77.0.0/16`, no solo `HUB_GRUPO2`) puede abrir:

- **App (oficial)**: `https://registro.campus.dpdns.org:8443` → cert válido,
  sin advertencias. Pasa por el proxy del ecosistema.
- **App (directa)**: `https://10.77.2.10:9443` → cert interno mkcert; instalar
  la CA del grupo para evitar advertencias o aceptar la advertencia.
- **Login**: OIDC Campus (`https://10.77.1.10:8444/oidc`). La cuenta local
  se resuelve por `issuer + sub`; tras cerrar sesión, **Probar con otra
  cuenta** fuerza `prompt=login` porque Campus no ofrece logout global.

## 7. Estado del código en el servidor

El árbol de trabajo documentado corresponde al commit
`e1434db` (`fix(ops): detect titular role in integration probe`). La corrección
ajusta únicamente la sonda operativa para resolver el rol desde la BD local
(con `SONDA_ROL` como override); no cambia la lógica de negocio ni la
infraestructura. Si se reconstruye el despliegue desde cero, la documentación
debe mantenerse alineada con el commit publicado:

- El servidor corre las imágenes reconstruidas de `app1`, `app2`, `app3` y
  `nginx` desde ese árbol.

## 8. Si el docente no responde a tiempo — superado parcialmente

> **Actualización 11-dic-2026**: el escenario "sin dominio/cert del docente"
> quedó resuelto por la **ruta asignada del ecosistema**
> (`registro.campus.dpdns.org:8443` vía proxy compartido). El cliente OIDC
> Campus y las cuatro vinculaciones locales ya están desplegados. El
> mantenimiento pendiente es renovar la CA Campus antes del 22-dic-2026 y
> completar la prueba interactiva desde un navegador que confíe en ella.

Evaluado originalmente: se puede usar un **dominio externo provisional**
(nip.io/sslip.io o DuckDNS) que resuelva a `10.77.2.10` — el DNS de la VPN
resuelve dominios externos (verificado: `10.77.2.10.nip.io` → `10.77.2.10`).

**Pero**: el certificado seguiría siendo autofirmado y el login seguiría en
STUB — por eso se decidió mantener la IP hasta tener los recursos del
docente. La migración a `campus.dpdns.org` resultó ser solo de
configuración (`.env` + redirect URIs del client OIDC), sin tocar código.
