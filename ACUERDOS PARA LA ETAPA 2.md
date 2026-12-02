# ACUERDOS PARA LA ETAPA 2 

# **Datos fijos (vienen de la Etapa 1)** 

|**Tema**|**Dato**|
|---|---|
|**Sistema**|Emisión y Renovación de Carné Universitario, Grupo 2, TPI115, Ciclo<br>II-2026|
|**Stack**|Backend Python 3.12 con FastAPI y Uvicorn (RESTR-10). Frontend React<br>18, Vite, Bootstrap 5, vite-plugin-pwa y Workbox (RESTR-08, RESTR-09).<br>Nginx con least_conn (RESTR-11). Redis 7, PostgreSQL 16, SQLAlchemy<br>y Alembic (RESTR-12). Docker Compose para la prueba de concepto<br>(RESTR-16). k6 para carga (RESTR-17).|
|**Topología**|1 frontal (Nginx) y 3 nodos de aplicación en máquinas independientes<br>(RESTR-01). BD centralizada y autohospedada (RESTR-02). Sesión<br>compartida sin afinidad (RESTR-05).**No hay VPN.**|
|**Certificados**|Let's Encrypt en Internet. CA interna (OpenSSL, mkcert o step-ca) en<br>Intranet (RESTR-15).|
|**Restricción**<br>**de código**|Los endpoints se escriben a mano, sin generadores automáticos de<br>CRUD (RESTR-03).|
|**Puntos únicos**<br>**de falla**|Frontal, Redis y PostgreSQL no tienen réplica. Solo el frontal tiene un<br>tiempo de recuperación declarado: ≤ 5 min (RNF-02). Para Redis y<br>PostgreSQL hay que declarar "riesgo aceptado" y el comportamiento<br>503 (EF-03, EF-11).|



# Los 5 CU principales 

|**CU**|**Por qué entra**|
|---|---|
|**CU-02 Generar carné**|Es el núcleo del negocio. Usa INT-01 e INT-02, tiene varios FA y<br>EX, y registra bitácora.|
|**CU-05 Emitir carta de**|Tiene el límite numérico más claro (CUM ≥ 7.0) y exige 3|
|**egresado**|consultas externas.|
|**CU-03 Gestionar**|Es el CRUD base. Usa Identidad y Catálogos (INT-06, INT-07).|



|**datos personales**||
|---|---|
|**CU-01 Gestionar foto**|Tiene formato y tamaño, la regla de renovación con solvencia y<br>la eliminación condicionada.|
|**CU-04 Consultar**|CU-04 Consultar expediente Permite al Usuario autenticado|
|**expediente**|visualizar su expedientepersonal,institucionalyacadémico.|



# Roles 

# **Roles (RBAC) y herramientas** 

- **Roles:** ESTUDIANTE, DOCENTE, EMPLEADO (agrupados como "Usuario"), ENCARGADO y ADMINISTRADOR (un Encargado con perfil admin). 

- **Clientes de servicio** (RN-21): COLECTURIA, BIBLIOTECA y PROCESO_GRADO. 

# **Propuestas, pero si las quieren cambiar está bueno.** 

- **Herramientas de pruebas:** Pytest (unitarias y API), Playwright (E2E), k6 (carga y PNF). 

- **Diagramas:** 

   - draw.io para C4, despliegue, 

   - ASTAH: UML de clases, relacional. PlantUML o Mermaid para las secuencias. 

   - Balsamiq: prototipos, wireframes 

# **Sistemas externos** 

|**INT**|**Sistema**|**Uso**|**Intrane**<br>**t**|**Timeout y**<br>**reintentos**<br>**[SUPUESTO**<br>**]**|**Si falla**|
|---|---|---|---|---|---|
|**INT**|Colecturí|Solvencia|URL|5 s, 2|503|
|**-01**|a||interna<br>por .en<br>v|reintentos<br>con espera<br>creciente<br>(GET)|ERR_COLECTURIA_NO_DISPONI<br>BLE, trámite bloqueado (EF-04)|
|**INT**<br>**-02**|Bibliotec<br>a|Multas|URL<br>interna|Igual|503<br>ERR_BIBLIOTECA_NO_DISPONIBL<br>E (EF-04)|
|**INT**|Sistema|Login|URL|5 s, 0|503|
|**-04**|de<br>Identidad||interna|reintentos|ERR_IDENTIDAD_NO_DISPONIBL<br>E (EF-05)|
|**INT**<br>**-06**|Sistema<br>de<br>Identidad|Altas y<br>bajas|URL<br>interna|5 s,**0**<br>**reintentos**<br>(no es<br>idempotent<br>e)|Se hace ROLLBACK de la BD y se<br>responde 503 (EF-05). Coincide<br>con la postcondición de CU-03:<br>"no se alteran registros".|
|**INT**|Catálogo|Facultade|URL|5 s, 2|503|
|**-07**|s|s y<br>carreras|interna|reintentos|ERR_CATALOGOS_NO_DISPONIB<br>LE (EF-12)|



