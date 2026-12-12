# API REST — referencia

> Estado: **Aprobado**. Documenta la API **implementada** bajo `/api/v1`.
> OpenAPI interactivo siempre disponible en `https://<host>/api/docs`
> (Swagger UI) y el contrato crudo en `/api/openapi.json`.

## 1. Convenciones

| Aspecto | Convención |
|---|---|
| Base URL | `https://<host>/api/v1` (detrás de nginx; en dev `http://localhost:8000/api/v1`) |
| Formato | JSON en ambos sentidos; fotos/cartas con `multipart/form-data` |
| Auth usuario | Cookie `carne_sesion` (HttpOnly) **o** `Authorization: Bearer <jwt>` |
| Auth servicio | `Authorization: Bearer <api_key>` (los `svc_...`) |
| Errores | `{error_code, mensaje, detalle, request_id, fecha}` — catálogo abajo |
| Trazabilidad | `X-Request-ID` en request y response |
| Idempotencia | `POST /carnes` y `POST /cartas-egresado` aceptan `idempotency_key` |

### Roles

| Rol | Puede |
|---|---|
| `ESTUDIANTE`, `DOCENTE`, `EMPLEADO` | Lo suyo: expediente, foto, citas, ver su carné/carta |
| `ENCARGADO` (staff) | Todo lo anterior **+** gestionar titulares, fotos, emitir carné/carta, ver elegibilidad |
| `ADMINISTRADOR` | Todo lo anterior **+** `/entorno` y `/bitacora` |

Superficie de la API agrupada por nivel de autenticación:

```mermaid
flowchart TB
    subgraph publico["Público — sin autenticación"]
        P1["GET /health · /info · /salud"]
        P2["POST /sesion · /sesion/renovar · /sesion/cierre"]
    end
    subgraph usuario["Usuario — cookie carne_sesion / Bearer JWT"]
        U1["/sesion/actual · /mi-expediente"]
        U2["/titulares (propio) · /citas · /catalogos · /mi-solvencia"]
        U3["/fotografias · /carnes · /cartas-egresado (lectura)"]
        U4["GET /carnes/{codigo}/verificacion — cookie o Bearer svc_BIBLIOTECA"]
    end
    subgraph staff["Staff — rol ENCARGADO / ADMINISTRADOR"]
        S1["/titulares gestión · /elegibilidad · /datos-academicos"]
        S2["/fotografias confirmar · /fotografias/pendientes"]
        S3["POST /carnes · POST /cartas-egresado"]
    end
    subgraph servicio["Servicio — Bearer svc_…"]
        V1["/estudiantes/{id}/cuota-mensual"]
        V2["/estudiantes/{id}/datos-academicos"]
        V3["/carnes/{codigo}/vigencia"]
    end
    subgraph admin["Admin — rol ADMINISTRADOR"]
        A1["/entorno · /bitacora"]
    end
```

| Router | Endpoints |
|---|---|
| `sesion.py` | `/sesion*` (todos los niveles de auth de sesión) |
| `titulares.py` | `/titulares*`, `/mi-expediente*`, `/citas*`, `/catalogos/*` |
| `documentos.py` | `/fotografias*`, `/carnes*`, `/cartas-egresado*` |
| `admin.py` | `/entorno`, `/bitacora` |
| `ofrecidas.py` | `/estudiantes/*`, `/carnes/{codigo}/vigencia` (solo servicio) |

## 2. Endpoints públicos (sin auth)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Salud del sistema: `{"status":"ok","checks":{"redis","database"}}` — 503 si algo falla |
| GET | `/info` | Info del nodo: `node_id`, versión, timestamp — **rota app1/2/3** (para probar balanceo) |
| GET | `/salud` | Ping a la BD (`{"estado":"OK"}`) — versión ligera de health |
| POST | `/sesion` | Crear sesión (canje del código OIDC → cookies) |
| POST | `/sesion/renovar` | Renovar access token: con IdP real canjea `grant_type=refresh_token` en el IdP y rota jti; en STUB firma un token de desarrollo |
| POST | `/sesion/cierre` | Cerrar sesión (revoca jti, borra cookies, devuelve `idp_logout_url` para el logout del IdP) |
| GET | `/carnes/{codigo}/verificacion` | Verificar carné por código — **requiere sesión o Bearer de Biblioteca**; no es anónimo |

## 3. Sesión (`sesion.py`)

