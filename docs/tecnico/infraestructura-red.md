# Infraestructura y red

> Estado: **En revisión**. Diseño de la infraestructura **tal como está
> desplegada**: VPN SoftEther del aula, equipo servidor del grupo,
> contenedores Docker, DNS y matriz de puertos/firewall. Pasos operativos
> en [`../manuales/conexiones.md`](../manuales/conexiones.md) y
> [`../procedimientos/04-modificar-la-red.md`](../procedimientos/04-modificar-la-red.md).

## 1. Vista general

```mermaid
flowchart LR
    subgraph Aula["Aula / grupos"]
        CLI["Clientes VPN<br/>PC y smartphones del grupo"]
    end
    subgraph UESVPN["UES — vpn-ues.vpnazure.net:443"]
        SRV["VPN Server SoftEther"]
        G2["HUB_GRUPO2<br/>SecureNAT"]
    end
    subgraph Equipo["Equipo coordinador 10.77.2.10"]
        HOST["Host Windows<br/>vpnserver_x64 :443"]
        DK["Docker Desktop"]
    end
    CLI --> SRV --> G2 -->|"10.77.2.x"| HOST
    HOST --> DK
```

## 2. Componentes de red

| Componente | Detalle | Referencia |
|---|---|---|
| VPN Server UES | `vpn-ues.vpnazure.net:443` (140.84.162.54) — infraestructura del aula | `../vpn/` |
| Hub del grupo | `HUB_GRUPO2`; clientes DHCP `10.77.2.100–253`; servidor con IP fija `10.77.2.10` — `../vpn/PLAN-IP-FIJAS-GRUPO2.md` | `../vpn/DESPLIEGUE-VPN.md` |
| Servidor SoftEther local | `vpnserver_x64` en el host — ocupa el **:443**, por eso nginx usa 9443 | riesgos.md §7 |
| Docker Desktop | Redes `frontend`/`backend`, volúmenes, healthchecks | `inventario.md` |
| DNS | IP directa `10.77.2.10`; `10.77.2.10.nip.io` (wildcard); DuckDNS opcional; `KC_HOSTNAME` para el IdP | `../manuales/riesgos.md` §3 |

## 3. Matriz de puertos

### 3.1 Publicados al host (accesibles según alcance)

| Puerto host | Contenedor/servicio | Protocolo | Alcance | Notas |
|---|---|---|---|---|
| `${HTTP_PORT:-8080}` | nginx :80 | HTTP | LAN/VPN/localhost | Solo redirect 301 → HTTPS |
| `${HTTPS_PORT:-443}` → real `9443` | nginx :443 | HTTPS | LAN/VPN/localhost | TLS 1.2/1.3; único acceso a la app |
| `8081` | keycloak :8080 | HTTP | localhost/VPN | Solo perfil `idp`; admin en `/admin` |
| `55432` | postgres :5432 | TCP | **solo dev** (`compose.dev`) | Seed y tests desde el host |
| `57379` | redis :6379 | TCP | **solo dev** (`compose.dev`) | Ídem |
| `8001` | app1 :8000 | HTTP | **solo dev** (`compose.dev`) | Smoke tests directos |
| `8090` | monitor (contenedor efímero o host) | HTTP | 127.0.0.1 | Panel CRUD local + vista Consumo |
| `443`, `5555`, `992`, `1194`… | `vpnserver_x64` | VPN | host | SoftEther local del equipo |

### 3.2 Internos Docker (sin publicar)

| Puerto | Servicio | Consumidores |
|---|---|---|
| `8000` | app1/2/3 (uvicorn) | nginx upstream |
| `5432` | postgres | app1/2/3, monitor, seed |
| `6379` | redis | app1/2/3, monitor |
| `8080` | keycloak | apps (canje OIDC) + navegador (authorize) |

**Membresía real de redes Docker:** `nginx` está conectado a `frontend` y
`backend`; `app1/2/3`, Redis y PostgreSQL están en `backend` (Keycloak se
agrega allí con el perfil `idp`). La red `frontend` solo contiene nginx y no
es el segmento nginx↔apps que algunas vistas proponen. Por eso, aunque
Postgres/Redis no publiquen puertos al host, nginx puede alcanzarlos por la
red Docker. La segmentación prevista requiere conectar nginx con apps en una
red de borde y dejar los datos solo en la red de backend.

