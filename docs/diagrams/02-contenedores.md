# Diagramas de contenedores — C4 nivel 2

> Estado: **En revisión**. Cada caja es un **contenedor desplegable** (proceso
> u almacén de datos) con su tecnología. El mapa de puertos y la topología
> física están en [`04-despliegue.md`](04-despliegue.md).

## Diagrama 1 — Contenedores del sistema

```mermaid
flowchart TB
    subgraph Cliente["Cliente"]
        PWA["PWA React+Vite<br/>(navegador / smartphone)"]
    end

    subgraph Host["Equipo servidor — Docker Desktop"]
        subgraph Edge["Borde (redes Docker: frontend + backend)"]
            NG["nginx:alpine<br/>TLS + estáticos PWA + proxy /api"]
        end
        subgraph Apps["Aplicación (red docker: backend)"]
            A1["app1 — FastAPI :8000<br/>NODE_ID=app1"]
            A2["app2 — FastAPI :8000<br/>NODE_ID=app2"]
            A3["app3 — FastAPI :8000<br/>NODE_ID=app3"]
        end
        subgraph Datos["Datos (red docker: backend)"]
            RD[("Redis 7<br/>sesiones · rate-limit · AOF")]
            PG[("PostgreSQL 16<br/>12 tablas · volumen")]
        end
        subgraph IdP["Identidad (perfil idp, opcional)"]
            KC["Keycloak 26<br/>realm tpi115 :8080→8081"]
        end
    end

    subgraph HostTools["Herramientas del host (fuera de compose)"]
        MON["monitor/ — FastAPI :8090<br/>panel CRUD + consumo<br/>(contenedor efímero vía ops monitor)"]
        LCH["launcher/ — GUI tkinter<br/>arranque del servidor"]
    end

    PWA -->|"HTTPS :443 (publicado :9443)"| NG
    NG -->|"/api → round-robin"| A1
    NG --> A2
    NG --> A3
    A1 & A2 & A3 --> RD
    A1 & A2 & A3 --> PG
    A1 & A2 & A3 -.->|"canje OIDC / JWKS"| KC
    MON --> PG
    MON --> RD
    MON -.->|"Admin API"| KC
    LCH -.->|"docker compose up"| NG
```

## Cómo leer el diagrama

| Elemento | Significado |
|---|---|
| `[Texto]` | Contenedor/proceso con su tecnología y puerto interno |
| `[(Texto)]` | Almacén de datos |
| `subgraph` | Frontera: cliente / host Docker / herramientas locales |
| `-->` | Tráfico dentro del despliegue |
| `-.->` | Integración opcional o herramienta de operación |

## Notas

- **Stateless**: `app1/2/3` no guardan estado propio; todo el estado
  compartido vive en `PG` (datos) y `RD` (sesiones). Por eso el balanceo es
  round-robin sin sticky sessions.
- **Redes Docker reales**: nginx está unido a `frontend` y `backend`; app1/2/3,
  Postgres y Redis están en `backend`. La red `frontend` solo contiene nginx,
  así que no es actualmente el segmento nginx↔apps. Postgres y Redis no
  publican puertos al host en despliegue; el override `docker-compose.dev.yml`
  sí los expone (`55432`, `57379`) en localhost para seed y pruebas. nginx
  puede alcanzar los puertos internos de datos por estar en `backend`.
- **Segmentación pendiente**: para aislar datos de nginx, conectar nginx y
  apps por una red de borde y dejar Postgres/Redis solo junto a las apps en
  `backend`.
- **Keycloak** local solo existe con `--profile idp` — es el IdP del login
  actual (realm `tpi115`). En el modo INTERNET activo el tráfico sale por
  el proxy del ecosistema (`registro.campus.dpdns.org:8443`); el IdP del
  campus (`idp.campus.dpdns.org:8443`, realm `campus`) sigue pendiente del
  docente — sin él se opera STUB solo fuera de producción.
- `monitor/` se lanza como contenedor efímero `tpi115-monitor` dentro de la
  red `backend` (`ops monitor`, botón del launcher o `Monitor.bat`; también
  puede correr en el host con `python monitor/app.py`) — panel local de
  operación con vista de consumo de la API. El launcher automatiza el
  arranque (procedimientos 16 y 17).