| Método | Ruta | Auth | Body / Respuesta |
|---|---|---|---|
| POST | `/sesion` | — | `{code, code_verifier, redirect_uri?}` → 201 `{rol, expira_en}` + cookies `carne_sesion`/`carne_rt` |
| GET | `/sesion/actual` | usuario | `{sub, rol, titular_id, cuenta_activa}` |
| POST | `/sesion/renovar` | cookie sesión | `{access_token, expira_en}` — rota jti en Redis (con IdP real el access token viene del canje del refresh token) |
| POST | `/sesion/cierre` | cookie sesión | `{idp_logout_url}` — revoca sesión, borra cookies y devuelve la URL de logout OIDC (el frontend navega ahí) |
| GET | `/salud` | — | `{"estado":"OK"}` (SELECT 1 a la BD) |

> En modo STUB el `code` es el identificador (`estudiante_test`, `ST24001`…)
> y `code_verifier` puede ser cualquier cadena.

## 4. Titulares y expediente (`titulares.py`)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/titulares` | **staff** | Registrar nuevo titular → 201. Valida `tipo`↔`tipo_carta` (RN-03) y adscripción (RN-24/INT-07); da de alta la cuenta en el IdP (INT-06) con rollback si falla |
| GET | `/titulares` | **staff** | Listar/buscar titulares (`?q=`, `?estado=`, `?pagina=`, `?tamano=`) |
| GET | `/titulares/{tid}` | usuario | Ver un titular |
| PATCH | `/titulares/{tid}` | usuario* | Editar campos editables según rol (`ERR_CAMPO_BLOQUEADO` si no) |
| POST | `/titulares/{tid}/inactivacion` | **staff** | Baja lógica del titular |
| GET | `/catalogos/adscripciones` | usuario | Catálogo INT-07 en cascada: sin filtros → facultades; `?facultad=` → escuelas (o vacío si el catálogo es de 2 niveles); `?escuela=` o `?facultad=&carreras=true` → carreras |
| GET | `/titulares/{tid}/elegibilidad` | **staff** | Elegibilidad para carné/carta: solvencia Colecturía + multas Biblioteca + datos completos |
| PUT | `/titulares/{tid}/datos-academicos` | **staff** | Actualizar calidad/CUM/carrera_finalizada/cuota |
| GET | `/mi-expediente` | usuario | El expediente del propio titular (RN-25) |
| PATCH | `/mi-expediente/contacto` | usuario | Actualizar solo datos de contacto propios |
| GET | `/mi-solvencia` | usuario | Consulta de solvencia propia en Colecturía y multas en Biblioteca; devuelve `{solvencia, multas}` y reporta `disponible:false` si un servicio no responde |

\* el alcance (propio vs. ajeno) lo resuelve `titular_del_actor` — un
estudiante solo toca su expediente; staff puede tocar cualquiera.

## 5. Citas (`titulares.py`)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/citas/franjas` | usuario | Franjas disponibles por fecha (`?fecha=`) con cupo restante |
| POST | `/citas` | usuario | Reservar cita → 201 `{comprobante}` · 409 `ERR_CITA_DUPLICADA`/`ERR_SIN_CUPO` · 422 franja pasada/inactiva. Las citas `CONFIRMADA` de franjas ya pasadas pasan a `NO_ASISTIO` al reservar (libera el índice único) |
| GET | `/citas` | usuario | Mis citas |
| DELETE | `/citas/{cid}` | usuario | Cancelar mi cita (libera cupo) |

## 6. Fotografías (`documentos.py`)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/titulares/{tid}/fotografias` | usuario | Historial de fotos del titular |
| POST | `/titulares/{tid}/fotografias` | usuario | Subir foto (`multipart`) → 201 · 422 formato inválido |
| GET | `/fotografias/{fid}/contenido` | usuario | Descargar la imagen binaria |
| PUT | `/fotografias/{fid}` | usuario | Reemplazar archivo de una foto propia |
| POST | `/fotografias/{fid}/confirmacion` | **staff** | Confirmar presencialmente (`{presente:true}`) — requisito para carné/carta |
| DELETE | `/fotografias/{fid}` | usuario | Eliminar foto no vinculada a **ningún** carné (`ON DELETE RESTRICT` aplica a EMITIDO/SUSTITUIDO/ANULADO) |
| GET | `/fotografias/pendientes` | **staff** | Cola de fotos por confirmar |

## 7. Carnés (`documentos.py`)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/carnes` | **staff** | Emitir carné `{titular_id, fotografia_id, tipo_tramite, idempotency_key?}` → 201 · 409 `ERR_CARNE_YA_EMITIDO` · 422 solvencias/foto |
| GET | `/carnes/{codigo}` | usuario | Datos del carné por código |
| GET | `/carnes/{codigo}/imprimible` | **staff** | Vista imprimible del carné |
| GET | `/carnes/{codigo}/verificacion` | **usuario o servicio Biblioteca** | `{codigo, estado, vigente, fecha_emision, fecha_vencimiento, datos_qr}` — `vigente` exige EMITIDO + no vencido (RN-16) |
| GET | `/titulares/{tid}/carne` | usuario | El carné vigente del titular |

