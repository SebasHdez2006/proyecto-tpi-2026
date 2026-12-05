# Diagrama de despliegue

> Estado: **En revisión**. Muestra dónde corre cada artefacto: el equipo
> servidor del grupo, la VPN SoftEther de la UES y los clientes. Los puertos
> corresponden al despliegue real en `HUB_GRUPO2` (ver
> [`../vpn/DESPLIEGUE-VPN.md`](../vpn/DESPLIEGUE-VPN.md) y
> [`../manuales/despliegue.md`](../manuales/despliegue.md)).

## Diagrama 1 — Despliegue físico (modo INTRANET)

```mermaid
flowchart TB
    subgraph Clientes["Clientes (cualquier equipo del grupo)"]
        PC1["PC / laptop<br/>navegador + PWA"]
        MB1["Smartphone<br/>PWA instalada"]
    end

    subgraph UES["Infraestructura UES"]
        VPN["vpn-ues.vpnazure.net:443<br/>SoftEther VPN Server"]
        HUB["HUB_GRUPO2<br/>SecureNAT DHCP"]
    end

    subgraph Servidor["Equipo coordinador — 10.77.2.100 (Windows)"]
        direction TB
        subgraph HostProc["Procesos del host"]
            VSS["vpnserver_x64<br/>SoftEther local :443"]
            MON["monitor/ :8090 (opcional)<br/>launcher/ GUI (opcional)"]
        end
        subgraph Docker["Docker Desktop"]
            subgraph Pub["Puertos publicados"]
                NGINX_P["nginx<br/>:8080 → 80 (redirect)<br/>:9443 → 443 (TLS)"]
                KC_P["keycloak<br/>:8081 → 8080 (perfil idp)"]
            end
            subgraph Int["Redes internas (sin publicar)"]
                APP_P["app1 · app2 · app3<br/>FastAPI :8000 c/u"]
                DATA_P["postgres :5432<br/>redis :6379"]
            end
            VOL[("Volúmenes Docker<br/>postgres-data · redis-data")]
        end
    end

    PC1 -->|"SoftEther client"| VPN
    MB1 -->|"SoftEther client"| VPN
    VPN --> HUB
    HUB -->|"IP 10.77.2.x"| Servidor
    PC1 -->|"https://10.77.2.100:9443"| NGINX_P
    MB1 -->|"https://10.77.2.100:9443"| NGINX_P
    NGINX_P --> APP_P
    APP_P --> DATA_P
    APP_P -.->|"OIDC"| KC_P
    DATA_P --- VOL
    MON -.->|"localhost"| DATA_P
```

## Cómo leer el diagrama

| Elemento | Significado |
|---|---|
| `[Texto]` | Proceso, servicio o artefacto desplegado |
| `[(Texto)]` | Almacén persistente (volumen Docker) |
| `:puerto` | Puerto publicado al host / escuchado |
| `subgraph` | Frontera física u organizativa |
| `-->` | Tráfico de red |
| `-.->` | Dependencia local u opcional |

## Notas

- **Por qué 9443 y no 443**: el `vpnserver_x64` local del equipo ocupa el
  443 del host; nginx publica TLS en `${HTTPS_PORT}` (9443 en el servidor
  del grupo, definido en `deploy/.env`).
- **Postgres y Redis no se publican**: solo son alcanzables desde la red
  Docker `backend`. El override `docker-compose.dev.yml` los expone
  (`55432`, `56379`, `app1:8001`) únicamente para desarrollo local.
- **Certificado**: autofirmado/mkcert en `deploy/certs/`; el real llegará
  del ecosistema del docente (procedimiento 01).
- **Modo INTERNET** usa el mismo compose + `docker-compose.internet.yml`
  y `env/.env.internet`: cambia dominio, IdP del campus y flags de cookies;
  los puertos internos no cambian.
- **Volúmenes**: `deploy_postgres-data` y `deploy_redis-data` sobreviven a
  `down`; respaldo/restauración en procedimiento 09.
