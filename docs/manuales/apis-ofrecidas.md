# APIs del carné ofrecidas a sistemas externos

> **Para quién**: los equipos de **Colecturía**, **Biblioteca** y
> **Proceso de grado** que consumen datos del Sistema de Carné Institucional
> UES (Grupo 2). Este documento es el entregable de integración: URL base,
> autenticación, contratos de los 3 endpoints y datos de prueba.
>
> Versión del contrato: `/api/v1` — los cambios se notifican por el canal
> del equipo antes de aplicarse.

## 1. URL base

| Entorno | URL base de la API |
|---|---|
| **Oficial (proxy del ecosistema)** | `https://registro.campus.dpdns.org:8443/api/v1` — cert wildcard válido |
| Fallback directo (VPN) | `https://10.77.2.10:9443/api/v1` — cert interno autofirmado/mkcert |

- TLS: por la URL oficial el cert es el wildcard Let's Encrypt del proxy
  (confiable sin configuración). Por la IP directa el cert es
  **autofirmado/mkcert** — el cliente debe confiar en la CA interna o
  desactivar verificación solo para pruebas.
- Documentación interactiva (OpenAPI): `https://<host>/api/docs`.

## 2. Autenticación

Todos los endpoints exigen credencial de servicio en cada request:

```http
Authorization: Bearer svc_<nombre>_<sufijo>
```

- La credencial **nos la pide el equipo del carné** (nosotros la generamos y
  entregamos por canal privado — ver `api-keys-servicio.md`). No hay registro
  público ni autoservicio.
- Cada sistema tiene **su propia clave**; en nuestra bitácora cada consulta
  queda registrada con el nombre del servicio.
- La clave **no expira**, pero puede ser **revocada** en cualquier momento
  (sospecha de filtrado, cambio de responsable). Si empieza a dar 401,
  contactar al equipo del carné por una nueva.
- **No usar** la clave en URLs, query params ni logs — solo en el header.

## 3. Endpoints

Los tres son `GET`, devuelven `application/json` y **no tienen cuerpo de
request** (los parámetros van en el path).

### 3.1 INT-03 — Cuota mensual del estudiante

```
GET /api/v1/estudiantes/{identificador}/cuota-mensual
```

Para **Colecturía**: monto de la cuota mensual que debe pagar el estudiante.

| Elemento | Detalle |
|---|---|
| `{identificador}` | Identificador del estudiante (el mismo que usan en trámites, ej. `ST24001`) |
| Auth | `Bearer svc_...` |

**Respuesta 200:**

```json
{
  "identificador": "ST24001",
  "cuota_mensual": 25.0,
  "calidad": "ESTUDIANTE",
  "cum": 8.5
}
```

| Campo | Tipo | Descripción |
|---|---|---|
| `identificador` | string | Eco del identificador consultado |
| `cuota_mensual` | number | Monto mensual en USD (0.00 si exonerado/no aplica) |
| `calidad` | string | `ESTUDIANTE` / `EGRESADO` / `GRADUADO` |
| `cum` | number \| null | Coeficiente de unidad mínima (0–10); `null` si no registrado |

### 3.2 INT-05 — Datos académicos del estudiante

```
GET /api/v1/estudiantes/{identificador}/datos-academicos
```

Para **Proceso de grado**: calidad académica y avance para la carta de
egresado.

**Respuesta 200:**

```json
{
  "identificador": "ST24001",
  "calidad": "ESTUDIANTE",
  "cum": 8.5,
  "carrera_finalizada": false
}
```

| Campo | Tipo | Descripción |
|---|---|---|
| `identificador` | string | Eco |
| `calidad` | string | `ESTUDIANTE` / `EGRESADO` / `GRADUADO` |
| `cum` | number \| null | CUM (0–10); `null` si no registrado |
| `carrera_finalizada` | boolean | `true` si el estudiante terminó el plan (condición para egresado) |

### 3.3 INT-08 — Vigencia de un carné

```
GET /api/v1/carnes/{codigo}/vigencia
```

Para **Biblioteca**: validar que un carné existe y está vigente antes de
prestar.

| Elemento | Detalle |
|---|---|
| `{codigo}` | Código del carné impreso/QR — formato `XX26NNN` (2 letras + año + correlativo, ej. `EM26001`) |
| Auth | `Bearer svc_...` |

`{codigo}` es el `carnes.codigo` del documento emitido; no es el
`titulares.identificador` institucional. Una persona puede estar registrada
en `titulares` y todavía no tener carné emitido, por lo que Biblioteca debe
guardar `card_code` como nullable hasta recibir el carné/QR. En una renovación
se genera un código nuevo y el anterior queda `SUSTITUIDO`.

**Respuesta 200:**

```json
{
  "codigo": "EM26001",
  "estado": "EMITIDO",
  "fecha_emision": "2026-09-01",
  "fecha_vencimiento": "2027-08-31",
  "vigente": true
}
```

