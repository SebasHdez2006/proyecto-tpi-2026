# Etapa 5 — Implementación y manual de instalación

> Estado: **Aprobado** — el despliegue real ya se realizó en la VPN del grupo.
> **Actualización dic-2026**: la app corre hoy en `APP_ENV_MODE=INTERNET` +
> `APP_ENTORNO=PRUEBAS` detrás de la ruta oficial
> `https://registro.campus.dpdns.org:8443` (proxy del ecosistema →
> `10.77.2.10:9443`, cert wildcard Let's Encrypt válido. El cliente OIDC
> Campus y las cuatro vinculaciones locales están activas; la prueba
> interactiva requiere que el navegador confíe en `campus-ca.crt`. Lo que
> sigue pendiente son las APIs reales restantes — ver
> `../../procedimientos/05-entornos-intranet-internet.md`.
> Procedimiento general: [`../../manuales/despliegue.md`](../../manuales/despliegue.md) ·
> Registro del despliegue VPN: [`../../vpn/DESPLIEGUE-VPN.md`](../../vpn/DESPLIEGUE-VPN.md).
> Convenciones y simbología: `../../convenciones.md`

## 1. Requisitos previos

- **Docker Desktop** en ejecución (engine + compose v2).
- **VPN SoftEther** conectada al hub del grupo (para acceso del equipo).
- **Puertos libres**: `HTTP_PORT` (8080) y `HTTPS_PORT` (9443). El **443 del
  host lo ocupa `vpnserver_x64`** (SoftEther Server local del equipo) → por
  eso la app usa 9443.
- **Esquema y datos**: `database/schema/schema_v2.sql` (idempotente) +
  `database/seed/seed_data_v2.py` (`APP_ENTORNO=PRUEBAS`).

## 2. Despliegue histórico — modo INTRANET (respaldo VPN del grupo)

El despliegue efectivo fue en modo intranet/VPN. Procedimiento:

```sh
cd deploy
cp env/.env.intranet env/.env          # ajustar valores reales
docker compose up -d --build           # nginx + app1/2/3 + redis + postgres
```

`deploy/.env` (interpolación de compose, no confundir con `env/.env`):

```ini
HTTP_PORT=8080
HTTPS_PORT=9443
DOMAIN=localhost
```

- `nginx.conf` es **plantilla envsubst**: `${HTTPS_PORT}` se sustituye al
  arrancar el contenedor → el redirect `http://:8080` apunta a `https://:9443`.
- Certificado: **autofirmado** generado por el entrypoint si `deploy/certs/`
  está vacío (aceptable una vez por dispositivo) — solo para el fallback
  directo por IP. La URL oficial `registro.campus.dpdns.org:8443` sale por
  el proxy del ecosistema, que termina el TLS con el wildcard
  `*.campus.dpdns.org` (Let's Encrypt).

### Esquema y datos de prueba

```sh
# Esquema (idempotente) como usuario migrador
psql "$DATABASE_URL" -f database/schema/schema_v2.sql
# Datos de prueba (destructivo: TRUNCATE)
APP_ENTORNO=PRUEBAS python database/seed/seed_data_v2.py
```

> La cadena Alembic versionada existe desde `0001_esquema_v2`
> (`backend/alembic/versions/`): `alembic upgrade head` aplica el DDL
> canónico. El seed sigue siendo el que genera los datos de prueba.

Topología resultante del despliegue INTRANET:

```mermaid
flowchart LR
    subgraph vpn["VPN HUB_GRUPO2 — 10.77.2.x"]
        USR["Estudiantes / staff<br/>g2_* → DHCP .100–.200"]
    end
    subgraph srv["Equipo coordinador — 10.77.2.10"]
        KC["keycloak :8081<br/>(perfil idp, opcional)"]
        NGX["nginx :9443 TLS<br/>:8080 → redirect"]
        subgraph st["red backend"]
            A1["app1"] --- A2["app2"] --- A3["app3"]
        end
        RDS[("redis :6379")] 
        PG[("postgres :5432")]
        VOL[("volúmenes<br/>postgres-data · redis-data")]
    end
    USR -->|"HTTPS :9443"| NGX
    NGX -->|"round-robin"| A1 & A2 & A3
    A1 & A2 & A3 --> RDS
    A1 & A2 & A3 --> PG
    A1 & A2 & A3 -.->|"canje OIDC"| KC
    PG -.-> VOL
    RDS -.-> VOL
```

## 3. Despliegue modo INTERNET (activo)

```sh
# La configuración activa está en deploy/env/.env (privada); no sobrescribirla
# con la plantilla pública. Si se requiere recuperar la plantilla, comparar
# primero contra deploy/env/.env.internet y conservar los valores del entorno.
docker compose -f deploy/docker-compose.yml up -d --build
```

- Certificados Let's Encrypt en `deploy/certs/` (ver `deploy/certs/README.md`).
- `APP_ENV_MODE=INTERNET` → cookies `Secure`, verifica TLS saliente.
- `APP_ENTORNO=PRODUCCION` → desactiva el modo STUB (obliga IdP y APIs reales).

## 4. IdP propio (opcional, perfil `idp`)

```sh
docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.intranet.yml --profile idp up -d
```

- Keycloak local para pruebas sin el IdP del campus.
- CA interna (step-ca/OpenSSL) + **instalación del certificado raíz en cada
  smartphone** — requisito para instalar la PWA sin advertencias.

## 5. Verificación post-despliegue (checklist real ejecutado)

```sh
curl -s https://registro.campus.dpdns.org:8443/api/v1/info     # node_id rota app1/app2/app3
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # {"status":"ok"}
curl -s -o /dev/null -w '%{redirect_url}' http://10.77.2.10:8080/  # -> :9443
```

- [x] 6 contenedores `running`/`healthy` (nginx, app1-3, redis, postgres)
- [x] `/api/v1/info` rota entre nodos (4/4/4 en 12 requests)
- [x] `/api/v1/health` → `{"status":"ok"}` (redis + postgres)
- [x] Redirect HTTP→HTTPS apunta a `:9443`
- [x] Login STUB funciona (`estudiante_test` → expediente ST24001)
- [x] PWA: `manifest.webmanifest` y `sw.js` responden 200
- [x] Accesible desde la VPN en `https://10.77.2.100:9443`
- [x] Certificado válido + dominio `campus.dpdns.org` — vía proxy del ecosistema (`registro.campus.dpdns.org:8443`, wildcard Let's Encrypt); la IP directa sigue con cert interno
- [x] Cliente OIDC Campus configurado y cuatro cuentas locales vinculadas por `issuer + sub`
- [ ] Login interactivo Campus desde navegador con `campus-ca.crt` confiada

## 6. Operación y actualizaciones

Ver [`../../manuales/despliegue.md`](../../manuales/despliegue.md) §7–§9:

- Datos persisten en volúmenes `deploy_postgres-data` / `deploy_redis-data`.
- Actualización: `git pull && docker compose up -d --build` (~1–3 min).
- `stubs_map.json` se actualiza sin rebuild (volumen montado).
- Evitar cambios durante la ventana de pruebas VPN.

## 7. Defensa — demo en vivo

Guion sugerido (todos los elementos ya verificados):

1. **Balanceo**: `curl /api/v1/info` repetido → `node_id` rota app1/2/3.
2. **Sesión compartida**: login → request a otro nodo → misma sesión (Redis).
3. **Flujo completo**: login Campus (o STUB en plan B) → expediente → subir foto → agendar cita →
   (staff) confirmar foto → emitir carné → ver QR → verificar público.
4. **PWA offline**: modo avión → la app abre y muestra datos cacheados.
5. **Cambio de entorno**: mostrar que `APP_ENV_MODE`/`INTEGRACION_MODO`/`APP_ENTORNO`
   son solo `.env` — el mismo código sirve internet/intranet.
6. **Consumo de API de otro equipo**: `GET /estudiantes/{id}/cuota-mensual`
   y `/carnes/{codigo}/vigencia` con `Bearer svc_...`.
7. **Bitácora**: como `admin_test` → la bitácora muestra los eventos append-only.
8. **VPN**: mostrar el acceso real en `https://10.77.2.100:9443` desde otro
   equipo del grupo.
