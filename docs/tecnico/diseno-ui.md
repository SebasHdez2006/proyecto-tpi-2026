# Diseño UI/UX — Carné Institucional UES

Documento del sistema de diseño implementado según `plan-rediseno-ui-ux.md`.
Describe los tokens, la estructura del frontend, los componentes y cómo
verificar que todo cumple los criterios de accesibilidad y contraste.

## 1. Dirección de diseño

**"Mesa gris, hoja blanca."** Lo que se toca va en relieve sobre `--bg`
(neumorfismo contenido); lo que se lee va sobre `--paper` (hojas blancas).
El relieve se reserva a superficies interactivas: nunca en texto largo ni
en áreas de lectura.

- Marca: escudo provisional tipográfico **"UES"** + rojo institucional
  `#B01218`. Pendiente **D1**: escudo/logo oficial cuando la universidad
  lo entregue (sustituir `login-mark`, `appbar-mark` e iconos PWA).
- Temas: claro por defecto, oscuro con `data-theme="dark"` en `<html>`
  (también `data-bs-theme` para Bootstrap). Preferencia del sistema +
  toggle manual persistido en `localStorage['tpi115-theme']`.
- Documentos (carné, carta) **siempre en papel claro** aunque el tema sea
  oscuro: son fieles al impreso.

## 2. Tokens (`frontend/src/styles/tokens.css`)

Los componentes consumen **tokens semánticos**, no hex directos:

| Token | Uso |
|---|---|
| `--bg` / `--paper` / `--surface-2` | Mesa, hojas, filas alternas |
| `--field` / `--field-inset` | Fondos de inputs y bloques hundidos |
| `--text` / `--text-2` / `--text-3` | Texto principal, secundario, terciario (≥4,5:1) |
| `--border` / `--border-ctl` | Decorativo vs. controles (≥3:1) |
| `--accent` / `--accent-hover` / `--accent-press` y sus `*-on` | Fondos y texto de acciones primarias por estado (≥4,5:1) |
| `--accent-text` / `--accent-text-rgb` / `--accent-soft` / `--accent-line` | Enlaces, acento como texto y superficies/bordes suaves |
| `--ok` / `--warn` / `--danger` / `--info` (+ `-bg`, `-fill`, `-rgb`) | Estados funcionales |
| `--admin` | Chip distintivo del rol administrador |
| `--neu-*`, `--shadow-raised*` | Neumorfismo contenido |
| `--font-sans` / `--font-serif` / `--font-mono` | Source Sans 3, Source Serif 4 (autoalojadas), mono del sistema |
| `--fs-*`, `--sp-*`, `--r-*`, `--dur-*`, `--ease` | Escalas de tipo, espacio (4 px), radios, movimiento |

Regla: al añadir un color nuevo, definirlo en **ambos** temas y verificar
contraste con `node tests/ui/contraste.mjs`.

## 3. Estructura del frontend

```
frontend/src/
  main.jsx                     bootstrap (importa CSS en orden)
  App.jsx                       shell: sesión, tema, nav, historial, OfflineBanner
  api.js                        fetch wrapper → ApiError{status,code,detalle,requestId}
  constants.js                  ROL_LABEL
  i18n/errores.js               catálogo error_code → mensaje + qué hacer
  i18n/textos.js                microcopy compartido
  lib/formatos.js               fechas es-SV / importes USD
  lib/utils.js                  nuevaIdemKey (idempotencia de emisiones)
  components/
    ui/                         Feedback, Panel, ErrorBoundary, FotoImg,
                                OfflineBanner, Iconos (SVG inline)
    carne/CarneCard.{jsx,css}   frente/reverso 3D, modo mostrar, impresión CR80
    carta/CartaHoja.jsx         hoja de egresado (vista + preview staff)
  views/
    Login.jsx
    UiCatalogo.jsx              catálogo interno /ui (sin entrada en nav)
    estudiante/{Inicio,Expediente,Fotos,Carne,Citas,Carta}.jsx
    staff/{Titulares,GestionarFotos,GenerarCarne,EmitirCarta,
           SelectorTitular,PanelSolvencias}.jsx
    admin/{Entorno,Bitacora}.jsx
  styles/{tokens,fonts,base,bootstrap-theme}.css  sistema
  styles.css                    legacy compartido (se vacía por fases)
  styles/views.css              estilos de las vistas nuevas
```

Navegación por estado (`setVista` + pila para "Volver"); `?vista=` en la
URL abre directo (shortcuts PWA del manifest, incluida `?vista=ui`). La
migración a React Router quedó **diferida (D5)**: la división por archivos
ya la prepara.

**Responsive**: en ≥768 px los destinos son pills bajo el appbar; en
<768 px se ocultan y aparece `.bottomnav` fija con los 3 destinos
principales del rol (`INFERIORES` en `App.jsx`) + "Más", que abre una hoja
inferior con todas las vistas (cierra con `Esc`, backdrop o al elegir).
El footer reserva `padding-bottom` para no quedar tapado por la barra.

Mapa de capas del frontend:

