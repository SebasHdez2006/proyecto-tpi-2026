# Integración con el Sistema de Carné Institucional — Grupo 5, Colecturía

Ficha preparada el 11 de diciembre de 2026 para compartir por mensajería.
Última actualización: **12-dic-2026**.

> **Cierre operativo:** INT-01 e INT-03 quedaron verificados para PRUEBAS.
> Grupo 5 corrigió la asociación de `SA24006` y `RR24028`; desde `app1`, las
> consultas de emisión y renovación devuelven HTTP 200 con solvencia. Esta
> ficha conserva el contrato y el historial de entrega; el estado consolidado
> está en [`../../ESTADO-ACTUAL.md`](../../ESTADO-ACTUAL.md).

## 1. Acceso al sistema del Grupo 2

| Dato | Valor |
|---|---|
| URL base recomendada | `https://registro.campus.dpdns.org:8443/api/v1` |
| Host y puerto | `registro.campus.dpdns.org:8443` (HTTPS) |
| IP directa por VPN | `10.77.2.10` |
| Puerto HTTPS directo | `9443` |
| URL directa por VPN | `https://10.77.2.10:9443/api/v1` |
| Documentación OpenAPI | `https://registro.campus.dpdns.org:8443/api/docs` |

La URL recomendada funciona dentro de la red VPN del campus y presenta un certificado público de Let's Encrypt, confiable con los almacenes de certificados habituales. La conexión directa llega al Nginx del Grupo 2 por la VPN. El puerto HTTP `8080` solo redirige; las integraciones deben usar HTTPS. El entorno activo está en `PRUEBAS`: usar los identificadores sintéticos de esta ficha, no tratar estas respuestas como datos de producción.

El inventario de VPN reporta `10.77.5.10` como IP del coordinador del Grupo 5.
La URL, puerto, contrato, autenticación y CA fueron entregados y probados desde
el despliegue del Grupo 2.

## 2. Endpoint disponible para Colecturía

### Consultar la cuota mensual de un estudiante (INT-03)

```http
GET /api/v1/estudiantes/{identificador}/cuota-mensual
Authorization: Bearer <credencial_de_servicio>
Accept: application/json
```

Ejemplo completo:

```http
GET https://registro.campus.dpdns.org:8443/api/v1/estudiantes/ST24001/cuota-mensual
```

Respuesta `200 OK` de ejemplo:

```json
{
  "identificador": "ST24001",
  "estado": "ACTIVO",
  "cuota_mensual": 25.0,
  "calidad": "ESTUDIANTE",
  "cum": 8.5
}
```

`cuota_mensual` es un número en dólares estadounidenses. Puede ser `0.0` cuando no aplica o hay exoneración. La respuesta no incluye nombre ni datos de contacto.

## 3. Consulta de datos académicos/persona

Existe el endpoint:

```http
GET /api/v1/estudiantes/{identificador}/datos-academicos
```

Ejemplo de respuesta `200 OK`:

```json
{
  "identificador": "ST24001",
  "estado": "ACTIVO",
  "calidad": "ESTUDIANTE",
  "cum": 8.5,
  "carrera_finalizada": false
}
```

**Este endpoint está autorizado para Proceso de Grado, no para Colecturía.** Una credencial `COLECTURIA_TEST` recibe `403 ERR_ACCESO_DENEGADO`. Tampoco hay un endpoint de servicio para consultar la ficha personal completa. La ruta disponible para Colecturía es la de mensualidad del §2, que devuelve el resumen limitado mostrado allí.

Si Colecturía necesita otros atributos, el Grupo 5 y el Grupo 2 deben acordar qué campos requiere y habilitar un permiso/contrato explícito antes de usar esa consulta.

## 4. Formato del identificador institucional

El endpoint recibe el identificador como texto en el path. En el sistema se guarda en un campo de hasta 20 caracteres. Para estudiantes, los datos de prueba siguen ejemplos como `ST24001` (`ST` + año de dos dígitos + correlativo); el endpoint no impone una expresión regular. Se debe enviar el identificador institucional exacto registrado.

Ejemplos: `ST24001` (estudiante), `DO24001` (docente), `EM24001` (empleado). La consulta de cuota requiere un estudiante con datos académicos.

## 5. Autenticación y entrega de la credencial

Cada llamada lleva un token de servicio dedicado en el encabezado:

```http
Authorization: Bearer svc_colecturia_test_<sufijo>
```

La clave concreta no aparece en esta ficha. El ZIP privado contiene una copia separada en `CREDENCIAL-SVC-COLECTURIA.txt`; enviarlo solo por mensajería privada. El equipo receptor debe guardar el token en su gestor de secretos, nunca en una URL, en el repositorio ni en logs. El nombre del servicio queda registrado en la bitácora de auditoría.

El token estándar de prueba puede rotarse si se vuelve a ejecutar el seed. La copia local incluida se generó el 7 de diciembre de 2026 y aún debe confirmarse contra la base activa antes de usarla. Si el seed se ejecutó después de esa fecha, hay que actualizarla desde el almacén local y reconstruir el paquete.

## 6. HTTPS y certificado/CA

