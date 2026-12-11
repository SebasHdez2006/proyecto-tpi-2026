# Diagramas de componentes — C4 nivel 3

> Estado: **En revisión**. Descompone los dos ejecutables principales
> (backend FastAPI y frontend React) en módulos. Los nombres corresponden a
> los paquetes reales del repositorio.

## Diagrama 1 — Componentes del backend (`backend/app/`)

```mermaid
flowchart TB
    subgraph API["api/v1 — capa HTTP"]
        RT["router.py<br/>monta /api/v1"]
        SES["routers/sesion.py<br/>login · renovar · cierre"]
        TIT["routers/titulares.py<br/>expediente · citas · mi-*"]
        DOC["routers/documentos.py<br/>fotos · carnés · cartas"]
        ADM["routers/admin.py<br/>entorno · bitácora"]
        OFR["routers/ofrecidas.py<br/>APIs a otros equipos"]
        HLT["routers/health.py · info.py"]
    end

    subgraph CORE["core/ — transversal"]
        CFG["config.py<br/>pydantic-settings (.env)"]
        DEP["deps.py<br/>Actor · roles · service key"]
        ERR["errors.py<br/>formato de error único"]
    end

    subgraph SVC["services/ — lógica"]
        EXT["externals.py<br/>Colecturía · Biblioteca · Catálogos<br/>STUB/REAL"]
        RDS["redis_client.py"]
        SST["session_store.py<br/>sesiones + jti revocados"]
        UTL["util.py"]
    end

    subgraph DATA["datos"]
        MDL["models/domain.py<br/>SQLAlchemy ORM"]
        DBL["db/session.py<br/>engine + sesión"]
    end

    PG[("PostgreSQL")]
    RD[("Redis")]

    RT --> SES & TIT & DOC & ADM & OFR & HLT
    SES & TIT & DOC & ADM & OFR --> DEP
    DEP --> CFG
    DEP --> SST
    TIT & DOC & ADM --> EXT
    EXT --> UTL
    DOC & TIT --> MDL
    MDL --> DBL --> PG
    SST --> RDS --> RD
```

## Diagrama 2 — Componentes del frontend (`frontend/src/`)

```mermaid
flowchart TB
    subgraph UI["Interfaz"]
        APP["App.jsx<br/>router por rol + guards"]
        LOGIN["views/Login.jsx"]
        CAT["views/UiCatalogo.jsx"]
    end
    subgraph VIEWS["views/ por rol"]
        EST["estudiante/<br/>Inicio · Expediente · Fotos · Citas · Carne · Carta"]
        STF["staff/<br/>Titulares · SelectorTitular · GestionarFotos · GenerarCarne · EmitirCarta · PanelSolvencias"]
        ADM["admin/<br/>Bitacora · Entorno"]
    end
    subgraph CORE2["Núcleo"]
        API["api.js<br/>fetch /api/v1 + ApiError"]
        I18N["i18n/textos.js · errores.js"]
        LIB["lib/formatos.js · utils.js"]
        CMP["components/<br/>carne · carta · ui (kit de diseño)"]
    end
    SW["Service Worker (vite-plugin-pwa)<br/>shell + NetworkFirst GET /api (incluye rutas privadas)"]

    APP --> LOGIN
    APP --> EST & STF & ADM
    EST & STF & ADM --> CMP
    EST & STF & ADM --> I18N & LIB
    EST & STF & ADM --> API
    API -->|"HTTPS /api/v1"| NGX["nginx → cluster app1/2/3"]
    SW -.->|"cache shell + lecturas"| APP
```

## Cómo leer los diagramas

| Elemento | Significado |
|---|---|
| `[Texto]` | Módulo/archivo del código |
| `-->` | Dependencia o llamada directa |
| `-.->` | Relación indirecta (p. ej. el SW envuelve a la app) |
| `&` | Varios destinos con la misma relación |

## Notas

- **Autorización en `deps.py`**: resuelve el `Actor` (usuario por sesión o
  servicio por `X-Service-Key`/Bearer) y los routers aplican
  `exigir_roles`/`titular_del_actor`. Es el único punto donde se decide
  "quién eres".
- **`externals.py`** concentra TODA la comunicación con sistemas externos
  (Colecturía, Biblioteca, Catálogos) y el mapa STUB/REAL; ningún router
  llama a `httpx` directamente.
- **`models/domain.py`** define las 12 tablas; el DDL canónico es
  `database/schema/schema_v2.sql` y las migraciones Alembic viven en
  `backend/alembic/`.
- En el frontend, la separación por rol es por **carpeta de vistas** +
  guardas en `App.jsx`; los componentes `ui/` son el design system
  ([diseno-ui.md](../tecnico/diseno-ui.md)). Workbox cachea GET de `/api/*`
  por URL durante 5 minutos, incluidas respuestas autenticadas, y logout no
  la limpia; es un pendiente antes de usar datos personales reales.