| Campo | Tipo | Descripción |
|---|---|---|
| `codigo` | string | Eco del código consultado |
| `estado` | string | `EMITIDO` / `ANULADO` / `SUSTITUIDO` |
| `fecha_emision` | string \| null | ISO `YYYY-MM-DD` |
| `fecha_vencimiento` | string \| null | ISO `YYYY-MM-DD`; `null` si no aplica |
| `vigente` | boolean | `true` solo si `estado=EMITIDO` **y** `fecha_vencimiento >= hoy` (misma regla que la verificación autenticada del QR) |

> **Regla de decisión sugerida**: prestar solo si `vigente == true`. Si su
> lógica necesita distinguir "vencido" de "anulado", usar `estado` +
> `fecha_vencimiento`.

## 4. Errores

| HTTP | `error` | Cuándo |
|---|---|---|
| `401` | `ERR_NO_AUTENTICADO` | Falta el header `Authorization: Bearer` |
| `401` | `ERR_CREDENCIAL_SERVICIO_INVALIDA` | Clave incorrecta, mal copiada o **revocada** |
| `404` | `ERR_RECURSO_NO_ENCONTRADO` | El identificador o código de carné no existe |
| `422` | `ERR_DATOS_ACADEMICOS_INCOMPLETOS` | INT-03/05 sobre alguien sin ficha académica (ej. docente/empleado o registro incompleto) |

Formato de error (igual al formato único de `core/errors.py`):

```json
{"error_code":"ERR_RECURSO_NO_ENCONTRADO","mensaje":"Titular no encontrado","detalle":null,"request_id":"…","fecha":"…"}
```

## 5. Datos de prueba (semilla)

En el ambiente de pruebas estos registros siempre existen:

| Recurso | Valor | Respuesta esperada |
|---|---|---|
| Estudiante con datos | `ST24001` | cuota `25.0`, calidad `ESTUDIANTE`, cum `8.5`, `carrera_finalizada:false` |
| Otros estudiantes | `LOAD0001`…`LOAD0040` | Datos académicos completos |
| Docente/empleado | `DO24001`, `EM24001` | INT-03/05 → `422` (no tienen ficha académica — **solo estudiantes**) |
| Carné vigente | `EM26001` | `estado:EMITIDO`, `vigente:true` |
| Carné vencido | `ST26081` | `estado:EMITIDO`, `fecha_vencimiento` pasada, **`vigente:false`** |
| Carné anulado | `ST26082` | `estado:ANULADO`, `vigente:false` |
| Carnés aleatorios | `XX26NNN` | Generados por el seed; consultar uno real para casos extra |

## 6. Ejemplos

```bash
BASE="https://registro.campus.dpdns.org:8443/api/v1"   # oficial (TLS válido)
# Fallback VPN: BASE="https://10.77.2.10:9443/api/v1" → usar -k (cert interno)

# INT-03 cuota mensual
curl -H "Authorization: Bearer $SVC_COLECTURIA" \
  "$BASE/estudiantes/ST24001/cuota-mensual"

# INT-05 datos académicos
curl -H "Authorization: Bearer $SVC_PROCESO" \
  "$BASE/estudiantes/ST24001/datos-academicos"

# INT-08 vigencia de carné
curl -H "Authorization: Bearer $SVC_BIBLIOTECA" \
  "$BASE/carnes/EM26001/vigencia"
```

En código (cualquier lenguaje): header `Authorization: Bearer <svc_...>`,
TLS verificado (o CA interna), timeout sugerido 5 s, reintentos solo en
fallos de red/5xx — **nunca** reintentar un 401/404/422.

## 7. Notas operativas

- **Auditoría**: cada consulta exitosa queda en `bitacora_auditoria`
  (`CUOTA_CONSULTADA`, `DATOS_ACADEMICOS_CONSULTADOS`,
  `VIGENCIA_CONSULTADA`) con el nombre de su servicio, IP y timestamp.
  Las consultas masivas o en horario raro pueden revisarse — usar
  cache/localmente lo posible.
- **Rate limiting**: la API aplica límite por IP (~30 req/s). Si el volumen
  lo requiere, avisar al equipo del carné para ajustar.
- **Disponibilidad**: las APIs ofrecidas leen solo la BD local — no dependen
  de sistemas externos, así que su disponibilidad ≈ la del despliegue.
- **Datos personales**: estos endpoints devuelven datos académicos mínimos
  (calidad, CUM, cuota) — no nombres ni datos sensibles. Aun así, las
  respuestas no deben republicarse ni loguearse con datos del titular.
- **Versionado**: prefijo `/api/v1`. Cambios incompatibles se anunciarán con
  anticipación; campos nuevos se agregan sin romper consumidores.

## 8. Checklist de integración (para el grupo consumidor)

- [ ] Recibida la credencial `svc_...` por canal privado y guardada en su gestor de secretos.
- [ ] Probado `GET .../cuota-mensual` (o el endpoint que corresponda) con `ST24001` → 200.
- [ ] Probado un caso negativo: sin header → 401; identificador inexistente → 404.
- [ ] TLS: CA interna instalada o verificación ajustada para el dominio.
- [ ] Implementado: timeout ~5 s, reintentos solo en red/5xx, nunca en 4xx.
- [ ] Confirmado con el equipo del carné cualquier duda de contrato **antes**
      de salir a producción.