- **Opción recomendada:** `https://registro.campus.dpdns.org:8443/api/v1`. El certificado del proxy es de confianza pública y no requiere adjuntar una CA.
- **Acceso directo por VPN:** `https://10.77.2.10:9443/api/v1`. Para esta opción, este paquete incluye `CA-VPN-GRUPO2-mkcert-rootCA.pem`, el certificado raíz público de la CA interna que firma el certificado directo.
- Instalar/confiar en esa CA en el cliente o pasarla explícitamente al cliente HTTP, por ejemplo con `curl --cacert CA-VPN-GRUPO2-mkcert-rootCA.pem ...`. Mantener la validación TLS habilitada.
- El archivo CA adjunto es un certificado público. No incluye `server.key` ni claves privadas del servidor.

## 7. Datos de prueba

| Identificador | Uso | Resultado esperado |
|---|---|---|
| `ST24001` | Estudiante con datos completos | `200`; cuota `25.00`, estado `ACTIVO`, calidad `ESTUDIANTE`, CUM `8.5` |
| `ST00003` | Caso de cuota cero | `200`; cuota `0.00` |
| `DO24001` | Control: docente sin ficha académica | `422 ERR_DATOS_ACADEMICOS_INCOMPLETOS` en consulta de cuota |
| Identificador inexistente | Control de recurso ausente | `404 ERR_RECURSO_NO_ENCONTRADO` |

Ejemplo de prueba contra la URL recomendada:

```bash
BASE="https://registro.campus.dpdns.org:8443/api/v1"
curl --fail-with-body --show-error \
  -H "Authorization: Bearer ${SVC_COLECTURIA}" \
  "$BASE/estudiantes/ST24001/cuota-mensual"
```

Para probar la conexión directa por VPN, sustituir `BASE` por `https://10.77.2.10:9443/api/v1` y configurar el cliente con `CA-VPN-GRUPO2-mkcert-rootCA.pem`.

## 8. Resumen de errores útiles

| HTTP | Significado para el consumidor |
|---|---|
| `401` | Token ausente, inválido o revocado |
| `403` | La credencial es válida, pero su servicio no tiene permiso para esa ruta |
| `404` | El identificador no existe |
| `422` | El titular no tiene datos académicos requeridos para consultar la cuota |

La respuesta de error usa JSON con `error_code`, `mensaje`, `detalle`, `request_id` y `fecha`.

## 9. Datos entregados y estado de cierre

La integración tiene dos sentidos. Esta ficha deja preparado el acceso del Grupo 5 a nuestra consulta de cuota (§2) y registra los datos recibidos para que nuestro sistema consulte la solvencia en Colecturía (INT-01).

1. **Conectividad recibida:** `https://10.77.5.10:8090/api/v1`, accesible por la VPN `10.77.0.0/16`, con TLS validado mediante la CA entregada.
2. **Contrato confirmado:** `GET {URL_BASE}/solvencia` con `identificador`, `rol` y `tipo_tramite`. El cliente envía `rol=ESTUDIANTE|DOCENTE|EMPLEADO` y `tipo_tramite=EMISION|RENOVACION`.
3. **Respuesta confirmada:** el adaptador consume `solvente` (booleano) y `rubros` (arreglo de `{concepto, monto}`). Colecturía también puede incluir `totalDeuda`.

   Solvente:

   ```json
   {"solvente": true, "rubros": []}
   ```

   Con deuda:

   ```json
   {"solvente": false, "rubros": [{"concepto": "MENSUALIDAD", "monto": 25.0}]}
   ```

4. **Autenticación recibida:** Bearer privado para INT-01, independiente de `svc_colecturia_test`, que Grupo 5 usa para consultar nuestra API.
5. **TLS recibido:** CA pública del servicio y verificación habilitada en el cliente.
6. **Pruebas cerradas:** `ST24077`, `ST24075` y `ST24076` cubren los escenarios sintéticos; `SA24006` y `RR24028` fueron asociados y devuelven HTTP 200 solvente en emisión y renovación.

Nuestro cliente fail-closed: timeout, servicio caído, HTTP no esperado o respuesta JSON inválida se convierten en `503 ERR_COLECTURIA_NO_DISPONIBLE`. La integración REAL se verificó con TLS y con titulares solventes; los escenarios de deuda y timeout se conservan en STUB para la demo controlada.

## 10. Checklist para cerrar la integración

- [x] El Grupo 2 compartió por privado la credencial `colecturia_test`; Grupo 5 confirmó las pruebas de INT-03.
- [x] Ambos grupos confirmaron que el resumen de cuota basta para INT-03; la ruta de datos académicos sigue separada y autorizada solo para Proceso de Grado.
- [x] Grupo 5 entregó URL, IP, puerto, ruta, parámetros, JSON, autenticación, CA y casos de prueba de INT-01.
- [x] Se verificaron desde el despliegue del Grupo 2 los casos REAL solventes y los escenarios STUB de deuda/indisponibilidad.
- [x] Se configuró `COLECTURIA_API_URL` y `COLECTURIA_API_TOKEN` en el entorno privado con `INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA`.
- [x] Se confirmó TLS y HTTP 200 para `SA24006` y `RR24028` en emisión y renovación.

El archivo `REQUERIMIENTOS-GRUPO5-COLECTURIA.md` adjunto especifica los datos y formatos que Colecturía debe entregar al Grupo 2.