# **Identidad y sesión [SUPUESTO]** 

El Sistema de Registro de Identidad es de otro grupo. Es e grupo 1 y 3. ELLOS MANDARON SU DOCUMENTO. No sabemos su contrato real, así que propongo asumir esto y ajustarlo cuando el otro grupo lo confirme (Solo es para que nos guiemos): 

- OIDC con código y PKCE. Identidad emite el JWT firmado y la API lo valida con su clave pública (JWKS). Por eso no existe JWT_SECRET. 

- TTL: token de acceso 15 min, refresh 8 h, y la sesión en Redis dura lo mismo que el refresh. 

- Revocación: lista negra en el Almacén de Sesiones (Redis) con el jti, con TTL igual a la vida restante del token. 

- En la PWA: token de acceso solo en memoria, refresh en cookie HttpOnly; Secure; SameSite=Strict. 

- **Rate Limiting:** solo en el Balanceador (limit_req por IP, más estricto en login). Hay un solo frontal y es el punto de entrada. 

- **Credenciales de servicio** (RN-21, para Colecturía, Biblioteca y Proceso de Grado): token de servicio en Authorization: Bearer. En la BD solo se guarda su hash. 

# **Endpoints propuestos** 

La Etapa 1 solo numeró las interfaces con otros sistemas (INT-01 a INT-08). Falta el API entre la PWA y el backend, y la guía exige contratos para todo. Propongo agregarlo como INT-09 a INT-15 y **registrarlo en la bitácora de ajustes** . Conviene confirmarlo con el docente. 

