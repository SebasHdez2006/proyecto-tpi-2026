Buenas, compañeros. Les compartimos la información correspondiente al sistema de Colecturía (Grupo 5\) para realizar la integración INT-01.

**1\. Datos de conexión**

* URL base: [https\://10.77.5.10:8090/api/v1](https://10.77.5.10:8090/api/v1)  
* IP VPN: 10.77.5.10  
* Puerto HTTPS: 8090  
* Acceso mediante la VPN institucional.

**2\. Endpoint de consulta de solvencia**

El contrato que estamos adaptando para su sistema es:

`GET /api/v1/solvencia?identificador=ST24077&rol=ESTUDIANTE&tipo_tramite=EMISION`

Parámetros:

* identificador: carnet institucional.  
* rol: ESTUDIANTE, DOCENTE o EMPLEADO.  
* tipo\_tramite: EMISION o RENOVACION.

**3\. Ejemplos de respuesta JSON**

Persona solvente:

```
{
  "solvente": true,
  "totalDeuda": 0.00,
  "rubros": []
}
```

Persona insolvente:

```
{
  "solvente": false,
  "totalDeuda": 25.00,
  "rubros": [
    {
      "concepto": "MENSUALIDAD",
      "monto": 25.00
    }
  ]
}
```

Todos los montos se expresan en dólares estadounidenses.

**4\. Autenticación**

Utilizaremos un token Bearer exclusivo para su sistema.

Encabezados:

* Authorization: Bearer \<token\>  
* Accept: application/json

La credencial será entregada por canal privado y será independiente de las utilizadas por los demás grupos.

**5\. Certificado HTTPS**

Les proporcionaremos nuestro certificado raíz público `rootCA.pem`, generado mediante mkcert, para que puedan validar la conexión HTTPS directa mediante la VPN.

**6\. Datos de prueba previstos**

* ST24077: estudiante solvente.  
* ST24075: estudiante con matrícula pendiente de \$10.00.  
* ST24076: estudiante con mensualidad pendiente de \$25.00.

**7\. Códigos de respuesta previstos**

* 200: consulta realizada correctamente.  
* 400: parámetros incorrectos.  
* 401: credencial ausente o inválida.  
* 403: acceso no autorizado.  
* 404: titular inexistente.  
* 409: titular inactivo o conflicto.  
* 429: límite de solicitudes excedido.  
* 500: error interno del servidor.  
* 502, 503 o 504: problemas de disponibilidad.

Nuestro balanceador tiene configurado un límite de 10 solicitudes por segundo, con una ráfaga de 20 solicitudes.

