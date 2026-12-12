# Plan de IPs fijas del Grupo 2 — VPN UES

> Estado: **VIGENTE** — tabla de §2 fijada por el coordinador (dic-2026);
> el grupo queda notificado por este documento. Pendiente externo: el
> registro DNS del docente (§3.5).
>
> Origen: aclaración del docente (dic-2026) sobre el esquema de IPs de la
> VPN. Complementa [`DESPLIEGUE-VPN.md`](DESPLIEGUE-VPN.md) (despliegue
> realizado) y [`Guia_Prueba_VPN_SoftEther_UES.md`](Guia_Prueba_VPN_SoftEther_UES.md).

## 1. Esquema de IPs de la VPN (según el docente)

- Red única **`10.77.0.0/16`**: toda dirección `10.77.x.x` puede comunicarse
  con cualquier otra — **la separación entre grupos es solo lógica** (cada
  grupo tiene su hub `HUB_GRUPO#`).
- **`10.77.<grupo>.<100–253>`** → pool **dinámico** (DHCP del SecureNAT del
  hub). Se asigna al conectar si el adaptador no tiene IP. Pensado para
  **clientes** de las aplicaciones.
- **`10.77.<grupo>.<2–99>`** → rango reservado para **IPs fijas** asignadas
  directamente al adaptador de red virtual VPN. Pensado para **servidores**
  (webapps, balanceadores, base de datos): "los servidores no pueden estar
  cambiando de IP".
- La IP fija se configura en el equipo servidor por el grupo (de acuerdo
  interno) desde `ncpa.cpl` → adaptador VPN → IPv4, o con el script de §3.2.

**Implicación para nosotros**: el servidor usaba `10.77.2.100`, que está
en el pool dinámico — podía cambiar en cada reconexión y arrastraba la
URL, el certificado, `KC_HOSTNAME`/`AUTH_ISSUER`, las redirect URIs de
Keycloak y el futuro registro DNS (todo el §5 del proc. 17 existe por
eso). Con IP fija `<100` todo eso queda estable de forma permanente.

## 2. Asignación de IPs del Grupo 2 (`10.77.2.x`)

| IP | Uso | Estado |
|---|---|---|
| `10.77.2.10` | **Servidor principal** — equipo coordinador: nginx + app1/2/3 + postgres + redis + keycloak (un solo host, todo en Docker) | **asignada** |
| `10.77.2.11`–`.19` | Reserva: futuros nodos `appN`, balanceador o BD si se reparten en otros equipos | reserva |
| `10.77.2.20`–`.99` | Libres para otros servidores del grupo | libre |
| `10.77.2.100`–`.253` | Clientes del grupo — **dinámico, no tocar** | DHCP SecureNAT |

> Hoy app1/2/3 son contenedores del mismo host → **una sola IP basta**. Las
> reservas `.11–.19` son por si el despliegue crece a varios equipos.
> Los integrantes que solo consumen la app siguen con IP dinámica — no
> hay que configurar nada en sus PCs.

## 3. Procedimiento para fijar la IP

### 3.1 Acuerdo del grupo

La tabla de §2 quedó **fijada por el coordinador** — difundirla al grupo
para que nadie asigne por su cuenta una IP del rango `2–99` (colisiones).

### 3.2 Fijar la IP en el adaptador VPN

**Opción A — script (recomendado)**: `scripts/vpn/Fijar-IP-VPN.bat`
(doble clic; usa `10.77.2.10` por defecto, auto-eleva a admin).
Funciona **con la VPN conectada o desconectada** — ya no necesita leer
el lease DHCP (DNS por defecto `10.77.0.2`). Flags útiles: `-WhatIf`
(simular), `-Dhcp` (revertir), `-Ip` (otra), `-HubGateway` (otro next-hop
de la ruta /16), `-SkipRoute16` (no crear la ruta /16).

**Modo SPLIT TUNNEL — no poner gateway por defecto.** El script fija la
IP **sin puerta de enlace** en el adaptador VPN y agrega una ruta
persistente `10.77.0.0/16 → 10.77.2.1` (next-hop del hub G2). Así:

- `10.77.x.x` (todos los grupos) → siempre por la VPN, nunca se filtra.
- Todo lo demás (internet, DNS público) → sigue saliendo por Wi-Fi.

