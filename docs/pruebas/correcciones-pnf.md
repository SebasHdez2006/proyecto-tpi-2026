\# Registro de correcciones y validación técnica — PNF



**Estado:** En revisión

**Fecha:** 9 de diciembre de 2026

**Proyecto:** TPI115 — Grupo 2

**Entorno:** Desarrollo local, Docker Compose, integraciones STUB.



\## 1. Objetivo



Registrar los defectos identificados durante la instalación, ejecución y validación de los protocolos no funcionales PNF-01, PNF-02 y PNF-06, junto con sus correcciones y las pruebas de regresión realizadas.



\## 2. Registro de defectos



\### DEF-03 — Excepción secundaria en el monitor



\- **Severidad:** Media.

\- **Componente:** `scripts/opslib/monitor.py`.

\- **Resultado esperado:** Informar correctamente los errores de Docker.

\- **Resultado observado:** Excepción `AttributeError` al intentar ejecutar `decode()` sobre un objeto `str`.

\- **Causa raíz:** Tratamiento incorrecto de los tipos devueltos por `core.capture()`.

\- **Corrección:** Diferenciar el tratamiento de la salida estándar en bytes y la salida de error en texto.

\- **Validación:** Compilación correcta y funcionamiento del monitor.

\- **Estado:** Corregido.



\### DEF-04 — Referencia de imagen no utilizable por el monitor



\- **Severidad:** Media.

\- **Componente:** `scripts/opslib/monitor.py`.

\- **Resultado esperado:** Iniciar el monitor reutilizando la imagen del backend.

\- **Resultado observado:** Docker no pudo utilizar la referencia de imagen obtenida mediante el mecanismo original.

\- **Causa identificada:** La referencia obtenida no correspondía a una imagen utilizable por Docker en el entorno evaluado. No se determinó el origen exacto de la discrepancia.

\- **Corrección:** Obtener dinámicamente la referencia de imagen del contenedor de `app1` y verificar su existencia local.

\- **Validación:** Arranque del monitor en el entorno local.

\- **Estado:** Corregido en el entorno evaluado.



\### DEF-05 — Sobreasignación de cupos concurrentes



\- **Severidad:** Alta.

\- **Componente:** `backend/app/api/v1/routers/titulares.py`.

\- **Protocolo:** PNF-01.

\- **Resultado esperado:** Tres reservas exitosas para una franja con tres cupos disponibles.

\- **Resultado observado:** Ocho reservas exitosas. PostgreSQL registró diez citas confirmadas para una franja con capacidad máxima de cinco.

\- **Causa raíz:** Condición de carrera entre la lectura, comprobación y actualización del contador de cupos.

\- **Corrección:** Bloqueo de filas mediante `with\_for\_update()` en las operaciones de reserva y cancelación.

\- **Validación:** En el cuarto intento se obtuvieron tres respuestas HTTP 201, 27 respuestas HTTP 409 por falta de cupo y ninguna respuesta inesperada. PostgreSQL confirmó cinco citas para cinco cupos.

\- **Estado:** Corregido para el escenario de concurrencia evaluado.



\### DEF-06 — Bloqueo de nodos durante la concurrencia



\- **Severidad:** Alta.

\- **Componente:** `backend/app/api/v1/routers/titulares.py`.

\- **Protocolo:** PNF-01.

\- **Resultado esperado:** Procesamiento concurrente sin pérdida de disponibilidad.

\- **Resultado observado:** Tras introducir los bloqueos de filas, las solicitudes agotaron sus tiempos de espera y el endpoint de salud dejó de responder.

\- **Diagnóstico:** PostgreSQL mostró una cadena de transacciones esperando bloqueos, incluyendo una sesión en estado `idle in transaction`.

\- **Causa probable:** Ejecución de operaciones síncronas y bloqueantes de SQLAlchemy dentro de endpoints declarados como asíncronos.

\- **Corrección:** Declarar las operaciones de reserva y cancelación como funciones síncronas, permitiendo su ejecución mediante el grupo de hilos de FastAPI, y conservar los bloqueos de filas.

\- **Validación:** Cuarto intento de PNF-01 satisfactorio, con 5395 iteraciones completadas, ninguna interrumpida y p95 de lecturas de 33 ms.

\- **Estado:** Corregido para el escenario evaluado.



\### DEF-07 — Exposición de credenciales en registros



\- **Severidad:** Alta.

\- **Componente:** `scripts/opslib/stack.py`.

\- **Resultado esperado:** Ocultar las credenciales sensibles en los registros de ejecución.

\- **Resultado observado:** El registro de ST-05 mostró una variable de autenticación sin enmascarar.

\- **Causa raíz:** El mecanismo original solo enmascaraba contraseñas presentes en URLs.

\- **Corrección:** Extender `\_sin\_claves()` para ocultar también asignaciones de variables sensibles identificadas por `core.SECRET\_KEYS`.

\- **Validación:** Prueba con credenciales ficticias y ejecución de la cadena oficial de regresión.

\- **Estado:** Corregido para los formatos evaluados.



\## 3. Incidentes de instalación y portabilidad



| Incidente | Descripción | Solución |

|---|---|---|

| DEF-01 | Finales de línea CRLF incompatibles con scripts Bash ejecutados en Linux. | Normalización a LF y configuración de `.gitattributes`. |

