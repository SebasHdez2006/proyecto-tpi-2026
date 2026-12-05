# ADR-0002 — Frontend React 18 + Vite + PWA

**Estado**: Aceptado · **Fecha**: etapa de diseño (Fase 0) · **Implementado**: sí

## Contexto

La guía exige una **PWA instalable** que funcione en smartphones y
desktops, con modo offline para lectura, en español, accesible por VPN
(intranet) e internet con el mismo código.

## Decisión

**React 18 + Vite 5** como toolchain, **Bootstrap 5** (bundle propio, sin
CDN en runtime), **vite-plugin-pwa + Workbox** para el service worker
(`autoUpdate`, `NavigateFallback` con denylist `/api/*`, caché
NetworkFirst de lecturas `/api/*` a 5 min). Idioma y textos en
`src/i18n/`; design system propio en `components/ui` + tokens CSS
([diseno-ui.md](../diseno-ui.md)).

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| Vue / Angular | Ecosistema válido pero menor experiencia del equipo; React tiene el mayor ecosistema de librerías PWA |
| SPA sin PWA | No cumple el requisito instalable/offline de la guía |
| Framework con SSR (Next) | Complejidad innecesaria: la app es un cliente de API tras nginx estático |

## Consecuencias

- **Positivas**: build rápido; SW generado por Workbox con estrategias
  declarativas; PWA instalable en Android/iOS; una sola base de código
  para ambos entornos.
- **Negativas**: las **escrituras requieren conexión** (no hay cola
  offline — mejora documentada en `arquitectura.md` §5); el bundle
  incluye Bootstrap completo (~200 KB gzip) aunque se usen pocas clases.
- **Referencias**: `frontend/`, [diseno-ui.md](../diseno-ui.md),
  [03-componentes.md](../../diagrams/03-componentes.md).