> ⚠️ **Por qué importa**: si el adaptador VPN tiene gateway por defecto
> `10.77.2.1` y el túnel está caído (o el adaptador queda habilitado sin
> sesión), Windows manda TODO el tráfico a un gateway inalcanzable → se
> cae internet, DNS y cualquier app que dependa de él. Ya pasó en este
> equipo (dic-2026); por eso el script además **verifica al final que no
> quede ninguna ruta `0.0.0.0/0` por el adaptador VPN** y desactiva la
> autoconfiguración APIPA (`169.254.x.x`) para que no reaparezca.

Equivalente manual (lo que indicó el docente, **con la corrección de
gateway**): `ncpa.cpl` → adaptador **VPN - VPN Client** → Propiedades de
IPv4 → "Usar la siguiente IP" → IP `10.77.2.10`, más los datos de red
del hub G2 (según `Guia_Prueba_VPN_SoftEther_UES.md` §2):

| Campo | Valor |
|---|---|
| Dirección IP | `10.77.2.10` |
| Máscara | `255.255.255.0` (subred del hub `/24`) |
| Puerta de enlace | **vacío** — la VPN no debe enrutar internet |
| DNS | Technitium `10.77.0.2` (resuelve `campus.dpdns.org` y externos) |

Y para alcanzar otros grupos (`10.77.1.x`, `10.77.3.x`, …) agregar la ruta
persistente del hub **atada al adaptador VPN** (en CMD **como
administrador** — `route add -p` no sirve aquí porque no guarda la
interfaz y puede quedar atada a Wi-Fi si el adaptador está caído):

```bat
netsh interface ipv4 add route prefix=10.77.0.0/16 interface="VPN - VPN Client" nexthop=10.77.2.1 store=persistent
```

> El script hace todo esto solo (IP + DNS + ruta /16 + limpieza de
> gateway/APIPA). Solo úsalo a mano si el script falla.

> La IP fija se configura **solo en el PC servidor**. No tocar los
> adaptadores de los clientes.

### 3.3 Verificar

```sh
ipconfig | findstr 10.77                    # → 10.77.2.10 en el adaptador VPN
route print -4 | findstr "10.77.0.0"        # → 10.77.0.0/16 via 10.77.2.1
# desconectar y reconectar la VPN → la IP NO debe volver a DHCP
# y el internet debe seguir funcionando con el túnel caído (split tunnel)
```

### 3.4 Propagar la IP al sistema

```sh
python launcher/app.py        # o doble clic en launcher/Arrancar-Servidor.bat
```

El launcher detecta `10.77.2.10` y reescribe `deploy/.env` +
`deploy/env/.env` (con backup `.bak`), levanta el stack y verifica health.
Después, dos botones del launcher:

- **Regenerar cert** → mkcert cubre `10.77.2.10` (+ nip.io, duckdns, localhost).
- **Actualizar Keycloak** → agrega `https://10.77.2.10:9443/*` a las
  redirect URIs del client `carne-pwa` (la vieja `.100` puede quedar, es inofensiva).

### 3.5 DNS del campus — resuelto (distinto a lo pedido)

~~Pedile al docente el registro **A** `registro-g2.campus.dpdns.org → 10.77.2.10`~~
**Resuelto dic-2026**: en vez de subdominio propio, el docente asignó la
ruta compartida **`registro.campus.dpdns.org:8443`** — el proxy reverso
del ecosistema (`10.77.0.3`) ya apunta a `10.77.2.10:9443` con cert
wildcard válido. La URL de trabajo es esa; `https://10.77.2.10:9443`
queda como fallback directo.

### 3.6 Avisar al grupo

Mensaje: *"Sistema arriba — https://registro.campus.dpdns.org:8443"*
(fallback directo: `https://10.77.2.10:9443`). Los clientes no cambian
nada: su IP dinámica sigue funcionando para entrar.

## 4. Qué cambia respecto al esquema anterior

| Antes (DHCP .100–.200) | Ahora (fija .10) |
|---|---|
| La IP podía cambiar en cada reconexión | Estable mientras no se toque el adaptador |
| Cada cambio = proc. 17 §5 completo (cert, .env, Keycloak, rebuild) | El launcher lo haría solo, pero ya no debería hacer falta |
| URL/cert/DNS siempre "provisionales" | **Resuelto**: ruta oficial `registro.campus.dpdns.org:8443` vía proxy del ecosistema (cert válido) + IP fija `.10` |
| Docs con `.100` por todas partes | Referencias a `.10` una vez confirmado el acuerdo |

