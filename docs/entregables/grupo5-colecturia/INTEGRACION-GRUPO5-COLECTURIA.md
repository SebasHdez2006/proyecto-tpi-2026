# Integración con el Sistema de Carné Institucional — Grupo 5, Colecturía

Ficha preparada el 11 de diciembre de 2026 para compartir por mensajería. Describe las APIs que ofrece el Grupo 2 a Colecturía y los datos de prueba disponibles.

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

El inventario de VPN reporta `10.77.5.10` como IP del coordinador del Grupo 5. No registra la URL ni el puerto de la API de Colecturía. Si el Grupo 2 debe llamar una API de Colecturía, el Grupo 5 debe confirmar esos datos, además de su contrato, autenticación y requisitos de TLS.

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

## 9. Datos aún necesarios del Grupo 5

La integración tiene dos sentidos. Esta ficha deja preparado el acceso del Grupo 5 a nuestra consulta de cuota (§2). Para que nuestro sistema consulte la solvencia en Colecturía (INT-01), el Grupo 5 debe confirmar y entregar lo siguiente:

1. **Conectividad:** URL base de su API, IP del servidor y puerto HTTPS. La IP reportada para el coordinador (`10.77.5.10`) no confirma por sí sola dónde escucha la API. Indicar si solo se accede por la VPN `10.77.0.0/16`.
2. **Contrato:** confirmar `GET {URL_BASE}/solvencia` y los parámetros `identificador`, `rol` y `tipo_tramite`. Nuestro cliente envía `rol=ESTUDIANTE|DOCENTE|EMPLEADO` y `tipo_tramite=EMISION|RENOVACION`; si Colecturía usa otros literales, acordar el mapeo antes de implementar.
3. **Respuesta:** confirmar el esquema JSON esperado. Nuestro adaptador consume `solvente` (booleano) y `rubros` (arreglo de `{concepto, monto}`). Ejemplos compatibles:

   Solvente:

   ```json
   {"solvente": true, "rubros": []}
   ```

   Con deuda:

   ```json
   {"solvente": false, "rubros": [{"concepto": "MENSUALIDAD", "monto": 25.0}]}
   ```

4. **Autenticación:** mecanismo y token de servicio para que el Grupo 2 invoque a Colecturía. Este token es independiente de `svc_colecturia_test`, que Colecturía usa para invocar nuestra API; cada secreto se intercambia por canal privado.
5. **TLS:** certificado válido para el host acordado o certificado raíz/CA pública que permita validar la cadena. Se mantiene la verificación TLS habilitada.
6. **Pruebas sintéticas:** proporcionar identificadores que coincidan con los que el Grupo 2 consultará, cubriendo una persona solvente, deuda de matrícula y deuda de mensualidad. Acordar también cómo simular timeout/indisponibilidad. Los IDs `ST24075`, `ST24076` y `ST24077` representan esos escenarios en nuestros stubs; no se debe asumir que ya existen en la base del Grupo 5.

Nuestro cliente fail-closed: timeout, servicio caído o respuesta JSON inválida se convierten en `503 ERR_COLECTURIA_NO_DISPONIBLE`. La integración real debe verificarse con TLS y con los escenarios de solvencia/deuda antes de activar Colecturía en modo REAL.

## 10. Checklist para cerrar la integración

- [ ] El Grupo 2 confirma la vigencia del token `colecturia_test` incluido y comparte el ZIP solo por privado; el Grupo 5 prueba `ST24001` (`25.00`) y `ST00003` (`0.00`) contra nuestra API.
- [ ] Ambos grupos deciden si el resumen de cuota basta o si Colecturía necesita otros campos. La ruta de datos académicos no está autorizada para el token de Colecturía actualmente.
- [ ] El Grupo 5 entrega URL, IP, puerto, ruta, parámetros, JSON, autenticación, CA/certificado y casos de prueba de su API de solvencia.
- [ ] Se verifican, desde el despliegue del Grupo 2, los casos solvente, deuda de matrícula, deuda de mensualidad y servicio no disponible.
- [ ] Se configura `COLECTURIA_API_URL` y `COLECTURIA_API_TOKEN` en el entorno privado y se habilita `INTEGRACION_MODO_REAL=COLECTURIA` para la prueba acordada. No colocar tokens en este documento ni en el repositorio.
- [ ] Se confirma la respuesta TLS y el resultado de las llamadas antes de considerar completa la integración.

El archivo `REQUERIMIENTOS-GRUPO5-COLECTURIA.md` adjunto especifica los datos y formatos que Colecturía debe entregar al Grupo 2.
