# Procedimiento 17 — Encendido del sistema, apagado y cambio de IP

> Caso: **se apagó el PC** (o se va a apagar). Este equipo hospeda TODO el
> sistema del grupo dentro de la VPN — es un solo punto de fallo. Este
> manual cubre: (a) el orden exacto de encendido desde que prendes el PC,
> (b) qué hacer si la IP VPN `10.77.2.10` cambió, y (c) los escenarios
> típicos de apagado.
>
> Complementa: proc. 04 (red/VPN), proc. 06 (emergencias), proc. 09
> (respaldos). Si algo no responde en el camino, salta al árbol del proc. 06.

## 0. TL;DR — encendido en 5 pasos

```text
docker info                                    # 1. ¿Docker Desktop arriba?
# conectar VPN en SoftEther Client Manager      # 2. hasta tener 10.77.2.x
cd deploy
docker compose -f docker-compose.yml up -d       # 3. levantar INTERNET
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # 4. verificar (oficial)
# abrir https://registro.campus.dpdns.org:8443 y login        # 5. probar + avisar al grupo
```

Equivalente automatizado: **launcher → INICIAR TODO**, o sin intervención
con las tareas programadas del proc. 20 §6. Estado en cualquier momento:
`python scripts/ops.py health`.

El adaptador del servidor debe mostrar la IP fija `10.77.2.10`. Los clientes
usan DHCP (`10.77.2.100–253`). Si el servidor no tiene `.10`, ve a §5 antes
de verificar el despliegue.

## 1. Qué vive en este PC (mapa de arranque)

```mermaid
flowchart TB
    subgraph PC["PC SERVIDOR-G2 (este equipo)"]
        WIN[Windows + sesión]
        DD[Docker Desktop]
        subgraph STACK["docker compose (proyecto deploy)"]
            NGX[nginx :8080/:9443]
            APP[app1 · app2 · app3]
            PG[(postgres — datos)]
            RD[(redis — sesiones)]
            KC[keycloak :8081<br/>perfil idp · respaldo]
        end
        SE[SoftEther VPN Client<br/>→ vpn-ues.vpnazure.net]
        SV[SoftEther VPN Server local<br/>vpnserver_x64 → :443]
    end
    REM["Servidor VPN UES + DNS campus<br/>(remotos — NO dependen del PC)"]
    WIN --> DD --> STACK
    WIN --> SE --> REM
    WIN --> SV
    EQUIPO["Equipos del grupo<br/>10.77.2.x"] --> SE
    EQUIPO -->|"https://registro.campus.dpdns.org:8443"| PROXY["proxy ecosistema<br/>10.77.0.3"]
    PROXY -->|"→ :9443"| NGX
```

**Consecuencia**: si este PC se apaga, la app, la BD y las sesiones quedan
**inaccesibles para todo el grupo**. El IdP Campus es remoto; el Keycloak
local solo se usa como respaldo INTRANET. El servidor VPN de la
UES sigue vivo — solo se cae "nuestro pedazo".

## 2. Arranque paso a paso

### Paso 0 — Docker Desktop

- Debe iniciar solo al entrar a Windows: Docker Desktop →
  **Settings → General → "Start Docker Desktop when you sign in"** ✅
- Verificar que el engine responde:
  ```sh
  docker info        # si falla, abrir Docker Desktop y esperar "Engine running"
  ```

### Paso 1 — VPN cliente

1. Abrir **SoftEther VPN Client Manager** → doble clic en la conexión del
   grupo (`g2_david_hernandez`) → **Connect**.
2. Verificar la IP asignada:
   ```sh
   ipconfig | findstr "10.77"
   ```
   - Debe mostrar `10.77.2.x` en el adaptador de la VPN.
   - **¿Es `10.77.2.10`?** → continuar al paso 2.
   - **¿No tiene `.10`?** → ir a **§5** y reaplicar la IP fija antes de
     dar el sistema por bueno.

### Paso 2 — Levantar el stack

```sh
cd "D:\Backup_Sebas\UES\Ciclo 6\TPI115\Proyecto_TPI115_2026\deploy"
docker compose -f docker-compose.yml up -d
```

> Para el despliegue INTERNET el perfil `idp` no es necesario: el login usa
> Campus. Solo agrega `-f docker-compose.intranet.yml --profile idp` si vas a
> activar el respaldo INTRANET de Keycloak. El comando es idempotente — crea
> lo que falte, no reinicia lo que ya corre.
>
> Si vas a usar las **pruebas unitarias desde el host**, añade el override
> dev (publica 55432/57379): `-f docker-compose.dev.yml`. El **monitor** ya
> no lo necesita — `ops monitor` corre dentro de la red del stack.

### Paso 3 — Verificación

