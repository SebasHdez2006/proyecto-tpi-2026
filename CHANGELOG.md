# Changelog

Todos los cambios notables del proyecto se documentan aquí. El formato
sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el
proyecto no tiene versionado semántico formal todavía (PoC académica).

## [Unreleased]

### Corte operativo 12-dic-2026

- **Colecturía REAL restablecida para la demo:** Grupo 5 corrigió la asociación
  de `SA24006` y `RR24028`; desde `app1`, emisión y renovación devuelven HTTP
  200 con `solvente=true` y `rubros=[]`.
- **Sonda de integraciones corregida** (`e1434db`):
  `scripts/opslib/_sonda_cliente.py` resuelve el rol del titular desde la BD
  local y deja `SONDA_ROL` como override para identificadores externos. La
  corrección evita falsos HTTP 400 al verificar docentes y empleados; no
  modifica la aplicación ni la infraestructura desplegada.
- **Estado de defensa consolidado:** OIDC Campus, Catálogos y Colecturía están
  activos/REAL; Biblioteca e INT-06 permanecen STUB. Ver
  [`docs/ESTADO-ACTUAL.md`](docs/ESTADO-ACTUAL.md).

### Added

- **Arranque del monitor en un comando**: `ops monitor` (y botón "Panel
  monitor :8090" en el launcher, `scripts/windows/Monitor.bat`) levanta el
  panel en un contenedor efímero dentro de la red `backend` del stack —
  sin puertos publicados ni dependencias en el host.
- **Observabilidad de consumo de la API**: tabla `consumo_api` (append-only,
  migración `0002_consumo_api`) que registra cada petición HTTP con nodo,
  método, plantilla de ruta, status, duración, IP real y `request_id` — la
  escribe un middleware best-effort de la app (`CONSUMO_API_LOG=false` la
  desactiva). El monitor gana la vista "◔ Consumo" con agregados
  (`GET /api/consumo/resumen`: top IPs, top rutas, por método/nodo/status y
  serie por hora) y la tabla en el CRUD.
- **Automatización operativa** (proc. 20): `scripts/ops.py` como único punto
  de entrada (`init`, `up`, `down`, `health`, `watchdog`, `migrate`, `seed`,
  `backup`, `restore`, `test`, `smoke`, `ui`, `readiness`, `integracion`…)
  sobre el núcleo `scripts/opslib/`, compartido con el launcher y el CI.
- **Launcher**: pestañas Operación e Integración, watchdog y modo
  `--auto [--watchdog]`; `scripts/windows/Instalar-Tareas.bat` registra el
  arranque desatendido y el respaldo diario.
- **Respaldo con rotación** (`ops backup` / `restore`): `pg_dump -F c`
  verificado + `.env`, secretos y certificados, con manifiesto.
- **Integración**: readiness para `INTEGRACION_MODO=REAL` (bloquea el
  arranque si falta configuración), verificador de conformidad de contrato
  INT-01/02/03/05/06/07/08 con informe, y mock de los sistemas externos
  (`deploy/docker-compose.mock.yml`) para ensayar el corte a REAL.
- **CI** en GitHub Actions (`.github/workflows/ci.yml`).
- **Runner local de la regresión de UI** (`tests/ui/run.mjs`, Playwright).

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
- **Integración INT-02 en REAL con Biblioteca (grupo 4)**: adaptador
  `multas_biblioteca` apuntando a `https://10.77.4.10:9443/api/v1`
  (IP fija `10.77.4.10`, cert TLS emitido por nuestra CA mkcert en
  `deploy/certs/biblioteca-grupo4.*`). Credenciales `svc_*` intercambiadas
  en ambos sentidos (INT-02 consumida / INT-08 ofrecida). Verificado e2e
  con titulares sintéticos `EST-001`/`EST-002` (evidencia en
  `docs/evidencias/int02_grupo4_e2e_20261209.md`).
- **Activación por servicio de integraciones reales**: nueva variable
  `INTEGRACION_MODO_REAL` (lista separada por comas: `COLECTURIA`,
  `BIBLIOTECA`, `CATALOGOS`, `IDENTIDAD`) que fuerza REAL por integración
  aunque `INTEGRACION_MODO=STUB` — cada grupo se conecta cuando publica su
  API, sin esperar a los demás ni romper los stubs.
- **Inventario de IPs fijas de la VPN** en `docs/vpn/PLAN-IP-FIJAS-GRUPO2.md`
  §8: IPs reportadas por los grupos 1–7 (con alerta de colisión G1/G3).

### Changed

- **Estado de identidad OIDC Campus documentado y activado**: el despliegue
  INTERNET+PRUEBAS usa el IdP Campus (`10.77.1.10:8444/oidc`), con cuatro
  cuentas locales activas vinculadas por `issuer + sub` y roles
  ADMINISTRADOR, DOCENTE, ENCARGADO y ESTUDIANTE. El Keycloak local queda como
  respaldo INTRANET y no se documentan `sub`, correos ni secretos.
- **Flujo de cierre y cambio de cuenta documentado**: `POST /sesion/cierre`
  revoca la sesión Redis, limpia cookies locales y responde sin caché; como
  Campus no ofrece logout global, el siguiente inicio usa `prompt=login`.
  Los procedimientos ahora describen la recuperación ante callback fallido y
  la diferencia entre la CA Campus y la CA mkcert de la app directa.
- **INT-02 Biblioteca en INTERNET (histórico)**: la evidencia con
  `EST-001`/`EST-002` y la URL de `biblioteca.campus.dpdns.org` se conserva en
  `docs/evidencias/int02_grupo4_e2e_20261209.md`, pero Biblioteca queda en
  STUB en el corte actual hasta reconfirmar disponibilidad e identificadores.
- **INT-06 implementado en código, activación pendiente**: `POST /titulares`
  da de alta la cuenta en el IdP (`externals.crear_cuenta_identidad`) con
  rollback si falla; `inactivar` notifica `/cuentas/{sub}/inactivacion` y
  desactiva `cuenta.activa`. La integración externa permanece en STUB hasta
  cerrar el contrato y la disponibilidad del grupo 1/3.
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

- `restart: unless-stopped` en nginx, postgres y redis (proc. 17 §6).
- Plantillas `.env`: las variables vacías con comentario en la misma línea
  (`VAR=   # nota`) llegaban al contenedor con el comentario como valor
  (p. ej. `IDENTIDAD_API_URL`); el comentario pasa a la línea anterior.
- Seed: fallaba con `UniqueViolation` en `cuentas` cuando una cuenta del IdP
  apuntaba a un titular que ya recibía la cuenta genérica.
- Frontend: `api.adscripciones()` sin parámetros lanzaba `TypeError` (lista
  de facultades vacía en Titulares); `fmtHora` dependía de la zona horaria
  del equipo.
- `POST /sesion` respondía 500 `ERR_BD_NO_DISPONIBLE` si el IdP no era
  alcanzable; ahora 503 `ERR_IDENTIDAD_NO_DISPONIBLE`.
- Pruebas desactualizadas: volumetría de `cuentas` en `tests/unit`, cierre de
  sesión y ritmo de peticiones en el smoke, `/ui` solo-personal en las de UI.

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
- **Segunda pasada de revisión**: nginx aceptaba bodies de solo 1m en
  `/api/` — las fotos de hasta `FOTO_MAX_MB`=5MB recibían 413 en HTML sin
  el formato de error JSON → `client_max_body_size 6m`; uvicorn ahora corre
  con `--proxy-headers` para que el rate-limit por IP y la `ip_origen` de
  la bitácora registren la IP real del cliente (antes la IP interna de
  nginx); tests ST-17 localizan las franjas fijas del seed por firma
  (`cupo_max=1`) en vez de `hoy + 2`, que solo valía ~2 días tras sembrar;
  `VITE_FOTO_MAX_MB` parametriza el tope de foto del frontend.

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
