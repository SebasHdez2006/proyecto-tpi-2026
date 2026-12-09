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
| URL de la app | **`https://10.77.2.10:9443`** |
| Redirect | `http://10.77.2.10:8080` → `:9443` |
| Certificado | Autofirmado (advertencia aceptable una vez) |
| Stack | nginx + app1/2/3 + redis + postgres (Docker compose) |
| Estado | ✅ Desplegado y verificado |

## 2. Por qué el puerto 9443 y no 443

El equipo del coordinador ejecuta **dos** cosas de SoftEther:

- **Cliente** VPN → `g2_david_hernandez` → hub `HUB_GRUPO2` (da la IP .100).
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
| IdP | `idp.campus.dpdns.org:8443` | **Keycloak**, realm `campus` (OIDC discovery OK) |
| App referencia | `registro.campus.dpdns.org:8443` | App del docente — usa `client_id=registro-web` + PKCE S256 |
| Certificados | `*.campus.dpdns.org` | Wildcard Let's Encrypt válido (la llave privada no es compartible) |

El ecosistema `campus.dpdns.org` dentro de la VPN:

```mermaid
flowchart LR
    subgraph vpn["VPN HUB_GRUPO2 — 10.77.2.0/24"]
        GRUPO["Equipo coordinador<br/>10.77.2.10"]
        OTROS["Resto del grupo<br/>.100–.200 DHCP"]
    end
    DNS["dns.campus.dpdns.org:5380<br/>Technitium — DNS interno + externos"]
    IDP["idp.campus.dpdns.org:8443<br/>Keycloak realm 'campus'"]
    REF["registro.campus.dpdns.org:8443<br/>app de referencia del docente"]
    NUEVO["registro-g2.campus.dpdns.org<br/>(pendiente — nuestro dominio)"]
    GRUPO --> DNS
    GRUPO --> IDP
    GRUPO --> REF
    NUEVO -.->|"A → 10.77.2.10<br/>cuando el docente lo cree"| GRUPO
    OTROS --> GRUPO
```

> **Servidores de otros grupos**: la red es plana `10.77.0.0/16` — cualquier
> `10.77.<grupo>.x` es alcanzable desde `10.77.2.10`. El inventario de IPs
> fijas reportadas por cada grupo está en
> [`PLAN-IP-FIJAS-GRUPO2.md`](PLAN-IP-FIJAS-GRUPO2.md) §8. Primer caso real:
> **Biblioteca (grupo 4)** en `10.77.4.10:9443` — INT-02 en producción desde
> dic-2026.

### Pendiente del docente (solicitado)

Para pasar de `10.77.2.10:9443` autofirmado a un dominio real con cert
válido e IdP:

1. Dominio `registro-g2.campus.dpdns.org` + credenciales/API token
   Technitium → registro **A → 10.77.2.10**.
2. Certificado TLS para ese subdominio (emitido por la CA del ecosistema).
3. Cliente OIDC confidential `registro-g2` en realm `campus` con redirect
   URIs (`/`, `:9443/`, `https://10.77.2.10:9443/`).
4. 2 usuarios de prueba con sus `sub`.
5. ~~Confirmación de estabilidad de la IP VPN~~ → **resuelto por el
   esquema del docente** (dic-2026): IP fija en el adaptador para
   servidores (rango `2–99`). Procedimiento:
   [`PLAN-IP-FIJAS-GRUPO2.md`](PLAN-IP-FIJAS-GRUPO2.md).

Mientras tanto, el sistema funciona completo en modo STUB.

## 5. Verificación realizada

```sh
# Desde el propio equipo (VPN conectada)
curl -k https://10.77.2.10:9443/api/v1/info     # rota app1/app2/app3
curl -k https://10.77.2.10:9443/api/v1/health   # {"status":"ok"}
curl -s -o /dev/null -w '%{redirect_url}' http://10.77.2.10:8080/  # -> :9443
```

- Balanceo round-robin verificado (4/4/4 en 12 requests).
- `/api/v1/health` → redis + postgres ok.
- BD con seed (~1500 titulares, cuentas de prueba, franjas, carnés).
- PWA sirviendo (`manifest.webmanifest`, `sw.js` 200).
- Volúmenes `deploy_postgres-data` / `deploy_redis-data` persisten datos.

## 6. Acceso para el resto del grupo

Cualquier integrante que conecte su cliente SoftEther al hub `HUB_GRUPO2`
(obtiene IP `10.77.2.x` por DHCP) puede abrir:

- **App**: `https://10.77.2.10:9443` → aceptar advertencia del cert una vez.
- **Login STUB**: identificador (`estudiante_test`, `admin_test`, `ST24001`…).

> Si la IP del coordinador cambia al reconectar la VPN, la URL cambia —
> verificar con `ipconfig` y compartir la nueva IP.

## 7. Estado del código en el servidor

Todo el trabajo está commiteado y pusheado a `origin/main`:

- `99368aa..8d3b9be` — fix deploy (redirect, `.env`, plantilla nginx), docs
  VPN, rework UI/UX, limpieza de docs viejas.
- El servidor corre la imagen construida desde ese árbol.

## 8. Si el docente no responde a tiempo

Evaluado: se puede usar un **dominio externo provisional** (nip.io/sslip.io
o DuckDNS) que resuelva a `10.77.2.10` — el DNS de la VPN resuelve dominios
externos (verificado: `10.77.2.10.nip.io` → `10.77.2.10`).

**Pero**: el certificado seguiría siendo autofirmado (el obstáculo real es
el cert, no el DNS) y el login seguiría en STUB. Por eso se decidió
**mantener la IP** hasta tener los recursos del docente — el dominio
externo no aporta suficiente para justificar el cambio ahora. La migración
posterior al subdominio es solo de configuración (`.env` + certs + rebuild),
sin tocar código.
