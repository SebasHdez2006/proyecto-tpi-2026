# Política de privacidad y tratamiento de datos personales

> Estado: **En revisión**. Versión ligera del análisis de impacto
> (DPIA/RAT del catálogo): qué datos personales trata el sistema, con qué
> finalidad, quién accede y cómo se protegen. **No es asesoría legal** —
> es la declaración interna del equipo.

## 1. Datos que trata el sistema

| Dato | Tabla | Finalidad | Base |
|---|---|---|---|
| Identificador (DUI/código institucional), nombre completo, fecha de nacimiento, teléfono, correo, dirección | `titulares` | Identificar y contactar al titular; emitir documentos | Necesidad del trámite |
| Adscripción (facultad/escuela/carrera), tipo de carta, referencia | `titulares` | Expediente institucional | Registro con carta de nuevo ingreso/contratación |
| Calidad académica, finalización, CUM, cuota mensual | `datos_academicos` | Elegibilidad de trámites y APIs a Proceso de Grado/Colecturía | Dominio académico |
| Fotografías (binario + metadatos + checksum) | `fotografias`, `fotografia_archivos` | Retrato para el carné | Requisito del documento |
| Estado de cuenta (`activa`), último acceso | `cuentas` | Acceso y auditoría | Operación |
| Historial de acciones (login, emisiones, consultas externas, config) | `bitacora_auditoria` | Trazabilidad y seguridad | Auditoría interna |
| IP de origen en registros sensibles | varias (`ip_origen`) | Investigación de incidentes | Seguridad |
| IP, user-agent, ruta, método, estado y duración de cada petición | `consumo_api` | Diagnóstico y medición de uso de API | Operación/seguridad |

## 2. Finalidades (para qué NO se usan)

- ❌ No se comparten datos personales con terceros fuera de las APIs
  institucionales autorizadas (Colecturía, Biblioteca, Proceso de Grado,
  Catálogos) y solo los campos que cada contrato exige.
- ❌ No hay publicidad, perfilado ni venta de datos.
- ❌ Los datos semilla son **sintéticos** (`seed_data_v2.py`) — ninguna
  persona real está en la base de pruebas.

## 3. Acceso por rol

| Rol | Datos personales que alcanza |
|---|---|
| Titular (ESTUDIANTE/DOCENTE/EMPLEADO) | **Solo los propios** (`titular_del_actor`, RN-25) |
| ENCARGADO | Expedientes de titulares para gestionar trámites |
| ADMINISTRADOR | Todo + bitácora y configuración del entorno |
| Servicios externos (`svc_*`) | Solo los endpoints ofrecidos (`ofrecidas.py`) con su service key |

## 4. Protección aplicada

- **En tránsito**: TLS 1.2/1.3 extremo a extremo (VPN + HTTPS); cookies
  `HttpOnly`/`SameSite=Strict`.
- **En reposo**: volumen Docker de Postgres en el equipo del grupo;
  credenciales con hash Argon2id (`clientes_servicio`); QR del carné
  firmado HMAC.
- **Integridad**: bitácora append-only por trigger; checksum SHA-256 de
  fotos; `creado_por`/`ip_origen` en registros sensibles.
- **Minimización**: `PATCH /mi-expediente` solo permite campos de
  contacto; los institucionales/académicos los edita el staff.
- **Caché local de la PWA (pendiente de corregir)**: Workbox guarda por URL
  las respuestas GET de `/api/*` durante hasta 5 minutos, incluidas rutas
  autenticadas; no se particiona por usuario ni se borra al cerrar sesión.
  Hasta que se limite o purgue por sesión, no usar datos personales reales
  ni cuentas de varias personas en un mismo perfil de navegador.

## 5. Retención y eliminación

| Dato | Retención | Eliminación |
|---|---|---|
| Trámites emitidos (carnés, cartas) | Permanente (son documentos) | No se borran; el carné pasa a `ANULADO`/`SUSTITUIDO` |
| Fotos | Mientras el titular esté activo o tenga trámites | `DELETE /fotografias/{id}` si no está vinculada a carné |
| Cuentas | Mientras la persona esté registrada | Baja lógica (`activa=false`), no borrado físico |
| Bitácora | Permanente | Append-only por diseño (trigger) |
| Respaldos | Ver `respaldos.md` | Se purgan con la política de retención de backups |
| Consumo de API (`consumo_api`) | Sin plazo automático configurado | No existe purga programada; requiere definir y aplicar una retención |

## 6. Derechos del titular (canal interno)

Como proyecto académico no hay canal formal de derechos ARCO, pero el
diseño ya los soporta parcialmente: el titular consulta/edita su propio
contacto (`mi-expediente`), y la inactivación conserva el historial sin
borrar la persona. Solicitudes de mayor alcance → coordinar con el
docente responsable del curso.