```mermaid
flowchart TB
    subgraph Shell["App.jsx — shell"]
        SES["sesión + tema + ErrorBoundary"]
        NAV["navegación: pills ≥768px<br/>bottomnav + Más <768px"]
        OFF["OfflineBanner"]
    end
    subgraph Vistas["views/"]
        EST["estudiante/<br/>Inicio · Expediente · Fotos<br/>Carne · Citas · Carta"]
        STAF["staff/<br/>Titulares · GestionarFotos<br/>GenerarCarne · EmitirCarta"]
        ADM["admin/<br/>Entorno · Bitacora"]
        EXT["Login · UiCatalogo (?vista=ui)"]
    end
    subgraph Comp["components/"]
        UI["ui/<br/>Panel · Feedback · FotoImg<br/>ErrorBoundary · Iconos"]
        CAR["carne/CarneCard<br/>frente/reverso 3D · impresión CR80"]
        CRT["carta/CartaHoja<br/>vista + preview staff"]
    end
    subgraph Base["base"]
        API["api.js → fetch /api/v1<br/>ApiError{status,code,detalle}"]
        TOK["styles/tokens.css<br/>+ fonts + base + bootstrap-theme"]
        ESTILOS["styles.css legacy<br/>+ styles/views.css"]
    end
    Shell --> Vistas
    Vistas --> Comp
    Vistas --> API
    Comp --> TOK
    Vistas --> ESTILOS
```

## 4. Componentes UI (`components/ui/`)

| Componente | Uso |
|---|---|
| `PanelHeader` | Título h1 de vista + descripción + acciones |
| `StatusBadge` | Estados con tono semántico (`statusTone`) |
| `InlineNotice` | Avisos inline success/warning/danger/info |
| `LoadingBlock` | Skeleton con la forma del contenido |
| `EmptyState` | Vacío que dice qué falta y cómo resolverlo |
| `PaginationControls`, `ProcessSteps` | Tablas largas y progreso de trámites |
| `FotoImg` | Foto de titular vía `/fotografias/{id}/contenido` |
| `ErrorBoundary` | Aísla fallos por vista (remonta al cambiar) |
| `OfflineBanner` | "Sin conexión" honesto; remonta la vista al volver |
| `Icono` | SVG inline trazo/currentColor (feather-style, MIT) |

`views/UiCatalogo.jsx` (`?vista=ui`) muestra todos los componentes con sus
tokens y estados — herramienta interna de desarrollo, sin entrada en la
navegación.

## 5. Estados, errores y offline

- **Errores**: toda vista muestra `mensajeError(e)` (`i18n/errores.js`).
  Cubre los 30+ `error_code` del backend, 401→sesión, 429, 503 y red
  caída (`ERR_SIN_CONEXION`); errores desconocidos llevan `request_id`
  recortado como referencia. Nunca se muestra `e.message` crudo ni "500".
- **Offline**: no hay cola de escrituras (decisión del plan). La PWA
  sirve shell y lecturas recientes; el banner explica que las acciones
  de envío no funcionarán. Al volver la red la vista se remonta y
  revalida.
- **Carga**: skeletons (`LoadingBlock`), spinner solo en botones.
- **Vacío**: `EmptyState` con acción sugerida.
- **Impresión**: `@media print` en `CarneCard.css` y `views.css`
  (`body:has(.carta-hoja)` / `.carnet-scene`) imprime solo el documento.

## 6. Vistas y sus patrones

| Rol | Vista | Patrón propio |
|---|---|---|
| Estudiante | Inicio | CarneCard + panel solvencia (`/mi-solvencia`) + tarjetas resumen |
| | Expediente | Secciones en grid + edición de contacto + "actualizado hace N min" |
| | Fotos | Encuadre guía 3:4, requisitos en vivo, historial |
| | Carne | CarneCard + imprimir + estado |
| | Citas | Tabs de día, "Quedan N", resumen de confirmada, ERR_SIN_CUPO |
| | Carta | CartaHoja + imprimir |
| Staff | Titulares | Chips filtro tipo/estado, tabla stack en móvil, edición inline |
| | GestionarFotos | Cola + modo revisión (foto grande, atajos A/Q/flechas/Esc) |
| | GenerarCarne | ProcessSteps + elegibilidad + PanelSolvencias + preview carné |
| | EmitirCarta | Requisitos checklist + preview vivo de CartaHoja |
| Admin | Entorno | Tarjetas de salud (app/BD/Redis/entorno) + JSON de config |
| | Bitácora | Filtros evento/entidad/fecha, request_id copiable, CSV |

## 7. Verificación

```bash
cd frontend
npm run build                 # debe quedar < ~90 KB JS gzip
node ../../tests/ui/contraste.mjs # 44 casos WCAG deben pasar
```

E2E con API mockeada (Playwright, Service Worker bloqueado — si no, el SW
intercepta las rutas): `tests/ui/e2e-vistas.func.js` recorre las 13 vistas
en los 3 roles; `tests/ui/axe-vistas.func.js` corre axe-core sobre las
vistas de estudiante (**0 violaciones**); `tests/ui/nav-movil.func.js`
verifica la barra inferior + panel "Más" + `/ui` en viewport 390 px;
`tests/ui/axe-movil.func.js` audita esas mismas superficies en móvil
(**0 violaciones**).

## 8. Pendientes conocidos

- **D1**: escudo/logo oficial UES (sustituir marca provisional).
- **D5**: migración a React Router (URL por vista, deep-linking real).
- Sidebar de escritorio (248 px) del plan §5.1 — por ahora las pills
  cumplen esa función; la barra inferior ya cubre móvil.
- Iconos PWA: regenerar con la marca definitiva junto a D1.
