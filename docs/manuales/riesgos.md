# Manual de riesgos y mitigaciones

> Qué puede fallar en el sistema desplegado, cómo detectarlo, cómo
> mitigarlo **en caliente** y cómo prevenirlo. Complementa a
> [`../procedimientos/06-emergencias.md`](../procedimientos/06-emergencias.md)
> (árbol de decisión cuando algo ya falla) y a
> [`despliegue.md`](despliegue.md) (operación normal).
>
> **Contexto**: el "servidor" es el PC del coordinador (`10.77.2.10`)
> conectado a la VPN `HUB_GRUPO2`. Si ese PC o la VPN caen, **nadie** del
> grupo entra a la app — la disponibilidad depende de dos piezas que no
> controlamos del todo (el PC y la infraestructura VPN de la UES).

## Índice

| # | Riesgo | Severidad | § |
|---|---|---|---|
| R1 | El PC servidor se apaga / suspende / Docker Desktop cerrado | 🔴 Total | [1](#1-el-pc-servidor-se-apaga-o-se-suspende) |
| R2 | La VPN SoftEther falla (cliente, servidor, hub, IP) | 🔴 Total | [2](#2-la-vpn-softether-falla) |
| R3 | Problemas de dominio / DNS | 🟡 Parcial | [3](#3-problemas-de-dominio--dns) |
| R4 | Keycloak / IdP caído | 🟠 Login caído | [4](#4-keycloak--idp-caído) |
| R5 | Postgres o Redis caídos | 🟠 Degradado | [5](#5-postgres-o-redis-caídos) |
| R6 | Certificado TLS (advertencia, CA, expiración) | 🟡 Acceso con fricción | [6](#6-certificado-tls) |
| R7 | Puertos ocupados o cambio de puerto | 🟡 Acceso | [7](#7-puertos-ocupados-o-cambio-de-puerto) |
| R8 | Firewall de Windows bloquea a los clientes VPN | 🟠 Acceso | [8](#8-firewall-de-windows-bloquea-a-los-clientes-vpn) |
| R9 | Pérdida de datos (volúmenes, seed, cuentas OIDC) | 🔴 Datos | [9](#9-pérdida-de-datos) |
| R10 | Rate limit / sesión expirada / cookies | 🟢 Menor | [10](#10-rate-limit--sesión-expirada--cookies) |
| R11 | Docker Desktop con problemas (disco, WSL, imágenes) | 🟠 Stack | [11](#11-docker-desktop-con-problemas) |
| R12 | `stubs_map.json` faltante o corrupto | 🟡 Integraciones STUB | [12](#12-stubs_mapjson-faltante-o-corrupto) |

Los 12 riesgos agrupados por componente afectado:

```mermaid
flowchart TB
    subgraph infra["Infraestructura del equipo"]
        R1["R1 PC servidor apagado<br/>🔴 Total"]
        R11["R11 Docker Desktop<br/>🟠 Stack"]
        R7["R7 Puertos ocupados<br/>🟡 Acceso"]
        R8["R8 Firewall Windows<br/>🟠 Acceso"]
    end
    subgraph red["Red y acceso"]
        R2["R2 VPN SoftEther<br/>🔴 Total"]
        R3["R3 Dominio / DNS<br/>🟡 Parcial"]
        R6["R6 Certificado TLS<br/>🟡 Fricción"]
    end
    subgraph datos["Datos y servicios"]
        R5["R5 Postgres / Redis<br/>🟠 Degradado"]
        R9["R9 Pérdida de datos<br/>🔴 Datos"]
        R12["R12 stubs_map.json<br/>🟡 STUB"]
    end
    subgraph app["Aplicación"]
        R4["R4 Keycloak / IdP<br/>🟠 Login caído"]
        R10["R10 Rate limit / sesión<br/>🟢 Menor"]
    end
    infra -->|"todo depende de"| app
    red --> infra
    datos --> app
```

---

## 1. El PC servidor se apaga o se suspende

**Síntoma**: todos los usuarios reportan "no se puede acceder" a la vez;
`curl https://10.77.2.10:9443/api/v1/health` da timeout incluso desde el
propio servidor.

**Causa típica**: suspensión por inactividad, apagado, corte de luz, o
Docker Desktop cerrado.

### Mitigación inmediata

1. En el PC del coordinador: **despertar/encender** la máquina.
2. Abrir **Docker Desktop** y esperar a que el engine esté listo
   (ballena verde).
3. Levantar el stack si no arrancó solo:
   ```sh
   cd deploy
   docker compose up -d
   docker compose ps          # 6 contenedores running/healthy
   curl -k https://localhost:9443/api/v1/health
   ```
4. Avisar al grupo la URL vigente (`ipconfig` por si la IP VPN cambió, §2.4).

### Prevención

- **Desactivar suspensión** mientras el sistema deba estar disponible:
  `Configuración → Sistema → Energía` → "Nunca" al suspender, o en el plan
  activo. Para la defensa, hacerlo la víspera.
- Mantener el PC **enchufado** y con Docker Desktop en "start on login".
- Hacer **commits/push frecuentes**: el código sobrevive en GitHub aunque el
  PC muera; los datos NO (ver §9).
- Tener el procedimiento de respaldo (§9) probado **antes** de la defensa.

> Si el PC muere del todo (disco dañado), el plan de recuperación es:
> reinstalar Docker → `git clone` del repo → `docker compose up -d --build`
> → restaurar el dump de Postgres (§9) → re-sembrar si no hay dump.

---

## 2. La VPN SoftEther falla

La app **solo** es alcanzable dentro de la VPN (o en el propio servidor)
— la URL oficial pasa por el proxy del ecosistema `10.77.0.3`, que también
es IP privada. Todo problema de VPN es un problema de acceso total.

### 2.1 El cliente VPN de un usuario se desconecta

**Síntoma**: un usuario (no todos) pierde el acceso; `ipconfig` ya no muestra
`10.77.2.x`.

**Mitigación**: reconectar SoftEther VPN Client (misma conexión
`vpn-ues.vpnazure.net:443`, hub `HUB_GRUPO2`, su usuario `g2_*`). Si la IP
cambió, la URL de la app es la misma (`10.77.2.10` es del servidor, no del
cliente).

### 2.2 El servidor VPN de la UES cae

**Servidor**: `vpn-ues.vpnazure.net` (IP pública `140.84.162.54`), administrado
por la UES — **no lo controlamos**.

**Cómo detectarlo**:
```sh
# Desde cualquier equipo CON internet (fuera de la VPN):
curl -s -o /dev/null -w "%{http_code}" http://vpn-ues.vpnazure.net/
# Si responde la página Apache -> el servidor está vivo
# Si timeout -> el servidor VPN está caído
```

**Mitigación**:
- **No hay acceso remoto posible**: la app vive en `10.77.2.x`, red privada
  de la VPN. Si el servidor VPN cae, nadie entra — punto.
- En el propio PC servidor sí funciona `https://localhost:9443` (sin VPN).
- Esperar a que la UES lo restaure (suele ser transitorio). Reportar al
  docente/coordinador del aula.
- **Prevención**: para la defensa, verificar la VPN 30 min antes y tener
  capturas de respaldo por si falla en vivo.

### 2.3 Hub incorrecto o usuario VPN inválido

**Síntoma**: el cliente conecta pero `ipconfig` no muestra `10.77.2.x`, o
la app no carga aunque la VPN diga "conectado".

**Causas**: el usuario está en otro hub (`VPNTests`, `HUB_GRUPO1`…) — cada
hub tiene su propio segmento; solo `HUB_GRUPO2` enruta a `10.77.2.x`. O el
usuario `g2_*` no existe / clave mala.

**Mitigación**:
- Verificar en el cliente que el **Hub** sea `HUB_GRUPO2` (se configura en
  la conexión VPN).
- Probar con otro usuario `g2_*` del grupo.
- Desde el servidor, revisar usuarios del hub:
  ```sh
  "C:\Program Files\SoftEther VPN Client\vpncmd.exe" \
    /SERVER:vpn-ues.vpnazure.net /HUB:HUB_GRUPO2 /PASSWORD:<CLAVE_HUB>
  # dentro: UserList
  ```
  (clave del hub en `secrets/credenciales.md` §2)
- Alta de usuario nuevo: proc. [`08-nuevo-integrante.md`](../procedimientos/08-nuevo-integrante.md).

### 2.4 La IP del servidor cambia — mitigado (IP fija)

**Estado (dic-2026)**: el servidor tiene **IP fija `10.77.2.10`** por el
esquema docente (DHCP solo en `.100+`; plan en
`docs/vpn/PLAN-IP-FIJAS-GRUPO2.md`). El escenario "la IP cambió" ya no
aplica al acceso normal.

**Si aun así `10.77.2.10` no responde**: el PC está apagado, Docker cayó,
> o la IP fija se perdió (`ipconfig | findstr "10.77"` en el servidor).
> La URL oficial `registro.campus.dpdns.org:8443` también fallaría porque
> el proxy apunta a esa IP — restaurar la IP fija lo arregla todo.

<details><summary>Procedimiento histórico (por si la IP fija se pierde)</summary>

1. En el PC servidor: `ipconfig | findstr "10.77"` → anotar la IP nueva.
2. Verificar que la app responde en esa IP:
   `curl -k https://<IP-NUEVA>:9443/api/v1/health`
3. **Avisar al grupo la nueva URL** `https://<IP-NUEVA>:9443`.
4. Si se usa dominio DuckDNS (`registro-g2.duckdns.org`), actualizarlo —
   tiene API (token en `database/secrets/duckdns_token.txt`, gitignored):
   `https://www.duckdns.org/update?domains=registro-g2&token=<TOKEN>&ip=<IP-NUEVA>`
   (requiere internet — el DNS de la VPN resuelve dominios externos).

</details>

---

## 3. Problemas de dominio / DNS

### 3.1 La URL oficial es del ecosistema (proxy compartido)

Desde dic-2026 la URL oficial es **`https://registro.campus.dpdns.org:8443`**:
la resuelve el DNS interno (`10.77.0.2`, Technitium) a la zona
`campus.dpdns.org` y el **proxy reverso** (`10.77.0.3`, Caddy) termina el
TLS con el wildcard Let's Encrypt y reenvía a `10.77.2.10:9443`.

| URL | Estado | Si falla |
|---|---|---|
| `registro.campus.dpdns.org:8443` | ✅ **oficial** (proxy → nosotros) | usar la directa `10.77.2.10:9443` |
| `10.77.2.10:9443` (IP directa) | ✅ fallback | — (requiere aceptar cert autofirmado) |
| `10.77.2.10.nip.io:9443` | ⚠️ provisional | usar la IP |
| `registro-g2.duckdns.org:9443` | ⚠️ provisional viejo | usar la oficial o la IP |
| `*.campus.ues` (nameserver sin respaldo) | ⚠️ `registro.campus.ues` → `10.77.0.2` pero `:9443` **no respondió** (09-dic) | la zona `campus.dpdns.org` es la que funciona |

> La zona `campus.dpdns.org` tiene **registros puntuales** (no wildcard
> DNS): `registro`, `idp`, `biblioteca`, `dns`, `colecturia`,
> `seminario`, `asignacion`, `email` — cada uno apunta al proxy `10.77.0.3`
> y este enruta por nombre al sistema del grupo correspondiente.

### 3.2 Si el proxy `10.77.0.3` cae

**Detectar**: `registro.campus.dpdns.org:8443` da timeout/502 pero
`10.77.2.10:9443` responde bien → el problema es del proxy del ecosistema,
no nuestro. **Avisar al docente** (es infraestructura compartida).

**Mitigación inmediata**: usar la URL directa `https://10.77.2.10:9443`
— la app sigue 100% funcional (pierde solo el cert válido y el nombre).

### 3.3 DuckDNS / nip.io (dominios provisionales)

Solo sirven de respaldo cosmético para la URL directa — el cert sigue
autofirmado así que **no aportan** sobre `10.77.2.10:9443`.

**Si hay que actualizar la IP** (caso histórico §2.4): llamada a la API de
DuckDNS con el token de `database/secrets/duckdns_token.txt`.

---

## 4. Keycloak / IdP caído

**Contexto**: el login OIDC usa el Keycloak local del perfil `idp`
(`http://10.77.2.10:8081`, contenedor `keycloak` en el mismo Docker).

**Síntoma**: el botón "Iniciar sesión con tu cuenta institucional" falla,
o vuelve con error; las sesiones ya iniciadas **siguen funcionando**
(la sesión vive en Redis, no en Keycloak — solo se necesita el IdP para
iniciar sesión nueva).

### Mitigación inmediata

```sh
cd deploy
docker compose ps                        # ¿keycloak está running?
docker compose logs keycloak --tail=50  # ¿error de arranque?
docker compose up -d keycloak           # recrear si está caído
docker compose restart keycloak         # o reiniciar
```

Si Keycloak no levanta (pérdida del volumen `keycloak-data`):
```sh
docker compose -f docker-compose.yml -f docker-compose.intranet.yml --profile idp up -d
docker compose exec keycloak /opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:8080 --realm master --user admin --password <ADMIN>
# re-correr aprovisionamiento:
python scripts/oidc/keycloak_setup.py    # recrea realm/client/usuarios (idempotente)
# re-insertar los sub en cuentas (ver nota abajo)
```

> ⚠️ **Si el volumen de Keycloak se pierde o se re-ejecuta el seed**,
> hay que re-insertar las cuentas OIDC en la BD — el seed hace TRUNCATE de
> `cuentas` y el titular `OIDCEST01` se creó a mano. Ver §9.3.

### Plan B — volver a modo STUB (login sin IdP)

Si Keycloak no se recupera y hay que demostrar igual:

```sh
# En deploy/env/.env:
#   IDENTIDAD_API_URL=        (vacío)
docker compose restart app1 app2 app3
```

Con `IDENTIDAD_API_URL` vacío + `INTEGRACION_MODO=STUB` + `APP_ENTORNO`
≠ PRODUCCION, el login acepta el **identificador del titular** directo
(`ST24001`, `encargado_test`…) — ver proc. 02 y `sesion.py`. Para volver a
OIDC se restaura la variable y se reinician las apps.

**Prevención**: Keycloak es un contenedor más — `docker compose ps` en el
checklist previo a la demo; volumen `keycloak-data` persiste el realm.

---

## 5. Postgres o Redis caídos

### 5.1 Postgres caído

**Síntoma**: `/api/v1/health` reporta `database: fail` o todo da 500/502;
`docker compose ps` muestra `postgres` exited/restarting.

**Mitigación**:
```sh
docker compose logs postgres --tail=50
docker compose restart postgres
# si no levanta:
docker compose up -d postgres
```

Los datos persisten en el volumen `deploy_postgres-data` — un restart no
pierde nada. Solo si el volumen se borra hay que restaurar el dump (§9).

### 5.2 Redis caído

**Síntoma**: `/health` marca `redis: fail`; **todos los usuarios pierden la
sesión** (deben re-login) y el rate-limit se reinicia. Los datos de la app
siguen bien (Postgres es la fuente de verdad).

**Mitigación**:
```sh
docker compose restart redis
# o
docker compose up -d redis
```

Las sesiones se pierden (viven en Redis, TTL 8 h) — los usuarios vuelven a
entrar. No hay datos que restaurar.

**Prevención**: ambas son imágenes `-alpine` estables con volumen; el
checklist previo (`docker compose ps` + `/health`) las detecta antes de la
demo.

---

## 6. Certificado TLS

### 6.1 Advertencia "no seguro" del navegador

**Causa**: el cert es mkcert (CA local) o autofirmado. Solo los equipos con
la CA mkcert instalada (`deploy/certs/mkcert-rootCA.pem`) no ven la
advertencia.

**Mitigación**: "Avanzado → Continuar" una vez por dispositivo (o instalar
la CA en el equipo del compañero).

### 6.2 El cert "caducó" o el navegador lo rechaza distinto

**Causa**: cert regenerado (el entrypoint solo genera si falta
`server.crt|key`), o el dispositivo tiene la CA vieja.

**Mitigación**: borrar `deploy/certs/server.crt` y `server.key` →
`docker compose restart nginx` → el entrypoint genera uno nuevo → aceptar
de nuevo en los navegadores.

### 6.3 Si se libera el puerto 443

`vpnserver_x64` ocupa el 443 del host hoy. Si ese proceso se detiene y se
quiere la URL limpia:
```sh
# deploy/.env: HTTPS_PORT=443
docker compose up -d nginx
```
Las redirect URIs del client OIDC (`carne-pwa` en Keycloak) deben incluir
`https://10.77.2.10/` o el dominio sin puerto — ajustar en Keycloak admin
si se cambia (proc. 01 §3).

---

## 7. Puertos ocupados o cambio de puerto

**Config**: `deploy/.env` → `HTTP_PORT=8080` (redirect), `HTTPS_PORT=9443` (app).

**Síntoma**: `docker compose up` falla con "port is already allocated", o la
app no responde en la URL de siempre.

**Mitigación**:
```sh
# Ver qué ocupa el puerto
netstat -ano | findstr ":9443"
# Cambiar en deploy/.env:
#   HTTPS_PORT=9444   (o el que esté libre)
docker compose up -d nginx
# Avisar al grupo la nueva URL https://10.77.2.10:9444
```

**Ojo**: cambiar el puerto rompe las **redirect URIs del OIDC** — hay que
agregar la nueva URL en Keycloak (Clients → carne-pwa → Valid redirect
URIs) y en `VITE_IDP_REDIRECT_URI` si aplica, luego rebuild del frontend.
Por eso **no conviene cambiar el puerto en plena demo**.

---

## 8. Firewall de Windows bloquea a los clientes VPN

**Síntoma**: la app responde en `https://localhost:9443` (mismo PC) pero los
demás del grupo no entran — timeout, no "cert no seguro".

**Causa**: el firewall de Windows bloquea los puertos publicados por Docker
(8080/9443) desde la red `10.77.2.x`.

**Mitigación**:
```sh
# Regla de entrada para los puertos (PowerShell como admin):
New-NetFirewallRule -DisplayName "TPI115 App 9443" -Direction Inbound -Protocol TCP -LocalPort 9443 -Action Allow
New-NetFirewallRule -DisplayName "TPI115 HTTP 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
```
O en "Firewall de Windows → Reglas de entrada" permitir los puertos.

**Prevención**: la primera vez que Docker publica puertos, Windows suele
preguntar — marcar "Permitir" en redes Privada/Pública.

---

## 9. Pérdida de datos

### 9.1 Volúmenes de Docker borrados

Postgres (`deploy_postgres-data`), Redis (`deploy_redis-data`) y Keycloak
(`keycloak-data` — nombre según compose) guardan los datos. Si se borran:

```sh
# Recuperar desde dump (proc. 09 — respaldar ANTES de cualquier operación)
docker compose cp backups/<dump>.dump postgres:/tmp/restore.dump
docker compose exec postgres pg_restore -U tpi115 -d tpi115 --clean --if-exists /tmp/restore.dump
# Sin dump: re-sembrar los datos de prueba (destructivo pero regenera todo)
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
```

**Prevención**: `docker volume ls` + dumps periódicos (proc.
[`09-respaldo-y-restauracion.md`](../procedimientos/09-respaldo-y-restauracion.md)).

### 9.2 Re-ejecutar el seed borra las cuentas OIDC

**Resuelto en el seed**: `seed_data_v2.py` ahora crea el titular
`OIDCEST01` y las cuentas del IdP (`oidc.estudiante/encargado/admin` →
subs del realm `tpi115`) en la misma pasada — ver `cuentas_oidc()`.
Ya no hace falta el INSERT manual.

**Si el realm se recreó** (los `sub` UUID cambian): re-correr el seed con
sync en vivo contra Keycloak, o fijar los subs a mano:

```sh
# Opción A — sync automático (el seed consulta la Admin API de Keycloak)
APP_ENTORNO=PRUEBAS SEED_DATABASE_URL=... \
  KC_ADMIN_URL=http://localhost:8081 KC_ADMIN_USER=admin KC_ADMIN_PASSWORD=*** \
  python database/seed/seed_data_v2.py

# Opción B — JSON explícito (tiene prioridad sobre todo)
OIDC_CUENTAS_JSON='[{"sub":"<uuid>","rol":"ESTUDIANTE","titular":"OIDCEST01"},
                   {"sub":"<uuid>","rol":"ENCARGADO"},
                   {"sub":"<uuid>","rol":"ADMINISTRADOR"}]' \
  python database/seed/seed_data_v2.py
```

Sin variables extra, el seed usa los subs por defecto del realm vigente
(ver `secrets/credenciales.md` §4). Si solo se perdió una cuenta sin
re-sembrar, el INSERT manual de abajo sigue funcionando:

```sql
-- como migrador tpi115
INSERT INTO cuentas (sub, titular_id, rol) VALUES
  ('<SUB_KEYCLOAK_USER1>', (SELECT id FROM titulares WHERE identificador='OIDCEST01'), 'ESTUDIANTE'),
  ('<SUB_KEYCLOAK_USER2>', NULL, 'ENCARGADO'),
  ('<SUB_KEYCLOAK_USER3>', NULL, 'ADMINISTRADOR')
ON CONFLICT (sub) DO NOTHING;
```
(los `sub` son los del realm — ver `secrets/credenciales.md` §4 o
Keycloak admin → Users → ID).

**Prevención**: no re-sembrar con datos que quieras conservar; si hace
falta, re-ejecutar el seed (ya incluye las cuentas OIDC).

### 9.3 `stubs_map.json` o `service_credentials.local.txt` se pierden

- `database/stubs/stubs_map.json` → lo regenera el seed; si se edita a
  mano, respaldar antes. Está versionado en git — `git checkout` lo
  restaura.
- `database/secrets/service_credentials.local.txt` → **gitignored, no hay
  respaldo en git**. Si se pierde: re-ejecutar el seed (regenera las
  credenciales `svc_*` con hash nuevo) o regenerar con `hash_credencial()`.
  Ojo: re-ejecutar el seed dispara el problema de §9.2.

---

## 10. Rate limit / sesión expirada / cookies

| Síntoma | Causa | Solución |
|---|---|---|
| `429` al hacer login muchas veces | `RATE_LOGIN_POR_MIN=5` | Esperar 1 min |
| `429` en la API | `RATE_API_POR_SEG=30` | Esperar unos segundos |
| "Sesión expirada" | TTL 8 h cumplido o Redis reiniciado | Volver a entrar (OIDC o STUB) |
| La sesión no persiste entre nodos | Redis caído o `REDIS_URL` mal | §5.2 |
| Cookies no se guardan | Entrar por `http://` (las cookies son `Secure` en modo INTERNET) o cert no aceptado del todo | Usar siempre `https://` — la oficial `registro.campus.dpdns.org:8443` ya es HTTPS válido |
| Login OIDC devuelve a la app pero no entra | `state`/PKCE mismatch o redirect URI no registrada | Verificar URL exacta en Keycloak; si es por el proxy, la redirect debe ser `https://registro.campus.dpdns.org:8443/` (ya registrada en el client local); proc. 01 §3 |

---

## 11. Docker Desktop con problemas

| Síntoma | Diagnóstico | Solución |
|---|---|---|
| `docker compose ps` vacío / error de engine | Docker Desktop cerrado o WSL caído | Abrir Docker Desktop; esperar ballena verde |
| "port is already allocated" | Otro proceso en el puerto | §7 |
| Disco lleno | `docker system df` | `docker image prune -f` + `docker builder prune -f` (proc. 11 §5 — **no** `prune -a`, hay otros proyectos) |
| Build muy lento / cache envenenada | — | `docker compose build --no-cache <svc>` (proc. 11 §1) |
| Contenedor en restart loop | Error de la app | `docker compose logs app1` → corregir → rebuild |
| `docker compose` comando no encontrado | Docker Desktop sin CLI en PATH | Abrir Docker Desktop una vez; o usar `docker-compose` |

---

## 12. `stubs_map.json` faltante o corrupto

**Qué hace**: en `INTEGRACION_MODO=STUB`, las consultas a Colecturía
(solvencia/cuota) y Biblioteca (multas) responden desde este archivo,
montado en los contenedores en `/database/stubs_map.json` y **recargado
automáticamente por fecha de modificación** (sin restart).

**Síntomas**: las verificaciones de solvencia/multas fallan o devuelven
error aunque la app esté sana; `/health` puede seguir `ok` (no prueba los
stubs).

**Mitigación**:
```sh
# Verificar que el archivo existe y es JSON válido
python -c "import json; json.load(open('database/stubs/stubs_map.json'))"
# Restaurar desde git si se corrompió
git checkout -- database/stubs/stubs_map.json
# Regenerar con el seed (destructivo — ver §9.2)
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
```

**Prevención**: no editarlo a mano salvo para cambiar escenarios
documentados (`solvente`, `deuda_matricula`, `deuda_mensualidad`,
`multa_pendiente`, `timeout`); el seed lo regenera completo.

---

## Checklist de riesgo antes de la defensa

- [ ] PC servidor: suspensión desactivada, enchufado, Docker Desktop "start on login"
- [ ] `docker compose ps` → 6 contenedores + keycloak (perfil idp) healthy
- [ ] `/api/v1/health` → `{"status":"ok"}` desde un equipo con VPN **y** desde localhost
- [ ] VPN de un segundo equipo verificada 30 min antes
- [ ] `ipconfig` del servidor → IP `10.77.2.x` anotada (por si cambia)
- [ ] `registro.campus.dpdns.org:8443` verificado (oficial) + `10.77.2.10:9443` como fallback directo
- [ ] Login OIDC probado con los 3 usuarios (`oidc.*`)
- [ ] Dump de Postgres reciente (proc. 09) + capturas de respaldo
- [ ] `manuales/demo/03-plan-b.md` revisado — qué hacer si cada pieza cae
