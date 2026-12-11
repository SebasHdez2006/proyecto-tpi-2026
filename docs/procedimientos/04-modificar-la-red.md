# Procedimiento 04 — Cómo modificar la red (VPN, DNS, puertos, firewall)

> Caso: necesitas tocar la infraestructura de red — crear/quitar usuarios
> VPN, cambiar el DNS, liberar el puerto 443, ajustar el firewall, o la IP
> del equipo cambió. Este manual cubre cada capa.
>
> **Advertencia**: los cambios en el hub VPN y el DNS del campus afectan a
> todo el grupo — confirma con tu equipo antes de tocar usuarios/admin.

## 0. Las 3 capas de red involucradas

```mermaid
flowchart LR
    subgraph Capa1["1. VPN SoftEther (internet → aula)"]
        CLI[Cliente VPN<br/>g2_david_hernandez]
        HUB[HUB_GRUPO2<br/>vpn-ues.vpnazure.net]
    end
    subgraph Capa2["2. IP/DHCP del hub (10.77.2.x)"]
        DHCP[SecureNAT<br/>DHCP clientes 10.77.2.100-253]
    end
    subgraph Capa3["3. Puertos/firewall del equipo"]
        FW[Windows Firewall<br/>8080/9443]
        APP[Nginx Docker<br/>publica 8080/9443]
    end
    CLI --> HUB --> DHCP --> FW --> APP
```

| Capa | Qué controla | Dónde se cambia |
|---|---|---|
| VPN | Quién entra y con qué usuario/clave | `vpncmd` al hub `HUB_GRUPO2` |
| IP | DHCP de clientes; IP fija del servidor | SecureNAT del hub (clientes) o adaptador VPN (`10.77.2.10`, servidor) |
| Puertos | Qué expone el equipo a la VPN | `deploy/.env` + firewall Windows |

## 1. Usuarios VPN del grupo

Los usuarios se crean en el **hub** `HUB_GRUPO2` del servidor
`vpn-ues.vpnazure.net`, con la clave de admin del hub (está en
`secrets/credenciales.md` §2 — **no va en el repo**).

### Con vpncmd (CLI)

```sh
# Conectarse al hub como admin — sustituir <CLAVE_HUB> por la de secrets/credenciales.md §2
"C:\Program Files\SoftEther VPN Client\vpncmd.exe" \
  /SERVER:vpn-ues.vpnazure.net /HUB:HUB_GRUPO2 /PASSWORD:<CLAVE_HUB>
```

Dentro de vpncmd (modo `Hub`):
```
UserList                        # listar usuarios del hub
UserCreate g2_nuevo_usuario     # crear usuario (pide nombre)
UserPasswordSet g2_nuevo_usuario # asignar/cambiar clave
UserDelete g2_usuario_viejo     # eliminar
UserEnable g2_usuario           # habilitar
UserDisable g2_usuario          # deshabilitar
```

> Si `vpncmd` no conecta por TLS, puede requerir aceptar el cert del
> servidor o usar `/CLIENTCERT:` — en la guía está el procedimiento exacto.

### Alternativa — VPN Server Manager (GUI)

Abrir `"C:\Program Files\SoftEther VPN Server\vmgr.exe"` (o VPN Client
Manager si es el cliente) → conectar al servidor → hub `HUB_GRUPO2` →
**Manage Users** → crear/editar.

### Dar de alta a un compañero nuevo

1. Crear el usuario VPN (arriba).
2. Compartirle: servidor `vpn-ues.vpnazure.net:443`, hub `HUB_GRUPO2`,
   su usuario y clave.
3. Él instala SoftEther Client, crea la conexión y conecta → recibe IP
   `10.77.2.x` por DHCP.
4. Entra a `https://10.77.2.10:9443` (acepta cert autofirmado una vez).
5. Login STUB con un identificador de prueba o su cuenta.