El §5 del proc. 17 **se conserva como contingencia** (si algún día la IP
tuviera que cambiar por fuerza mayor).

## 5. Cómo revertir

`scripts/vpn/Fijar-IP-VPN.bat -Dhcp` (o ncpa.cpl → "Obtener una dirección
IP automáticamente"). El script vuelve el adaptador a DHCP, quita la ruta
`10.77.0.0/16` y reactiva la autoconfiguración — el equipo regresa al pool
dinámico y el launcher detectará la IP que asigne el hub como siempre.

## 6. Seguridad — la red es plana

Como **toda** `10.77.x.x` se comunica, cualquier cliente de **otro grupo**
puede alcanzar `https://10.77.2.10:9443` y Keycloak `:8081`. Mitigaciones
sugeridas (ver `../tecnico/modelo-amenazas.md` §2.6):

- Firewall de Windows: permitir 9443/8081 **solo desde `10.77.2.0/24`**
  (regla con `-RemoteAddress`), no desde toda la /16.
- No publicar más puertos de los necesarios.
- Las `svc_*` de los demás grupos son revocables si se filtran.

## 7. Inventario de lo que depende de la IP (referencia rápida)

| Elemento | Archivo / lugar | ¿Se actualiza solo? |
|---|---|---|
| `VITE_IDP_AUTHORIZE_URL`, `DOMAIN`, `KC_HOSTNAME` | `deploy/.env` | ✅ launcher |
| `AUTH_ISSUER`, `CORS_ALLOWED_ORIGINS` | `deploy/env/.env` | ✅ launcher |
| IP del adaptador VPN | Windows (ncpa.cpl / script) | manual, una vez |
| Cert TLS SANs | `deploy/certs/` | botón "Regenerar cert" |
| Redirect URIs Keycloak | Admin API / `keycloak_setup.py` | botón "Actualizar Keycloak" |
| Registro DNS campus | docente (Technitium) | manual (§3.5) |
| `KC_HOSTNAME` default compose | `deploy/docker-compose.intranet.yml` | ya apunta a `.10` |
| Plantillas `.env.intranet`/`.env.example` | `deploy/env/` | ya actualizadas |

## 8. IPs fijas reportadas por los demás grupos

IPs **estáticas** que cada grupo notificó para sus servidores (rango
`10.77.<grupo>.2–99`). Son datos reportados por ellos — no verificables
hasta que sus sistemas estén arriba; la conectividad es plana `/16`.

| Grupo | IPs fijas reportadas | Estado |
|---|---|---|
| Grupo 1 | `10.77.1.10` (coord.), `.11`, `.12`, `.13` | reportado |
| Grupo 2 (nosotros) | `10.77.2.10` servidor; `.11–.19` reserva | **vigente** (§2) |
| Grupo 3 | `10.77.1.10`–`.13` (mismo reporte que G1 — ¿error o comparten?) | reportado, **dudoso** |
| Grupo 4 (Biblioteca) | `10.77.4.10` — **confirmado**; API oficial conservada `https://biblioteca.campus.dpdns.org:8443/api/v1` (INT-02 en STUB temporal; la URL por IP no valida TLS en INTERNET) | reportado, pendiente de disponibilidad |
| Grupo 5 | `10.77.5.10` (coord.), `.11`, `.12`, `.13` | reportado |
| Grupo 6 | `10.77.6.60` (coord.), `.61`, `.62`, `.63` | reportado |
| Grupo 7 | `10.77.7.70` + "otras del mismo segmento" | reportado, incompleto |
| Grupo 8 | — | sin reporte |

> ⚠️ **Grupo 3 reportó las mismas IPs que Grupo 1** (`10.77.1.x`) — si es
> un error de digitación no pasa nada, pero si ambos grupos configuran
> `10.77.1.10` habrá colisión en la red plana. Conviene confirmar con el
> docente o con el grupo 3 su subred real (`10.77.3.x` según el esquema).
>
> El coordinador de cada grupo elige su offset dentro del rango `2–99`
> (G6 usa `.60`, G7 `.70`); no hay registro central — este cuadro es el
> único inventario conocido.