## 4. Reglas de firewall / exposición

| Regla | Estado | Fundamento |
|---|---|---|
| Postgres y Redis **no** publicados al host en despliegue | ✅ por diseño | Solo red Docker `backend`; override `dev` los expone solo en local |
| App solo por HTTPS (`9443`) | ✅ | Redirect HTTP; TLS obligatorio |
| `vpnserver_x64` ocupa :443 del host | ⚠️ hecho físico | nginx corre en 9443; documentado en `deploy/.env` |
| Firewall de Windows | ✅ endurecido | `scripts/vpn/endurecer-red.ps1` (admin): deshabilita reglas inbound de IIS/RDP/SQL Server/Hyper-V/MSMQ/SoftEther Server/CDP, detiene `simptcp` y W3SVC, y restringe Delivery Optimization a `LocalSubnet`. Postgres local (:5434), sqlservr, SMB (:139/:445) y vpnserver_x64 quedan sin regla allow → bloqueados por defecto |
| Reglas "Docker Desktop Backend" | ⚠️ `RemoteAddress=Any` | Son reglas especiales "defer to user" que no admiten restricción; son el mecanismo que publica los puertos de la app (9443/8081/8080) — deben aceptar `10.77.0.0/16` |
| Sin exposición a internet público | ✅ | Todo es red privada `10.77.0.0/16` — el "modo INTERNET" de la app va tras el proxy del ecosistema, que también es IP privada |
| Ruta oficial `registro.campus.dpdns.org:8443` | ✅ activa (dic-2026) | Proxy reverso `10.77.0.3` (Caddy) → `10.77.2.10:9443`; TLS `*.campus.dpdns.org` en el proxy; requiere VPN |
| Modo activo | ✅ | `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS`; Keycloak local `tpi115`; Biblioteca en REAL |
| Paso a `APP_ENTORNO=PRODUCCION` | ⏳ | Cliente OIDC institucional pendiente; faltan confirmar contratos/credenciales de otras integraciones. La URL actual sigue limitada a la VPN |

## 5. DNS y nombres

| Nombre | Resuelve a | Uso |
|---|---|---|
| `registro.campus.dpdns.org:8443` | proxy `10.77.0.3` → `10.77.2.10:9443` | **URL oficial** (nuestro sistema "registro") |
| `10.77.2.10` | IP VPN fija del servidor | URL directa fallback (`:9443`) |
| `10.77.2.10.nip.io` | misma IP (wildcard DNS público) | Dominio provisional sin registro |
| `*.duckdns.org` | IP dinámica | Alternativa si nip.io falla |
| `idp.campus.dpdns.org:8443` | proxy → Keycloak realm `campus` | IdP institucional (client propio pendiente) |
| `biblioteca.campus.dpdns.org:8443` | proxy → grupo 4 | URL activa de `BIBLIOTECA_API_URL`; INT-02 verificada e2e con `EST-001`/`EST-002` |
| `app.intranet.local` / `app.ejemplo.com` | — | Defaults de los overrides compose |
| `KC_HOSTNAME` | `http://10.77.2.10:8081` | Issuer OIDC del Keycloak local |

> La zona `campus.dpdns.org` usa **registros puntuales** (sin wildcard
> DNS): `registro`, `idp`, `biblioteca`, `dns`, `colecturia`,
> `seminario`, `asignacion`, `email`. El respaldo `*.campus.ues` existe
> en DNS (`registro.campus.ues` → `10.77.0.2`) pero el nameserver no
> respondió en la prueba del 09-dic-2026.

## 6. Qué cambiar si…

| Situación | Acción | Referencia |
|---|---|---|
| La IP VPN del servidor cambia | Reescribir `.env` (launcher lo hace con **Detectar IP**) + `KC_HOSTNAME` + cert | proc. 17, launcher |
| El 443 queda libre | `HTTPS_PORT=443` en `deploy/.env` | proc. 04 |
| Se abre un puerto nuevo | Documentarlo aquí + en `inventario.md` §3 + matriz de arriba | esta página |
| Pasar a INTERNET completo | IdP realm `campus` + APIs reales + `APP_ENTORNO=PRODUCCION` (la ruta TLS ya está cubierta por el proxy) | proc. 05 |