## 2. La IP del equipo (10.77.2.10) — qué pasa si cambia

> **Actualización dic-2026**: el docente definió el esquema de IPs — los
> **servidores deben usar IP fija** del rango `10.77.2.2–99` asignada al
> adaptador VPN (el DHCP `100–253` es para clientes). Plan y procedimiento:
> [`../vpn/PLAN-IP-FIJAS-GRUPO2.md`](../vpn/PLAN-IP-FIJAS-GRUPO2.md)
> (servidor `10.77.2.10`). Si el servidor pierde la IP fija, restáurala con
> `scripts/vpn/Fijar-IP-VPN.bat`; no uses una dirección DHCP de cliente para
> publicar el servidor. El procedimiento dinámico siguiente queda solo como
> contingencia si el docente autoriza renumerar.

El servidor debe conservar `10.77.2.10`. El SecureNAT entrega por DHCP a
clientes direcciones del rango `10.77.2.100–253`, que pueden cambiar al
reconectar.

### Verificar la IP actual

```sh
ipconfig | findstr /C:"10.77"     # Windows
grep "10.77" /etc/resolv.conf     # Linux (si aplica)
```

### Si el servidor perdió la IP fija `.10`

Restaurar primero `.10` con el script indicado en el plan del grupo. Solo si
el docente autoriza renumerar se actualizan también las URLs y registros:

**a) Contingencia autorizada** — compartir temporalmente la nueva IP:
```sh
# La app sigue en el mismo puerto; solo cambia la IP en la URL
# https://10.77.2.X:9443  (donde X es la nueva)
```

**b) Fijar IP estática en el adaptador VPN** — el docente confirmó que el
rango `10.77.2.2–99` está reservado para servidores: se asigna directo al
adaptador virtual desde `ncpa.cpl` o con `scripts/vpn/Fijar-IP-VPN.bat`.
Ver [`../vpn/PLAN-IP-FIJAS-GRUPO2.md`](../vpn/PLAN-IP-FIJAS-GRUPO2.md).

**c) Si hay DNS del grupo** — actualizar el registro A al nuevo valor
(ver §3).

## 3. DNS del campus (Technitium)

El DNS interno `dns.campus.dpdns.org:5380` resuelve la zona
`campus.dpdns.org`. Solo es relevante cuando tengas el dominio del
docente (ver proc. 01 §1). Mientras tanto, la app se accede por IP.

### Crear/actualizar un registro (cuando aplique)

- **Panel web**: `http://dns.campus.dpdns.org:5380` → login → zona →
  Add/Edit Record → tipo `A`, valor = IP del servidor (`10.77.2.10` cuando
  se aplique la IP fija — ver `../vpn/PLAN-IP-FIJAS-GRUPO2.md`).
- **API** (con token): `POST /api/zones/records/add` (ver proc. 01 §1B).

> Si la IP cambia y ya existe el registro DNS, **actualizarlo** al nuevo
> valor — es la única forma de que el dominio siga funcionando.

## 4. Puertos y firewall del equipo

La app publica `HTTP_PORT=8080` y `HTTPS_PORT=9443` (definidos en
`deploy/.env`). El **443 está ocupado por `vpnserver_x64`** (SoftEther
Server local del equipo).

### Ver qué ocupa cada puerto

```sh
netstat -ano | findstr ":443 :8080 :9443"
# 443 -> vpnserver_x64 (PID del SoftEther Server local)
# 8080/9443 -> Docker (com.docker.backend / vpnkit)
```

### Cambiar los puertos de la app

Editar `deploy/.env`:
```ini
HTTP_PORT=8080      # redirect HTTP->HTTPS
HTTPS_PORT=9443     # TLS de la app
# Si liberas el 443 (detienes vpnserver_x64): HTTPS_PORT=443
```

```sh
docker compose up -d   # recrea nginx con los nuevos puertos
```

