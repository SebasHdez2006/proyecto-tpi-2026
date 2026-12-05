# Documentación del proyecto

> Índice de toda la documentación técnica del Sistema Universitario de
> Registro de Personas (Carné Institucional UES).
> Convenciones y simbología: [`convenciones.md`](convenciones.md).

## Documentos principales

| Documento | Contenido |
|---|---|
| [`tecnologias.md`](tecnologias.md) | **El stack completo explicado**: qué es cada tecnología, cómo se comporta, para qué se usa y dónde vive en el código. Punto de partida recomendado. |
| [`arquitectura.md`](arquitectura.md) | Arquitectura **tal como está construida**: flujo de una petición de punta a punta, sesiones, balanceo, PWA offline y topología de despliegue. |
| [`base-de-datos.md`](base-de-datos.md) | Modelo de datos: las 11 tablas, relaciones, restricciones que implementan las RN y datos semilla. |
| [`api.md`](api.md) | Referencia de la API REST `/api/v1`: endpoints, autenticación, roles y catálogo de errores. |
| [`integraciones.md`](integraciones.md) | Sistemas externos: modos STUB/REAL, `stubs_map.json`, credenciales de servicio e identidad OIDC. |
| [`seguridad.md`](seguridad.md) | Autenticación, autorización por roles, sesiones en Redis, cookies, rate limiting, cabeceras y secretos. |
| [`pruebas.md`](pruebas.md) | Documentación de pruebas: suites unitarias de capa de datos, humo E2E, carga k6, UI (contraste/axe) y prueba entre grupos por VPN. |
| [`pruebas/`](pruebas/) | **Manuales de pruebas por rol**: devs (cómo correr/escribir tests), QA (plan de ejecución y bugs) y testers (casos manuales paso a paso). |
| [`manual-usuario.md`](manual-usuario.md) | Manual de usuario: login, expediente, foto, citas, carné y carta por rol. |
| [`manual-despliegue.md`](manual-despliegue.md) | Manual de despliegue y operación: compose, variables de entorno, puertos, VPN, actualizaciones y troubleshooting. |
| [`diseno-ui.md`](diseno-ui.md) | Sistema de diseño implementado: tokens, temas, componentes, estructura de vistas, errores/offline y verificación. |
| [`plan-rediseno-ui-ux.md`](plan-rediseno-ui-ux.md) | Plan de rediseño UI/UX por fases (documento de trabajo del que salió `diseno-ui.md`). |

## Procedimientos (runbooks paso a paso)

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

## Por etapa del curso

| Carpeta | Contenido |
|---|---|
| [`fase0/`](fase0/) | Diseño de referencia: selección tecnológica, herramientas, arquitectura objetivo y reporte de la PoC. |
| [`etapas/`](etapas/) | Informes por etapa del curso (requisitos, análisis, diseño, pruebas, instalación). |
| [`vpn/`](vpn/) | Documentos del entorno VPN SoftEther de la UES y del ecosistema `campus.dpdns.org`, más el registro del despliegue realizado. |

## Lectura sugerida

1. **Primera vez en el proyecto**: `tecnologias.md` → `arquitectura.md` → `manual-usuario.md`.
2. **Para probar o defender**: `pruebas.md` → `api.md` → `seguridad.md`.
3. **Para desplegar, operar o defender**: `manual-despliegue.md` →
   `procedimientos/` (runbooks por caso) → `vpn/DESPLIEGUE-VPN.md`.
4. **¿Qué hago si…?**: `procedimientos/README.md` tiene el índice por
   situación.