| DEF-02 | Permisos insuficientes sobre archivos del proyecto en Windows. | Corrección de permisos locales y ubicación del repositorio. |



También se resolvió un incidente de Docker Desktop relacionado con referencias persistentes a directorios compartidos de una ubicación anterior del repositorio.



\## 4. Ajustes a los instrumentos de prueba



\- Corrección del índice utilizado para asignar sesiones a los usuarios virtuales de k6.

\- Incorporación de umbrales específicos para el escenario de carrera por cupos.

\- Corrección del veredicto de latencia para utilizar la métrica de lecturas.

\- Incorporación de `pnf02\_caida\_abrupta.sh` para evaluar la interrupción abrupta de PostgreSQL mediante SIGKILL, complementando el script original de parada controlada.



\## 5. Resultados de los protocolos no funcionales



\### PNF-01 — Concurrencia



| Intento | Resultado | Observación |

|---|---|---|

| 01 | No cumple | Ocho reservas exitosas para tres cupos disponibles. |

| 02 | No concluyente | Solicitudes rechazadas por problemas de autenticación. |

| 03 | No cumple | Bloqueo de transacciones y agotamiento de tiempos de espera. |

| 04 | Cumple | Tres reservas exitosas, 27 rechazos por falta de cupo y capacidad respetada. |



Indicadores del cuarto intento:



| Indicador | Resultado |

|---|---:|

| Solicitudes en la carrera inicial | 30 |

| HTTP 201 en la carrera inicial | 3 |

| HTTP 409 por falta de cupo en la carrera inicial | 27 |

| Respuestas inesperadas en la carrera inicial | 0 |

| Iteraciones completadas | 5395 |

| Iteraciones interrumpidas | 0 |

| Lecturas HTTP 2xx | 3384 |

| p95 de la métrica de lecturas | 33 ms |

| p95 HTTP general | 36,26 ms |

| Citas confirmadas finales en la franja 68 | 5 |

| Capacidad máxima de la franja 68 | 5 |

| Reservas exitosas no persistidas | 0 |



\### PNF-02 — Tolerancia a fallos



| Indicador | Resultado |

|---|---|

| Prueba de parada controlada | 11/11 comprobaciones |

| Prueba de caída abrupta | 22/22 comprobaciones |

| Respuestas durante la indisponibilidad | HTTP 503 |

| Código de error | `ERR\_BD\_NO\_DISPONIBLE` |

| Patrones de trazas internas en las respuestas examinadas | No detectados |

| Recuperación desde la orden de arranque | 7 segundos |

| Sesión conservada | Sí |

| Contacto modificado por la solicitud rechazada | No |



\### PNF-06 — Revocación distribuida



| Indicador | Resultado |

|---|---|

| Comprobaciones aprobadas | 25/25 |

| Nodos observados | `app1`, `app2`, `app3` |

| Solicitudes posteriores al cierre de sesión | 6 |

| Respuestas HTTP 401 con `ERR\_TOKEN\_REVOCADO` | 6 |

| Control de acceso por roles | Correcto |

| Validación de credenciales de servicio | Correcta |

| Cabeceras de seguridad evaluadas | Correctas |

| Limitación de solicitudes evaluada | Correcta |



Los registros de los nodos complementaron la evidencia de revocación distribuida.



\## 6. Pruebas de regresión



| Suite | Resultado |

|---|---|

| ST-05 — Citas | 13/13 |

| Build del frontend | Correcto |

| Vitest | 21/21 |

| Contraste WCAG 2.x | Todos los pares aprobados |

| API | 11/11 |

| Unitarias | 119/119 |

| Smoke E2E | 51/51 |

| Cadena oficial `ops.py test` | Código de salida 0 |



Una ejecución previa de las pruebas unitarias presentó un fallo de volumetría debido a datos posteriores a la siembra. Tras preparar nuevamente la semilla, las 119 pruebas fueron aprobadas.



\## 7. Limitaciones y trabajo futuro



\- Los resultados corresponden al entorno local de pruebas con integraciones STUB.

\- No se evaluó la concurrencia de cancelaciones ni la reserva simultánea por una misma cuenta como escenarios independientes.

\- La métrica de latencia de lecturas de k6 incluye solicitudes que no necesariamente finalizaron con HTTP 2xx.

\- PNF-02 evaluó la caída de PostgreSQL, no la caída de Redis ni la pérdida de un nodo durante una prueba de carga.

\- No se verificó el proveedor OIDC real.

\- No se ejecutaron las suites adicionales de interfaz mediante Playwright.

\- Las pruebas de API reportaron tres advertencias de obsolescencia relacionadas con AnyIO, Starlette y FastAPI.

\- El enmascaramiento de credenciales no garantiza la eliminación de todos los formatos posibles de información sensible.



\## 8. Conclusión



Las correcciones permitieron superar los escenarios evaluados de los tres protocolos no funcionales y la cadena oficial de regresión del proyecto.



Se comprobó la conservación de la capacidad de las franjas de atención ante solicitudes concurrentes, la recuperación controlada tras la caída abrupta de PostgreSQL y la revocación de sesiones en los tres nodos del sistema distribuido.



Los resultados respaldan las correcciones realizadas dentro del alcance de las pruebas ejecutadas.
