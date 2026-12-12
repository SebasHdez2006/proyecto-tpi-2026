# Datos requeridos al Grupo 5 — API de Colecturía

> **Estado al 12-dic-2026: cerrado para PRUEBAS.** Los datos solicitados en
> este documento fueron entregados por Grupo 5 y la conexión REAL quedó
> verificada. La URL activa es `https://10.77.5.10:8090/api/v1`; la prueba
> reciente devolvió HTTP 200 para `SA24006` (`ESTUDIANTE`) y `RR24028`
> (`DOCENTE`) en emisión y renovación. Se conserva el documento como lista de
> requisitos y contrato de referencia; ver la evidencia actualizada en
> [`../../evidencias/int01_int03_grupo5_e2e_20261212.md`](../../evidencias/int01_int03_grupo5_e2e_20261212.md).

Esta lista sirvió para completar la conexión en sentido Grupo 2 → Grupo 5:
nuestro sistema consulta a Colecturía para verificar solvencia (INT-01). La IP,
URL, puerto, contrato, CA y credencial ya fueron confirmados.

## 1. Conectividad

Entregar los valores concretos para:

```text
COLECTURIA_API_URL=https://<FQDN>:<PUERTO>/<PREFIJO_API>
IP_SERVIDOR=<IP_VPN_DEL_SERVIDOR>
PUERTO_HTTPS=<PUERTO>
```

El backend del Grupo 2 añade `/solvencia` a `COLECTURIA_API_URL`. Ejemplo de formato (valores ficticios; no usar como URL real):

```text
COLECTURIA_API_URL=https://colecturia.ejemplo.campus:8443/api/v1
Ruta final: GET https://colecturia.ejemplo.campus:8443/api/v1/solvencia
```

Indicar si solo se accede por la VPN `10.77.0.0/16`, si el servidor permite conexiones desde `10.77.2.10` y si hay reglas de firewall o allowlist.

## 2. Contrato de la consulta

El formato esperado por el cliente del Grupo 2 es:

```http
GET {COLECTURIA_API_URL}/solvencia?identificador=<IDENTIFICADOR>&rol=<ROL>&tipo_tramite=<TIPO_TRAMITE>
Authorization: Bearer <COLECTURIA_API_TOKEN>
Accept: application/json
```

Es un `GET` sin cuerpo. Confirmar si Colecturía acepta estos valores:

| Parámetro | Formato esperado |
|---|---|
| `identificador` | Identificador institucional exacto compartido por ambos sistemas; texto de hasta 20 caracteres en el Sistema de Carné. Ejemplos de estudiantes: `ST24075`, `ST24076`, `ST24077`. |
| `rol` | Uno de `ESTUDIANTE`, `DOCENTE`, `EMPLEADO`. |
| `tipo_tramite` | `EMISION` o `RENOVACION`. |

Si Colecturía utiliza otro identificador, enum o nombre de parámetro, entregar su formato y una regla de mapeo inequívoca antes de habilitar la integración REAL.

## 3. Respuesta JSON

El adaptador consume `solvente` como booleano y `rubros` como arreglo. Cada rubro debe tener `concepto` de tipo string y `monto` numérico.

Solvente:

```json
{
  "solvente": true,
  "rubros": []
}
```

Con deuda:

```json
{
  "solvente": false,
  "rubros": [
    {"concepto": "MENSUALIDAD", "monto": 25.0}
  ]
}
```

Indicar moneda, si `rubros` siempre viene presente y cómo se representa una persona inexistente o sin cuenta de pago. Un identificador no encontrado nunca debe interpretarse implícitamente como solvente.

## 4. Autenticación y TLS

- Informar el mecanismo de autenticación. El contrato esperado utiliza `Authorization: Bearer <token>`.
- Entregar el token `COLECTURIA_API_TOKEN` al Grupo 2 por canal privado. Es independiente de `svc_colecturia_test`, que Colecturía usará para consultar la cuota del Grupo 2.
- La URL debe usar HTTPS con certificado válido para el hostname. Si la cadena depende de una CA interna, entregar únicamente el certificado raíz/intermedio público en PEM o CRT; nunca enviar una clave privada.
- La verificación TLS permanecerá habilitada. Si se conecta por IP, el certificado debe incluir esa IP como SAN; es preferible un FQDN cubierto por el certificado.

## 5. Registros sintéticos y casos de prueba

Para la prueba de extremo a extremo, preparar datos que coincidan con identificadores registrados en ambos sistemas. En los stubs del Grupo 2 estos IDs representan los casos:

| Identificador | Caso requerido en Colecturía | Respuesta esperada |
|---|---|---|
| `ST24077` | Solvente | `solvente: true`, `rubros: []` |
| `ST24075` | Adeuda matrícula | `solvente: false`, rubro `MATRICULA` con monto numérico |
| `ST24076` | Adeuda mensualidad | `solvente: false`, rubro `MENSUALIDAD` con monto numérico |

Estos son IDs de prueba del Grupo 2; no se presume que existan en la base del Grupo 5. Si Colecturía necesita otros, acordar identificadores que existan en ambos entornos y registrar el resultado esperado para cada uno. Probar también timeout/indisponibilidad y documentar cómo se simula.

## 6. Errores y límites operativos

Documentar códigos HTTP y JSON de error para token inválido, parámetros incorrectos, identificador desconocido, límite de peticiones y error interno. El Grupo 2 trata timeout, servicio caído o respuesta JSON inválida como no disponible (`503 ERR_COLECTURIA_NO_DISPONIBLE`); una falla nunca concede solvencia.

Indicar límites de tasa y ventana de mantenimiento. El cliente tiene timeout configurado de 5 segundos para llamadas externas.

## 7. Documentación a adjuntar

Adjuntar OpenAPI/Swagger, colección Postman o especificación equivalente que confirme la URL, query string, autenticación, respuestas y errores. Si se dispone de sandbox, incluir su URL y los registros sintéticos correspondientes.
