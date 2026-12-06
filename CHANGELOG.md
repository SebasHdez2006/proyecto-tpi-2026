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
- **Manuales de integración** en `docs/manuales/`:
  `integracion-sistemas-externos.md` (contratos INT-01 a INT-09, entregables
  por grupo, runbook STUB→REAL), `api-keys-servicio.md` (ciclo de vida de
  credenciales `svc_*`) y `apis-ofrecidas.md` (entregable a Colecturía,
  Biblioteca y Proceso de grado).
- **`docs/anexos/catalogo_ues.json`**: catálogo oficial UES derivado del
  anexo del docente (12 facultades, 428 códigos de carrera) como formato
  de intercambio para INT-07.

### Changed

- **INT-06 implementado**: `POST /titulares` da de alta la cuenta en el
  IdP (`externals.crear_cuenta_identidad`) con rollback si falla;
  `inactivar` notifica `/cuentas/{sub}/inactivacion` y desactiva
  `cuenta.activa` (desincronización → bitácora `CUENTA_INACTIVACION_FALLIDA`).
- **INT-07 corregido**: `catalogos()`/`validar_adscripcion()` arman las
  rutas y envían token/params correctamente; tolera catálogo de 2 niveles
  (facultad → carrera, sin escuela) y nuevo `?carreras=true` en
  `GET /catalogos/adscripciones`.
- **`X-Request-Id` propagado** a todas las llamadas salientes (IdP,
  Catálogos, Colecturía, Biblioteca) vía `services/request_ctx.py`;
  `bitacora_auditoria.request_id` ahora correlaciona con la petición real.
- **`POST /sesion/renovar`** canjea `grant_type=refresh_token` en el IdP
  (antes devolvía el refresh token como access token) y rota `carne_rt`.
- Índice `docs/README.md` actualizado con las nuevas secciones
  (`diagrams/`, `adr/`, `politicas/`) y los manuales de integración.

### Fixed

- **Revisión global de bugs** (19): emisión propaga `tipo_tramite` real a
  solvencia y al payload QR; fotos no se pueden borrar con cualquier carné
  vinculado (RESTRICT); citas rechazan franjas pasadas, bloquean solo con
  `CONFIRMADA` vigente y las `CONFIRMADA` vencidas pasan a `NO_ASISTIO` al
  reservar; `confirmar_foto` marca la cita `ATENDIDA`; validación
  `ck_titular_adscripcion`/`ck_titular_tipo_carta` en API (400/422 en vez
  de 500); `request_ctx` se resetea por request; guards de URL vacía en
  integraciones externas; `vigencia` de carné (INT-08) ahora exige
  `fecha_vencimiento >= hoy` igual que `/verificacion`.
- **Frontend**: formulario "Nuevo titular" deriva `tipo_carta` del tipo y
  captura escuela/carrera con catálogo INT-07 en cascada; filtro de estado
  server-side; vista `?vista=ui` restringida a staff; `api.adscripciones`
  acepta filtros.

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
