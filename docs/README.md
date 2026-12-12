# Documentación del proyecto

> Índice de toda la documentación del Sistema Universitario de Registro de
> Personas (Carné Institucional UES).
> Convenciones y simbología: [`convenciones.md`](convenciones.md).

> **Fuente de estado vigente (12-dic-2026):** consulta primero
> [`ESTADO-ACTUAL.md`](ESTADO-ACTUAL.md). Los documentos fechados de
> evidencias y los entregables del curso conservan el contexto histórico, pero
> no sustituyen el corte operativo.

## Organización

| Carpeta | Contenido |
|---|---|
| [`tecnico/`](tecnico/) | Documentación técnica de referencia del sistema construido |
| [`manuales/`](manuales/) | Manuales de uso y operación (usuario, conexiones, despliegue, riesgos, demo, FAQ) |
| [`procedimientos/`](procedimientos/README.md) | Runbooks paso a paso por caso operativo |
| [`pruebas/`](pruebas/README.md) | Manuales de pruebas por rol (devs, QA, testers) |
| [`vpn/`](vpn/) | Entorno VPN SoftEther UES y ecosistema `campus.dpdns.org` |
| [`curso/`](curso/) | Entregables históricos del curso: `fase0/` (diseño de referencia) y `etapas/` (informes por etapa) |
| [`diagrams/`](diagrams/README.md) | Diagramas del sistema tal como está construido (Mermaid/UML) |
| [`politicas/`](politicas/README.md) | Políticas ligeras: privacidad de datos, credenciales, respaldos |
| [`img/`](img/) | Capturas de pantalla usadas por los manuales |
| [`anexos/`](anexos/) | Anexos del docente: catálogo UES oficial (xlsx) y su derivado JSON para INT-07 |

| [`ESTADO-ACTUAL.md`](ESTADO-ACTUAL.md) | Estado consolidado para operación y defensa: URL, modos, integraciones, últimas pruebas y cambios recientes |

## tecnico/ — referencia del sistema

| Documento | Contenido |
|---|---|
| [`tecnologias.md`](tecnico/tecnologias.md) | **El stack completo explicado**: qué es cada tecnología, cómo se comporta, para qué se usa y dónde vive en el código. Punto de partida recomendado. |
| [`arquitectura.md`](tecnico/arquitectura.md) | Arquitectura **tal como está construida**: flujo de una petición de punta a punta, sesiones, balanceo, PWA offline y topología de despliegue. |
| [`base-de-datos.md`](tecnico/base-de-datos.md) | Modelo de datos: las 12 tablas, relaciones, restricciones que implementan las RN y datos semilla. |
| [`api.md`](tecnico/api.md) | Referencia de la API REST `/api/v1`: endpoints, autenticación, roles y catálogo de errores. |
| [`integraciones.md`](tecnico/integraciones.md) | Sistemas externos: modos STUB/REAL, `stubs_map.json`, credenciales de servicio e identidad OIDC. |
| [`seguridad.md`](tecnico/seguridad.md) | Autenticación, autorización por roles, sesiones en Redis, cookies, rate limiting, cabeceras y secretos. |
| [`pruebas.md`](tecnico/pruebas.md) | Documentación de pruebas: suites unitarias de capa de datos, humo E2E, carga k6, UI (contraste/axe) y prueba entre grupos por VPN. |
| [`diseno-ui.md`](tecnico/diseno-ui.md) | Sistema de diseño implementado: tokens, temas, componentes, estructura de vistas, errores/offline y verificación. |
| [`plan-rediseno-ui-ux.md`](tecnico/plan-rediseno-ui-ux.md) | Plan de rediseño UI/UX por fases (documento de trabajo del que salió `diseno-ui.md`). |
| [`variables-entorno.md`](tecnico/variables-entorno.md) | Catálogo completo de variables de entorno y secretos por archivo/componente (sin valores). |
| [`inventario.md`](tecnico/inventario.md) | Inventario de activos (CMDB-lite): componentes, versiones, puertos, volúmenes, URLs y dependencias externas. |
| [`modelo-amenazas.md`](tecnico/modelo-amenazas.md) | Threat model STRIDE ligero: activos críticos, amenazas por componente y riesgos residuales aceptados. |
| [`infraestructura-red.md`](tecnico/infraestructura-red.md) | Infraestructura y red: VPN SoftEther, subredes, matriz de puertos/firewall, DNS y escenarios de cambio. |
| [`observabilidad.md`](tecnico/observabilidad.md) | Señales disponibles (health, logs, bitácora, k6), qué vigilar y qué no hay (sin APM). |
| [`licencias.md`](tecnico/licencias.md) | SBOM de dependencias directas (backend, frontend, imágenes Docker) con sus licencias. |
| [`adr/`](tecnico/adr/README.md) | Registros de decisiones de arquitectura (ADR-0001 a 0008): contexto, decisión, alternativas y consecuencias. |