```sh
docker compose -f docker-compose.yml ps   # nginx + app1/2/3 + postgres + redis
curl -k https://localhost:9443/api/v1/health        # local, sin VPN
curl -k https://10.77.2.10:9443/api/v1/health      # por la IP VPN
```

- [ ] Todos los contenedores `Up`/`healthy` (nginx, app×3, postgres, redis)
- [ ] Health responde `ok` por ambas vías
- [ ] Login E2E en `https://registro.campus.dpdns.org:8443` (oficial) o `https://10.77.2.10:9443` (fallback)
- [ ] La CA Campus está instalada en el navegador de prueba y **Probar con otra cuenta** envía `prompt=login`

### Paso 4 — Avisar al grupo

Mensaje corto: *"Sistema arriba — https://registro.campus.dpdns.org:8443"*
(o la nueva IP si cambió, §5).

### Qué se auto-arranca y qué no

| Componente | `restart` policy | ¿Solo? |
|---|---|---|
| app1 / app2 / app3 | `unless-stopped` | ✅ si Docker Desktop arrancó |
| keycloak | `unless-stopped` (perfil `idp`, respaldo) | Solo si se activa INTRANET |
| nginx / postgres / redis | `unless-stopped` | ✅ si Docker Desktop arrancó |
| SoftEther VPN client | — | ❌ conexión manual (o autoconnect §6) |
| vpnserver_x64 (:443) | servicio Windows | según `services.msc` — no afecta a la app |

> Todo el stack tiene auto-restart, pero solo revive lo que ya existía: tras
> un `down`, un cambio de `.env` o de IP sigue haciendo falta el `up -d` del
> paso 2. Ver §6 para hacerlo 100% automático.

## 3. Apagado

### Apagado normal (planificado)

1. **Avisar al grupo** con anticipación (la app queda caída para todos).
2. Si hubo trámites/fotos nuevos que importen → **backup primero**
   (proc. 09 — no hay backup automático).
3. Opcional pero más limpio:
   ```sh
   docker compose -f docker-compose.yml -f docker-compose.intranet.yml stop
   ```
4. Apagar Windows normalmente.

### Apagado de emergencia

No hay nada que preparar — los volúmenes persisten. Al volver, seguir §2.

### Qué sobrevive al apagado

| Dato | ¿Sobrevive? | Nota |
|---|---|---|
| PostgreSQL (todo el estado) | ✅ | volumen `postgres-data` |
| Código y `.env` | ✅ | disco + git |
| Certificados mkcert | ✅ | disco; la **CA raíz sigue instalada** en los clientes — solo cambia el leaf si se regenera |
| Sesiones Redis | ⚠️ | AOF persiste en volumen; las sesiones de 8h pueden seguir válidas, pero si Redis no cerró limpio algunos usuarios tendrán que re-loguear |
| **IP VPN** | ✅ | servidor fijado en `10.77.2.10`; los clientes sí reciben DHCP. Si cambia la configuración del adaptador, seguir §5; la ruta oficial apunta a `.10` |
| Stack corriendo | ❌ | hay que volver a levantar (§2) |

### Lo que NUNCA hacer al apagar

- ❌ `docker compose down -v` — borra los volúmenes (BD + sesiones).
- ❌ Apagar el PC en medio de una prueba de carga k6 o de la defensa —
  resultados corruptos.
- ❌ Mover/renombrar `deploy/certs/` o `deploy/env/.env` "para ordenar".

## 4. Escenarios típicos de "apagué el PC"

| # | Escenario | Qué pasa | Qué hacer al volver |
|---|---|---|---|
| 1 | Reinicio rápido (Windows Update) | Todo cae 2–5 min | Checklist §2 completo |
| 2 | Apagado prolongado (días) | Nadie del grupo puede entrar — la app es su único acceso | Avisar antes/después; al volver §2; si la defensa es ese día, hacer dry-run la víspera |
| 3 | Olvidé conectar la VPN | `ipconfig` sin `10.77.x`; el stack puede estar up pero nadie entra por IP | Conectar SoftEther → verificar IP → si cambió, §5 |
| 4 | Docker Desktop no arrancó solo | `docker info` falla / ícono pausado | Abrir Docker Desktop, esperar engine; habilitar inicio auto (§6) |
| 5 | El servidor ya no tiene `10.77.2.10` | Puede fallar el acceso directo, certificado o proxy | Reaplicar la IP fija con el plan del grupo; seguir §5 completo solo si el docente autorizó renumerar |
| 6 | IdP Campus no responde o la CA no es confiable | Login da error de IdP; la app puede seguir saludable | Verificar VPN, `deploy/certs/campus-ca.crt` en el navegador y el endpoint Campus; para contingencia activar el perfil `idp` INTRANET |
| 7 | Quiero apagar "bien" la próxima vez | — | §3 (avisar + backup si aplica + `stop`) |

