# Plan de rediseño UI/UX — Carné Institucional UES

> Estado: **Borrador para revisión** · Fecha: 5 de diciembre de 2026
> Alcance: toda la capa visual y de experiencia del frontend (`frontend/`), sin cambiar contratos de la API ni la arquitectura de despliegue.
> Ubicación sugerida en el repo: `docs/plan-ui-ux.md`

---

## Índice

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Punto de partida y supuestos](#2-punto-de-partida-y-supuestos)
3. [Decisión de corriente de diseño](#3-decisión-de-corriente-de-diseño)
4. [Sistema de diseño (tokens)](#4-sistema-de-diseño-tokens)
5. [Arquitectura de información y navegación](#5-arquitectura-de-información-y-navegación)
6. [Rediseño pantalla por pantalla](#6-rediseño-pantalla-por-pantalla)
7. [Catálogo de componentes](#7-catálogo-de-componentes)
8. [Estados, errores, offline y microcopy](#8-estados-errores-offline-y-microcopy)
9. [Accesibilidad](#9-accesibilidad)
10. [Rendimiento y restricciones de despliegue](#10-rendimiento-y-restricciones-de-despliegue)
11. [PWA: identidad visual instalada](#11-pwa-identidad-visual-instalada)
12. [Reestructura del código frontend](#12-reestructura-del-código-frontend)
13. [Fases, entregables y estimación](#13-fases-entregables-y-estimación)
14. [Verificación y QA](#14-verificación-y-qa)
15. [Riesgos y mitigaciones](#15-riesgos-y-mitigaciones)
16. [Decisiones pendientes](#16-decisiones-pendientes)
17. [Primeros pasos](#17-primeros-pasos)

---

## 1. Resumen ejecutivo

**Recomendación:** no adoptar neumorfismo puro como sistema global. Se propone un **minimalismo institucional con relieve táctil contenido**, resumido en una regla:

> **Mesa gris, hoja blanca.** Lo que se *toca* (tarjetas de acción, navegación activa, interruptores, el carné) va en relieve suave sobre gris. Lo que se *lee o se llena* (datos, tablas, formularios, cartas) va en papel blanco, plano y con contraste alto.

**Por qué:** medí la paleta propuesta. Las sombras neumórficas sobre gris claro dan **1,40:1** de contraste (WCAG 2.2 exige 3:1 para delimitar controles), así que el neumorfismo puro falla en accesibilidad justo en formularios y botones, que son el núcleo de esta app (foto, citas, trámites). Confinado a elementos decorativos o redundantes con un borde, conserva su carácter táctil sin esa penalización.

**Pieza memorable:** el **carné digital**. Es el entregable que el estudiante abre y muestra; recibe el relieve más alto, la franja roja institucional y una interacción propia (voltear al reverso). Todo lo demás se mantiene silencioso.

**Paleta:** rojos, grises, blancos y negros de la UES, con 4 reglas de uso del rojo (§4.1) y modo oscuro verificado.

**Alcance:** 6 vistas de estudiante, 4 de staff, 2 de admin, login, estados (vacío/cargando/error/offline), PWA instalada, accesibilidad AA y rendimiento en móviles modestos.

**Esfuerzo indicativo:** ~36 jornadas de un desarrollador frontend (§13), paralelizables.

---

## 2. Punto de partida y supuestos

**Lo que sé** (de `README.md` y `docs/tecnico/tecnologias.md`):

- React 18 + Vite, PWA con `vite-plugin-pwa`/Workbox, Bootstrap, `styles.css` con variables CSS y toggle claro/oscuro.
- Todo el frontend vive en `App.jsx` (~1 700 líneas): shell, vistas por rol y lógica de UI.
- Roles y vistas: **estudiante** (inicio, expediente, foto, carné, citas, carta), **staff** (titulares, gestión de fotos, generar carné, emitir carta), **admin** (entorno, bitácora).
- La API responde errores uniformes `{error_code, mensaje, detalle, request_id, fecha}`.
- Hay un modo **STUB** de pruebas con escenarios (`solvente`, `deuda_matricula`, `deuda_mensualidad`, `multa_pendiente`, `timeout`).
- Dos despliegues (internet / intranet) con el mismo código; la intranet puede no tener salida a internet.
- La PWA usa NetworkFirst para `/api/*` (5 s, caché de 5 min) y **no tiene cola offline de escrituras**.

**Lo que no he visto:** el código real de `App.jsx`, `styles.css` ni capturas. Por eso este plan arranca con una **auditoría (Fase 0)** y las recomendaciones por pantalla parten de la documentación; deben contrastarse con lo implementado antes de construir.

---

## 3. Decisión de corriente de diseño

### 3.1 Candidatas evaluadas

| Corriente | Legibilidad y contraste | Encaje institucional/académico | Accesibilidad | Costo y rendimiento | Veredicto |
|---|---|---|---|---|---|
| Neumorfismo puro | Baja (sombras ≈ 1,4:1) | Media: moderno y táctil, pero poco formal | Baja | Medio: muchas sombras de gran desenfoque | **No como sistema global** |
| Minimalismo plano / tipográfico | Alta | Alta: sobrio, serio, atemporal | Alta | Bajo | **Base del sistema** |
| Material Design 3 | Alta | Media: identidad de Google, genérica | Alta | Medio | Diluye la identidad UES |
| Glassmorphism | Media | Baja: necesita fondos ricos | Media-baja | Alto: `backdrop-filter` pesa en móviles económicos | Descartado |
| Neo-brutalismo | Alta | Baja: tono inadecuado | Alta | Bajo | Descartado |
| **Minimalismo institucional + relieve táctil contenido** | **Alta** | **Alta** | **Alta (con mitigaciones)** | **Bajo-medio** | **Recomendado** |

### 3.2 Evidencia: por qué el neumorfismo puro no basta

Contrastes calculados con la fórmula WCAG sobre la paleta de §4:

| Par | Contraste | Umbral | Resultado |
|---|---|---|---|
| Sombra oscura neumórfica `#C9CACE` sobre base `#EDEDEF` | 1,40:1 | 3:1 (UI) | Falla |
| Borde `#C4C6CA` sobre base | 1,46:1 | 3:1 (UI) | Falla |
| Borde de control `#80838A` sobre base | 3,25:1 | 3:1 (UI) | Cumple |
| Texto secundario `#80838A` sobre base | 3,25:1 | 4,5:1 (texto) | Falla (solo para bordes/iconos) |
| Texto secundario `#5F6269` sobre base | 5,22:1 | 4,5:1 | Cumple |

Conclusión práctica: la **sombra nunca puede ser la única señal** de que algo es un control, está activo o está seleccionado. Siempre va acompañada de borde ≥ 3:1, icono, texto o cambio de forma.

### 3.3 Dónde sí y dónde no se usa relieve

| Elemento | Tratamiento |
|---|---|
| **Carné digital** | Relieve alto + franja roja + marco de foto hundido |
| Tarjetas de resumen en Inicio (máx. 4) | Relieve bajo |
| Ítem activo de navegación | Hundido + barra roja de 3 px + texto en negrita |
| Interruptor de tema, controles segmentados, switches | Relieve / hundido según estado, con icono |
| Marco de foto | Hundido |
| Botón primario | **Plano**, rojo sólido, sin relieve |
| Botón secundario | Borde 1 px `#80838A`, sin sombra; al presionar, hundido leve |
| Campos de formulario | Fondo papel, borde 1 px `#80838A`, hundido muy leve |
| Tablas y listas largas | **Planas**, separadores de 1 px, sin sombras |
| Cartas, expediente, bitácora | Papel blanco plano |
| Modales | Papel blanco, sombra difusa convencional + velo |
| Alertas y estados | Planas, borde izquierdo de 4 px + icono + texto |

### 3.4 Revisión del plan contra lugares comunes

Antes de fijar la dirección revisé si caía en defaults de "interfaz generada":

- **Tarjetas idénticas con la misma sombra gris:** se corrige con la regla de dos materiales (relieve vs. papel) y solo 3 niveles de elevación con función distinta.
- **Etiquetas en MAYÚSCULAS sobre cada título, flechas `→` en botones, separadores con puntos medios:** se prohíben (§4.6, §8.4). Todo en minúscula con mayúscula inicial.
- **Fondo crema + serif + acento terracota:** descartado; la base es gris neutro y blanco, y el acento es el rojo de la marca.
- **Números decorativos "01/02/03":** solo se usan en los pasos de flujos secuenciales (foto, carné, cita), que sí son secuencias.
- **Acento en una sola palabra de cada título:** no se usa.

---

## 4. Sistema de diseño (tokens)

> Todos los valores son **propuestos**. El rojo exacto debe validarse con el manual de identidad de la UES (decisión D1, §16); si difiere, se reemplaza `--ues-red-600` y se vuelven a correr los contrastes con el script de §14.

### 4.1 Color — tema claro

| Token | Hex | Rol | Contraste |
|---|---|---|---|
| `--ues-red-900` | `#4F0A0E` | Texto sobre rojo muy claro, énfasis profundo | — |
| `--ues-red-800` | `#6E0E13` | Estado presionado, texto sobre `red-50` | 10,70:1 sobre `red-50` |
| `--ues-red-700` | `#8F1218` | Hover, enlaces sobre gris | 7,92:1 sobre base |
| `--ues-red-600` | `#B01218` | **Primario**: botón, nav activo, franja del carné | 7,13:1 con texto blanco |
| `--ues-red-100` | `#F6DADB` | Fondo de selección | — |
| `--ues-red-50` | `#FBEEEE` | Fondo de alerta de error | — |
| `--g-0` | `#FFFFFF` | **Papel**: superficies de lectura | — |
| `--g-50` | `#F7F7F8` | Filas alternas, fondos suaves | — |
| `--g-100` | `#EDEDEF` | **Base** (la "mesa") y superficie del relieve | — |
| `--g-200` | `#DDDEE1` | Separadores decorativos | decorativo |
| `--g-300` | `#C4C6CA` | Bordes no interactivos | decorativo |
| `--g-500` | `#80838A` | **Bordes de controles e iconos** (no texto) | 3,25:1 base · 3,80:1 papel |
| `--g-600` | `#5F6269` | Texto secundario | 5,22:1 base · 6,11:1 papel |
| `--g-800` | `#2A2B2F` | Texto fuerte alternativo | — |
| `--g-900` | `#17181A` | **Texto principal** | 15,20:1 base · 17,77:1 papel |
| `--black` | `#0E0E10` | Negro: fondo oscuro profundo, iconos de énfasis | — |

**Reglas de uso del rojo** (evita que la interfaz se vuelva "toda roja" y que se confunda con error):

1. El rojo ocupa como máximo ~10 % de cualquier pantalla.
2. Solo se usa como **relleno** en: botón primario, franja del carné y marca de navegación activa.
3. Como **texto**, solo en enlaces y en el nombre del trámite activo; nunca en párrafos.
4. Un bloque rojo grande significa error y siempre lleva icono y texto (ver §4.3).

### 4.2 Color — tema oscuro

| Token | Hex | Rol | Contraste |
|---|---|---|---|
| `--bg` | `#1B1B1E` | Base | — |
| `--paper` | `#242427` | Superficie de lectura elevada | — |
| `--text` | `#F7F7F8` | Texto principal | 16,05:1 |
| `--text-2` | `#B4B6BC` | Texto secundario | 8,48:1 base · 7,63:1 papel |
| `--border-ctl` | `#80838A` | Bordes de controles | 4,53:1 base |
| `--red-action` | `#C8242B` | Fondo de botón primario | 5,61:1 con texto blanco |
| `--red-action-hover` | `#D93339` | Hover del primario | 4,68:1 con texto blanco |
| `--red-text` | `#F0646A` | Enlaces y rojo como texto | 5,51:1 base · 4,97:1 papel |

> Nota: el rojo `#E5484D` fue descartado para texto oscuro: da 4,39:1, bajo el umbral de 4,5:1.

El tema se respeta por `prefers-color-scheme` en la primera visita y luego se persiste con el toggle existente.

### 4.3 Colores funcionales (decisión pendiente D2)

El rojo de marca y el rojo de error comparten matiz. Propuesta para evitar la ambigüedad:

| Estado | Tema claro | Tema oscuro | Señal obligatoria |
|---|---|---|---|
| Éxito | `#1E6B3A` (6,52:1 sobre blanco) | `#5CC98A` (8,33:1) | Icono de visto + texto |
| Aviso | `#8A5A00` (5,93:1 sobre blanco) | `#E0B04A` (8,57:1) | Icono de triángulo + texto |
| Error | `red-800` sobre `red-50` | `red-text` | Icono de círculo con `!` + borde izquierdo de 4 px + texto |
| Información | `--g-600` | `--text-2` | Icono `i` + texto |

Los colores funcionales aparecen **solo** en chips, iconos y bordes de 4 px, nunca como fondos grandes. Si se decide mantener estrictamente rojos/grises/blancos/negros, éxito y aviso se resuelven solo con icono y texto (menos escaneable, pero cumple la restricción).

### 4.4 Elevación y relieve

Tres niveles con función distinta (no una sombra para todo):

```css
:root {
  /* tema claro */
  --neu-bg: #EDEDEF;
  --neu-hi: #FFFFFF;
  --neu-lo: #C9CACE;

  --shadow-raised-sm: 3px 3px 8px var(--neu-lo), -3px -3px 8px var(--neu-hi);   /* tarjetas de resumen */
  --shadow-raised:    6px 6px 14px var(--neu-lo), -6px -6px 14px var(--neu-hi); /* controles grandes */
  --shadow-raised-lg: 10px 10px 24px var(--neu-lo), -10px -10px 24px var(--neu-hi); /* carné */
  --shadow-inset:     inset 3px 3px 7px var(--neu-lo), inset -3px -3px 7px var(--neu-hi); /* activo/presionado */
  --shadow-overlay:   0 12px 32px rgba(23, 24, 26, .18); /* modales: sombra convencional */
}

[data-bs-theme="dark"] {
  --neu-bg: #1B1B1E;
  --neu-hi: #2A2A2E;
  --neu-lo: #0B0B0C;
  --shadow-overlay: 0 12px 32px rgba(0, 0, 0, .55);
}

@media (forced-colors: active) {
  /* En contraste forzado las sombras desaparecen: los bordes toman el relevo */
  .neu-raised, .neu-inset { box-shadow: none; border: 1px solid CanvasText; }
}
```

Reglas de rendimiento: máximo ~12 elementos con relieve a la vez en pantalla, nunca en filas de tablas; no animar el desenfoque de la sombra (animar `transform`/`opacity` o intercambiar entre estados ya definidos).

### 4.5 Tipografía

| Rol | Familia | Uso |
|---|---|---|
| Títulos y nombre en el carné | **Source Serif 4** (variable), 600 | Aporta tono académico, de diploma y escudo |
| Interfaz, tablas, formularios | **Source Sans 3** (variable), 400/500/600 | Alta legibilidad en pantallas pequeñas, soporta tildes y `ñ` |
| Números de carné, fechas, importes | Source Sans 3 con `font-variant-numeric: tabular-nums lining-nums` | Alineación de columnas sin recurrir a monoespaciada |

Ambas son de licencia abierta (SIL OFL) y se **autoalojan** en `frontend/public/fonts/` como `woff2` con subconjunto latino (§10). Pila de respaldo: `Georgia, 'Times New Roman', serif` y `system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif`.

Escala (razón ≈ 1,2; base 16 px; 4 px de rejilla):

| Token | Tamaño | Interlineado | Uso |
|---|---|---|---|
| `--fs-xs` | 0,8125 rem (13 px) | 1,4 | Notas, marcas de tiempo |
| `--fs-sm` | 0,875 rem (14 px) | 1,5 | Etiquetas de campo, tablas densas |
| `--fs-base` | 1 rem (16 px) | 1,5 | Texto general |
| `--fs-lg` | 1,125 rem (18 px) | 1,45 | Lead de página |
| `--fs-xl` | 1,375 rem (22 px) | 1,3 | Título de sección (serif) |
| `--fs-2xl` | 1,75 rem (28 px) | 1,25 | Título de página (serif) |
| `--fs-3xl` | 2,25 rem (36 px) | 1,2 | Encabezado del login (serif) |

Alineación: texto **alineado a la izquierda** en todo; solo el login y los estados vacíos centran. Longitud de línea ≤ 70 caracteres (`max-width: 68ch`). Nunca texto justificado.

### 4.6 Espaciado, radios, iconos y movimiento

- **Espaciado** (múltiplos de 4): 4, 8, 12, 16, 24, 32, 48, 64.
- **Radios con jerarquía:** controles 10 px · superficies y tarjetas 16 px · carné 20 px · chips 999 px. No un solo radio para todo.
- **Iconos:** una sola familia de línea de 1,5 px, **Lucide** (licencia MIT) importada por componente (tree-shaking), sin fuente de iconos → funciona offline y no requiere CDN. Tamaños 16/20/24. Todo icono con significado lleva texto o `aria-label`.
- **Movimiento:** 120 ms (presionar), 200 ms (aparecer/cerrar), 320 ms (voltear el carné); curva `cubic-bezier(.2, 0, 0, 1)`. Solo se anima en respuesta a una acción del usuario. Sin entradas animadas por sección ni *shimmer* continuo. Todo se desactiva con `prefers-reduced-motion`.
- **Mayúsculas:** no se usan para etiquetas. Todo en "Mayúscula inicial".

### 4.7 Integración con Bootstrap

Se conserva Bootstrap solo como reboot + rejilla + utilidades y se **re-tematiza por variables**, sin escribir CSS que pelee con él:

```css
:root {
  --bs-primary: var(--ues-red-600);
  --bs-primary-rgb: 176, 18, 24;
  --bs-body-bg: var(--neu-bg);
  --bs-body-color: var(--g-900);
  --bs-link-color: var(--ues-red-700);
  --bs-border-color: var(--g-300);
  --bs-border-radius: 10px;
  --bs-font-sans-serif: 'Source Sans 3', system-ui, sans-serif;
}
```

Requiere Bootstrap ≥ 5.3 para `data-bs-theme`; verificar la versión en `frontend/package.json`. Los componentes propios (§7) no dependen de clases visuales de Bootstrap. Decisión D7: retirarlo por completo si la auditoría muestra que se usa muy poco.

---

## 5. Arquitectura de información y navegación

### 5.1 Navegación por rol

| Rol | Destinos principales |
|---|---|
| Estudiante | Inicio · Carné · Citas · Más (Expediente, Foto, Carta, Ajustes) |
| Staff | Titulares · Fotos · Generar carné · Emitir carta |
| Admin | Entorno · Bitácora (+ acceso a vistas de staff si el rol lo permite) |

- **Móvil (< 768 px):** barra inferior con 4 destinos (zona del pulgar), "Más" abre un panel con el resto. Barra superior mínima: título + tema + avatar.
- **Tablet y escritorio (≥ 768 px):** barra lateral de 248 px expandida (72 px solo iconos en tablet). Ruta actual siempre visible.
- Cada pantalla tiene un encabezado (`PageHeader`) con título en serif, una línea de contexto y la acción principal a la derecha.
- Con router por URL (D5): enlaces profundos, botón "atrás" correcto y *code-splitting* por rol (el estudiante no descarga el código de staff/admin).

Arquitectura de información por rol:

```mermaid
flowchart LR
    APP["App — navegación por estado<br/>(router por URL: D5)"]
    APP --> EST["ESTUDIANTE / DOCENTE / EMPLEADO<br/>Inicio · Carné · Citas<br/>+ Más: Expediente · Foto · Carta"]
    APP --> STF["ENCARGADO<br/>Titulares · Gestionar foto<br/>Generar carné · Emitir carta"]
    APP --> ADM["ADMINISTRADOR<br/>Entorno · Bitácora<br/>(+ vistas de staff)"]
    APP --> NAV{"Ancho de viewport"}
    NAV -->|"< 768 px"| MOV["bottomnav fija:<br/>3 destinos del rol + Más<br/>(hoja inferior con el resto)"]
    NAV -->|"≥ 768 px"| desk["pills bajo el appbar<br/>todas las vistas del rol"]
```

### 5.2 Wireframes

**Login (móvil).** Entrada institucional con el bloque de pruebas separado y visible solo si el entorno no es producción.

```text
┌────────────────────────────────┐
│                                │
│        [ escudo UES ]          │
│   Universidad de El Salvador   │
│      Carné institucional       │
│                                │
│  ┌──────────────────────────┐  │
│  │ Iniciar sesión con tu    │  │
│  │ cuenta institucional     │  │
│  └──────────────────────────┘  │
│                                │
│  Entorno de pruebas            │
│   ( ) estudiante_test          │
│   ( ) ST24001                  │
│                                │
│  Atendido por app2   [ Tema ]  │
└────────────────────────────────┘
```

**Inicio del estudiante (móvil).** El carné domina; el resto es secundario.

```text
┌────────────────────────────────┐
│ [=] Carné UES      [Tema] (JP) │
├────────────────────────────────┤
│  Hola, Juan                    │
│  Tu carné está vigente         │
│                                │
│  ╭──────────────────────────╮  │
│  │▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓│  │
│  │ ┌──────┐ Juan Pérez      │  │
│  │ │ foto │ Ing. de Sistemas│  │
│  │ └──────┘ ST24001         │  │
│  │           [ QR ]         │  │
│  ╰──────────────────────────╯  │
│      Toca para ver el reverso  │
│                                │
│  Pendiente                     │
│  ┌──────────────────────────┐  │
│  │ Cita  12 dic, 9:00 a. m. │  │
│  │ Foto  Aprobada           │  │
│  │ Solvente                 │  │
│  └──────────────────────────┘  │
├────────────────────────────────┤
│ [Inicio]  Carné   Citas   Más  │
└────────────────────────────────┘
```

**Citas (móvil).** Dos pasos claros: elegir día, elegir hora; la disponibilidad se expresa con texto, no solo con color.

```text
┌────────────────────────────────┐
│ <  Reservar cita               │
├────────────────────────────────┤
│  1. Elige el día               │
│  [Lun 14] [Mar 15] [Mié 16]    │
│                                │
│  2. Elige la hora              │
│  ( ) 9:00 a. m.   Quedan 3     │
│  (o) 10:00 a. m.  Quedan 1     │
│  ( ) 11:00 a. m.  Agotado      │
│                                │
│  Resumen                       │
│  Mar 15 dic, 10:00 a. m.       │
│                                │
│  [ Confirmar cita          ]   │
└────────────────────────────────┘
```

**Titulares (escritorio, staff).** Tabla plana sobre papel; relieve solo en navegación activa.

```text
┌────────────────────┬────────────────────────────────────────────────────────────────┐
│ [escudo] UES       │ Titulares                          [ Buscar titular...   ]     │
│                    ├────────────────────────────────────────────────────────────────┤
│▌Titulares          │ Filtros: [Facultad v] [Estado v] [Foto v]                      │
│ Fotos              │                                                                │
│ Generar carné      │ Nombre            Carné     Foto           Solvencia           │
│ Emitir carta       │ ───────────────────────────────────────────────────────        │
│                    │ Juan Pérez        ST24001   Aprobada       Solvente            │
│                    │ Ana Martínez      ST24002   En revisión    Solvente            │
│                    │ Luis Hernández    ST24003   Rechazada      Deuda matrícula     │
│                    │ Rosa Girón        ST24004   Sin foto       Solvente            │
│                    │                                                                │
│ [Tema] (JP)        │ 1-25 de 312                          [ < ]  1  2  3  [ > ]     │
└────────────────────┴────────────────────────────────────────────────────────────────┘
```

---

## 6. Rediseño pantalla por pantalla

### 6.1 Estudiante

| Vista | Problema probable a resolver (verificar en Fase 0) | Propuesta |
|---|---|---|
| **Login** | Puerta de entrada genérica; en STUB se mezclan usuarios de prueba con el flujo real | Escudo oficial + una acción principal ("Iniciar sesión con tu cuenta institucional"). Bloque "Entorno de pruebas" plegable, aparte y con otro tratamiento visual, solo si `APP_ENTORNO ≠ PRODUCCION`. Contador visible si se activa el límite de 5 intentos/min. |
| **Inicio** | Vista de entrada sin jerarquía | Saludo corto + **carné** como pieza central + máximo 3 tarjetas de estado: próxima cita, foto, solvencia. Cada una con un solo verbo de acción. |
| **Carné** | Es el entregable más visible | Tarjeta con proporción de tarjeta CR80 (85,6 × 54 mm), relieve alto, franja roja, foto en marco hundido, nombre en serif, número con cifras tabulares y **QR** grande. Toque o botón "Ver reverso" voltea (320 ms). Modo "Mostrar": pantalla completa con brillo máximo sugerido y sin barra de navegación. Alinear horizontal/vertical con el formato impreso real que genera el backend (D6). |
| **Foto** | Subida sin guía; rechazos tardíos | Flujo en 4 pasos: elegir o tomar → recortar en 3:4 con guía de encuadre → comprobaciones previas en el cliente (formato, tamaño, resolución, alineadas con la validación de `routers/documentos`) → vista previa **dentro del marco del carné** → enviar. Estado posterior: En revisión · Aprobada · Rechazada con motivo y botón "Subir otra". |
| **Citas** | Reserva con cupo atómico (RN-15): la última plaza puede ganarla otra persona | Selector de día + franjas con "Quedan N lugares" (texto). Confirmación con resumen. Si el cupo se agota durante la reserva: "Ese horario se acaba de llenar. Elige otro" y refresco automático de franjas. Cancelar/reprogramar desde la tarjeta de cita. |
| **Carta** | Documento formal mostrado como pantalla de app | Vista de **hoja** (papel blanco, ancho de lectura, tipografía serif), con acciones "Descargar PDF" e "Imprimir" y hoja de estilos de impresión propia. Si el backend ya incluye verificador/QR, mostrarlo en el pie. |
| **Expediente** | Datos académicos densos | Secciones con listas de definición (etiqueta + valor), solo lectura, con *skeleton* de carga y sello "Actualizado hace N min" (aprovecha la caché de 5 min de la PWA). |

**Panel de solvencia** (aparece en Inicio y condiciona trámites según las reglas de negocio vigentes):

| Escenario STUB | Presentación |
|---|---|
| `solvente` | Chip "Solvente" con icono de visto; sin pasos adicionales |
| `deuda_matricula` / `deuda_mensualidad` | Alerta de aviso con el concepto, "qué hacer" en una frase y enlace a la instrucción de pago; las acciones bloqueadas muestran el motivo, no solo se deshabilitan |
| `multa_pendiente` | Igual, con origen "Biblioteca" |
| `timeout` | "No pudimos consultar el estado de Colecturía. Reintentar", conservando el último dato con su hora |

### 6.2 Staff

| Vista | Propuesta |
|---|---|
| **Titulares** | Tabla con búsqueda arriba, filtros como chips, orden por columna, cabecera fija, paginación. En móvil, cada fila pasa a tarjeta con 3 datos clave. Detalle del titular en panel lateral (*drawer*) para no perder el contexto de la lista. |
| **Gestión de fotos** | Cola de revisión: foto grande con zoom, datos del titular al lado, motivos de rechazo predefinidos, atajos de teclado (`A` aprobar, `R` rechazar, `→`/`←` siguiente/anterior), contador de pendientes. Acciones destructivas con confirmación. |
| **Generar carné** | Asistente de 3 pasos (elegir titular → previsualizar el carné exacto → generar), con estado y resultado verificable. |
| **Emitir carta** | Formulario corto a la izquierda y **vista previa en vivo de la hoja** a la derecha; confirmación antes de emitir. |

### 6.3 Admin

| Vista | Propuesta |
|---|---|
| **Entorno** | Panel de salud con 5 fichas (app1, app2, app3, Redis, PostgreSQL), cada una con estado en texto + icono, valores de `/api/v1/health` y `/api/v1/info`. Útil para la demostración del balanceo. |
| **Bitácora** | Tabla plana con filtros por fecha, usuario y acción; el `request_id` es copiable; detalle expandible; exportación CSV si el backend la soporta. |

### 6.4 Elementos transversales

- **Pie discreto:** "Atendido por app2" (valor de `node_id`), útil para la PoC de 3 nodos.
- **Chip de entorno** ("Pruebas") visible solo cuando `APP_ENTORNO ≠ PRODUCCION`, para que nadie confunda datos de prueba con reales.
- **Logo:** escudo oficial en SVG proporcionado por la UES (D1). No se redibuja.

---

## 7. Catálogo de componentes

Todos en `frontend/src/components/ui/`, con estados: reposo, hover, foco, activo, deshabilitado, cargando y error cuando aplique.

| Componente | Reglas clave |
|---|---|
| `Button` | Variantes: primario (plano rojo), secundario (borde), terciario (texto), destructivo (borde `red-800` + icono + confirmación). Altura mínima 44 px. Estado "cargando" mantiene el ancho y bloquea doble envío. |
| `IconButton` | 44 × 44 px; `aria-label` obligatorio. |
| `Field` | Etiqueta visible siempre (no solo placeholder), ayuda, error enlazado por `aria-describedby`, contador cuando hay límite. |
| `FileDrop` | Arrastrar, elegir o usar cámara; muestra requisitos antes de elegir. |
| `Checkbox / Radio / Switch` | Objetivo táctil ≥ 44 px; el switch combina relieve con icono de estado. |
| `Segmented` | Control segmentado hundido/elevado con `aria-pressed`; usado en tema y filtros. |
| `Chip / Badge` | Estado = icono + texto + color; nunca solo color. |
| `Card` | Dos materiales: `neu` (relieve) y `paper` (plano). Máx. 4 `neu` por pantalla. |
| `Alert` | Plana, borde izquierdo de 4 px, icono, título y acción. `role="alert"` solo para errores bloqueantes. |
| `Toast` | Confirmaciones breves con `aria-live="polite"`; mismo verbo que el botón ("Guardar" → "Guardado"). |
| `Modal / Drawer` | Atrapa el foco, cierra con `Esc`, devuelve el foco al disparador. |
| `Table` | Plana, cabecera fija, `scope` en `th`, filas de 48 px, en móvil se convierte en lista de tarjetas. |
| `Pagination / Tabs` | Foco visible, flechas de teclado en tabs. |
| `PageHeader` | Título (serif) + contexto + acción principal. |
| `EmptyState` | Una frase que invita a actuar + un botón. Sin ilustraciones decorativas. |
| `Skeleton` | Bloques estáticos que reservan espacio (evita saltos de layout); sin animación continua. |
| `PhotoFrame` | Marco hundido con proporción 3:4. |
| `Stepper` | Único lugar con numeración: solo para secuencias reales (foto, generar carné, reservar cita). |
| `SlotPicker` | Días y franjas con cupo en texto; estado "agotado" con icono y descripción. |
| `CarneCard` | Frente/reverso, voltear, modo "Mostrar", versión impresión. |
| `QrBlock` | QR con margen de silencio, tamaño mínimo y texto alternativo con el número de carné. |
| `OfflineBanner` | Franja bajo la barra superior; texto y hora del último dato. |
| `EnvChip` | "Pruebas" en entornos no productivos. |

---

## 8. Estados, errores, offline y microcopy

### 8.1 Errores de API → mensajes de interfaz

La API ya devuelve `error_code`, `mensaje`, `request_id`. La interfaz los traduce con un catálogo único `frontend/src/i18n/errores.js`:

| Situación | Presentación |
|---|---|
| Error con código conocido | Texto claro del catálogo + qué hacer. Nunca "Error 500". |
| Error desconocido | "No se pudo completar la acción. Intenta de nuevo." + `request_id` copiable ("Código de soporte") |
| `422` de validación | Mensajes junto a cada campo; foco en el primero con error |
| `429` (límite de login: 5/min) | "Demasiados intentos. Espera 45 s." con cuenta regresiva |
| `503 ERR_SESIONES_NO_DISPONIBLE` | "El servicio no está disponible en este momento. Reintenta en unos minutos." |
| Sesión vencida (8 h) | Redirige al login, conserva la ruta de destino y explica: "Tu sesión terminó. Inicia sesión de nuevo." |
| Cupo de cita agotado | Mensaje específico + refresco de franjas |

### 8.2 Offline (PWA)

La PWA muestra el *shell* y lecturas recientes (NetworkFirst, 5 min); **no** hay cola de escrituras. La interfaz debe ser honesta:

- `OfflineBanner`: "Sin conexión. Mostrando datos de hace 3 min."
- Acciones de escritura (subir foto, reservar cita) deshabilitadas con el motivo visible: "Necesitas conexión para reservar."
- Al volver la conexión, la banner se cierra y se revalida la vista.
- Sin promesas falsas: no se muestran botones que parecen funcionar sin red.

### 8.3 Cargando, vacío y éxito

- **Cargando:** *skeletons* con la forma final del contenido; spinner solo en botones.
- **Vacío:** dice qué falta y cómo resolverlo ("Aún no tienes citas. Reserva una.").
- **Éxito:** confirmación persistente donde importa (cita confirmada con resumen), *toast* donde es secundario.

### 8.4 Microcopy y formato

- Español de El Salvador, **sentence case**, verbos activos y específicos: "Guardar cambios", no "Enviar".
- Una acción conserva el mismo nombre en todo el flujo (botón, *toast*, historial).
- Tratamiento "tú" neutro (sin voseo) o impersonal; confirmar en D4.
- Fechas con `Intl.DateTimeFormat('es-SV')` y zona `America/El_Salvador`: "12 de dic. de 2026, 9:00 a. m." Importes en USD: "$25.00".
- Los errores no piden disculpas ni son vagos: dicen qué pasó y cómo seguir.
- Sin etiquetas en mayúsculas, sin `→` en los botones, sin cadenas "A · B · C".
- Todos los textos en `frontend/src/i18n/textos.js` (un solo lugar para revisión editorial).

---

## 9. Accesibilidad

Meta: **WCAG 2.2 nivel AA** en todas las vistas, en ambos temas.

| Área | Requisito |
|---|---|
| Contraste | Texto ≥ 4,5:1; texto grande e iconos/bordes de controles ≥ 3:1. Verificado en tokens (§4) y automatizado (§14). |
| Foco | Anillo visible de 2 px en `red-700` con separación de 2 px de color de papel; nunca `outline: none` sin sustituto. |
| Teclado | Todo operable sin ratón; orden lógico; *skip link* "Saltar al contenido"; atajos de staff documentados y desactivables. |
| Objetivos táctiles | ≥ 44 × 44 px en móvil (el mínimo AA es 24 px; se apunta más alto). |
| Semántica | Un `h1` por vista, jerarquía de títulos correcta, `nav`/`main`/`aside`, tablas con `th scope`, `lang="es"`. |
| Formularios | Etiqueta visible, error asociado, `autocomplete` correcto, sin vaciar el formulario al fallar. |
| Estados | Nunca solo por color ni solo por sombra: icono + texto. |
| Anuncios | `aria-live` para *toasts* y cambios de estado; `role="alert"` solo para errores bloqueantes. |
| Imágenes | Foto del titular con `alt` útil; QR con alternativa textual (número de carné). |
| Movimiento | `prefers-reduced-motion` desactiva el volteo y transiciones. |
| Zoom y reflujo | Usable a 200 % y 320 px de ancho sin scroll horizontal; `text-spacing` sin pérdida de contenido. |
| Modo de alto contraste | `forced-colors: active`: bordes reales sustituyen a las sombras (§4.4). |
| Soporte | Lectores: NVDA (Windows), VoiceOver (iOS/macOS), TalkBack (Android). |

---

## 10. Rendimiento y restricciones de despliegue

### 10.1 Presupuestos

| Métrica | Objetivo |
|---|---|
| LCP en móvil gama media, 4G simulado | ≤ 2,5 s |
| JS inicial (gzip) | ≤ 200 KB; resto por rutas/rol |
| CSS total (gzip) | ≤ 60 KB |
| Fuentes | ≤ 120 KB en total (variables, subconjunto latino, `font-display: swap`) |
| Lighthouse | Rendimiento ≥ 90 · Accesibilidad ≥ 95 · Buenas prácticas ≥ 95 |
| CLS | ≤ 0,05 (los *skeletons* reservan espacio) |

### 10.2 Restricciones propias de este proyecto

- **Sin dependencias de internet:** la intranet puede no tener salida. Fuentes e iconos van **autoalojados** (`public/fonts/`, iconos por componente SVG). No se usa Google Fonts ni CDN externo. `CDN_BASE_URL` queda como sustitución opcional; verificar cómo la consume hoy el frontend antes de depender de ella.
- **CSP** (la aplica el *middleware* del backend): revisar `font-src 'self'` (y el CDN si se usa), `img-src` con `data:` y `blob:` (vista previa de foto antes de subir) y `style-src`. Probar con la consola abierta, sin violaciones.
- **Service Worker:** añadir las fuentes y el escudo al *precache* de Workbox para que la identidad visual no cambie sin conexión; estrategia *cache-first* para `/fonts/*` con versión en el nombre.
- **nginx:** habilitar `gzip`/`brotli` para CSS/JS/SVG/`woff2` y `Cache-Control: immutable` con *hash* en estáticos; `sw.js` y `index.html` sin caché larga.
- **Fotos:** `loading="lazy"`, dimensiones explícitas, `decoding="async"`.
- **Mismo código, dos despliegues:** ningún color, logo o texto depende del entorno; solo `EnvChip` y el bloque de pruebas del login.

---

## 11. PWA: identidad visual instalada

| Elemento | Propuesta |
|---|---|
| `theme_color` | `#B01218` (claro); `meta theme-color` con `media` para oscuro `#1B1B1E` |
| `background_color` | `#EDEDEF` |
| Íconos | 192 / 512 / **maskable** regenerados con el escudo sobre rojo, con zona segura del 80 %; `apple-touch-icon` 180 |
| Nombre | "Carné UES" (corto) y "Carné Institucional — UES" (completo) |
| Pantalla de arranque | Fondo base + escudo centrado, sin animación |
| Accesos directos del manifest | "Mi carné" y "Mis citas" |
| Actualización | `autoUpdate` se mantiene; tras actualizar se muestra *toast* "Nueva versión instalada" |
| Impresión | CSS `@media print` para carta y carné: sin barras, sin sombras, fondo blanco, tamaños en mm |

---

## 12. Reestructura del código frontend

La mejora visual exige partir `App.jsx` (~1 700 líneas). Es **prerrequisito**, no un extra: sin componentes aislados no hay sistema de diseño mantenible.

```
frontend/
  public/
    fonts/                    # woff2 autoalojados (Source Serif 4, Source Sans 3)
    icons/                    # íconos PWA y escudo
  src/
    main.jsx
    App.jsx                   # solo providers + rutas
    api.js                    # sin cambios
    styles/
      tokens.css              # color, tipografía, espaciado, radios, relieve, movimiento
      base.css                # reset, foco, print, forced-colors, reduced-motion
      bootstrap-theme.css     # variables --bs-* (§4.7)
    components/
      ui/                     # Button, Field, Card, Chip, Alert, Toast, Modal, Table, ...
      layout/                 # AppShell, SideNav, BottomNav, TopBar, PageHeader
      carne/                  # CarneCard, CarneFront, CarneBack, QrBlock
    pages/
      auth/                   # Login
      estudiante/             # Inicio, Carne, Foto, Citas, Carta, Expediente
      staff/                  # Titulares, GestionFotos, GenerarCarne, EmitirCarta
      admin/                  # Entorno, Bitacora
    hooks/                    # useTheme, useOnline, useCountdown, useRole
    i18n/                     # errores.js, textos.js
tests/ui/                     # Playwright + axe + contraste (§14)
```

Orden seguro: (1) escribir pruebas E2E de los flujos actuales con Playwright, (2) extraer componentes sin cambiar la apariencia, (3) aplicar tokens y rediseño. Así los cambios visuales no ocultan regresiones funcionales.

---

## 13. Fases, entregables y estimación

Estimación en jornadas de **un** desarrollador frontend; indicativa, a afinar tras la Fase 0.

| Fase | Contenido | Entregables | Criterio de aceptación | Jornadas |
|---|---|---|---|---|
| **0. Auditoría y decisiones** | Inventario de pantallas y componentes reales; capturas del estado actual; revisar `styles.css`, uso de Bootstrap y CSP; cerrar decisiones D1–D7 | `docs/ui/auditoria.md`, capturas "antes", lista de decisiones cerradas | Todas las vistas catalogadas; D1–D7 con respuesta | 2 |
| **1. Fundamentos** | Pruebas E2E base; `tokens.css`, `base.css`, tema Bootstrap; fuentes e iconos autoalojados; tema claro/oscuro; script de contraste | Tokens, tipografía cargada offline, tests de contraste | Sin llamadas externas; contrastes verdes; sin violaciones CSP | 4 |
| **2. Componentes base** | `components/ui/` completo con estados y documentación | Biblioteca de componentes + página interna `/ui` (catálogo) | Cada componente con sus 7 estados y navegable por teclado | 5 |
| **3. Shell y navegación** | `AppShell`, barra lateral, barra inferior, `PageHeader`, rutas por rol con carga diferida | Navegación responsive por rol | Rutas con URL propia; foco correcto al navegar; JS de staff no se carga para estudiante | 3 |
| **4. Estudiante** | Login, Inicio, Carné (frente/reverso/Mostrar), Foto, Citas, Carta, Expediente | 7 vistas rediseñadas | Flujos E2E verdes; carné fiel al impreso; sin errores axe | 8 |
| **5. Staff y admin** | Titulares, Fotos (cola con atajos), Generar carné, Emitir carta, Entorno, Bitácora | 6 vistas rediseñadas | Flujos E2E verdes; tablas responsive | 5 |
| **6. Estados y mensajes** | Catálogo de errores, offline, vacío, cargando, microcopy | `errores.js`, `textos.js`, estados en todas las vistas | Ningún error "crudo"; offline honesto | 3 |
| **7. Calidad y PWA** | Accesibilidad AA, rendimiento, íconos y manifest, impresión, regresión visual | Informe Lighthouse/axe, íconos PWA, CSS de impresión | Presupuestos de §10 cumplidos | 4 |
| **8. Documentación y cierre** | `docs/tecnico/diseno-ui.md`, actualizar `manuales/usuario.md` con capturas nuevas y `tecnico/tecnologias.md` (fuentes, iconos) | Docs actualizadas, capturas "después" | Manual coincide con la app | 2 |
| | | **Total** | | **≈ 36** |

Paralelización: tras la Fase 1, las fases 2 y 3 pueden avanzar a la vez; 4 y 5 pueden repartirse entre dos personas (estudiante / staff-admin).

---

## 14. Verificación y QA

### 14.1 Automatizada (`tests/ui/`)

| Herramienta | Qué comprueba |
|---|---|
| **Pruebas de contraste de tokens** | Cada par texto/fondo y borde/fondo de §4 contra su umbral (4,5:1 o 3:1), en claro y oscuro. Falla el CI si un token cambia y baja del umbral |
| **Playwright + `@axe-core/playwright`** | Cero violaciones AA en cada vista y tema |
| **Playwright (capturas)** | Regresión visual en 360 × 740, 768 × 1024 y 1440 × 900, tema claro y oscuro |
| **Playwright (flujos)** | Login STUB, ver carné, subir foto, reservar cita, emitir carta, revisión de foto por staff |
| **Lighthouse CI** | Presupuestos de §10.1 |

Esquema del chequeo de contraste (referencia para el script):

```js
// luminancia relativa WCAG 2.x
const lum = (hex) => {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(c => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a, b) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
```

### 14.2 Manual

- Solo teclado, de principio a fin, por cada rol.
- Lectores de pantalla: NVDA, VoiceOver y TalkBack en login, carné, foto y citas.
- Dispositivo Android de gama baja y un iPhone: carga, volteo del carné, cámara, instalación PWA.
- Zoom 200 %, ancho 320 px, texto agrandado del sistema, modo de alto contraste.
- Sin conexión: apertura, lectura de datos recientes, bloqueo honesto de escrituras.
- Impresión real de carta y carné.

### 14.3 Con usuarios

5 estudiantes y 2 miembros del staff, tareas cronometradas: *obtener mi carné*, *subir mi foto*, *reservar una cita*, *revisar 5 fotos* (staff). Meta: ≥ 90 % de éxito sin ayuda y SUS ≥ 80.

---

## 15. Riesgos y mitigaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Relieve neumórfico reduce legibilidad | Alto | Regla "mesa gris, hoja blanca"; bordes ≥ 3:1; pruebas de contraste en CI; plan B: modo plano (quitar sombras cambiando solo tokens) |
| Rojo de marca se confunde con error | Medio | Reglas de uso del rojo; errores siempre con icono, texto y borde de 4 px (§4.1, §4.3) |
| `App.jsx` monolítico provoca regresiones al refactorizar | Alto | E2E primero; extracción sin cambio visual; luego rediseño (§12) |
| Fuentes o iconos no cargan en intranet sin internet | Alto | Autoalojados, en *precache* del SW; sin CDN externo (§10.2) |
| CSP bloquea fuentes, `blob:` o estilos | Medio | Revisar cabeceras en Fase 0; prueba con consola limpia |
| Rendimiento en móviles modestos por sombras | Medio | Límite de elementos con relieve; sin sombras en tablas; sin animar blur |
| El carné web no coincide con el impreso | Medio | Tomar el formato real del backend como fuente de verdad (D6) |
| Tiempo ajustado dentro del cronograma del curso | Medio | Orden de valor: Fase 1 → carné + Inicio + Foto + Citas → resto |
| Contraste del rojo oficial distinto al propuesto | Bajo | Reemplazar `--ues-red-600` y repetir las pruebas de contraste |

---

## 16. Decisiones pendientes

| # | Decisión | Opciones | Recomendación |
|---|---|---|---|
| **D1** | Identidad oficial: escudo en SVG, rojo institucional exacto, uso permitido del logo | Obtener el manual de identidad de la UES | Pedirlo antes de la Fase 1; si no existe, mantener los tokens propuestos |
| **D2** | ¿Se permiten verde (éxito) y ámbar (aviso) además de rojos/grises/blancos/negros? | Sí, solo en chips/iconos · No, solo icono+texto | **Sí**, restringido a chips, iconos y bordes de 4 px |
| **D3** | Alcance del relieve | Contenido (propuesto) · Plano total | Contenido; el plan B plano queda disponible por tokens |
| **D4** | Tratamiento en los textos | "Tú" neutro · "Usted" · impersonal | "Tú" neutro, con frases impersonales donde sea natural |
| **D5** | Router por URL y carga diferida por rol | Sí (React Router) · No | **Sí**: enlaces profundos, "atrás" correcto, menor JS inicial |
| **D6** | Formato del carné en la web | Horizontal · vertical · fiel al impreso | Fiel al impreso que genera el backend |
| **D7** | Bootstrap | Re-tematizar por variables · retirarlo | Re-tematizar; retirarlo si la auditoría muestra poco uso |

---

## 17. Primeros pasos

1. Pedir el manual de identidad y el escudo en SVG (D1) y cerrar D2–D7.
2. Hacer la auditoría: capturas de todas las vistas, inventario de componentes, revisión de `styles.css`, versión de Bootstrap y cabeceras CSP.
3. Escribir las pruebas E2E con Playwright de los flujos actuales.
4. Crear `tokens.css` con la paleta de §4 y el script de contraste; confirmar que todo pasa.
5. Construir primero **`CarneCard` + Inicio** como vertical de validación del lenguaje visual y mostrarla al docente antes de rediseñar el resto.

---

*Contrastes calculados con la fórmula de luminancia relativa de WCAG 2.x. Si cualquier valor de §4 cambia, volver a ejecutar las pruebas de §14.1.*