> Al cambiar `HTTPS_PORT`, el redirect HTTP→HTTPS se ajusta solo
> (envsubst de la plantilla). Pero las **redirect URIs del IdP** y los
> bookmarks del grupo deben actualizarse a la nueva URL.

### Firewall de Windows

Docker Desktop suele crear las reglas automáticamente, pero si otro equipo
no puede entrar:

```sh
# Ver reglas de Docker (PowerShell como admin)
Get-NetFirewallRule -DisplayName "*docker*" | Select DisplayName,Enabled,Profile

# Abrir explícitamente los puertos (PowerShell como ADMINISTRADOR)
New-NetFirewallRule -DisplayName "App-HTTP-8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow -Profile Any
New-NetFirewallRule -DisplayName "App-HTTPS-9443" -Direction Inbound -Protocol TCP -LocalPort 9443 -Action Allow -Profile Any
```

> El perfil de la VPN suele ser **Public** — las reglas deben aplicar a
> `Any` o `Public`. Sin elevación de admin no se pueden crear reglas.

### ¿Detener el vpnserver_x64 local para liberar el 443?

Si **no usas** el servidor SoftEther local para nada:

```sh
# Opción A — servicios
services.msc → "SoftEther VPN Server" → Detener
# Opción B — terminar proceso
taskkill /F /IM vpnserver_x64.exe
```

Luego `HTTPS_PORT=443` en `deploy/.env` + `docker compose up -d` → la app
queda en `https://10.77.2.10/` (URL limpia, sin `:9443`).

> ⚠️ Solo hazlo si estás seguro de que ese servidor local no lo necesita
> nadie del equipo — podría ser parte de otra práctica.

## 5. El servidor SoftEther local (vpnserver_x64)

Es un **servidor** SoftEther corriendo en TU equipo (distinto del cliente
que te conecta a la VPN de la UES). Ocupa el 443.

- **Para qué sirve**: probablemente una práctica de SoftEther del curso —
  levanta un servidor VPN propio en localhost.
- **Por qué estorba**: su puerto 443 impide que nginx use el 443 → por eso
  la app va en 9443.
- **Cómo verificarlo**: `netstat -ano | findstr :443` + `tasklist | findstr
  vpnserver`.

## 6. Escenarios de red comunes

| Situación | Acción |
|---|---|
| Compañero no conecta a la VPN | Verificar usuario existe en hub (`UserList`), clave correcta, servidor `vpn-ues.vpnazure.net:443` |
| Compañero conecta pero no abre la app | Verificar que está en `HUB_GRUPO2` (no otro hub), que la IP es `10.77.2.x`, probar `https://10.77.2.10:9443/api/v1/health` |
| IP del coordinador cambió | Compartir nueva URL; si hay DNS, actualizar registro A — o mejor, fijar IP estática (`../vpn/PLAN-IP-FIJAS-GRUPO2.md`) |
| Nadie entra a la app | `docker compose ps` + `curl localhost:9443` local → si local funciona, es red/firewall; si no, es Docker |
| Quiero cambiar el puerto | `deploy/.env` + `docker compose up -d` (§4) |
| Quiero liberar el 443 | Detener `vpnserver_x64` (§4/§5) |
| Crear usuario VPN nuevo | vpncmd `UserCreate`/`UserPasswordSet` (§1) |
| El DNS del campus no resuelve | Verificar VPN conectada (el DNS 10.77.0.2 solo existe dentro de la VPN) |

## 7. Lo que NO debes tocar sin coordinación

- ❌ La config del hub `HUB_GRUPO2` del lado del servidor UES (eso es del
  docente/admin central) — solo gestionas **usuarios dentro del hub**.
- ❌ El rango DHCP `10.77.2.0/24` ni la IP del gateway `10.77.2.1`.
- ❌ Otros hubs de la VPN (`VPNTests`, hubs de otros grupos).
- ❌ Reconfigurar el `vpnserver_x64` local si otros del equipo lo usan.