|**INT**|**Método y ruta (prefijo /api/v1)**|**Roles**|**CU /**<br>**RF**|
|---|---|---|---|
|**INT-03**|GET /estudiantes/{id}/cuota-mensual|COLECTURIA|CU-10,|
|**(ofrecida)**|||RF-10|
|**INT-05**|GET /estudiantes/{id}/datos-|PROCESO_GRADO|CU-11,|
|**(ofrecida)**|academicos||RF-16|
|**INT-08**|GET /carnes/{codigo}/vigencia|BIBLIOTECA|CU-14,|
|**(ofrecida)**|||RF-20|
|**INT-09**|POST /sesion, POST /sesion/cierre,|Autenticados|CU-06,|
|**Sesión**|GET /sesion/actual||RF-01|
|**INT-10**|POST/GET /titulares, GET/PATCH|ENCARGADO, ADMIN|CU-03,|
|**Titulares**|/titulares/{id}, POST||RF-02,|
||/titulares/{id}/inactivacion, GET<br>/catalogos/adscripciones||03, 18,<br>19|
|**INT-11**|POST/GET /titulares/{id}/fotografias,|USUARIO(solo la|CU-01,|



|**Fotos y**<br>**citas**|PUT/DELETE /fotografias/{fid}, POST<br>/fotografias/{fid}/confirmacion, GET<br>/citas/franjas, POST /citas|propia), ENCARGADO|CU-12,<br>RF-04,<br>05, 06|
|---|---|---|---|
|**INT-12**|POST /carnes, GET /carnes/{codigo},|ENCARGADO (emitir);|CU-02,|
|**Carnés**|GET /carnes/{codigo}/imprimible,|USUARIO y|CU-14,|
||GET /carnes/{codigo}/verificacion|ENCARGADO<br>(verificar)|RF-09,<br>12|
|**INT-13**<br>**Cartas**|POST /cartas-egresado, GET /cartas-<br>egresado/{numero}|ENCARGADO|CU-05,<br>RF-17|
|**INT-14**|GET /mi-expediente, PATCH /mi-|USUARIO|CU-04,|
|**Expediente**|expediente/contacto||CU-13,<br>RF-14,<br>15|
|**INT-15**<br>**Entorno**|GET /entorno (solo lectura)|ADMINISTRADOR|CU-07,<br>RF-11|
|**(técnico)**|GET /salud (sin autenticación; lo usa el<br>instalador)|Público|RNF-0<br>8|



# **Catálogo de errores (formato {error_code, mensaje, detalle})** 

# **Criterio único:** 

- 409 = conflicto con el estado actual de un recurso. 

- 422 = una regla de negocio impide la operación. 

- 404 = recurso identificado en la ruta. 

|**HTT**|**error_code**|**Origen**|
|---|---|---|
|**P**|||
|**400**|ERR_SOLICITUD_INVALIDA, ERR_FOTO_FORMATO_INVALIDO,|RN-14; FA-4a de|
||ERR_FOTO_TAMANO_EXCEDIDO|CU-01; FA-3a de|
|||CU-03|
|**401**|ERR_NO_AUTENTICADO, ERR_TOKEN_EXPIRADO,|EF-06, RNF-04,|
||ERR_TOKEN_INVALIDO, ERR_TOKEN_REVOCADO,|RN-21|



||ERR_CREDENCIAL_SERVICIO_INVALIDA||
|---|---|---|
|**403**|ERR_ACCESO_DENEGADO, ERR_CAMPO_BLOQUEADO|RN-13, RN-19,<br>RNF-11|
|**404**|ERR_RECURSO_NO_ENCONTRADO,<br>ERR_CARNE_NO_ENCONTRADO|CU-10/FA-3a,<br>CU-11/FA-3a,<br>CU-14/FA-2a|
|**409**|ERR_IDENTIFICADOR_DUPLICADO, ERR_FOTO_VINCULADA,<br>ERR_SIN_CUPO, ERR_TITULAR_INACTIVO,<br>ERR_FOTO_SIN_CONFIRMAR|CU-03/FA-3a,<br>RN-10, RN-15,<br>RN-11|
|**422**|ERR_INSOLVENCIA_COLECTURIA,<br>ERR_MULTAS_BIBLIOTECA,<br>ERR_REQUISITOS_CARTA_NO_CUMPLIDOS,<br>ERR_DATOS_ACADEMICOS_INCOMPLETOS,<br>ERR_ADSCRIPCION_INVALIDA,<br>ERR_CONFIGURACION_INVALIDA|RN-06, 08, 09,<br>18, 24; EF-13,<br>EF-08|
|**429**|ERR_DEMASIADAS_PETICIONES|Control del<br>Balanceador<br>(PNF-06)|
|**503**|ERR_BD_NO_DISPONIBLE, ERR_SESIONES_NO_DISPONIBLE,<br>ERR_FOTOS_NO_DISPONIBLE, más los de la sección 4|EF-03, 11, 10,<br>04, 05, 12|
|**500**|ERR_INTERNO|No debe ocurrir<br>ante<br>condiciones<br>previstas<br>(RNF-10)|



# **Tablas de la BD (nombres propuestos)** 

|**Tabla**|**Para qué**|
|---|---|
|**titulares**|Estudiantes, docentes y empleados. Tiene tipo, estado<br>Activo/Inactivo, contacto, y la facultad y carrera como códigos<br>del catálogo externo (RN-24: no se duplica el catálogo)|
|**datos_academicos**|Solo estudiantes: calidad, carrera finalizada, CUM y cuota<br>mensual|
|**cartas_respaldo**|Carta de nuevo ingreso o contratación (RN-03, RN-04)|
|**fotografias y**<br>**fotografia_archivos**|Metadatos y archivo de las fotos|
|**franjas_atencion y**<br>**citas_foto**|Cupos y citas (RN-15)|
|**carnes**|Emisión o renovación, código QR único, vigencia y foto usada|
|**cartas_egresado**|Constancias emitidas|
|**cuentas**|Enlace entre la identidad externa (sub) y el titular y el rol|
|**clientes_servicio**|Colecturía, Biblioteca y Proceso de Grado, con el hash de su<br>credencial|
|**bitacora_auditoria**|RF-13, de solo adición|



**Decisión pendiente (la foto):** con 3 nodos independientes, las fotos deben estar en un lugar compartido. Recomiendo guardarlas en PostgreSQL (BYTEA) para no agregar otro componente, y simular EF-10 con una falla controlada. La alternativa es MinIO, que exige un contenedor más. 

**Datos deterministas de prueba (propuesta para el Integrante 2)** 

Se usa el formato de carné UES de la carátula (dos letras, año y tres dígitos). Valores en dólares, dos decimales. 

|**Registro**|**Valores fijos**|**Prueba**|
|---|---|---|
|**Aranceles**|Matrícula 10.00; renovación 3.00 (estudiante) y 5.00<br>(docente o empleado); primera emisión 0.00|RN-06, 07, 22|
|**EG24069**|Egresado, CUM**6.9**|RN-18, límite<br>inferior|
|**EG24070**|Egresado, CUM**7.0**|RN-18,<br>frontera|
|**EG24071**|Egresado, CUM**7.1**|RN-18, límite<br>superior|
|**EG24072**|Egresado sin CUM|EF-13|
|**ST24074**|Calidad Estudiante, CUM 9.0|RN-18,<br>calidad<br>incorrecta|
|**IN24076**|Titular Inactivo|RN-11|
|**DO24001**|Docente, primera emisión|RN-06|
|**EM24001**|Empleado, renovación|RN-22|
|**Cuentas del**<br>**IdP de**<br>**pruebas**|estudiante_test, docente_test, empleado_test,<br>encargado_test, admin_test|401 y 403|
|**Clientes de**<br>**servicio**|colecturia_test, biblioteca_test, proceso_grado_test,<br>con hash real|RN-21|
|**Stubs**<br>**externos**|Cada titular de prueba tiene un resultado fijo en<br>Colecturía y Biblioteca: solvente, deuda de matrícula,<br>deuda de mensualidad, multa pendiente y timeout|EF-04|



**[SUPUESTO]:** el CUM va de 0.0 a 10.0 con un decimal. La Etapa 1 no lo define. 

Como la autenticación es externa, las contraseñas viven en el IdP y no en nuestra BD. El requisito de "hashes sembrados" de la guía se cumple con los hashes de los clientes de servicio, y para las cuentas de personas se justifica un N/A en el documento. 

# **Umbrales de los PNF (propuestos)** 

|**PNF**|**Umbral**|
|---|---|
|**PNF-**|30 usuarios virtuales por 5 min en 3 nodos, ≥ 95 % de lecturas ≤ 2 s y 0 % de<br>i|
|**01**|pérdida de escrituras confirmadas (RNF-03)|
|**PNF-**<br>**02**|(a) Nodo caído: el frontal deja de enrutarle tráfico en ≤ 10 s y las sesiones se<br>conservan (RNF-01, RNF-05). (b) BD caída: 503 controlado (EF-03). (c) Redis<br>caído: falla cerrada con 503 (EF-11).**(d) Frontal caído: recuperación en ≤ 5 min**<br>**(RNF-02, EF-02)**|
|**PNF-**<br>**03**|100 % de los flujos obligatorios sin peticiones a servicios públicos (RNF-06,<br>RNF-09)|
|**PNF-**<br>**04**|Instalación en ≤ 30 min y ≤ 5 pasos manuales, y reejecutarla conserva los datos<br>(RNF-08)|
|**PNF-**|La PWA se instala y carga la interfaz sin red, y sin conexión no confirma|
|**05**|emisiones (RNF-07)|
|**PNF-**|100 % de accesos por HTTPS y 100 % de rechazo sin credencial o permiso válido|
|**06**|(RNF-04, RNF-11)|



**11. Hallazgos para la Bitácora de ajustes (3.1)** 

   1. **CU-07 y RF-11 contradicen la guía de la Etapa 2.** La Etapa 1 deja al administrador cambiar Internet/Intranet desde un panel. La guía (3.5.3) dice que la pantalla del entorno es **solo lectura** y que el cambio se hace solo por configuración. Hay que ajustar CU-07 y registrarlo. 

   2. El diagrama de casos de uso muestra actores que no están en la tabla 2.3 ("Administrador" y "Sistema de Mensajería interna") y un caso "Gestionar Usuario" que no está en el diccionario. Para la Etapa 2 usamos la tabla de actores. 

   3. CU-02 invoca CU-10 como consulta interna, pero CU-10 es la API que se ofrece a Colecturía. Aclarar que la mensualidad se consulta por INT-01. 

   4. La columna RF de varias RN no coincide con la Tabla B: RN-02, RN-08, RN-12, RN-14, RN-17 y RN-19 tienen RF adicionales en la Tabla B. Hay que elegir una versión. 

   5. Se agregan INT-09 a INT-15 (sección 6). 

6. Glosario: Etapa 1 dice "frontal", la guía dice "Balanceador". Redis es el "Almacén de Sesiones". El "Sistema de Identidad" se define una vez como IdP. 

7. No hay un RNF de Rate Limiting. El control se justifica con RNF-04, RNF-11 y OWASP. 

