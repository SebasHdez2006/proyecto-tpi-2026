# Changelog

Todos los cambios notables del proyecto se documentan aquí. El formato
sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el
proyecto no tiene versionado semántico formal todavía (PoC académica).

## [Unreleased]

### Added

- **Diagramas del sistema** en `docs/diagrams/`: contexto, contenedores,
  componentes, despliegue, casos de uso, secuencias, actividad/estados y
  DER — todos en Mermaid versionado.
- **ADRs** en `docs/tecnico/adr/`: 8 registros de decisiones de
  arquitectura (FastAPI, React PWA, Redis, Postgres, nginx, un-código,
  OIDC BFF, STUB/REAL).
- **Documentación técnica complementaria**: `variables-entorno.md`
  (catálogo completo de env vars), `inventario.md` (CMDB-lite),
  `modelo-amenazas.md` (STRIDE ligero), `infraestructura-red.md`
  (puertos/firewall/DNS), `observabilidad.md`, `licencias.md` (SBOM de
  dependencias directas).
- **Políticas ligeras** en `docs/politicas/`: privacidad de datos,
  credenciales/secretos y respaldos.
- **`docs/manuales/faq.md`**: preguntas frecuentes consolidadas.
- **Procedimientos 18 y 19**: plantilla de post-mortem blameless y
  checklist go/no-go de liberación.
- **`CONTRIBUTING.md`**: guía para nuevos colaboradores.

### Changed

- Índice `docs/README.md` actualizado con las nuevas secciones
  (`diagrams/`, `adr/`, `politicas/`).

---

## Notas de hitos (referencia histórica)

El detalle de cada entrega está en el historial de Git. Hitos
principales del proyecto:

- **PoC Fase 0**: selección tecnológica, arquitectura de referencia y
  prueba de concepto (`docs/curso/fase0/`).
- **Etapas 1–5 del curso**: requisitos → análisis → diseño → pruebas →
  instalación (`docs/curso/etapas/`).
- **Login OIDC real**: Keycloak local en Docker (perfil `idp`),
  usuarios `oidc.*`, RP-Initiated Logout.
- **Rediseño UI/UX**: design system con tokens, tema claro/oscuro,
  navegación móvil, catálogo `/ui`.
- **Monitor CRUD + Launcher**: panel de operación (:8090) y GUI de
  arranque del servidor.
- **Despliegue en HUB_GRUPO2**: nginx en :9443, VPN SoftEther,
  `stubs_map.json` montado en vivo.