El `datos_qr` del carné lleva payload firmado con `CARNE_QR_HMAC_SECRET` → la
verificación autenticada detecta adulteraciones.

## 8. Cartas de egresado (`documentos.py`)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/cartas-egresado` | **staff** | Emitir carta `{titular_id, idempotency_key?}` → 201 · 422 requisitos no cumplidos |
| GET | `/titulares/{tid}/carta` | usuario | Carta del titular |
| GET | `/cartas-egresado/{numero}` | usuario | Datos por número |
| GET | `/cartas-egresado/{numero}/documento` | usuario | Documento imprimible de la carta (HTML `text/html`) |

## 9. Administración (`admin.py`)

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/entorno` | **admin** | Estado del entorno: modo STUB/REAL, entornos, versiones |
| GET | `/bitacora` | **admin** | Registro de auditoría (filtros por fecha/actor/acción) |

## 10. APIs ofrecidas a otros equipos (`ofrecidas.py`)

Estas son las que **otros sistemas** consumen con su `svc_...` Bearer:

| Método | Ruta | Auth | Devuelve |
|---|---|---|---|
| GET | `/estudiantes/{identificador}/cuota-mensual` | **servicio** | Cuota del ciclo del estudiante |
| GET | `/estudiantes/{identificador}/datos-academicos` | **servicio** | Calidad, CUM, carrera finalizada |
| GET | `/carnes/{codigo}/vigencia` | **servicio** | Estado/vencimiento del carné |

## 11. Catálogo de errores

Formato único: `{"error_code","mensaje","detalle","request_id","fecha"}`.

| error_code | HTTP | Significado |
|---|---|---|
| `ERR_SOLICITUD_INVALIDA` | 400 | Payload inválido / validación pydantic |
| `ERR_NO_AUTENTICADO` | 401 | Sin credencial |
| `ERR_TOKEN_EXPIRADO` / `INVALIDO` / `REVOCADO` | 401 | JWT/sesión |
| `ERR_CREDENCIAL_SERVICIO_INVALIDA` | 401 | api_key de servicio mala/revocada |
| `ERR_ACCESO_DENEGADO` | 403 | Rol insuficiente o cuenta inactiva |
| `ERR_CAMPO_BLOQUEADO` | 403 | Campo no editable por el rol |
| `ERR_RECURSO_NO_ENCONTRADO` | 404 | No existe |
| `ERR_IDENTIFICADOR_DUPLICADO` | 409 | Titular duplicado |
| `ERR_TITULAR_INACTIVO` | 409 | Titular dado de baja |
| `ERR_CARNE_YA_EMITIDO` | 409 | Ya tiene carné vigente |
| `ERR_FOTO_VINCULADA` | 409 | Foto atada a cualquier carné (EMITIDO/SUSTITUIDO/ANULADO) |
| `ERR_CITA_DUPLICADA` | 409 | Ya tiene cita vigente |
| `ERR_SIN_CUPO` | 409 | Franja llena |
| `ERR_FOTO_FORMATO_INVALIDO` | 422 | Extensión/tipo no permitido o supera `FOTO_MAX_MB` |
| `ERR_PRESENCIA_REQUERIDA` | 422 | Confirmación exige `presente=true` |
| `ERR_FOTO_SIN_CONFIRMAR` | 422 | Sin foto confirmada activa |
| `ERR_DATOS_ACADEMICOS_INCOMPLETOS` | 422 | Faltan datos para el trámite |
| `ERR_REQUISITOS_CARTA_NO_CUMPLIDOS` | 422 | No aplica para carta |
| `ERR_INSOLVENCIA_COLECTURIA` | 422 | Deuda en Colecturía (STUB/REAL) |
| `ERR_MULTAS_BIBLIOTECA` | 422 | Multas en Biblioteca (STUB/REAL) |
| `ERR_ADSCRIPCION_INVALIDA` | 422 | Fac/escuela/carrera fuera de catálogo |
| `ERR_FRANJA_NO_DISPONIBLE` | 422 | Franja inactiva, inexistente o ya pasada |
| `ERR_METODO_NO_PERMITIDO` | 405 | Método no soportado |
| `ERR_DEMASIADAS_PETICIONES` | 429 | Rate limit (5 login/min, 30 req/s) |
| `ERR_*_NO_DISPONIBLE` | 503 | BD / sesiones / fotos / Colecturía / Biblioteca / Catálogos / Identidad / config |

Fuente canónica: [`backend/app/core/errors.py`](../../backend/app/core/errors.py).