## manuales/ — uso y operación

| Documento | Contenido |
|---|---|
| [`usuario.md`](manuales/usuario.md) | Manual de usuario: login, expediente, foto, citas, carné y carta por rol. |
| [`conexiones.md`](manuales/conexiones.md) | Conexiones paso a paso: VPN SoftEther → app (PC y teléfono), localhost del servidor, APIs de servicio y el camino a internet. |
| [`despliegue.md`](manuales/despliegue.md) | Manual de despliegue y operación: compose, variables de entorno, puertos, VPN, actualizaciones y troubleshooting. |
| [`riesgos.md`](manuales/riesgos.md) | Manual de riesgos: qué puede fallar (servidor apagado, VPN caída, dominio/DNS, IdP, TLS…) y cómo prevenirlo y mitigarlo. |
| [`faq.md`](manuales/faq.md) | Preguntas frecuentes consolidadas: acceso, uso de la app, trámites y operación. |
| [`integracion-sistemas-externos.md`](manuales/integracion-sistemas-externos.md) | Manual de integración con los sistemas de los demás grupos: contratos INT-01 a INT-09, checklist de conexión STUB→REAL y verificación. |
| [`api-keys-servicio.md`](manuales/api-keys-servicio.md) | Crear, entregar, rotar y revocar las credenciales `svc_*` de `clientes_servicio` (seed, monitor CRUD, SQL). |
| [`apis-ofrecidas.md`](manuales/apis-ofrecidas.md) | Entregable para los grupos consumidores: URL base, auth `Bearer svc_*`, contratos INT-03/05/08 y datos de prueba. |
| [`demo/`](manuales/demo/) | Secuencias de demostración: guion de defensa, recorridos por rol con cuentas OIDC y plan B. |

## procedimientos/ — runbooks por caso

> [`procedimientos/`](procedimientos/README.md) — manuales independientes por
> caso: qué hacer cuando el docente entregue los datos, plan B sin docente,
> cómo modificar la app o la red, entornos intranet/internet, emergencias,
> defensa, nuevo integrante, respaldo, actualización e imágenes Docker.