## 5. Si cambia la IP VPN — mapa de impacto y procedimiento

> **Actualización dic-2026**: el docente aclaró el esquema de IPs de la VPN
> (red `10.77.0.0/16` plana; `2–99` = IPs **fijas** de servidores,
> `100–253` = clientes dinámicos). El servidor quedó con IP fija
> **`10.77.2.10`** — ver
> [`../vpn/PLAN-IP-FIJAS-GRUPO2.md`](../vpn/PLAN-IP-FIJAS-GRUPO2.md).
> Este § queda como **contingencia** si se pierde la asignación fija o el
> docente aprueba renumerar. En el caso normal, restaura `.10` con
> `scripts/vpn/Fijar-IP-VPN.bat`; el rango DHCP `.100–.253` es para clientes.

> **Nota sobre el IdP:** las referencias a `KC_HOSTNAME`, Admin API y
> Keycloak local que siguen aplican únicamente al cambio al respaldo
> **INTRANET**. En el estado activo **INTERNET**, el IdP es Campus
> (`10.77.1.10:8444/oidc`); para problemas de acceso se revisan primero la
> CA Campus, la conectividad y la sesión, no un realm local.

### Por qué pasa

La IP del servidor debe ser fija (`10.77.2.10`, rango reservado `.2–.99`).
El rango DHCP `10.77.2.100–253` corresponde a clientes. Si el adaptador
del servidor vuelve a DHCP y obtiene otra IP, fija de nuevo `.10` con el
procedimiento de `docs/vpn/PLAN-IP-FIJAS-GRUPO2.md`.

### Mapa de impacto — solo si se autoriza `10.77.2.10 → 10.77.2.X`

| Elemento | Dónde vive | ¿Rompe? | Acción |
|---|---|---|---|
| URL de acceso | bookmarks / mensaje al grupo | ✅ | fallback `https://10.77.2.X:9443` · **oficial rota** hasta que el proxy `10.77.0.3` se re-apunte (pedir al docente) |
| **Cert TLS (mkcert)** | `deploy/certs/server.crt` | ✅ SAN incluye IP vieja | Regenerar con la IP nueva (abajo) |
| `AUTH_ISSUER` | `deploy/env/.env` | ✅ el `iss` del token cambia con `KC_HOSTNAME` | actualizar a `http://10.77.2.X:8081/realms/tpi115` |
| `KC_HOSTNAME` | `docker-compose.intranet.yml` (default) | ✅ Keycloak emite `iss` con esta URL | exportar `KC_HOSTNAME=http://10.77.2.X:8081` o cambiar el default |
| `VITE_IDP_AUTHORIZE_URL` | `deploy/.env` | ✅ | actualizar IP → **rebuild del frontend** |
| `DOMAIN` (nip.io) | `deploy/.env` | ⚠️ cosmético | `10.77.2.X.nip.io` resuelve solo → actualizar `DOMAIN` |
| Redirect URIs del client | Keycloak admin / `keycloak_setup.py` | ✅ login redirect falla | agregar `https://10.77.2.X:9443/*` (§5 paso 5) |
| Cookies / sesiones | usuarios finales | ⚠️ leve | cookies son host-only → re-login normal, nada que hacer |
| Datos (Postgres) | volumen | ❌ | intactos |
| k6 / monitor | — | ❌ | `BASE_URL` es parámetro; el monitor es local (`ops monitor` → `localhost:8090`, sin puertos publicados) |
| CORS | `env/.env` | ❌ | la app es same-origin vía nginx |
| Docs (proc. 12, guiones) | repo | referencias viejas | actualizar cuando la IP se estabilice |
| DNS Technitium | solo modo internet | futuro | registro A → nueva IP (proc. 01 §1) |
| PWA instalada en teléfonos | clientes | ⚠️ | `start_url` es relativo; si falla, reinstalar |
| Cert de clientes | CA mkcert | ❌ | la **CA raíz no cambia** — solo se regenera el leaf, los clientes siguen confiando |

### Procedimiento de cambio de IP (paso a paso)

