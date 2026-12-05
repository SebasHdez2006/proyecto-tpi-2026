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
| [`pruebas.md`](pruebas.md) | Documentación de pruebas: suites unitarias de capa de datos, humo E2E, carga k6 y prueba entre grupos por VPN. |
| [`manual-usuario.md`](manual-usuario.md) | Manual de usuario: login, expediente, foto, citas, carné y carta por rol. |
| [`manual-despliegue.md`](manual-despliegue.md) | Manual de despliegue y operación: compose, variables de entorno, puertos, VPN, actualizaciones y troubleshooting. |

## Por etapa del curso

| Carpeta | Contenido |
|---|---|
| [`fase0/`](fase0/) | Diseño de referencia: selección tecnológica, herramientas, arquitectura objetivo y reporte de la PoC. |
| [`etapas/`](etapas/) | Informes por etapa del curso (requisitos, análisis, diseño, pruebas, instalación). |
| [`vpn/`](vpn/) | Documentos del entorno VPN SoftEther de la UES y del ecosistema `campus.dpdns.org`, más el registro del despliegue realizado. |

## Lectura sugerida

1. **Primera vez en el proyecto**: `tecnologias.md` → `arquitectura.md` → `manual-usuario.md`.
2. **Para probar o defender**: `pruebas.md` → `api.md` → `seguridad.md`.
3. **Para desplegar o mantener**: `manual-despliegue.md` → `integraciones.md` → `vpn/DESPLIEGUE-VPN.md`.