| Procedimiento | Caso |
|---|---|
| [`01-integracion-docente.md`](procedimientos/01-integracion-docente.md) | El docente entregó dominio/cert/OIDC — activarlos |
| [`02-plan-b-sin-docente.md`](procedimientos/02-plan-b-sin-docente.md) | El docente no respondió — opciones escalonadas |
| [`03-modificar-la-app.md`](procedimientos/03-modificar-la-app.md) | Cambiar frontend/backend/BD |
| [`04-modificar-la-red.md`](procedimientos/04-modificar-la-red.md) | VPN, DNS, puertos, firewall, IP |
| [`05-entornos-intranet-internet.md`](procedimientos/05-entornos-intranet-internet.md) | Diferencias y cambio de modo |
| [`06-emergencias.md`](procedimientos/06-emergencias.md) | Troubleshooting / árbol de decisión |
| [`07-defensa.md`](procedimientos/07-defensa.md) | Guion de demo en vivo |
| [`08-nuevo-integrante.md`](procedimientos/08-nuevo-integrante.md) | Alta de un compañero |
| [`09-respaldo-y-restauracion.md`](procedimientos/09-respaldo-y-restauracion.md) | Backup/restore de datos |
| [`10-actualizacion.md`](procedimientos/10-actualizacion.md) | Llevar cambios al servidor |
| [`11-imagenes-docker.md`](procedimientos/11-imagenes-docker.md) | Imágenes Docker: rebuild selectivo, tags de rollback, limpieza |
| [`12-acceso-app.md`](procedimientos/12-acceso-app.md) | Todas las vías de acceso: VPN, localhost, dev, PWA, internet futuro |
| [`13-checklist-credenciales-docente.md`](procedimientos/13-checklist-credenciales-docente.md) | Checklist ejecutable post-credenciales del docente |
| [`14-devops-git.md`](procedimientos/14-devops-git.md) | Commits, push, pull, deshacer cambios en git |
| [`15-devops-entorno-desarrollo.md`](procedimientos/15-devops-entorno-desarrollo.md) | Montar el entorno desde un clone limpio |
| [`16-monitor-crud.md`](procedimientos/16-monitor-crud.md) | Monitor CRUD: crear/editar/borrar cuentas y objetos |
| [`17-arranque-y-apagado.md`](procedimientos/17-arranque-y-apagado.md) | Encendido del PC, apagado y cambio de IP (+ launcher) |
| [`18-postmortem.md`](procedimientos/18-postmortem.md) | Post-mortem blameless: plantilla para analizar incidentes |
| [`19-liberacion.md`](procedimientos/19-liberacion.md) | Liberación de versión: checklist go/no-go + notas de versión + rollback |
| [`20-automatizacion-operativa.md`](procedimientos/20-automatizacion-operativa.md) | Automatización: `scripts/ops.py`, pestañas del launcher, respaldo con rotación, readiness/conformidad de integración, tareas programadas, CI |

## politicas/ — reglas internas ligeras

| Documento | Contenido |
|---|---|
| [`politicas/README.md`](politicas/README.md) | Marco y clasificación de la información (Restringida → Pública) |
| [`politicas/privacidad-datos.md`](politicas/privacidad-datos.md) | Tratamiento de datos personales: qué se guarda, quién accede, retención |
| [`politicas/credenciales-secretos.md`](politicas/credenciales-secretos.md) | Manejo de contraseñas, tokens y secretos (rotación, filtrados) |
| [`politicas/respaldos.md`](politicas/respaldos.md) | Qué se respalda, frecuencia, retención, RTO/RPO orientativos |

## Por etapa del curso

| Carpeta | Contenido |
|---|---|
| [`curso/fase0/`](curso/fase0/) | Diseño de referencia: selección tecnológica, herramientas, arquitectura objetivo y reporte de la PoC. |
| [`curso/etapas/`](curso/etapas/) | Informes por etapa del curso (requisitos, análisis, diseño, pruebas, instalación). |
| [`vpn/`](vpn/) | Documentos del entorno VPN SoftEther de la UES y del ecosistema `campus.dpdns.org`, más el registro del despliegue realizado y el plan de IPs fijas del grupo. |

## Lectura sugerida

> **Qué documento manda para el estado actual:** usa `tecnico/`,
> `manuales/` y `procedimientos/` para operar el código desplegado. Los
> documentos de `curso/fase0/` y `curso/etapas/` conservan el diseño y los
> informes entregados en su momento; sus URLs, rangos de red y decisiones
> pueden describir estados anteriores y no sustituyen las guías actuales.

1. **Primera vez en el proyecto**: `tecnico/tecnologias.md` → `tecnico/arquitectura.md` → `manuales/usuario.md`.
2. **Para probar o defender**: `tecnico/pruebas.md` → `tecnico/api.md` → `tecnico/seguridad.md` → `manuales/demo/`.
3. **Para desplegar, operar o defender**: `manuales/despliegue.md` →
   `manuales/riesgos.md` → `procedimientos/` (runbooks por caso) → `vpn/DESPLIEGUE-VPN.md`.
4. **¿Qué hago si…?**: `procedimientos/README.md` tiene el índice por
   situación y `manuales/riesgos.md` el de riesgos con mitigaciones.