```text
1. Detectar  → ipconfig | findstr "10.77"     → anotar 10.77.2.X
2. Cert      → mkcert 10.77.2.X 10.77.2.X.nip.io localhost 127.0.0.1
               copiar el .crt/.key generados a deploy/certs/
               (server.crt y server.key)
3. deploy/.env       → VITE_IDP_AUTHORIZE_URL=http://10.77.2.X:8081/.../auth
                       DOMAIN=10.77.2.X.nip.io
4. deploy/env/.env   → AUTH_ISSUER=http://10.77.2.X:8081/realms/tpi115
   + exportar        → KC_HOSTNAME=http://10.77.2.X:8081
5. Keycloak admin (http://localhost:8081/admin, realm tpi115)
                     → Clients → carne-pwa → Redirect URIs:
                       agregar https://10.77.2.X:9443/*
                     (o editar REDIRECT_URIS en scripts/oidc/keycloak_setup.py
                      y re-correrlo — es idempotente)
6. Levantar         → docker compose -f docker-compose.yml \
                       -f docker-compose.intranet.yml --profile idp up -d --build
                       (el --build es por las VITE_* horneadas en el frontend)
7. Verificar        → checklist §2.3 + login E2E con la nueva IP
8. Avisar           → "sistema arriba en https://10.77.2.X:9443"
```

> **atajo si no usas OIDC**: si el sistema está en modo STUB
> (`AUTH_ISSUER` vacío), los pasos 2, 4, 5 y el rebuild no aplican —
> basta compartir la nueva URL.

### Cómo evitar que vuelva a pasar

- **IP fija en el adaptador VPN** — el docente confirmó que el rango
  `10.77.2.2–99` es para servidores con IP estática asignada al adaptador
  virtual (ya no hace falta pedírsela al admin del hub). Procedimiento:
  [`../vpn/PLAN-IP-FIJAS-GRUPO2.md`](../vpn/PLAN-IP-FIJAS-GRUPO2.md).
- **Dominio en vez de IP**: **ya resuelto** — la URL oficial es
  `registro.campus.dpdns.org:8443` (proxy del ecosistema). El `nip.io`/
  `duckdns` quedaron obsoletos; solo el fallback directo por IP depende
  de `10.77.2.10`.

## 6. Automatización — el launcher

Existe una **GUI de escritorio** que hace todo el §2 (y el §5 cuando la IP
cambia) con un botón: `launcher/` — ver `launcher/README.md`.

```sh
python launcher/app.py          # o doble clic en launcher/Arrancar-Servidor.bat
```

**INICIAR TODO** (modo INTRANET): Docker check → conecta la VPN → detecta la
IP real → reescribe los `.env` afectados (con backup `.bak`) →
`compose up -d --profile idp [--build si cambiaron VITE_*]` → health checks
con reintentos → avisos si falta cert/Keycloak para la nueva IP.

Incluye botones para **Detectar IP**, **Regenerar cert** (mkcert),
**Actualizar Keycloak** (redirect URIs por Admin API) y **Abrir app**.
Los campos se guardan en `launcher/config.json`.

**Modo INTERNET** ya está **activo** en el mismo launcher (selector arriba)
— el stack corre con `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS` tras
el proxy `registro.campus.dpdns.org:8443` desde dic-2026 (proc. 05). Los
campos de dominio/IdP/secret quedan listos para cuando llegue el client
del realm `campus` (proc. 13).

Las pestañas **Operación** e **Integración** del launcher dan además estado,
logs, respaldo/restauración, pruebas, watchdog, readiness para REAL y
conformidad de contrato (proc. 20).

**Encender el PC y olvidarse:** `scripts\windows\Instalar-Tareas.bat` registra
el arranque desatendido (`launcher/app.py --auto --watchdog`) y el respaldo
diario — proc. 20 §6.

Configuración manual equivalente (si no usas el launcher):

| Qué | Cómo |
|---|---|
| Docker Desktop al login | Settings → General → ✅ "Start Docker Desktop when you sign in" |
| Restart policies | Ya aplicadas: todos los servicios llevan `restart: unless-stopped` → el stack se auto-sana tras reinicio de Docker |
| VPN autoconnect | En SoftEther Client Manager: conexión → opciones de autoconexión; o en Programador de tareas de Windows al iniciar sesión:<br>`"C:\Program Files\SoftEther VPN Client\vpncmd.exe" /CLIENT /CMD AccountConnect g2_david_hernandez` |

## 7. Checklist final de encendido (copiar/pegar)

```text
[ ] Docker Desktop "Engine running" (docker info responde)
[ ] VPN conectada — servidor en 10.77.2.10; clientes DHCP en .100–.253
[ ] compose up -d ejecutado (INTERNET; sin perfil idp)
[ ] docker compose ps → nginx + app×3 + postgres + redis Up
[ ] CA Campus instalada en el navegador de prueba
[ ] curl -k https://localhost:9443/api/v1/health → ok
[ ] curl -s https://registro.campus.dpdns.org:8443/api/v1/health → ok (oficial)
[ ] Login E2E en la app (oficial; fallback https://10.77.2.10:9443)
[ ] Avisado al grupo con la URL correcta
[ ] Si la IP cambió → §5 completo (cert, envs, proxy/IdP, rebuild, docs)
```
