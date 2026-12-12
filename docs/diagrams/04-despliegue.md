# Diagrama de despliegue

> Estado: **En revisión**. Muestra dónde corre cada artefacto: el equipo
> servidor del grupo, la VPN SoftEther de la UES y los clientes. Los puertos
> corresponden al despliegue real en `HUB_GRUPO2` (ver
> [`../vpn/DESPLIEGUE-VPN.md`](../vpn/DESPLIEGUE-VPN.md) y
> [`../manuales/despliegue.md`](../manuales/despliegue.md)).

## Diagrama 1 — Despliegue físico (VPN + proxy del ecosistema)

```mermaid
flowchart TB
    subgraph Clientes["Clientes (cualquier equipo del grupo)"]
        PC1["PC / laptop<br/>navegador + PWA"]
        MB1["Smartphone<br/>PWA instalada"]
    end

    subgraph UES["Infraestructura UES"]
        VPN["vpn-ues.vpnazure.net:443<br/>SoftEther VPN Server"]
        HUB["HUB_GRUPO2<br/>SecureNAT DHCP"]
        PROXY["Proxy reverso del ecosistema<br/>10.77.0.3 (Caddy)<br/>TLS *.campus.dpdns.org"]
    end

    subgraph Servidor["Equipo coordinador — 10.77.2.10 (Windows)"]
        direction TB
        subgraph HostProc["Procesos del host"]
            VSS["vpnserver_x64<br/>SoftEther local :443"]
            MON["monitor/ :8090 (opcional)<br/>launcher/ GUI (opcional)"]
        end
        subgraph Docker["Docker Desktop"]
            subgraph Pub["Puertos publicados"]
                NGINX_P["nginx<br/>:8080 → 80 (redirect)<br/>:9443 → 443 (TLS)"]
                KC_P["keycloak<br/>:8081 → 8080 (respaldo INTRANET)"]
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
    PC1 -->|"https://registro.campus.dpdns.org:8443"| PROXY
    MB1 -->|"https://registro.campus.dpdns.org:8443"| PROXY
    PROXY -->|"→ :9443"| NGINX_P
    PC1 -.->|"fallback :9443 directo (cert interno)"| NGINX_P
    MB1 -.->|"fallback :9443 directo"| NGINX_P
    NGINX_P --> APP_P
    APP_P --> DATA_P
    CAMPUS["IdP OIDC Campus<br/>10.77.1.10:8444/oidc<br/>(CA Campus)"]
    APP_P -.->|"OIDC oficial INTERNET"| CAMPUS
    APP_P -.->|"OIDC respaldo INTRANET"| KC_P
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
  Docker `backend` y el override `docker-compose.dev.yml` los expone
  (`55432`, `57379`, `app1:8001`) únicamente para desarrollo local. En la
  configuración actual nginx también está en `backend`, por lo que puede
  alcanzar los puertos internos de datos; la segmentación nginx/datos que
  muestra el diseño aún falta implementarla.
- **Certificado**: por la URL oficial (`registro.campus.dpdns.org:8443`)
  el TLS `*.campus.dpdns.org` lo termina el proxy del ecosistema
  (`10.77.0.3`, Let's Encrypt válido); nuestro nginx conserva el cert
  interno autofirmado/mkcert solo para el fallback directo `:9443`.
- **Modo INTERNET** está **activo** (`APP_ENV_MODE=INTERNET` +
  `APP_ENTORNO=PRUEBAS`, dic-2026) tras el proxy; el modo completo
  (`PRODUCCION`+`REAL`+IdP `campus`) usa `docker-compose.internet.yml` y
  `env/.env.internet` — mismos puertos internos (proc. 05).
- **Volúmenes**: `deploy_postgres-data` y `deploy_redis-data` sobreviven a
  `down`; respaldo/restauración en procedimiento 09.
