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
Requisitos: VPN **conectada** (para leer gateway/DNS/máscara del lease
DHCP actual) — si está desconectada pide los datos a mano o se conecta
primero. Flags útiles: `-WhatIf` (simular), `-Dhcp` (revertir), `-Ip` (otra).

Equivalente manual (lo que indicó el docente): `ncpa.cpl` → adaptador
**VPN - VPN Client** → Propiedades de IPv4 → "Usar la siguiente IP" →
IP `10.77.2.10`, más los datos de red del hub G2 (según
`Guia_Prueba_VPN_SoftEther_UES.md` §2 y el lease DHCP):

| Campo | Valor |
|---|---|
| Dirección IP | `10.77.2.10` |
| Máscara | `255.255.255.0` (subred del hub `/24`) |
| Puerta de enlace | `10.77.2.1` (L3 switch del hub) |
| DNS | los del lease — Technitium `10.77.0.2` (resuelve `campus.dpdns.org` y externos) |

> El script hace esto mismo pero **lee máscara/gateway/DNS del lease
> actual** — úsalo con la VPN conectada para no teclear nada. Si la VPN
> está desconectada, los valores de arriba sirven de referencia.

> La IP fija se configura **solo en el PC servidor**. No tocar los
> adaptadores de los clientes.

### 3.3 Verificar

```sh
ipconfig | findstr 10.77     # → 10.77.2.10 en el adaptador VPN
# desconectar y reconectar la VPN → la IP NO debe volver a DHCP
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

### 3.5 DNS del campus — pendiente del docente

Pedile al docente el registro **A** `registro-g2.campus.dpdns.org → 10.77.2.10`
(sustituye el pendiente de `DESPLIEGUE-VPN.md` §4 — ahora con IP estable).
Mientras no exista, la URL de trabajo sigue siendo `https://10.77.2.10:9443`
(o `https://10.77.2.10.nip.io:9443`, que resuelve solo por DNS wildcard).

### 3.6 Avisar al grupo

Mensaje: *"Sistema arriba — https://10.77.2.10:9443"*. Los clientes no
cambian nada: su IP dinámica sigue funcionando para entrar.

## 4. Qué cambia respecto al esquema anterior

| Antes (DHCP .100–.200) | Ahora (fija .10) |
|---|---|
| La IP podía cambiar en cada reconexión | Estable mientras no se toque el adaptador |
| Cada cambio = proc. 17 §5 completo (cert, .env, Keycloak, rebuild) | El launcher lo haría solo, pero ya no debería hacer falta |
| URL/cert/DNS siempre "provisionales" | Base firme para el dominio `registro-g2.campus.dpdns.org` y el IdP campus |
| Docs con `.100` por todas partes | Referencias a `.10` una vez confirmado el acuerdo |

El §5 del proc. 17 **se conserva como contingencia** (si algún día la IP
tuviera que cambiar por fuerza mayor).

## 5. Cómo revertir

`scripts/vpn/Fijar-IP-VPN.bat -Dhcp` (o ncpa.cpl → "Obtener una dirección
IP automáticamente"). El equipo vuelve al pool dinámico y el launcher
detectará la IP que asigne el hub como siempre.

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
