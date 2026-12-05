#### UNIVERSIDAD DE EL SALVADOR 

FACULTAD DE INGENIERÍA Y ARQUITECTURA 

ESCUELA DE INGENIERÍA DE SISTEMAS INFORMÁTICOS TÉCNICAS DE PROGRAMACIÓN PARA INTERNET- TPI115 

#### CICLO II-2026 



TAREA EX-AULA: 

#### **ETAPA 2: DISEÑO TÉCNICO, ARQUITECTURA Y CASOS DE PRUEBA** 

#### **PROYECTO: SISTEMA DE EMISIÓN Y RENOVACIÓN DE CARNÉ UNIVERSITARIO** 

Enunciado asignado: aplicación web progresiva (PWA) para registrar titulares, gestionar su fotografía y emitir o renovar el carné universitario y la carta de egresado, integrada con Colecturía, Biblioteca, Proceso de Grado e Identidad y Catálogos, desplegada con un Balanceador y tres Nodos de Aplicación, operable en Internet e Intranet. 

#### GRUPO #2 

PRESENTADO POR: 

HERNÁNDEZ ELÍAS, DAVID SEBASTIÁN HE24006 PINEDA JACO, KAILY NABIKI PJ24002 RIVAS RIVAS, DAVID ALEXANDER RR24028 SOMOZA ALAS, KAREN ANDREA SA24006 

AL INGENIERO CARLOS BALMORE ORTIZ 

CIUDAD UNIVERSITARIA, 2 DE DICIEMBRE DEL 2026 

## **TABLA DE CONTENIDO** 

|1. Objetivo, alcance y estándares de referencia.......................................................................................1|
|---|
|2. Puente de trazabilidad: de la Etapa 1 a la Etapa 2...............................................................................1|
|3.1 Carátula y control de cambios respecto a la Etapa 1.........................................................................3|
|3.2 Diseño de Arquitectura del Sistema...................................................................................................5|
|3.2.1 Vista de Contexto del Sistema....................................................................................................5|
|3.2.2 Vista de Contenedores................................................................................................................6|
|3.2.3 Vista de Componentes Internos..................................................................................................7|
|3.2.4 Vista de Despliegue Físico........................................................................................................10|
|3.2.5 Diseño de Configurabilidad e Instalabilidad Segura................................................................13|
|3.2.5.1 Esquema de configuración (.env)......................................................................................13|
|3.2.5.2 Variables que cambian entre modos..................................................................................14|
|3.2.5.3 Validación del .env y configuración inválida (EF-08).......................................................15|
|3.2.5.4 Política de gestión de secretos...........................................................................................15|
|3.2.5.5 Script de instalación (install.sh) en pseudocódigo.............................................................16|
|3.2.5.6 Cumplimiento de los requisitos.........................................................................................18|
|3.2.6 Diseño Transversal de Seguridad (Autenticación, Autorización y Cifrado)............................18|
|3.2.6.1 Autenticación.....................................................................................................................19|
|3.2.6.2 Sesión y revocación distribuida.........................................................................................19|
|3.2.6.3 Autorización y control de acceso.......................................................................................19|
|3.2.6.4 Cifrado y protección de datos............................................................................................20|
|3.2.6.5 Validación, errores y anti-inyección..................................................................................20|
|3.2.6.6 Trazabilidad con requisitos................................................................................................20|
|3.3 Diseño de Dominio, Base de Datos y Poblado Masivo Sintético....................................................21|
|3.3.1 Modelo de Dominio UML........................................................................................................21|
|3.3.2 Modelo Relacional Físico.........................................................................................................22|
|3.3.3 Diccionario de Datos, Script DDL y Mínimo Privilegio..........................................................23|
|3.3.3.1 Diccionario de Datos..........................................................................................................23|
|3.3.3.2 Script DDL.........................................................................................................................33|
|3.3.3.3 Mínimo privilegio..............................................................................................................33|
|3.3.4 Diseño del Script de Poblado Masivo Sintético (Data Seeding)...............................................34|
|3.3.4.1 Tecnología y justificación offline......................................................................................34|
|3.3.4.2 Orden topológico y limpieza idempotente.........................................................................34|
|3.3.4.3 Seguridad de los datos sembrados.....................................................................................34|
|3.3.4.4 Tabla de volumetría y rangos sintéticos.............................................................................34|
|3.4 Diseño Detallado de Interfaces y Comportamiento.........................................................................35|
|3.4.1 Especificación de Contratos API RESTful (evolución de INT-XX)........................................35|



A 

|3.4.1.1 Información general...........................................................................................................35|
|---|
|3.4.1.2 Catálogo de error canónico y rutas del API.......................................................................36|
|3.4.1.3 Interfaces ofrecidas............................................................................................................47|
|3.4.1.4 Interfaces consumidas........................................................................................................48|
|3.4.2 Diagramas de Secuencia (UML)...............................................................................................49|
|3.5 Diseño de Arquitectura de Información e Interfaz (PWA)..............................................................55|
|3.5.1 Mapa del Sitio y Navegación....................................................................................................56|
|3.5.1.1 Reglas de navegación.........................................................................................................56|
|3.5.1.2 Tabla de rutas.....................................................................................................................56|
|3.5.2 Matriz de Permisos por Rol y Vista..........................................................................................58|
|3.5.3 Wireframes de Baja Fidelidad..................................................................................................60|
|3.5.3.1 Pantalla de Gestionar foto..................................................................................................60|
|3.5.3.2 Pantalla Mi fotografía (Usuario)........................................................................................62|
|3.5.3.3 Pantalla de Generar carné..................................................................................................64|
|3.5.3.4 Pantalla de Gestionar datos personales..............................................................................67|
|3.5.3.5 Pantalla de Consultar expediente.......................................................................................69|
|3.5.3.6 Pantalla de Emitir carta de egresado..................................................................................71|
|3.5.4 Diseño del Comportamiento Offline y Seguridad Local (PWA)..............................................72|
|3.5.4.1 Contexto seguro................................................................................................................. 73|
|3.5.4.2 Estrategia de caché (Service Worker con Workbox).........................................................73|
|3.5.4.3 Vistas y datos disponibles sin conexión.............................................................................73|
|3.5.4.4 Clasificación de operaciones..............................................................................................73|
|3.5.4.5 Datos locales prohibidos y almacenamiento permitido.....................................................74|
|3.5.4.6 Protocolo de purga automática...........................................................................................75|
|3.6 Diseño Algorítmico de Pruebas Dirigidas por Datos (Data-Driven Testing) [1][15]......................76|
|3.6.1 Enfoque Metodológico y Herramientas de Ejecución (Locales/Offline).................................76|
|3.6.1.1 Enfoque metodológico.......................................................................................................76|
|3.6.1.2 Herramientas de ejecución.................................................................................................76|
|3.6.2 Estructura Obligatoria de cada Suite Funcional (ST-XX)........................................................77|
|3.6.2.1 Convenciones comunes y preparación reproducible..........................................................77|
|3.6.2.2 Datos base y dependencias de integración.........................................................................78|
|3.6.2.3 Suites..................................................................................................................................78|
|3.6.3 Protocolos de Pruebas No Funcionales, Infraestructura y Seguridad (PNF-XX)...................131|
|PNF-01: Concurrencia y rendimiento..........................................................................................131|
|PNF-02: Tolerancia a fallos y sesión compartida........................................................................131|
|PNF-03: Conmutación Internet / Intranet....................................................................................132|
|PNF-04: Instalabilidad idempotente............................................................................................132|
|PNF-05: Resiliencia offline y purga local PWA..........................................................................133|



B 

|PNF-06: Seguridad, control de acceso y revocación distribuida.................................................133|
|---|
|3.7 Matriz de Trazabilidad de Diseño y Pruebas.................................................................................134|
|3.7.1 Tabla D: Cobertura Funcional y de Datos..............................................................................134|
|3.7.2 Tabla E: Cobertura de Reglas, Fallos, Seguridad y RNF.......................................................135|
|Glosario................................................................................................................................................141|
|Términos técnicos............................................................................................................................141|
|Siglas y abreviaturas........................................................................................................................ 142|
|Referencias...........................................................................................................................................144|
|Anexos................................................................................................................................................. 145|
|Archivo env.example.txt..................................................................................................................145|
|Script DDL completo.......................................................................................................................149|
|Mapa de stubs de sistemas externos (stubs_map.json)....................................................................154|
|Artefactos del repositorio (no impresos)..........................................................................................154|
|Supuestos y riesgos pendientes de confirmación externa................................................................155|



C 

## **1. OBJETIVO, ALCANCE Y ESTÁNDARES DE REFERENCIA** 

Este documento traduce los requisitos aprobados en la Etapa 1 del Sistema de Emisión y Renovación de Carné Universitario en su diseño técnico: la arquitectura distribuida, el diseño transversal de seguridad, el modelo de dominio y de base de datos, el poblado masivo sintético, los contratos de las API, la arquitectura de información de la PWA y el diseño de las pruebas dirigidas por datos que se automatizarán en la etapa siguiente. 

La estructura se inspira y adapta del estándar IEEE 1016-2009 (Software Design Descriptions) [3]: cada sección es una vista de diseño que declara sus insumos, sus elementos y sus relaciones. Los estándares y modelos de referencia son: 

**IEEE 1016-2009** [3]: organización del documento en vistas de diseño (contexto, composición, lógica, información, interfaz, interacción y despliegue). 

**Modelo C4** [4]: vistas arquitectónicas progresivas de las secciones 3.2.1 a 3.2.4 (Contexto, Contenedores, Componentes y Despliegue). 

**UML 2.5.1** (OMG) [16]: diagrama de clases del dominio (3.3.1) y diagramas de secuencia (3.4.2). 

**OWASP Top 10:2025 [2] y OWASP ASVS 5.0.0 [17]** : controles de seguridad de la sección 3.2.6; los requisitos del ASVS se citan con el formato v5.0.0-<capítulo>.<sección>.<requisito>. 

**ISO/IEC/IEEE 29119-3:2021** [1]: documentación de las suites (ST-XX), los datasets (DS-XX.n) y los protocolos (PNF-XX) de la sección 3.6. 

**ISO/IEC/IEEE 29119-4:2021** [15]: técnicas de diseño de pruebas (partición de equivalencia y análisis de valores límite) usadas para derivar los datasets. 

Los diagramas C4, de despliegue, UML y el mapa del sitio se elaboraron con PlantUML [14] y el modelo C4 [4], usando UML 2.5.1 [16] para los diagramas de secuencia; los wireframes, con una herramienta de prototipado de baja fidelidad. Los artefactos técnicos (schema_v2.sql, seed_data_v2.py, install.sh, .env.example, stubs_map.json, openapi.yaml y las suites de prueba) se entregan como archivos adjuntos y se citan desde las secciones que los describen. 

**Regla de continuidad.** Los identificadores de la Etapa 1 (RF, CU, FA, EX, CA, RN, INT, RNF, EF y RESTR) se conservan con su número y su significado. Todo vacío o inconsistencia detectado se registra en la bitácora de la sección 3.1 con un identificador AJ-XX; los identificadores nuevos de esta etapa son ST-XX, DS-XX.n y PNF-XX, numerados de forma correlativa. 

## **2. PUENTE DE TRAZABILIDAD: DE LA ETAPA 1 A LA ETAPA 2** 

Ningún producto de la Etapa 1 queda sin uso. La tabla indica en qué sección de este documento se transforma cada artefacto; además, cada subsección declara sus insumos al inicio. 

**Artefacto de la Se transforma en la Etapa 2 en… Etapa 1 Cambios o** Bitácora de ajustes AJ-01 a AJ-23 (3.1). **vacíos detectados en la Etapa 1** 

**Actores, INT** Vista de Contexto (3.2.1) y Matriz de Permisos por Rol (3.5.2). **externas y** 

1 

|**alcance**||
|---|---|
|**RESTR**<br>**y**<br>**Entorno**<br>**de**<br>**operación**|Vista de Contenedores (3.2.2) y Vista de Despliegue Físico (3.2.4).|
|**RNF-01,**<br>**RNF-02,**<br>**RNF-03**<br>**y**<br>**RNF-05**<br>**(disponibilidad,**<br>**recuperación,**<br>**rendimiento y**<br>**sesión**<br>**compartida)**|Riesgos de disponibilidad (3.2.4), PNF-01 y PNF-02 (3.6.3).|
|**RNF-04**<br>**y**<br>**RNF-11**<br>**(comunicación,**<br>**acceso y control**<br>**de acceso)**|Componentes de seguridad (3.2.3), Diseño Transversal de Seguridad (3.2.6),<br>permisos de BD (3.3.3.3), RBAC del API (3.4.1), purga offline (3.5.4) y PNF-06.|
|**Actores, RF y**<br>**RN (conceptos**<br>**del negocio)**|Modelo de Dominio UML (3.3.1), Modelo Relacional Físico (3.3.2),<br>Diccionario de Datos y DDL (3.3.3).|
|**RN con límites,**<br>**cálculos**<br>**y**<br>**estados; RNF-03**|Poblado Masivo Sintético (3.3.4) y Matrices de Datasets (3.6.2).|
|**INT-01**<br>**a**<br>**INT-08,**<br>**CU**<br>**(pasos, FA, EX)**<br>**y EF**|Contratos de API (3.4.1) y Diagramas de Secuencia (3.4.2).|
|**Actores**<br>**internos, CU y**<br>**RNF-07**|Mapa del sitio (3.5.1), wireframes (3.5.3) y comportamiento offline (3.5.4).|
|**RNF-08,**<br>**RNF-09, EF-08 y**<br>**EF-09**|Configurabilidad e instalabilidad (3.2.5), PNF-03 y PNF-04.|



2 

**CA, FA, EX, RN,** Suites ST-01 a ST-17 (3.6.2), protocolos PNF-01 a PNF-06 (3.6.3) y matrices D **EF, RNF y** y E (3.7). **RESTR** 

## **3.1 CARÁTULA Y CONTROL DE CAMBIOS RESPECTO A LA ETAPA 1** 

**Insumos de la Etapa 1:** carátula original e identificadores aprobados (RF-01 a RF-20, CU-01 a CU-14, RN-01 a RN-24, INT-01 a INT-08, RNF-01 a RNF-11, EF-01 a EF-13 y RESTR-01 a RESTR-18). 

La carátula se encuentra al inicio del documento. La bitácora registra cada ajuste a la Etapa 1 con un identificador AJ-XX; ningún identificador previo se renumera ni cambia de significado. Los identificadores INT-09 a INT-17 y RN-25 son adiciones de esta etapa. 

#### **Bitácora de ajustes a la Etapa 1** 

|**N.º**|**ID modificado**|**Qué cambió**|**Justificación técnica**|
|---|---|---|---|
|**AJ**<br>**-01**|CU-07, RF-11,<br>CA-11.1|CU-07 deja de modificar parámetros<br>desde la interfaz: la pantalla del<br>entorno es de solo lectura (INT-15) y<br>el cambio de modo se hace por el<br>archivo .env y el script de instalación.|La guía de la Etapa 2 (3.5.3) exige<br>que la pantalla del entorno sea de<br>solo lectura; evita que un cambio<br>en caliente deje nodos con<br>configuraciones<br>distintas<br>(RNF-09, EF-08).|
|**AJ**<br>**-02**|Actores<br>del<br>diagrama de<br>casos de uso|Se adopta la tabla de actores (Etapa 1,<br>sección 2.3) como fuente única:<br>«Administrador» es un perfil del<br>Encargado y la mensajería interna<br>queda fuera del alcance.|El diagrama mostraba actores y un<br>caso «Gestionar Usuario» ausentes<br>del diccionario de casos de uso.|
|**AJ**<br>**-03**|CU-02, CU-10,<br>INT-01|La solvencia de mensualidad en CU-02<br>se consulta por la interfaz consumida<br>INT-01 (CU-08); CU-10 queda<br>reservado para la interfaz ofrecida a<br>Colecturía (INT-03).|CU-10 es un servicio ofrecido a un<br>sistema externo, no una operación<br>interna.|
|**AJ**<br>**-04**|RN-02, RN-08,<br>RN-12, RN-14,<br>RN-17, RN-19|La columna RF de estas reglas se toma<br>de la Tabla B de la Etapa 1.|La tabla de RN y la Tabla B<br>diferían; se fija una sola fuente de<br>trazabilidad RF–RN.|
|**AJ**<br>**-05**|INT-09<br>a<br>INT-15<br>(nuevas)|Se agregan las interfaces entre la PWA<br>y el API: sesión (INT-09), titulares<br>(INT-10), fotografías (INT-11), carnés<br>(INT-12), cartas (INT-13), expediente<br>(INT-14) y entorno/salud (INT-15),<br>con el prefijo /api/v1.|La Etapa 1 solo numeró las<br>interfaces con sistemas externos<br>(INT-01 a INT-08) y la guía exige<br>el contrato de todas las API.|
|**AJ**<br>**-06**|RF-03, RN-17,<br>RN-18|Se fija el dominio del CUM en [0.0,<br>10.0] con un decimal; NULL significa<br>«no registrado» (EF-13).|La Etapa 1 no definía el rango ni la<br>precisión; se necesitan para el<br>CHECK del DDL y los valores<br>límite.|
|**AJ**|Glosario|Se adoptan «Balanceador» (Nginx),<br>«Almacén de Sesiones» (Redis) e|Glosario obligatorio de la guía<br>(1.2): un solo término por|



3 

|**-07**||«IdP» como términos únicos; en la<br>Etapa 1 aparecían como «frontal»,<br>«Redis» y «Sistema de Identidad».|concepto. Los identificadores no<br>cambian.|
|---|---|---|---|
|**AJ**<br>**-08**|RNF-04,<br>RNF-11|Se añade el control de tasa (Rate<br>Limiting) en el Balanceador, con<br>respuesta<br>429<br>ERR_DEMASIADAS_PETICIONES.|La Etapa 1 no tenía un requisito<br>explícito contra fuerza bruta; lo<br>exige la guía (3.2.6) y OWASP<br>Top 10:2025 [2] y ASVS 5.0.0<br>[17] (A07).|
|**AJ**<br>**-09**|CU-04/FA-2a,<br>RF-01|cuentas.titular_id admite NULL para<br>el personal de la unidad (Encargado,<br>Administrador) que no tiene<br>expediente.|El personal inicia sesión, pero no<br>es titular de carné; sin el ajuste no<br>se podría representar.|
|**AJ**<br>**-10**|RN-16, RF-12|Los estados del carné son EMITIDO,<br>SUSTITUIDO<br>y<br>ANULADO;<br>«vencido» no es un estado, se deriva de<br>fecha_vencimiento.|Evita un proceso que cambie<br>estados por fecha y mantiene una<br>sola fuente para la vigencia.|
|**AJ**<br>**-11**|RN-16, RN-23|Vigencia del carné: 365 días desde la<br>emisión (supuesto S-06).|La Etapa 1 no fijó la duración; se<br>necesita para INT-08 y los valores<br>límite de ST-09.|
|**AJ**<br>**-12**|INT-16<br>(nueva),<br>CU-12, RF-06|Se agrega INT-16 Citas (franjas y<br>reserva de cita de toma fotográfica).|CU-12 no tenía interfaz asociada.|
|**AJ**<br>**-13**|RN-25<br>(nueva),<br>RF-14,<br>CA-14.1|RN-25: un Usuario solo accede a su<br>propio expediente, fotografía y carné;<br>el titular se resuelve por el sub del<br>token, nunca por la ruta ni por el<br>cuerpo.|La regla de pertenencia estaba<br>implícita en CA-14.1 y RNF-11;<br>RN-20 conserva su significado<br>(API de datos académicos de solo<br>lectura).|
|**AJ**<br>**-14**|RN-14|El «tamaño máximo configurado» se<br>fija en 5 MB (FOTO_MAX_MB=5; 5<br>242 880 bytes). El DDL conserva un<br>tope físico de 20 MiB que no es el<br>límite de negocio.|RN-14 remite a un valor<br>configurable sin indicarlo; el tope<br>físico protege la BD si la<br>configuración cambia.|
|**AJ**<br>**-15**|RN-21,<br>INT-03,<br>INT-05,<br>INT-08|La credencial de servicio es una clave<br>por cliente enviada en Authorization:<br>Bearer; en la BD solo se guarda su hash<br>Argon2id; no expira y se revoca con<br>activo = false.|La Etapa 1 exige autenticación de<br>sistemas externos sin definir el<br>mecanismo.|
|**AJ**<br>**-16**|INT-17<br>(nueva), RF-13|Se agrega INT-17 Bitácora (consulta<br>paginada de solo lectura para el<br>Administrador).|RF-13 exige registrar la auditoría,<br>pero no había interfaz para<br>consultarla.|
|**AJ**<br>**-17**|RN-15|Aclaración: un titular tiene a lo sumo<br>una cita vigente (CONFIRMADA).|Sin el límite, un titular podría<br>agotar el cupo de varias franjas.|
|**AJ**<br>**-18**|RN-12|Contenido del QR versión 1: código,<br>identificador y vencimiento, con firma<br>HMAC.|RN-12 exige el QR «con los datos<br>del usuario» sin fijar su contenido;<br>la firma impide falsificarlo.|
|**AJ**|CU-02, CU-05|POST /carnes y POST /cartas-egresado|Evita emisiones duplicadas ante|



4 

|**-19**||aceptan la cabecera Idempotency-Key;<br>un reintento con la misma clave<br>devuelve el documento ya emitido.|reintentos de red con tres nodos<br>activos.|
|---|---|---|---|
|**AJ**<br>**-20**|INT-04|El API actúa como cliente OIDC<br>confidencial: canjea el código de<br>autorización (con PKCE) en el<br>backend y el token de refresco nunca<br>llega a JavaScript.|La Etapa 1 solo indicaba «validar<br>identidad»; el canje en el backend<br>es condición de la cookie<br>HttpOnly.|
|**AJ**<br>**-21**|RF-03, EF-13|datos_academicos.carrera_finalizada<br>admite NULL («no registrado»).|EF-13 distingue «no consta» de<br>«no finalizada»; con NOT NULL<br>no se podría representar.|
|**AJ**<br>**-22**|CU-01<br>a<br>CU-05|Se diseñan diagramas de secuencia y<br>wireframes para los cinco CU<br>principales de la Etapa 1, no solo<br>cuatro.|La guía pide cuatro; la Etapa 1<br>marcó cinco como principales y se<br>conservan todos.|
|**AJ**<br>**-23**|Pantalla<br>Consultar<br>expediente<br>(wireframe)|Se elimina la pestaña «Documentos»<br>del wireframe: no tiene RF, CU ni RN<br>en la Etapa 1 y sugeriría un alcance no<br>aprobado.|La matriz de permisos y el contrato<br>INT-14 no la contemplan; se<br>registra<br>para<br>no<br>perder<br>trazabilidad.|



## **3.2 DISEÑO DE ARQUITECTURA DEL SISTEMA** 

**Insumos de la Etapa 1 (sección 3.2):** actores (sección 2.3), INT-01 a INT-08, RESTR-01 a RESTR-18, RNF-01 a RNF-11 y la sección 2.4 (Entorno de operación). La arquitectura se presenta con el acercamiento progresivo del Modelo C4 [4]: Contexto, Contenedores, Componentes y Despliegue. 

## **3.2.1 Vista de Contexto del Sistema** 

**Insumos de la Etapa 1:** actores y roles (sección 2.3), alcance (sección 2.2) e INT-01 a INT-08. 

La figura muestra al sistema y los actores y otros sistemas con los que interactúa. Son dos actores humanos: el Usuario (estudiante, docente o empleado) y el Encargado, que incluye el perfil ADMINISTRADOR. 

Con cuatro sistemas externos se intercambia información mediante ocho interfaces. La flecha indica quién inicia la comunicación. INT-01, INT-02, INT-04, INT-06 e INT-07 son consumidas por el sistema; INT-03, INT-05 e INT-08 son ofrecidas y las invocan Colecturía, Proceso de Grado y Biblioteca respectivamente. 

**Ambos actores inician sesión directamente en el** IdP (INT-04, OIDC con código de autorización y PKCE; flecha discontinua). El Encargado consulta el entorno de operación, pero no lo configura: la pantalla es de solo lectura y el modo se cambia por configuración. 

5 



<!-- Start of picture text -->
Encargado<br>Usuario<br>Personal de la unidad de<br>Estudiante, Docente o Empleado carnetización; incluye el perfil<br>ADMINISTRADOR<br>Gestiona su foto, solicita cita, Gestiona titulares, confirma<br>consulta y edita su fotos, emite carnés y cartas,<br>expediente, verifica carnés consulta el entorno<br>[HTTPS] [HTTPS]<br>Sistema de Emisión y<br>Renovación de Carné<br>Universitario<br>PWA + APIs REST propias<br>INT-04 autenticación<br>(OIDC); INT-06 altas, bajas INT-01 consulta solvencia INT-03 consulta cuotamensual INT-02 consulta multas INT-08 consulta vigencia delcarné INT-05 consulta datosacadémicos<br>y roles; INT-07 catálogos [HTTPS] [HTTPS]<br>[HTTPS] [HTTPS] [HTTPS]<br>[HTTPS]<br>Sistema de Identidad y<br>Catálogos (IdP) Sistema de Colecturía Sistema de Biblioteca Sistema de Proceso de Grado<br>Grupos 1 y 3. OIDC, cuentas y Solvencias y cuota mensual Multas y vigencia del camé Inscripción de trabajo de grado<br>catálogos<br><!-- End of picture text -->

_Figura 1. Vista de contexto del sistema (C4 Nivel 1): actores y sistemas externos._ 

## **3.2.2 Vista de Contenedores** 

**Insumos de la Etapa 1:** RESTR-01 a RESTR-06 y RESTR-08 a RESTR-12; RNF-05; sección 2.4 (Entorno de operación). 

La figura ofrece más detalles del sistema y muestra sus seis unidades desplegables: el Servidor de Estáticos/CDN, el Frontend PWA, el Balanceador (Nginx [11]), el API Backend (tres Nodos de Aplicación independientes, FastAPI [6]), el Almacén de Sesiones (Redis 7) y la Base de Datos centralizada (PostgreSQL 16 [9]). La PWA se construye con React 18 [7] y Workbox [8] (RESTR-08 a RESTR-10 y RESTR-12). 

Fuera del sistema se dibujan el IdP (INT-04 e INT-06), el servicio de Catálogos (INT-07) y los sistemas de negocio (Colecturía, Biblioteca y Proceso de Grado). Solo el API Backend se comunica con Redis, PostgreSQL y los sistemas externos (salvo en el inicio de sesión, donde la PWA redirige al usuario al IdP: INT-04); las interfaces ofrecidas (INT-03, INT-05 e INT-08) entran por el Balanceador. 

6 



<!-- Start of picture text -->
Sistema de Emisión y Renovación de Carné Universitario<br>[Sistema]<br>Servidor de Estáticos / CDN<br>[Nginx (Intranet) o CDN público (Internet)]<br>Entrega index.html, JS, CSS,<br>manifiesto y sw.js<br>Descarga el shell<br>[HTTPS]<br>Frontend PWA<br>esn [React 18, Vite, Bootstrap 5, Workbox] Sistema de Proceso<br>Usuario / Encargado [HTTPS] Interfaz por rol; token de acceso solo en memoria;caché solo del shell de Grado<br>Navegador o PWA instalada INT-05<br>Llama a /api/v1/*[HTTPS, REST/JSON] [HTTPS + token de servicio]INT-05<br>INT-03 Balanceador<br>Sistema de Colecturía de servicio][HTTPS + token [Nginx, least_conn]<br>INT-01 / INT-03 Termina TLS, Rate Limiting por IP, Sistema de Biblioteca<br>cabeceras de seguridad, reparte a 3 nodos INT-08 INT-02 / INT-08<br>[HTTPS + token<br>de servicio]<br>Reenvia<br>OIDC + PKCE)(redirección[HTTPS]Inicia sesión [HTTPS]INT-01 [HTTPS (TLS interno)] INT-02<br>[HTTPS]<br>API Backend (Nodos de Aplicación 1..3)<br>[Python 3.12, FastAPI, Uvicorn]<br>Contratos REST /api/v1, RBAC,<br>Servicios de Dominio (RN),<br>Adaptadores Externos<br>JWKS, intercambio de<br>código, cuentas,<br>catálogos[HTLPS] Lee/escribe sesiones SQL parametrizado<br>[RESP sobre TLS, usuario [TCP/TLS verify-full,<br>y contraseña] psnder<br>IdP: Sistema de Identidad<br>y Catálogos<br>Almacén de Sesiones Base de Datos Centralizada<br>OIDC, INT-04/06/07 [Redis 7 (TLS + ACL)] [PostgreSQL 16 (TLS, app_user)]<br>Sesiones, tokens registrados Titulares, fotos (BYTEA), carnés,<br>por jti, claves de idempotencia cartas, bitácora<br><!-- End of picture text -->

_Figura 2. Vista de contenedores del sistema (C4 Nivel 2): unidades desplegables y almacenes._ 

## **3.2.3 Vista de Componentes Internos** 

**Insumos de la Etapa 1:** RN-01 a RN-24 (más RN-25, AJ-13), INT-01 a INT-08, RNF-04, RNF-05, RNF-10 y RNF-11; RESTR-03, RESTR-06, RESTR-09 y RESTR-10. 

#### **_Diagrama C4 de nivel 3 del API backend_** 

7 



<!-- Start of picture text -->
Clientes de servicio<br>Colecturia (INT-03), Proceso de<br>Grado (INT-05), Biblioteca<br>(INT-08)<br>HTTPS + clave de servicio<br>Balanceador<br>[Nginx]<br>TLS, Rate Limiting por IP (único<br>punto de entrada)<br>HTTPS<br>API Backend (un Nodo de Aplicación; los 3 son idénticos)<br>[Contenedor]<br>Manejador global de errores[Exception handlers] excepciones de toda lacadena [FastAPI APIRouter]Enrutador<br>mensaje, detalle, request_id,Formato único {error_code,fecha); sin trazas Prefijo /api/v1; /api/v1/salud y/api/v1/salud/dependencias<br>rutas de usuario rutas de INT-03, INT-05,INT-08<br>Middleware de Credencial<br>Middleware de de servicio<br>Autenticación JWT [Argon2id]<br>[PyJWT + JWKS en caché]<br>Clave de servicio (Authorization:<br>Firma, is, aud, exp; jti registrado y Bearer) verificada contra su hash;<br>sesión vigente COLECTURIA, BIBLIOTECA,<br>PROCESO_GRADO (RN-21)<br>identidad y rol<br>Middleware de Autorización<br>RBAC<br>[Dependencias FastAPI] cliente autorizado<br>Rol por ruta y pertenencia del<br>recurso<br>petición autorizada<br>Controladores REST<br>valida jti y sesión obtiene JWKS del IdP(INT-04) INT-03, INT-05, INT-08 a INT-17;[Pydantic v2] hash de la credencial<br>validación de esquema (400)<br>comando validado<br>Servicios de Dominio<br>[Python]<br>RN-01..RN-25, transacciones,<br>idempotencia, bitácora (RF-13)<br>crear/revocar sesión(INT-09) consultas externas lectura/escrituratransaccional<br>Cliente del Almacén de<br>Sesiones[ad-stpds] Adaptadores Externos[httpx (timeout, reintentos)] Repositorios[SQLAlchemy 2]<br>Lee y escribe sesiones (sid, jti) y lalista de revocación; claves deidempotencia INT-01, INT-02, INT-04, INT-06,INT-07 Consultas parametrizadas;repositorio de fotografias(BYTEA)<br>RESP/TLS HTTPS, timeout 5 s TCP/TLS<br>Sistemas externos<br>consumidos<br>Almacén de Sesiones Base de Datos<br>[Redis 7] IdP (INT-04, INT-06), Catálogos(INT-07), Colecturia (INT-01), [PostgreSQL 16]<br>Biblioteca (INT-02)<br><!-- End of picture text -->

_Figura 3. Componentes internos del API Backend (C4 Nivel 3): capas y servicios de dominio._ 

La figura hace zoom dentro del API Backend. Cada petición entra por el Enrutador y pasa por los middlewares de seguridad: Autenticación JWT y Autorización RBAC para las rutas de usuario, o Credencial de servicio para las interfaces ofrecidas (INT-03, INT-05 e INT-08). Los Controladores REST solo validan la entrada y llaman a los Servicios de Dominio, donde viven las reglas de negocio (RN-XX) y se escribe la bitácora. Los servicios acceden a PostgreSQL únicamente mediante los Repositorios y a los sistemas externos mediante los Adaptadores Externos. 

8 

El middleware de autenticación depende del Cliente del Almacén de Sesiones para validar la sesión (sid y jti vigente) y la lista de tokens revocados, y del Adaptador de Identidad (dentro de los Adaptadores Externos) para obtener la clave pública del IdP (JWKS). El Cliente del Almacén de Sesiones es un componente del API (biblioteca redis-py) y no debe confundirse con el Almacén de Sesiones, que es el contenedor Redis. Los Servicios de Dominio también lo usan al crear y revocar sesiones (INT-09), y el middleware de Credencial de servicio consulta el hash de la clave mediante los Repositorios. 

Un Manejador global de errores convierte las excepciones al formato único de error (3.4.1.1), sin trazas ni credenciales. El Rate Limiting vive solo en el Balanceador (limit_req de Nginx, por IP): es el único punto de entrada, los tres nodos quedan protegidos con una sola regla y no hace falta un contador compartido entre nodos. El Balanceador responde 429 con el mismo formato JSON de error. La exposición de salud usa GET /api/v1/salud (vida del nodo, la consulta el Balanceador) y GET /api/v1/salud/dependencias (estado de PostgreSQL, Redis y sistemas externos). 

#### **_Diagrama C4 de nivel 3 PWA frontend_** 



<!-- Start of picture text -->
Usuario / Encargado<br>[Contenedor]Frontend PWA (se ejecuta en el navegador) interactúa<br>Vistas y Rutas<br>[React Router]<br>Pantallas por rol; guardián de rutas<br>(solo presentación)<br>acciones iniciar/cerrar sesión<br>redirección OIDC +<br>Gestor de Estado Módulo de Sesión OIDC PKCE<br>[React Context] solicita datos [Authorization Code + PKCE] [HTPS]<br>Token de acceso SOLO en memoria; Redirige al IdP; entrega el código a IdP (INT-04)<br>datos de la vista POST /sesion<br>POST /sesion,<br>/sesion/cierre<br>cierre o expiración Cliente HTTP con interceptores<br>[fetch]<br>escribevencimientos Bearer, X-Request-Id, renovacióncon cookie Host-sid, manejo401/503<br>Módulo de Purga<br>[Cache Storoge API, IndexedDB,<br>BroodcastChannel] fetch<br>Limpia datos locales al cerrar<br>sesión o expirar shell<br>Service Worker [HTPS] Servidor de Estáticos / CDN<br>[Workbox]<br>Precache + Cache-Firt del shell;<br>NetworkOnly para /api/v1 /api/v1/* sin caché<br>borra marcadores borra cachésde datos [HTTPS] Balanceador (Nginx)<br>lee/guarda shell<br>localStorage Cache Storage<br>[Navegador] [Navegodor]<br>Marcadores de expiración y Solo shell versionado<br>preferencias (sin datos personales)<br><!-- End of picture text -->

_Figura 4. Componentes internos de la PWA (C4 Nivel 3): vistas, gestor de estado y navegación._ 

La figura hace zoom dentro del Frontend PWA. Las Vistas y Rutas envían las acciones del usuario al Gestor de Estado, que guarda el token de acceso solo en memoria; el inicio de sesión redirige al IdP (INT-04, OIDC con código de autorización y PKCE) y la PWA entrega el código al API (POST /api/v1/sesion), que es quien lo canjea. 

Las peticiones salen por el Cliente HTTP, cuyos interceptores adjuntan el token, lo renuevan con la cookie HttpOnly y gestionan los errores 401 y 503. Toda petición pasa por el Service Worker (Workbox), que aplica Cache-First a los estáticos y NetworkOnly a la API (sin copia local de datos 

9 

personales; ver 3.5.4), sin guardar datos en Cache Storage ni IndexedDB. Al cerrar sesión, o al detectar el token expirado al abrir la aplicación, el módulo de Purga vacía ese almacenamiento local. 

## **3.2.4 Vista de Despliegue Físico** 

**Insumos de la Etapa 1:** RESTR-01, 02, 04, 05, 11, 13 y 15; RNF-01, 02, 06 y 10; EF-01 a EF-05, EF-07, EF-11 y EF-12; INT-01 a INT-08; sección 2.4 (Entorno de operación). 

**Topología.** El sistema se despliega con un Balanceador (Nginx) y tres Nodos de Aplicación en máquinas físicamente independientes (RESTR-01); cada Nodo de Aplicación es un servicio systemd con su entorno virtual de Python, sin Docker. Docker Compose [10] se usa solo para reproducir la prueba de concepto en un equipo de desarrollo (RESTR-16). El Almacén de Sesiones (Redis) y la Base de Datos (PostgreSQL) son servicios centralizados en la red privada y los comparten los tres nodos (RESTR-02, RESTR-05). No hay VPN. El modo Internet o Intranet se elige solo por configuración (RNF-09, ver 3.2.5). 

Sistemas externos (otros grupos) en modo Intranet (sin conexión). Ninguna INT usa modo diferido, porque EF-04 y EF-05 exigen bloquear el trámite y no presumir resultados. Los stubs solo se usan en pruebas (INTEGRACION_MODO=STUB, rechazado en producción). 

|**INT**|**Sistema**|**Tratamiento en**<br>**Intranet**|**Timeout**<br>**y**<br>**reintentos**<br>**(supuesto S-09)**|**Si falla**|
|---|---|---|---|---|
|**INT-01**<br>**(consumida)**|Colecturía|Disponible por<br>red interna; URL<br>interna en .env|5 s, 2 reintentos<br>con<br>espera<br>creciente|503<br>ERR_COLECTU<br>RIA_NO_DISPO<br>NIBLE; trámite<br>bloqueado, no se<br>presume<br>solvencia;<br>bitácora (EF-04)|
|**INT-02**<br>**(consumida)**|Biblioteca|Disponible por<br>red interna; URL<br>interna en .env|5 s, 2 reintentos|503<br>ERR_BIBLIOTE<br>CA_NO_DISPO<br>NIBLE; trámite<br>bloqueado<br>(EF-04)|
|**INT-04**<br>**(consumida)**|Identidad (login)|Disponible por<br>red interna; IdP<br>local sin salida a<br>internet|5 s, 0 reintentos|503<br>ERR_IDENTIDA<br>D_NO_DISPONI<br>BLE; no se crean<br>sesiones (EF-05)|
|**INT-06**<br>**(consumida)**|Identidad (altas y<br>bajas)|Disponible por<br>red interna|5 s, 0 reintentos<br>(no<br>es<br>idempotente)|ROLLBACK de<br>la BD y 503<br>ERR_IDENTIDA<br>D_NO_DISPONI<br>BLE (EF-05)|
|**INT-07**<br>**(consumida)**|Catálogos|Disponible por<br>red interna|5 s, 2 reintentos|503<br>ERR_CATALOG<br>OS_NO_DISPO<br>NIBLE; no se<br>registra|



10 

|||||adscripción sin<br>verificar (EF-12)|
|---|---|---|---|---|
|**INT-03**<br>**(ofrecida)**|Colecturía|Colecturía invoca<br>al Balanceador<br>por su dirección<br>interna,<br>con<br>certificado de la<br>CA interna|No aplica<br>invoca el exte|(la<br>rno)<br>Credencial<br>inválida:<br>401<br>ERR_CREDENC<br>IAL_SERVICIO<br>_INVALIDA<br>(EF-06);<br>BD<br>caída:<br>503<br>ERR_BD_NO_D<br>ISPONIBLE<br>(EF-03)|
|**INT-05**<br>**(ofrecida)**|Proceso de Grado|Igual que INT-03|No aplica|Igual que INT-03|
|**INT-08**<br>**(ofrecida)**|Biblioteca|Igual que INT-03|No aplica|Igual que INT-03|



Los timeouts y reintentos son supuestos (S-09, anexo «Supuestos y riesgos») hasta que cada grupo confirme su contrato. 



<!-- Start of picture text -->
Zona pública: Internet<br>CDN público HTTPS (shell) (navegador / PWA instalada)Dispositivo cliente HTTPS 443 (/apl/v1)<br>(estáticos de la PWA.<br>VITE_CDN_BASE_URL)<br>HTTPS (login OIDC)<br>Colecturia · Biblioteca ·<br>IdP grupos 1 y 3 Proceso de Grado<br>(OIDC, cuentas, catálogos) (URLs acordadas)<br>URL piblica<br>HTTPS 443 (INT-03/05/08)<br>DMZ<br>desde cada nodo: HTTPS srv-frontal<br>saliente (INT-01/02) Ubuntu Server 24.04<br>Nginx 1.26: Balanceador<br>:80 → 301 · :443 TLS 1.2/1.3<br>HTTPS salientedesde cada nodo: Certificado Let's Encrypt (ACME)Rate Limiting · cabeceras<br>(JWKS, token,<br>INT-06/07)<br>HTTPS HTTPS HTTPS (CA interna)<br>Red privada de aplicación 10.10.20.0/24<br>(sin acceso entrante desde Internet)<br>srv-app2 srv-app3 srv-app1<br>Uvicomn :8443 TLS Uvicorn :8443 TLS Uvicom :8443 TLS<br>Nodo de Aplicación 2 Nodo de Aplicación 3 Nodo de Aplicación 1<br>SQL/TLS RESP/TLS<br>Red privada de datos 10.10.30.0/24<br>srv-bd srv-redis<br>PostgreSQL. 16 :5432 Redis 7 :6380 TLS + ACL<br>hostssl, verify-full Almacén de Sesiones<br>Certificados internos (nodos, Redis, BD) emitidos por la CA interna;<br>solo el frontal usa certificado público. Las salidas de los nodos a<br>Internet se permiten únicamente hacia las URLs del .env.<br><!-- End of picture text -->

11 

_Figura 5. Despliegue físico en modo Internet: TLS público, certificado emitido por una autoridad de certificación y acceso desde cualquier red._ 

La figura muestra la topología física del modo Internet: el usuario accede por HTTPS a través de Internet; el Balanceador (Nginx) termina TLS con un certificado emitido por una autoridad de certificación pública y distribuye las peticiones entre los tres Nodos de Aplicación con la política least_conn. La sesión es compartida a través del Almacén de Sesiones (Redis) y los datos residen en el PostgreSQL central. 



<!-- Start of picture text -->
Red institucional de usuarios 10.10.10.0/24 (SIN salida a Internet)<br>Dispositivo cliente<br>con raíz de la CA interna instalada<br>(navegador / PWA)<br>HTTPS 443 (shell + /api/v1) HTTPS (login OIDC)<br>Red de aplicación 10.10.20.0/24 Red de servicios institucionales 10.10.40.0/24<br>srv-frontal (manual, una vez)emite certificados Equipo de la CA interma<br>Nginx 1.26: Balanceador + Servidor de Estáticos:443 TLS · certificado de la CA interna HTTPS 443 (INT-03/05/08) (step-ca / OpenSSL, fuera de línea) (OIDC, cuentas, catálogos)URL interma<br>Rate Limiting · cabeceras<br>Colecturia · Biblioteca ·<br>Proceso de Grado<br>HTTPS HTTPS HTTPS (URLs internas)<br>个<br>desde cada nodo: HTTPS (INT-01/02)<br>Uvicom :8443 TLSsrv-app3 Uvicom :8443 TLSsrv-app1 Uvicom :8443 TLSsrv-app2 desde cada nodo: HTTPS (JWKS, token, INT-06/07)<br>SQL/TLS RESP/TLS<br>Red de datos 10.10.30.0/24<br>srv-bd srv-redlis<br>PostgreSQL 16 :5432 hostssl Redis 7 :6380 TLS + ACL<br>Ningún componente resuelve ni contacta dominios púiblicos:<br>estáticos locales (VITE_CDN_BASE_URL, interno), IdP local y<br>sistemas de negocio por direcciones intermas (RNF-06, RESTR-04).<br><!-- End of picture text -->

_Figura 6. Despliegue físico en modo Intranet: TLS interno con CA de la institución y acceso restringido a la red universitaria._ 

La figura muestra la topología física del modo Intranet: los mismos contenedores (C4) se despliegan dentro de la red universitaria, el Balanceador termina TLS con un certificado emitido por la CA interna de la UES y el acceso queda restringido a la red institucional. La única diferencia respecto al modo Internet está en la configuración (.env y certificados); el código es idéntico (RNF-09, RESTR-13). 

#### **Riesgos de disponibilidad (puntos únicos de falla).** 

|**Componente**|**Redundancia**|**Mitigación**|**o**<br>**Impacto**|**Comportamiento**|
|---|---|---|---|---|
|||**riesgo**||**esperado**|



12 

|**Balanceador**<br>**(Nginx)**|Ninguna<br>(RESTR-01,<br>RESTR-11)||Mitigado<br>con<br>reinicio<br>automático<br>(systemd<br>Restart=always);<br>recuperación ≤ 5<br>min (RNF-02)|Sin<br>acceso<br>HTTPS a la<br>PWA ni a las<br>APIs ofrecidas;<br>los nodos y las<br>sesiones no se<br>pierden|Acceso re<br>tras el<br>(EF-02, P|staurado<br>reinicio<br>NF-02 d)|
|---|---|---|---|---|---|---|
|**Almacén**<br>**de**<br>**Sesiones (Redis)**|Ninguna||Riesgo aceptado<br>(RESTR-05)|No se puede<br>validar sesión ni<br>lista negra; sin<br>sesiones nuevas|Falla cerr<br>ERR_SES<br>NO_DISP<br>; no se<br>ninguna<br>protegida<br>PNF-02 c)|ada: 503<br>IONES_<br>ONIBLE<br>autoriza<br>acción<br>(EF-11,<br>|
|**Base de Datos**<br>**(PostgreSQL)**|Ninguna||Riesgo aceptado<br>(RESTR-02)|Sin escrituras ni<br>datos<br>verificados;<br>también<br>las<br>fotos, porque se<br>guardan<br>en<br>BYTEA|503<br>ERR_BD<br>SPONIBL<br>confirma<br>escritura;<br>recuperaci<br>automátic<br>restablece<br>(EF-03, P|_NO_DI<br>E; no se<br>ninguna<br>ón<br>a<br>al<br>rla<br>NF-02 b)|
|**Servidor**<br>**de**<br>**Estáticos / CDN**|Ninguna<br>Intranet|en|Mitigado:<br>la<br>PWA<br>usa<br>recursos<br>empaquetados y<br>el caché del<br>Service Worker<br>(RESTR-08)|Sin<br>actualizaciones<br>de la interfaz|La PW<br>cargando<br>caché<br>PNF-05)|A sigue<br>desde<br>(EF-07,|



Los Nodos de Aplicación no son punto único de falla: con least_conn, el Balanceador deja de enrutar a un nodo caído y las sesiones se conservan en Redis (RNF-01, EF-01, PNF-02 a). 

## **3.2.5 Diseño de Configurabilidad e Instalabilidad Segura** 

**Insumos de la Etapa 1:** RNF-08 y RNF-09; EF-08 y EF-09; RESTR-07, RESTR-13, RESTR-15 y RESTR-16. 

### 3.2.5.1 Esquema de configuración (.env) 

Cada servidor tiene un único archivo .env, y el modo de operación se elige solo con sus valores (RNF-09): para pasar de Internet a Intranet no se edita código. El anexo .env.example se versiona sin valores reales; el .env nunca se versiona. Los comentarios van en línea propia porque systemd no admite comentarios al final de un valor. 

|**Grupo**|**Variables**||**Observaciones**|
|---|---|---|---|
|**Modo y**<br>**entorno**|<br>APP_ENV_MODE,<br>APP_FQDN,|APP_ENTORNO,<br>APP_NODE_ID,|Modo: INTERNET o INTRANET.<br>Entorno: PRODUCCION, PRUEBAS o<br>DESARROLLO (el script de poblado|



13 

||ACME_EMAIL|solo corre fuera de producción).<br>APP_NODE_ID lo ajusta el instalador<br>al nombre de cada nodo.|
|---|---|---|
|**Topología**|NODOS_APP, NODOS_SAN_COMUN|Exactamente 3 nodos (RESTR-01). El<br>nombre común va en el certificado de<br>cada nodo y el Balanceador lo verifica.|
|**Base de**<br>**datos**|DB_HOST, DB_PORT, DB_NAME,<br>DB_USER, DB_PASS, DB_SSLMODE,<br>DB_SSLROOTCERT|DB_USER=app_user<br>(mínimo<br>privilegio); DB_SSLMODE=verify-<br>full. El usuario de migraciones no va en<br>el .env.|
|**Almacén**<br>**de**<br>**sesiones**|REDIS_HOST,<br>REDIS_PORT,<br>REDIS_PASS,<br>REDIS_TLS,<br>REDIS_CA_FILE|Con contraseña y TLS (RESTR-05).|
|**Identidad**<br>**(INT-04,**<br>**06, 07)**|AUTH_ISSUER,<br>AUTH_JWKS_URL,<br>AUTH_AUDIENCE, AUTH_CLIENT_ID,<br>AUTH_ACCESS_TTL_MIN<br>(15),<br>AUTH_REFRESH_TTL_HOURS<br>(8),<br>SESSION_TTL_SECONDS<br>(28800),<br>IDENTIDAD_API_URL,<br>CATALOGOS_API_URL||
|**Sistemas**<br>**externos**<br>**(INT-01,**<br>**02)**|COLECTURIA_API_URL,<br>COLECTURIA_API_TOKEN,<br>BIBLIOTECA_API_URL,<br>BIBLIOTECA_API_TOKEN,<br>INTEGRACION_MODO,<br>INTEGRACION_TIMEOUT_MS (5000),<br>INTEGRACION_REINTENTOS_GET (2)|Los tokens los entrega cada grupo.<br>INTEGRACION_MODO=STUB solo<br>se admite fuera de producción. INT-06<br>nunca reintenta.|
|**Seguridad**<br>**y reglas**|CORS_ALLOWED_ORIGINS,<br>FOTO_MAX_MB<br>(5),<br>RATE_LOGIN_POR_MIN<br>(5),<br>RATE_API_POR_SEG (30)|CORS con lista blanca, nunca *. El Rate<br>Limiting se aplica solo en el<br>Balanceador (ver 3.2.6) El DDL fija el<br>tope físico de 20 MiB.|
|**Estáticos**<br>**(RESTR-**<br>**09)**|VITE_CDN_BASE_URL|CDN público en Internet; servidor de<br>estáticos propio en Intranet.|



Fragmento representativo de los secretos y sus placeholders: 

DB_USER=app_user DB_PASS=__DB_PASS_GENERAR__ REDIS_PASS=__REDIS_PASS_GENERAR__ COLECTURIA_API_TOKEN=__PROPORCIONADO_POR_COLECTURIA__ BIBLIOTECA_API_TOKEN=__PROPORCIONADO_POR_BIBLIOTECA__ 

### 3.2.5.2 Variables que cambian entre modos 

|**Variable**|**Modo Internet**|**Modo Intranet**|
|---|---|---|
|**APP_ENV_MODE**<br>**AUTH_*,**<br>**IDENTIDAD_API_URL,**|INTERNET<br>IdP en internet|INTRANET<br>IdP dentro de la red|



14 

|**CATALOGOS_API_URL**||privada|
|---|---|---|
|**COLECTURIA_API_URL,**<br>**BIBLIOTECA_API_URL**|URLs acordadas para<br>internet|URLs internas|
|**VITE_CDN_BASE_URL**|CDN público|Servidor de estáticos<br>propio|
|**CORS_ALLOWED_ORIGINS**|Dominio público|FQDN interno|
|**Certificado del Balanceador**|Let's Encrypt (ACME)|CA interna|
|**DB_*, REDIS_*, TTL, límites**|Sin cambio|Sin cambio|



La PWA no se recompila por modo: el instalador publica un config.json (sin secretos) con el modo, la URL de estáticos y los datos públicos del IdP, y la PWA lo lee al arrancar. Así el mismo build sirve en ambos modos (RNF-09). 

### 3.2.5.3 Validación del .env y configuración inválida (EF-08) 

Primero, el instalador valida el .env: variables obligatorias presentes, valores numéricos enteros, URLs que comienzan con https://, modos permitidos, DB_USER=app_user, SESSION_TTL_SECONDS igual a AUTH_REFRESH_TTL_HOURS por 3600, exactamente 3 nodos y existencia de ca-raiz.crt. También rechaza INTEGRACION_MODO=STUB con APP_ENTORNO=PRODUCCION y los tokens externos sin completar. Si algo falla, lista las claves erróneas sin imprimir valores y termina sin modificar el sistema. 

Tras cada despliegue correcto, el instalador guarda .env.ultimo-valido. Si un nodo no responde en /salud después de aplicar un cambio, restaura esa copia y se detiene con el aviso de no continuar con el siguiente nodo. 

### 3.2.5.4 Política de gestión de secretos 

.env está en .gitignore; solo se versiona .env.example, sin valores reales. 

Cada secreto aleatorio tiene su propio placeholder (__DB_PASS_GENERAR__, __REDIS_PASS_GENERAR__) y el instalador del primer nodo genera todos con openssl rand -hex 24, distintos entre sí. Si queda alguno sin reemplazar, el script se detiene. 

Las credenciales de servicio salientes (Colecturía y Biblioteca) y el secreto de cliente OIDC (AUTH_CLIENT_SECRET) los entrega cada grupo; no se generan. 

Las claves de los clientes de servicio que nos invocan (RN-21, AJ-15) las genera el instalador del primer nodo con openssl rand. En la BD solo se guarda el hash Argon2id y el texto plano se muestra una única vez para entregarlo por canal seguro; para rotar una clave se genera otra y se sustituye el hash. 

ADMIN_DATABASE_URL (usuario de migraciones) nunca va en el .env: se pasa por variable de entorno solo al ejecutar el instalador. 

.env queda con propietario del usuario de servicio y chmod 600; las llaves TLS también chmod 600. 

Como los tres nodos comparten credenciales, el .env se copia entre servidores únicamente por canal seguro (scp con llave). 

Ningún log, bitácora ni respuesta de error incluye secretos. 

Para rotar una contraseña se cambia el .env y se reejecuta el instalador, que resincroniza el rol con ALTER ROLE. 

15 

### 3.2.5.5 Script de instalación (install.sh) en pseudocódigo 

El script completo se entrega como anexo. Se ejecuta como root, servidor por servidor, con --primernodo, --nodo o --balanceador (y --dev solo para desarrollo). 

inicio = ahora() 

1. VERIFICAR dependencias (openssl, curl, systemctl; psql y python3 en nodos; nginx en el Balanceador) SI falta alguna ENTONCES abortar con mensaje claro FIN SI CREAR usuario de servicio SI NO existe 2. CONFIGURAR .env SI NO existe .env ENTONCES SI rol != primer-nodo ENTONCES abortar (copiar el .env del primer nodo) FIN SI copiar .env.example con permisos 600 salir pidiendo completar valores propios FIN SI fijar propietario y chmod 600 SI quedan placeholders _GENERAR__ ENTONCES SI rol != primer-nodo ENTONCES abortar FIN SI reemplazar CADA uno por un secreto aleatorio distinto FIN SI SI rol es nodo ENTONCES ajustar APP_NODE_ID al nombre del servidor FIN SI VALIDAR .env (sección 3.2.5.3) SI es inválido ENTONCES abortar sin tocar nada FIN SI 3. BACKEND (nodos) copiar el código crear el venv SI NO existe instalar dependencias (desde wheelhouse local si existe, para Intranet sin internet) 4. BASE DE DATOS (solo --primer-nodo, UNA sola vez), con el usuario de migraciones CREAR rol app_user SI NO existe (contraseña por variable de entorno) ALTER ROLE app_user con la contraseña del .env aplicar la migración (schema_v2.sql idempotente, o Alembic upgrade head) CREAR clientes de servicio que falten (hash Argon2id) mostrar su clave una sola vez // app_user se crea ANTES del DDL; el script de poblado NO se ejecuta 5. CERTIFICADOS TLS (nodos: siempre CA interna; Balanceador: según modo) SI --dev ENTONCES autofirmado con subjectAltName (solo desarrollo) SINO SI ya existen certificado y llave ENTONCES avisar si vencen en menos de 30 días NO regenerar SINO SI Balanceador e INTERNET ENTONCES solicitar certificado público (ACME / Let's Encrypt) SINO generar llave y CSR (con el nombre del servidor y el nombre común de los nodos) pedir firmarlo con la CA interna salir con código 2 // al repetir, continúa FIN SI 6. DESPLEGAR NODO: escribir el servicio systemd reiniciar SOLO este nodo esperar GET /api/v1/salud (hasta 60 s) SI no responde ENTONCES restaurar .env.ultimo-valido avisar: NO continuar con el siguiente nodo SINO guardar .env.ultimo-valido FIN SI BALANCEADOR: publicar la PWA y config.json generar nginx.conf con los 3 nodos (least_conn), TLS, Rate Limiting, cabeceras de seguridad y estáticos ejecutar nginx -t SI falla ENTONCES conservar la configuración anterior 

16 

SINO 

recargar nginx (reload, no restart) FIN SI 7. IMPRIMIR duración = ahora() - inicio advertir si supera 30 minutos (RNF-08) 

La figura resume el flujo de decisión del instalador: verifica prerrequisitos, genera o reutiliza secretos, crea app_user y aplica el DDL con el usuario de migraciones, protege los archivos sensibles, instala el servicio systemd de cada Nodo de Aplicación y deja el servicio activo de forma idempotente. En la figura, los roles bd y redis preparan los servidores de PostgreSQL y Redis antes del primer nodo. 



<!-- Start of picture text -->
install.sh -rol <bd | edis | primer-nodo | nodo | balanceador><br>t0 = ahora()<br>1. Verificación previa (sin can<br>Verificar dependencias del rol<br>(openssl, ur, systemt, pyton3.12, psql, nginx, redis-server)<br>Cargar .env CANDIDATO en memoria<br>(o .env.example si no existe .env)<br>VALIDAR canndidato (EF-08):<br>claves obligatorias, tipos, ngos, URL hps/<br>modo INTERNETINTRANET, 3 nodos, placcholders<br>¿candidato válido?<br>Listar CLAVES erróneas (sin valores);<br>:Registrar CONFIG_RECHAZADA (si la BD es accesible)<br>2. Secretos y archivos sensibles<br>¿quedan placcholders *_GENERAR<br>rol = primer-nodo o bd<br>Generar CADA secreto con Abortar: copiar el env del primer nodo<br>openssl rand -hex 32 (distintos)<br>Escribir env (propictario camne:carme, chmod 600)<br>y llaves TLS (chmod 600)<br>3. Acciones del rol (idempotentes)<br>redis<br>Instalar Redis 7 SI NO existe; Continúa en 4 Publicar PWA + config.json;<br>:sslmon, hostssl n pg_ hba (solo red de app); :tls-port 6380, port 0, ACL usuario app; :Generar nginx.conf (3 nodos, least_conn, TLS,<br>:CREAR rol migrador y BD SI NO existen limit_req, cabeceras, JSON de error)<br>Continúa en 4 fallanginx tok<br>Conservar configuración anterior nginx -s reload (sin cortar conexiones)<br>个<br>rol es primer-nodo o nodo?<br>si<br>4. Despliegue gradual del nodo<br>Respaldar env vigente como env.anterior<br>Reiniciar SOLO este nodo (systemd)<br>Esperar GET /api/v1/salud (hasta 60 s)<br>¿responde 200?<br>Resturar env.anterior y reiniciar Guardar .env como .env.ultimo-valido<br>Verificar salad de moevo<br>Salir con código 3: NO continar con l siguinte nodo<br>Re   itoa<br>(actor SO, hash anterior/nuevo, sin secretos)<br>Imprimir duración = ahora()-0;<br>advertir si > 30 min (RNF-08)<br><!-- End of picture text -->

17 

_Figura 7. Flujo del script de instalación (install.sh): idempotente, por rol de nodo y verificable._ 

3.2.5.6 Cumplimiento de los requisitos 

|**Requisito**|**Mecanismo**|
|---|---|
|**Idempotencia**<br>**(EF-09, RNF-08)**|El .env y los secretos se generan solo si no existen; el rol se crea solo si no existe;<br>la migración es idempotente; los clientes de servicio se crean solo si faltan; los<br>certificados no se regeneran; los datos nunca se borran. Una instalación<br>interrumpida se reanuda ejecutando de nuevo el mismo comando.|
|**Mínimo**<br>**privilegio**<br>**y**<br>**orden**|app_user se crea con el usuario de migraciones antes del DDL; app_user no<br>migra ni modifica el esquema.|
|**Protección de**<br>**archivos**|.env y llaves con propietario correcto y chmod 600.|
|**Varios nodos**|Migración una sola vez (--primer-nodo); reinicio nodo por nodo con verificación<br>de salud antes de continuar (EF-01, RNF-01).|
|**Modo Internet o**<br>**Intranet**|Misma lógica; solo cambian los valores del .env y el origen del certificado del<br>Balanceador (RNF-09).|
|**Balanceador**<br>**único**<br>**(RESTR-11)**|nginx -t antes de recargar y recarga en lugar de reinicio. Con max_fails=1 y<br>fail_timeout=10s, el Balanceador deja de enrutar a un nodo caído en menos de<br>10 s (RNF-01); solo se reintenta ante errores de conexión, nunca ante respuestas<br>5xx, para no duplicar escrituras.|
|**Configuración**<br>**inválida (EF-08)**|Validación previa sin imprimir valores y restauración de .env.ultimo-valido.|
|**Tiempo**<br>**de**<br>**instalación**<br>**(RNF-08)**|El script imprime su duración y advierte si supera 30 minutos.|



#### **Pasos manuales, modo Intranet:** 

Completar el .env en el primer nodo y copiar ca-raiz.crt a /etc/ssl/carne. 

Ejecutar install.sh --primer-nodo (con ADMIN_DATABASE_URL). 

En los nodos 2 y 3: copiar el .env y ca-raiz.crt y ejecutar install.sh --nodo. 

En el servidor Nginx: ejecutar install.sh --balanceador. 

Firmar con la CA interna los CSR que generaron los pasos 2 a 4, copiar server.crt a cada servidor y repetir el script en él. 

## **3.2.6 Diseño Transversal de Seguridad (Autenticación, Autorización y** 

## **Cifrado)** 

**Insumos de la Etapa 1:** RNF-04, RNF-05, RNF-10 y RNF-11; EF-05, EF-06 y EF-11; RN-13, RN-19 y RN-21; RESTR-05, RESTR-14 y RESTR-15. 

Esta sección concentra las decisiones de seguridad que atraviesan todos los componentes: autenticación, autorización, protección de sesión, cifrado en tránsito y en reposo, y control de abuso. Responde a RNF-04 (comunicación y acceso), RNF-05 (sesión compartida), RNF-10 (manejo de errores) y RNF-11 (control de acceso), a EF-05, EF-06 y EF-11, y a los controles de OWASP Top 10:2025 [2] y OWASP ASVS 5.0.0 [17]; cada mecanismo cita el requisito o la regla que lo origina. 

18 

### 3.2.6.1 Autenticación 

La autenticación de usuarios se delega al IdP de la institución mediante OpenID Connect [5] con flujo de código de autorización y PKCE (INT-04). La PWA nunca maneja contraseñas: redirige al usuario al IdP y recibe un código de un solo uso que entrega al API (POST /api/v1/sesion). El API es un cliente confidencial (AJ-20): canjea el código en el backend con su client_secret y el code_verifier, de modo que el token de refresco nunca llega a JavaScript (v5.0.0-10.2.1). Quien emite los tokens es el IdP; quien los valida es cada Nodo de Aplicación, con la clave pública del IdP (JWKS en caché), por lo que no existe un secreto de firma compartido entre nodos (v5.0.0-9.1.1, v5.0.0-9.2.1). El token de acceso es un JWT de 15 minutos y el de refresco dura 8 horas (supuesto S-05); la entrada de sesión en el Almacén de Sesiones dura lo mismo que el token de refresco (SESSION_TTL_SECONDS = 28 800). 

**Almacenamiento del token en la PWA.** El token de acceso vive solo en memoria de la pestaña; el token de refresco y el identificador de sesión (sid) viajan en cookies HttpOnly, Secure y SameSite=Strict, con prefijo __Host- (v5.0.0-3.3.1, v5.0.0-3.3.2, v5.0.0-3.3.4). XSS se mitiga con Content-Security-Policy sin scripts en línea y porque ningún token queda en localStorage, sessionStorage, IndexedDB ni Cache Storage; CSRF se mitiga con SameSite=Strict y la cabecera X- Requested-With obligatoria en POST /sesion/renovar y POST /sesion/cierre, que son las únicas rutas que se autentican con cookie. 

Los sistemas externos que invocan las interfaces ofrecidas (INT-03, INT-05 e INT-08) se autentican con una credencial de servicio por cliente (RN-21, AJ-15): una clave aleatoria enviada en Authorization: Bearer, de la que la BD solo guarda el hash Argon2id. No es un JWT ni expira; el control es la revocación (activo = false), que surte efecto en la siguiente petición. Nunca se usan credenciales de usuario. El despliegue final no usa Docker: las llamadas entre el Balanceador, los Nodos de Aplicación, PostgreSQL y Redis viajan por la red privada con TLS y certificados de la CA interna (v5.0.0-12.3.3), y toda petición externa pasa por el Balanceador. 

### 3.2.6.2 Sesión y revocación distribuida 

La sesión no vive en un solo nodo: el backend mantiene en el Almacén de Sesiones (Redis) un registro sesion:{sid} por sesión. El sid lo genera el backend (UUID v4) al crear la sesión, no se deriva del token, y guarda el sub, el rol y el jti del token de acceso vigente. Como los tres Nodos de Aplicación comparten el mismo Almacén, un cierre de sesión, un cambio de rol o la inactivación del titular surten efecto inmediato sin importar qué nodo atienda la siguiente petición (RNF-05, RESTR-05, v5.0.0-7.4.1). El cierre elimina sesion:{sid}, con lo que queda invalidada toda la familia de tokens, y además escribe revocado:{jti} con TTL igual a la vida restante del token de acceso, para responder 401 ERR_TOKEN_REVOCADO. 

La renovación del access token (INT-09) exige una sesión vigente en el Almacén de Sesiones y un refresh token válido en la cookie; el nuevo access token reutiliza el mismo sid, por lo que la revocación sigue cubriendo la sesión completa. Si el Almacén de Sesiones no responde, la API falla cerrada con 503 ERR_SESIONES_NO_DISPONIBLE (EF-11): nunca se acepta una sesión no verificable. 

### 3.2.6.3 Autorización y control de acceso 

La autorización es por rol (RBAC): Usuario (Estudiante, Docente, Empleado), Encargado y los servicios externos, cada uno con su conjunto de operaciones permitido. El rol viaja en el JWT pero se verifica contra el registro de sesión en cada petición, de modo que una revocación o cambio de rol se aplica sin esperar la expiración del token. Las rutas del API declaran el rol mínimo requerido y el middleware rechaza con 403 ERR_ACCESO_DENEGADO cualquier acceso fuera de alcance (v5.0.08.2.1, v5.0.0-8.2.2); el Encargado opera sobre cualquier titular, el Usuario solo sobre su propio expediente, fotografía y carné (RN-25, AJ-13), y los servicios externos solo sobre los endpoints que tienen concedidos. 

El control de tasa (Rate Limiting) se aplica solo en el Balanceador, por IP (AJ-08): 5 peticiones por minuto en POST /api/v1/sesion (RATE_LOGIN_POR_MIN) y 30 por segundo en el resto del API 

19 

(RATE_API_POR_SEG). Al excederse, el Balanceador responde 429 ERR_DEMASIADAS_PETICIONES con el formato único de error. Se eligió el Balanceador porque es el único punto de entrada y evita mantener contadores compartidos entre los tres nodos; el API no repite el control. Mitiga fuerza bruta y abuso (OWASP A07:2025, v5.0.0-6.3.1) y sus límites se ajustan con los resultados de PNF-01 y PNF-06. 

### 3.2.6.4 Cifrado y protección de datos 

En tránsito, toda comunicación usa TLS 1.2 como mínimo, con TLS 1.3 preferido (v5.0.0-12.1.1, v5.0.0-12.2.1): el Balanceador termina TLS con certificado de Let's Encrypt [13] en Internet y de la CA interna en Intranet (RESTR-15), redirige el puerto 80 a HTTPS con 301 y las conexiones hacia los nodos, PostgreSQL (sslmode=verify-full) y Redis usan TLS con autenticación. El certificado autofirmado queda limitado a desarrollo (--dev), porque el Service Worker no se registra con un certificado no confiable. En reposo, las contraseñas y secretos nunca se guardan en claro: la contraseña de app_user y la de Redis las genera el instalador, las claves de los clientes de servicio se almacenan solo como hash Argon2id (v5.0.0-11.4.2) y el .env queda con permisos 600. 

**Controles perimetrales.** El Balanceador añade Strict-Transport-Security (max-age de un año), Content-Security-Policy (con frame-ancestors 'none'), X-Content-Type-Options: nosniff y X-FrameOptions: DENY (v5.0.0-3.4.1, v5.0.0-3.4.3, v5.0.0-3.4.4, v5.0.0-3.4.6). CORS usa una lista blanca por entorno (CORS_ALLOWED_ORIGINS), nunca el comodín (v5.0.0-3.4.2). Las respuestas con datos personales llevan Cache-Control: no-store (v5.0.0-14.3.2). 

Las fotografías se almacenan en PostgreSQL como BYTEA y solo se sirven a través del API con autorización del titular o del Encargado; nunca se exponen por una URL pública directa. Los datos personales se limitan a los necesarios para el trámite (principio de minimización) y la bitácora de auditoría registra actor, acción, entidad e IP sin incluir secretos ni tokens. 

### 3.2.6.5 Validación, errores y anti-inyección 

Toda entrada se valida en el borde con esquemas estrictos (tipos, longitudes, catálogos) antes de llegar a la lógica de dominio; las consultas usan parámetros ligados, por lo que no hay concatenación de SQL (OWASP A05:2025, v5.0.0-1.2.4). Las fotografías se validan por tamaño y por contenido real, no solo por extensión (v5.0.0-5.2.1, v5.0.0-5.2.2). Las respuestas de error usan el catálogo canónico de §3.4.1.2 y nunca filtran trazas, consultas ni datos internos (RNF-10, OWASP A10:2025, v5.0.0-16.5.1); las condiciones previstas responden 4xx o 503, nunca 500, y los errores 5xx se registran en bitácora con el X-Request-Id para correlación. 

### 3.2.6.6 Trazabilidad con requisitos 

|**Amenaza / requisito**|**Mecanismo**|**Verificación**|
|---|---|---|
|**Robo de sesión o de tokens**<br>**(A07:2025)**|Token de acceso en memoria;<br>refresco en cookie HttpOnly,<br>Secure y SameSite=Strict;<br>JWT de 15 min; revocación en<br>el Almacén de Sesiones|PNF-06, DS-01.10|
|**Fuerza bruta en el inicio de**<br>**sesión (A07:2025)**|Rate Limiting por IP en el<br>Balanceador (5 por minuto en<br>POST /sesion)|PNF-06 (429), DS-01.15|
|**Escalada de privilegios y**<br>**acceso a recursos ajenos**<br>**(A01:2025)**|RBAC por ruta, RN-25 (titular<br>tomado del token) y<br>verificación de sesión en cada<br>petición|DS-01.9, DS-02.32, DS-03.4,<br>DS-03.17,<br>DS-04.22,<br>DS-06.24; matriz §3.5.2|
|**Inyección SQL (A05:2025)**|Consultas<br>parametrizadas<br>(SQLAlchemy) y validación de|DS-02.6, DS-02.9, DS-03.8;|



20 

||esquemas|ST-11 a ST-16|
|---|---|---|
|**Exposición de datos y fallas**<br>**criptográficas (A04:2025)**|TLS<br>obligatorio,<br>hash<br>Argon2id, minimización de<br>datos, bitácora sin secretos|PNF-06, revisión §3.2.5.4|
|**Configuración**<br>**insegura**<br>**(A02:2025)**|Validación del .env, permisos<br>600, cabeceras de seguridad y<br>CORS con lista blanca|PNF-03, PNF-04, PNF-06|
|**Manejo de condiciones**<br>**excepcionales (A10:2025)**|Manejador global de errores;<br>503 controlado ante fallas<br>previstas; falla cerrada sin<br>Almacén de Sesiones|PNF-02 (b) y (c)|
|**Registro**<br>**y**<br>**auditoría**<br>**insuficientes (A09:2025)**|bitacora_auditoria de solo<br>adición, con actor, IP y<br>request_id|DS-06.1, DS-07.2, DS-16.15,<br>DS-16.16|
|**Uso de una sesión revocada en**<br>**otro nodo**|sid generado por el backend y jti<br>vigente en el Almacén de<br>Sesiones compartido|PNF-02 (c), PNF-06|



## **3.3 DISEÑO DE DOMINIO, BASE DE DATOS Y POBLADO MASIVO SINTÉTICO** 

## **3.3.1 Modelo de Dominio UML** 

**Insumos de la Etapa 1:** actores y RF-01 a RF-20; RN-01 a RN-24 y RN-25; CU-01 a CU-14 (entidades y atributos). 

El modelo de dominio captura las entidades del negocio y sus relaciones sin comprometer el almacenamiento físico. Las entidades principales son: **Titular** (persona registrada: estudiante, docente o empleado), **Cuenta** (credencial de acceso del titular), **DatosAcadémicos** (expediente académico del estudiante), **FranjaAtención** y **CitaFoto** (agenda presencial), **Fotografía** y su **Archivo** (imagen y binario), **Carné** (documento emitido), **CartaEgresado** (constancia) y **BitácoraAuditoría** (registro de solo adición). Los **ClientesServicio** representan a los sistemas externos autorizados a invocar la API. 

Las invariantes de negocio se expresan como reglas sobre las entidades: un Titular solo puede estar Activo o Inactivo (RN-01); solo un titular Activo con datos completos y fotografía confirmada puede recibir carné (RN-11); una renovación de foto exige solvencia del derecho de carné (RN-05 y CA-05.1); una Carta de egresado exige CUM ≥ 7.0 (RN-18); y toda operación sensible queda registrada en la Bitácora (RF-13). La figura muestra las clases de dominio con sus atributos clave y relaciones de asociación/composición. 

21 



<!-- Start of picture text -->
wenumeratione enumerations merations ClienteServicio<br>ansbuto tipo de TitslarESTUDIANTETipoTitular atrbuto estado de TiularEstadoTitularACTIVO ENCARGADOUSUARIORol - credencial_hash : texto- activo : booleano- nombre : texto<br>DOCENTE INACTIVO ADMINISTRADOR<br>EMPLEADO 个<br>0.*<br>Titular Cuenta BitacoraAuditoria «solo adición»<br>- identificador : texto (único) 0..1 - sub : texto (ldP) 0.* - evento : texto<br>- tipo : TipoTitular - rol : Rol - resultado : texto<br>- estado : EstadoTitular - activa : booleano - entidad, entidad_id<br>- ultimo_acceso_en : fecha - ip_origen : dirección IP<br>- correo, teléfono, dirección cea  ce : eoeor -<br>- facultad, escuela, carrera : código<br>CitaFoto FranjaAtencion<br>0..1 (solo estudiantes) 0..* - estado : EstadoCita 0.. - fecha, hora_inicio, hora_fin<br>DatosAcademicos Carne Fotografia<br>- calidad : CalidadAcademica - codigo : texto (único) 0.* - formato : JPG | PNG - solicitada_en : fecha y hora - cupos_ocupados : entero (≤ cupo_max)<br>- cum : decimal [0.0, 10.0] - tipo_tramite : EMISION | RENOVACION - estado : EstadoFoto<br>- carera_finalizada : booleano (nullable) - estado : EstadoCame - es_activa : booleano<br>- cuota_mensual : decimal moreo : eoecma - - origen : OrigenFoto<br>- fecha_vencimiento : fecha<br>- datos_qr : texto CartaEgresado<br>0.* - numero : texto (único)<br>- cum_al_emitir : decimal<br>FotografiaArchive - calidad_al_emitir : texto- fecha_emision : fecha<br>«enumeratione enumeratione - contenido : binario<br>CalidadAcademica EstadoCarne - checksum_sha256 : texto<br>ESTUDIANTE EMITIDO<br>EGRESADO VENCIDO<br>GRADUADO SUSTITUIDO<br>ANULADO<br><!-- End of picture text -->

_Figura 8. Modelo de dominio UML: entidades del negocio, atributos clave y cardinalidades._ 

Los agregados del dominio son: el expediente del titular (Titular + DatosAcadémicos + Fotografías + Citas), el carné (Carné + Fotografía + Titular) y la carta de egresado (CartaEgresado + Titular + DatosAcadémicos). Cada agregado garantiza sus invariantes en una única transacción; por ejemplo, la emisión de carné verifica titular, solvencia y foto en la misma unidad de trabajo. 

## **3.3.2 Modelo Relacional Físico** 

**Insumos de la Etapa 1:** entidades del modelo de dominio (3.3.1) y RN con unicidades, cupos y dominios de estado. 

El modelo relacional traduce las entidades de dominio a once tablas en PostgreSQL 16. El diseño está normalizado hasta 3FN: los datos académicos viven en su propia tabla para no duplicar información del titular; las fotografías separan metadatos (fotografias) del binario (fotografia_archivos) para permitir la verificación de integridad y la descarga diferida; y la bitácora es de solo adición (sin UPDATE ni DELETE para app_user). Las claves primarias son BIGINT IDENTITY y las relaciones se expresan con llaves foráneas con borrado restringido. 

Las restricciones más relevantes son: unicidad del identificador institucional y del código de carné, una sola fotografía activa por titular, un solo carné emitido vigente por titular, una sola carta por titular, el CUM dentro de [0.0, 10.0] y los dominios de estado/tipo limitados por CHECK. Los índices cubren las consultas frecuentes: titular por tipo/estado, franjas por fecha, citas por franja y titular, carnés por código/estado/vencimiento y bitácora por fecha/evento/entidad. La figura muestra el diagrama entidad –relación con todas las llaves y cardinalidades. 

22 



<!-- Start of picture text -->
bitacora_anditoria (solo INSERT/SELECT) clientes_servicio<br> BIGINT PK creado_en TIMESTAMPTZ  BIGINT PK nombre VARCHAR(30) UQ<br>actor_coema_id FK � caensas NULL actor_servicio_id FK � clientes_servicio NULL credencia_hesh VARCHAR(255) activo BOOLEAN DEF TRUE<br>eveto VARCHAR(S0), resultado entidad, ertidad_id creado_en, modificado_en<br>detalle JSONB p_origen INET, request_id UUID<br>Y0.<br> BIGINT PKactiva BOOLEAN DEF TRUEcreado_et, modificado_entitular_id FK → titalares NULLcuentasultimo_accrso_en TIMESTAMPTZip_origen INETrol VARCHAR(20) CKsub VARCHAR(255) UQ creada_por FK  cuentas, Ip_orige BIGINT PKfranja_dFK→ franjas_atencioncompeobante VARCHAR(20) UQcitas_fototitalar_id FK  titularesestado VARCHAR(20) CKsolicitda_en, atendida_en cupo_max INTEGER CK > 0 BIGINT PKactivo BOOLEAN DEF TRUEfranjas_atencioncreado_enfecha DATE, hora_inicio/fin TIME<br>UQ: tinlar_id (1:1 si no es nulo)<br>0..1<br> BIGINT PK titularesidentificador VARCHAR(20)UQ d BIGINT PK fotografiastitolar_id FK  titulares<br>none_completo VARCHAR(150)tipo VARCHAR(20) CK correo, elefono, direccionestado VARCHAR(20) CK a.+ formato VARCHAR(10) CKorigen VARCHAR(20) CK tamano_byws BIGINT CK ≤ 20 MiBestado VARCHAR(20) CK fotografia_if BIGINT PK FK  fotograflasfotografia_archivoscontenido BYTEA<br>facultad_codigo, escuela_codigo, carrera_codigo creado_en, modificado_en TIMESTAMPTZ es_activa BOOLEAN cita_id FK � citas_foto NULL checksum_sha256 CHAR(64) ON DELETE CASCADE<br>creado_por, modificado_por FK  cuentas ip_origm INET subida_por, confirmada_por F  cuentas confirmada_en TIMESTAMPTZ<br>IDX:uq_tiular_identificadr Ix_tinular_ipo_estado UQ parcial: una foto activa por titalar (uq_foto_activa_titular)<br>creado_n,modificado_en, ip_origencum NUMERIC(3,1) CK (0.0,10.0]couota_mensal NUMERIC(10,2)titalar_id BIGINT PK FK  tlaresdatos_academicoscanera_finalitada BOOLEAN NULLcalidad VARCHAR(20) CKmodlficado_por FK – centas sustido_por F -cares NULLtitular_ld FK  tulares BIGINT PKtipo_tramite VARCHAR(20) CK cartesa.codigo VARCHAR(10) UQfotografia_id FK �fotografiasestado VARCHAR(20) CK<br>fecha_emision, feche_vencimiento momo_derecho NUMERIC(10,2)<br>datos_qr TEXT,emitido_por FK-cuentas ip_origen, creado_en<br>cartas_egresado UQ parcial: un carmé EMITIDO vigemme por titular<br> BIGINT PK numero VARCHAR(30) UQ<br>titalar_ id FK  titslaes calidad_al_emitir VARCHAR(20)<br>cum_al_emitir NUMERIC(3,1) CK ≥ 7.0 fecha_emision TIMESTAMPTZ<br>Idempoomcy_key UUID UQ NULL emitida_por FK → cuentas, Ip_origen<br><!-- End of picture text -->

_Figura 9. Modelo relacional físico: once tablas, llaves primarias, foráneas e índices._ 

## **3.3.3 Diccionario de Datos, Script DDL y Mínimo Privilegio** 

**Insumos de la Etapa 1:** tablas del modelo relacional (3.3.2), RN-01 a RN-25 y EF-03, EF-08, EF-10 y EF-13. 

El diccionario de datos documenta cada columna de las once tablas: su tipo, nulabilidad, clave (PK/FK) y descripción de negocio. Los tipos siguen la convención del motor: BIGINT para identificadores, VARCHAR para catálogos y textos cortos, TEXT para descripciones largas, DATE/TIMESTAMPTZ para fechas, NUMERIC para valores, BOOLEAN para indicadores, INET para direcciones IP y BYTEA para el binario de las fotos. Las columnas de auditoría (creado_en, modificado_en, ip_origen, creado_por, modificado_por) se repiten de forma uniforme en las tablas transaccionales. La columna Descripción cita la regla de negocio relacionada (RN-XX, EF-XX, CU-XX/FA-Xx o AJ-XX) y, cuando aplica, la restricción física; los CHECK, UNIQUE y claves foráneas se verifican en el DDL de la sección 3.3.3.2. 

### 3.3.3.1 Diccionario de Datos 

### _3.3.3.1.1 Titulares (titulares)_ 

|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|---|---|---|---|---|---|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**identificador**|VARCHAR(2<br>0)|No|UNIQUE;<br>NOT NULL|CU-03, FA-3a|identificador<br>institucional<br>único<br>(CU-03/FA-3<br>a)|
|**tipo**|VARCHAR(2<br>0)|No|CHECK;<br>NOT NULL|—|dominio de<br>tipos (RF-02)|
|**estado**|VARCHAR(2<br>0)<br>(def.|No|NOT NULL|RN-01|RN-01: inicia|



23 

||'ACTIVO')||||Activo|
|---|---|---|---|---|---|
|**nombre_com**<br>**pleto**|VARCHAR(1<br>50)|No|NOT NULL|—|Nombre<br>completo del<br>titular|
|**fecha_nacimi**<br>**ento**|DATE|Sí|—|—|Fecha<br>de<br>nacimiento|
|**telefono**|VARCHAR(3<br>0)|Sí|—|RN-19|RN-19:<br>contacto<br>editable por el<br>titular|
|**correo**|VARCHAR(1<br>50)|Sí|—|RN-19|RN-19|
|**direccion**|VARCHAR(2<br>00)|Sí|—|RN-19|RN-19|
|**facultad_codi**<br>**go**|VARCHAR(2<br>0)|No|FK;<br>NOT<br>NULL|INT-07,<br>RN-24|catálogo<br>externo<br>INT-07<br>(RN-24: no se<br>duplica)|
|**escuela_codig**<br>**o**|VARCHAR(2<br>0)|Sí|FK|INT-07,<br>RN-24|catálogo<br>externo<br>INT-07<br>(RN-24)|
|**carrera_codi**<br>**go**|VARCHAR(2<br>0)|Sí|FK|INT-07,<br>RN-24|catálogo<br>externo<br>INT-07<br>(RN-24)|
|**tipo_carta**|VARCHAR(2<br>0)|No|NOT NULL|RN-03|RN-03|
|**carta_referen**<br>**cia**|VARCHAR(5<br>0)|No|NOT NULL|RN-03,<br>RN-04|número de la<br>carta<br>de<br>respaldo<br>(RN-03/RN-0<br>4)|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|**creado_por**|BIGINT|Sí|FK|—|FK->cuentas<br>añadida<br>al<br>final (circular)|
|**modificado_e**<br>**n**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>la<br>última<br>modificación|
|**modificado_p**|BIGINT|Sí|FK|—|FK->cuentas<br>añadida<br>al|



24 

|**or**|||||final (circular)|
|---|---|---|---|---|---|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|_3.3.3.1.2 Cuent_|_as(cuentas)_|||||
|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**sub**|VARCHAR(2<br>55)|No|NOT NULL|INT-04|'sub' emitido<br>por el IdP<br>(INT-04)|
|**titular_id**<br>**FK→titulare**<br>**s**|BIGINT|Sí|—|CU-04, FA-2a|NULL solo<br>para personal<br>sin expediente<br>(AJ-09,<br>CU-04/FA-2a<br>)|
|**rol**|VARCHAR(2<br>0)|No|NOT NULL|RN-13|RF-01, RN-13|
|**activa**|BOOLEAN<br>(def. TRUE)|No|NOT NULL|—|La<br>cuenta<br>puede iniciar<br>sesión|
|**ultimo_acces**<br>**o_en**|TIMESTAMP<br>TZ|Sí|—|—|Último inicio<br>de<br>sesión<br>registrado|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|**modificado_e**<br>**n**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>la<br>última<br>modificación|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|_3.3.3.1.3 Client_|_es de servicio(c_|_lientes_ser_|_vicio)_|||
|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**nombre**|VARCHAR(3|No|NOT NULL|—|COLECTURI|



25 

||0)||||A<br>|<br>BIBLIOTEC<br>A<br>|<br>PROCESO_G<br>RADO<br>(+pruebas)|
|---|---|---|---|---|---|
|**credencial_h**<br>**ash**|VARCHAR(2<br>55)|No|NOT NULL|RN-21|hash<br>Argon2id,<br>nunca texto<br>plano (RN-21,<br>AJ-15)|
|**activo**|BOOLEAN<br>(def. TRUE)|No|NOT NULL|—|Registro<br>habilitado|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|**modificado_e**<br>**n**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>la<br>última<br>modificación|
|_3.3.3.1.4 Datos_|_académicos(da_|_tos_acade_|_micos)_|||
|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|**titular_id**<br>**PK**<br>**FK→titulare**<br>**s**|BIGINT|No|PK; FK; NOT<br>NULL|—|Titular<br>asociado (PK<br>o FK)|
|**calidad**|VARCHAR(2<br>0)<br>(def.<br>'ESTUDIANT<br>E')|No|NOT NULL|RN-02|RN-02|
|**cum**|DECIMAL(3,<br>1)|Sí|CHECK|EF-13|dominio del<br>CUM (AJ-06,<br>aclaración de<br>RF-03);<br>NULL = no<br>registrado<br>(EF-13)|
|**carrera_final**<br>**izada**|BOOLEAN|Sí|—|CU-11,<br>EF-13,<br>FA-3b, RN-18|RN-18;<br>NULL = no<br>registrado<br>(EF-13,<br>CU-11/FA-3b<br>)|
|**cuota_mensu**<br>**al**|DECIMAL(1<br>0,2)|No|NOT NULL|RN-04|RN-04: valor<br>de la carta de<br>nuevo ingreso|



26 

|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|---|---|---|---|---|---|
|**modificado_e**<br>**n**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>la<br>última<br>modificación|
|**modificado_p**<br>**or**<br>**FK→cuentas**|BIGINT|Sí|—|—|Cuenta que<br>modificó el<br>registro|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|



### _3.3.3.1.5 Franjas de atención (franjas_atencion)_ 

|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|---|---|---|---|---|---|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**fecha**|DATE|No|NOT NULL|—|Fecha de la<br>franja|
|**hora_inicio**|TIME|No|NOT NULL|—|Hora de inicio|
|**hora_fin**|TIME|No|NOT NULL|—|Hora de fin|
|**cupo_max**|INTEGER|No|NOT NULL|RN-15|RN-15|
|**cupos_ocupa**<br>**dos**|INTEGER<br>(def. 0)|No|NOT NULL|RN-15|RN-15:<br>invariante de<br>cupo|
|**activo**|BOOLEAN<br>(def. TRUE)|No|NOT NULL|—|Registro<br>habilitado|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|



### _3.3.3.1.6 Citas de foto (citas_foto)_ 

|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|---|---|---|---|---|---|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**titular_id**<br>**FK→titulare**<br>**s**|BIGINT|No|FK;<br>NOT<br>NULL|—|Titular<br>asociado (PK<br>o FK)|
|**franja_id**<br>**FK→franjas**|BIGINT|No|NOT NULL|—|Franja|



27 

|**_atencion**|||||asignada|
|---|---|---|---|---|---|
|**estado**|VARCHAR(2<br>0)<br>(def.<br>'CONFIRMA<br>DA')|No|NOT NULL|—|Estado<br>del<br>registro según<br>su ciclo de<br>vida|
|**comprobante**|VARCHAR(2<br>0) (def. ('CIT-'<br>||<br>lpad(nextval('<br>seq_comproba<br>nte_cita')::text<br>, 8, '0')))|No|NOT NULL|—|Número de<br>comprobante<br>de la cita|
|**solicitada_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora en<br>que se solicitó|
|**atendida_en**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>atención<br>presencial|
|**creada_por**<br>**FK→cuentas**|BIGINT|Sí|—|—|Cuenta que<br>creó<br>el<br>registro|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|_3.3.3.1.7 Fotog_|_rafías(fotografi_|_as)_||||
|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**titular_id**<br>**FK→titulare**<br>**s**|BIGINT|No|FK;<br>NOT<br>NULL|—|Titular<br>asociado (PK<br>o FK)|
|**formato**|VARCHAR(1<br>0)|No|NOT NULL|RN-14|RN-14|
|**tamano_byte**<br>**s**|BIGINT|No|NOT NULL|RN-14|RN-14: tope<br>físico;<br>el<br>límite efectivo<br>es<br>config<br>(FOTO_MAX<br>_MB)|
|**origen**|VARCHAR(2<br>0)|No|NOT NULL|RN-05|RN-05|
|**estado**|VARCHAR(2<br>0)<br>(def.|No|NOT NULL|RN-05,<br>RN-11|RN-05/RN-11|



28 

||'CARGADA')|||||
|---|---|---|---|---|---|
|**es_activa**|BOOLEAN<br>(def. TRUE)|No|NOT NULL|CU-01|foto vigente;<br>las demás son<br>historial<br>(CU-01,<br>operación<br>Leer)|
|**cita_id**<br>**FK→citas_fo**<br>**to**|BIGINT|Sí|—|RN-05|toma<br>presencial<br>asociada<br>(RN-05)|
|**subida_por**<br>**FK→cuentas**|BIGINT|Sí|—|—|Cuenta que<br>subió<br>el<br>archivo|
|**confirmada_**<br>**en**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>confirmación<br>presencial|
|**confirmada_**<br>**por**<br>**FK→cuentas**|BIGINT|Sí|—|—|Cuenta que<br>confirmó la<br>fotografía|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|**modificado_e**<br>**n**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>la<br>última<br>modificación|
|**modificado_p**|BIGINT|Sí|—|—|Cuenta que|
|**or**<br>**FK→cuentas**|||||modificó el<br>registro|
|_3.3.3.1.8 Archiv_|_os defoto(foto_|_grafia_arc_|_hivos)_|||
|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|**fotografia_id**|BIGINT|No|PK;<br>NOT|—|el<br>archivo|
|**PK**<br>**FK→fotograf**<br>**ias**|||NULL||muere con su<br>metadata|
|**contenido**|BYTEA|No|NOT NULL|—|Contenido<br>binario del<br>archivo|
|**checksum_sh**<br>**a256**|CHAR(64)|No|NOT NULL|—|integridad del<br>blob|



29 

_3.3.3.1.9 Carnés (carnes)_ 

|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|---|---|---|---|---|---|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**codigo**|VARCHAR(1<br>0)|No|NOT NULL|—|formato carné<br>UES: 2 letras<br>+ año(2) +<br>correlativo(3)|
|**titular_id**<br>**FK→titulare**<br>**s**|BIGINT|No|FK;<br>NOT<br>NULL|—|Titular<br>asociado (PK<br>o FK)|
|**fotografia_id**<br>**FK→fotograf**<br>**ias**|BIGINT|No|NOT NULL|RN-10,<br>RN-12|RN-10/<br>RN-12: la foto<br>queda<br>vinculada|
|**tipo_tramite**|VARCHAR(2<br>0)|No|NOT NULL|RN-06|RN-06|
|**estado**|VARCHAR(2<br>0)<br>(def.<br>'EMITIDO')|No|NOT NULL|—|AJ-10:<br>el<br>vencimiento<br>se deriva de la<br>fecha|
|**sustituido_po**<br>**r**<br>**FK→carnes**|BIGINT|Sí|—|—|carné que lo<br>reemplazó en<br>una<br>renovación|
|**idempotency**<br>**_key**|UUID|Sí|—|—|AJ-19:<br>reintentos de<br>POST /carnes|
|**fecha_emisio**<br>**n**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha<br>de<br>emisión del<br>documento|
|**fecha_vencim**<br>**iento**|DATE|No|NOT NULL|INT-08,<br>RN-16,<br>RN-23|vigencia;<br>RN-16/RN-23<br>, INT-08|
|**monto_derec**<br>**ho**|DECIMAL(1<br>0,2)<br>(def.<br>0.00)|No|NOT NULL|RN-06,<br>RN-22|RN-06/<br>RN-22: 0.00<br>1ra emisión;<br>3.00/5.00<br>renovación|
|**datos_qr**|TEXT|No|NOT NULL|RN-12|contenido QR<br>v1 firmado<br>(RN-12,<br>AJ-18)|



30 

|**emitido_por**<br>**FK→cuentas**|BIGINT|No|NOT NULL|—|Cuenta que<br>emitió|
|---|---|---|---|---|---|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|**modificado_e**<br>**n**|TIMESTAMP<br>TZ|Sí|—|—|Fecha/hora de<br>la<br>última<br>modificación|
|**modificado_p**<br>**or**<br>**FK→cuentas**|BIGINT|Sí|—|—|Cuenta que<br>modificó el<br>registro|



_3.3.3.1.10 Cartas de egresado (cartas_egresado)_ 

|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripc**|**ión**|
|---|---|---|---|---|---|---|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identifica<br>interno<br>(IDENTI|dor<br>TY)|
|**numero**|VARCHAR(3<br>0) (def. ('CE-'<br>||<br>lpad(nextval('<br>seq_carta_egr<br>esado')::text,<br>8, '0')))|No|NOT NULL|—|Número<br>documen|del<br>to|
|**titular_id**<br>**FK→titulare**<br>**s**|BIGINT|No|FK;<br>NOT<br>NULL|—|Titular<br>asociado<br>o FK)|(PK|
|**calidad_al_e**<br>**mitir**|VARCHAR(2<br>0)|No|NOT NULL|RN-18|RN-18:<br>egresado|solo<br>s|
|**cum_al_emiti**<br>**r**|DECIMAL(3,<br>1)|No|NOT NULL|RN-18|RN-18:<br>mínimo<br>(copia<br>emitir)|CUM<br>7.0<br>al|
|**fecha_emisio**<br>**n**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha<br>emisión<br>documen|de<br>del<br>to|
|**idempotency**<br>**_key**|UUID|Sí|—|—|AJ-19:<br>reintento<br>POST<br>/api/v1/c<br>egresado|s de<br>artas-|
|**emitida_por**|BIGINT|No|31<br>NOT NULL|—|Cuenta|que|



|**FK→cuentas**|||||emitió|
|---|---|---|---|---|---|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|_3.3.3.1.11 Bitác_|_ora de auditorí_|_a(bitacora_|__auditoria)_|||
|**Columna**|**Tipo**|**Nulo**|**Restricción**<br>**física**|**RN**<br>**relacionada**|**Descripción**|
|**id  PK**|BIGINT|No|PK;<br>NOT<br>NULL|—|Identificador<br>interno<br>(IDENTITY)|
|**creado_en**|TIMESTAMP<br>TZ|No|NOT NULL|—|Fecha/hora de<br>creación del<br>registro|
|**actor_cuenta**<br>**_id**<br>**FK→cuentas**|BIGINT|Sí|—|—|Cuenta que<br>originó<br>el<br>evento|
|**actor_servici**<br>**oid**|BIGINT|Sí|—|—|Servicio<br>externo que|
|**_**<br>**FK→clientes**<br>**_servicio**|||||<br>originó<br>el<br>evento|
|**actor_sistem**<br>**a**|VARCHAR(6<br>0)|Sí|—|—|usuario del SO<br>para eventos<br>del instalador<br>(CONFIG_AP<br>LICADA,<br>RF-13)|
|**evento**|VARCHAR(5<br>0)|No|NOT NULL|—|Tipo<br>de<br>evento<br>auditado|
|**resultado**|VARCHAR(1<br>0)<br>(def.<br>'EXITO')|No|NOT NULL|CA-13.1|CA-13.1:<br>fecha, actor y<br>resultado   --<br>CARNÉ_EMI<br>TIDO,<br>SOLVENCIA<br>_CONSULTA<br>DA,<br>CONSULTA_<br>CUOTA,<br>CONSULTA_<br>DATOS_AC<br>ADEMICOS,<br>CONSULTA_<br>VIGENCIA,|



32 

||||||CONFIG_CO<br>NSULTADA,<br>...|
|---|---|---|---|---|---|
|**entidad**|VARCHAR(4<br>0)|Sí|—|—|p.ej. 'carnes',<br>'titulares',<br>'cuentas'|
|**entidad_id**|VARCHAR(4<br>0)|Sí|—|—|Identificador<br>de la entidad<br>afectada|
|**detalle**|JSONB|Sí|—|—|resumen del<br>evento (sin<br>datos<br>sensibles)|
|**ip_origen**|INET|Sí|—|—|IP de origen<br>de<br>la<br>operación|
|**request_id**|UUID|Sí|—|—|un solo actor<br>por evento|



### 3.3.3.2 Script DDL 

El script DDL (schema_v2.sql (anexo «Script DDL completo»)) crea las once tablas de forma **idempotente** (CREATE TABLE IF NOT EXISTS, CREATE INDEX IF NOT EXISTS y restricciones con nombres estables), de modo que puede reejecutarse sin efectos secundarios. Se ejecuta siempre con el usuario de **migraciones** (propietario del esquema), nunca con app_user; el script verifica que el rol app_user exista antes de continuar y no contiene contraseñas ni secretos. 

### 3.3.3.3 Mínimo privilegio 

El rol app_user recibe solo los permisos necesarios por tabla y nunca DDL, TRUNCATE ni DELETE sobre las tablas de negocio ni la bitácora. La tabla siguiente resume los privilegios otorgados; las tablas de solo consulta para servicios (clientes_servicio, cartas_egresado, bitacora_auditoria) no admiten UPDATE, y las de bitácora y archivos solo admiten INSERT/SELECT. 

|**Tabla**|**Entidad**|**Privilegios de app_user**|
|---|---|---|
|**titulares**|Titulares|SELECT,INSERT,UPDATE|
|**cuentas**|Cuentas|Una por titular + staff_test<br>(cuenta ENCARGADO sin<br>titular)|
|**clientes_servicio**|Clientes de servicio|Colecturía, Biblioteca, Proceso<br>de Grado y uno revocado de<br>prueba|
|**datos_academicos**|Datos académicos|SELECT,INSERT,UPDATE|
|**franjas_atencion**|Franjas de atención|SELECT,INSERT,UPDATE|
|**citas_foto**|Citas de foto|Distribuidas en franjas; estados<br>CONFIRMADA/ATENDIDA/<br>CANCELADA/NO_ASISTIO|
|**fotografias**|Fotografías|Estados|



33 

|||CARGADA/CONFIRMADA<br>según el titular|
|---|---|---|
|**fotografia_archivos**|Archivos de foto|SELECT,INSERT|
|**carnes**|Carnés|73<br>ANULADO,<br>730<br>EMITIDO, 80 SUSTITUIDO;<br>vigencia = emisión + 365 días|
|**cartas_egresado**|Cartas de egresado|SELECT,INSERT|
|**bitacora_auditoria**|Bitácora de auditoría|SELECT,INSERT|



La verificación del mínimo privilegio se comprobó sobre PostgreSQL 16: app_user puede hacer SELECT/INSERT/UPDATE según la tabla y DELETE únicamente en fotografias (borrado de foto no vinculada, RN-10); TRUNCATE y cualquier operación DDL están denegados; por ejemplo, no puede borrar una fotografía vinculada (FK RESTRICT + SIN DELETE en carnes) ni truncar la bitácora. 

## **3.3.4 Diseño del Script de Poblado Masivo Sintético (Data Seeding)** 

**Insumos de la Etapa 1:** RN con límites y estados (RN-02, RN-04, RN-06, RN-07, RN-08, RN-11, RN-15, RN-16, RN-22, RN-24), RNF-03 y EF-09; tabla de casos de prueba de la Etapa 1. 

### 3.3.4.1 Tecnología y justificación offline 

El poblado se implementa en Python (seed_data_v2.py) con psycopg contra PostgreSQL 16. Se eligió Python porque el script debe ejecutarse offline en el servidor de despliegue sin dependencias de red, admite transacciones explícitas para la carga masiva y permite generar datos deterministas reproducibles. El script se niega a correr cuando APP_ENTORNO=PRODUCCION, de modo que el poblado masivo nunca puede aplicarse sobre el ambiente real por accidente. 

### 3.3.4.2 Orden topológico y limpieza idempotente 

Las inserciones siguen el orden topológico de las llaves foráneas: titulares → cuentas → clientes_servicio → datos_academicos → franjas_atencion → citas_foto → fotografias → fotografia_archivos → carnes → cartas_egresado → bitacora_auditoria. 

Antes de cargar, el script elimina los datos generados en orden inverso (limpieza idempotente), de modo que reejecutarlo produce exactamente el mismo estado sin duplicados ni violaciones de unicidad. 

### 3.3.4.3 Seguridad de los datos sembrados 

Todos los datos son sintéticos: los nombres provienen de listas generadas con la librería Faker, las identificaciones son ficticias y ninguna persona real está representada. Los archivos de foto son imágenes sintéticas generadas por el propio seed (no fotografías reales de personas). El script crea una cuenta por rol de prueba —admin_test (Administrador), encargado_test (Encargado) y un Usuario por tipo de titular— con contraseñas hasheadas con Argon2id; las credenciales de los clientes de servicio se generan con el mismo algoritmo y se documentan en stubs_map.json solo como procedimiento de generación, nunca con el valor en texto plano (AJ-15). El script se niega a correr cuando APP_ENTORNO=PRODUCCION y los datos incluyen marcadores que facilitan identificarlos y purgarlos. 

### 3.3.4.4 Tabla de volumetría y rangos sintéticos 

La tabla resume el volumen sembrado por tabla y los rangos usados para los campos variables. Los valores son deterministas: con la misma semilla (SEMILLA=20261128) el script produce exactamente los mismos registros en cada ejecución. 

|**Tabla**|**Registros**<br>**Rango /**|**criterio sintético**|
|---|---|---|
|**titulares**|1 500<br>1 000|ESTUDIANTE, 300|



34 

|||DOCENTE, 200 EMPLEADO;<br>identificadores<br>ST/DO/EM<br>correlativos|
|---|---|---|
|**cuentas**|1 501|Una por titular + staff_test<br>(cuenta ENCARGADO sin<br>titular)|
|**clientes_servicio**|4|Colecturía, Biblioteca, Proceso<br>de Grado y uno revocado de<br>prueba|
|**datos_academicos**|1 000|Solo titulares ESTUDIANTE;<br>CUM en [0.0, 10.0] con 1<br>decimal|
|**franjas_atencion**|153|51 días × 3 franjas diarias;<br>cupos 1–8|
|**citas_foto**|600|Distribuidas en franjas; estados<br>CONFIRMADA/ATENDIDA/<br>CANCELADA/NO_ASISTIO|
|**fotografias**|1 430|Estados<br>CARGADA/CONFIRMADA<br>según el titular|
|**fotografia_archivos**|1 430|Un binario por fotografía<br>(imagen sintética)|
|**carnes**|883|73<br>ANULADO,<br>730<br>EMITIDO, 80 SUSTITUIDO;<br>vigencia = emisión + 365 días|
|**cartas_egresado**|51|Solo egresados con CUM ≥ 7.0;<br>números correlativos|
|**bitacora_auditoria**|15 000|Eventos<br>de<br>auditoría<br>distribuidos en el tiempo|



Fixtures fijos para las pruebas: ST24001 (estudiante activo de referencia), ST24075–ST24082 (escenarios de deuda, multa y timeout), EG24069–EG24072 (CUM 6.9/7.0/7.1/sin CUM), ST24074 (CUM 9.0), IN24076 (titular inactivo), SC00001–SC00003 (servicios), ST00003 y LOAD0001– LOAD0040 (carga PNF-01). Las franjas LLENA (cupo 1/1) y CON_CUPO (cupo 5) tienen identificadores fijos para los datasets de concurrencia. 

## **3.4 DISEÑO DETALLADO DE INTERFACES Y COMPORTAMIENTO** 

## **3.4.1 Especificación de Contratos API RESTful (evolución de INT-XX)** 

**Insumos de la Etapa 1:** INT-01 a INT-08, CU-01 a CU-14 (pasos, FA y EX), EF-01 a EF-13, RN-01 a RN-25 y RNF-04, RNF-05, RNF-10 y RNF-11. La especificación sigue el contrato REST de la guía (3.4.1); el contrato legible por máquina se entrega en openapi.yaml (OpenAPI 3.1 [18], RESTR-14). 

35 

### 3.4.1.1 Información general 

### _3.4.1.1.1 Ejemplo del formato único de error_ { 

"error_code": "ERR_INSOLVENCIA_COLECTURIA", 

"mensaje": "El titular tiene un rubro pendiente en Colecturía.", 

"detalle": { "rubros": ["mensualidad"] }, 

"request_id": "7b0e9a52-3d1c-4c47-9a3e-1f6d2f8e0a11", 

"fecha": "2026-11-30T15:04:05Z" 

} 

_3.4.1.1.2 Criterio único de código HTTP_ 

|**HTTP**||**Clase de error**|
|---|---|---|
|**400 ERR_SOL**<br>**código específico**|**ICITUD_INVALIDA (o el**<br>**de la foto)**|Solicitud mal formada, tipo incorrecto o valor<br>fuera de rango (por ejemplo CUM = 10.1, foto<br>GIF)|
|**401**||Token ausente, vencido, manipulado o revocado;<br>credencial de servicio inválida|
|**403 ERR_ACCE**|**SO_DENEGADO**|Rol sin privilegio, o recurso ajeno|
|**404 ERR_RECU**|**RSO_NO_ENCONTRADO**|Recurso inexistente, ya sea en la ruta o en el<br>cuerpo (por ejemplo titular_id)|
|**409**||Conflicto con el estado actual (duplicado, titular<br>inactivo, foto vinculada, sin cupo)|
|**422**||Regla de negocio incumplida con datos válidos<br>(solvencia, CUM, foto sin confirmar)|
|**429**||Excedió el límite de peticiones|
|**405 ERR_MET**|**ODO_NO_PERMITIDO**|Método no permitido para la ruta (por ejemplo<br>PATCH sobre /entorno, que es de solo lectura)|
|**503 (nunca 500)**||Falla de BD, Redis, almacén de fotos o sistema<br>externo|
|**500 ERR_INTE**<br>**cliente**<br>.4.1.2 Catálogo|**RNO, sin detalle técnico al**<br>de error canónicoyrutas del|Error no previsto<br>API|
|**INT**|**Caso de uso**<br>**Método y ru**|**ta**<br>**Roles**<br>**autorizados**|
|**INT-09 Sesión**|CU-06<br>POST /api/v1|/sesion<br>Público (canje<br>del<br>código<br>OIDC<br>+<br>code_verifier)|
|**INT-09**|CU-06<br>GET /api/v1/|sesion/actual<br>Cualquier<br>usuario|



3.4.1.2 Catálogo de error canónico y rutas del API 

36 

||||autenticado|
|---|---|---|---|
|**INT-09**|CU-06|POST /api/v1/sesion/renovar|Cualquier<br>usuario<br>autenticado<br>(refresh<br>en<br>cookie<br>HttpOnly)|
|**INT-09**|CU-06|POST /api/v1/sesion/cierre|Cualquier<br>usuario<br>autenticado|
|**INT-10**<br>**Titulares**|CU-03|POST /api/v1/titulares|Encargado,<br>Administrador|
|**INT-10**|CU-03|GET /api/v1/titulares|Encargado,<br>Administrador|
|**INT-10**|CU-03|GET /api/v1/titulares/{identificador}|Encargado,<br>Administrador|
|**INT-10**|CU-03|PATCH /api/v1/titulares/{identificador}|Encargado,<br>Administrador|
|**INT-10**|CU-03|POST<br>/api/v1/titulares/{identificador}/inactivacio<br>n|Encargado,<br>Administrador|
|**INT-10**|CU-03|GET /api/v1/catalogos/adscripciones|Encargado,<br>Administrador|
|**INT-11**<br>**Fotografías**|CU-01|GET<br>/api/v1/titulares/{identificador}/fotografias|Usuario (solo la<br>propia),<br>Encargado,<br>Administrador|
|**INT-11**|CU-01|POST<br>/api/v1/titulares/{identificador}/fotografias|Usuario (solo la<br>propia),<br>Encargado,<br>Administrador|
|**INT-11**|CU-01|PUT /api/v1/fotografias/{foto_id}|Usuario (solo la<br>propia),<br>Encargado,<br>Administrador|
|**INT-11**|CU-01|DELETE /api/v1/fotografias/{foto_id}|Usuario (solo la<br>propia),<br>Encargado,<br>Administrador|
|**INT-11**|CU-01|POST<br>/api/v1/fotografias/{foto_id}/confirmacion|Encargado,<br>Administrador|
|**INT-11**|CU-01|GET<br>/api/v1/fotografias/{foto_id}/contenido|Usuario (solo la<br>propia),<br>Encargado,|



37 

||||Administrador|
|---|---|---|---|
|**INT-12 Carnés**|CU-02, CU-14|POST /api/v1/carnes|Encargado,<br>Administrador|
|**INT-12**|CU-02|GET /api/v1/carnes/{codigo}|Usuario (solo el<br>propio),<br>Encargado,<br>Administrador|
|**INT-12**|CU-02|GET /api/v1/carnes/{codigo}/imprimible|Usuario (solo el<br>propio),<br>Encargado,<br>Administrador|
|**INT-12**|CU-14|GET /api/v1/carnes/{codigo}/verificacion|Cualquier<br>usuario<br>autenticado|
|**INT-12**|CU-02|GET /api/v1/titulares/{identificador}/carne|Usuario (solo el<br>propio),<br>Encargado,<br>Administrador|
|**INT-13 Cartas**<br>**de egresado**|CU-05|POST /api/v1/cartas-egresado|Encargado,<br>Administrador|
|**INT-13**|CU-05|GET /api/v1/cartas-egresado/{numero}|Encargado,<br>Administrador|
|**INT-13**|CU-05|GET<br>/api/v1/cartas-egresado/{numero}/documen<br>to|Encargado,<br>Administrador|
|**INT-14**<br>**Expediente**|CU-04, CU-13|GET /api/v1/mi-expediente|Usuario|
|**INT-14**|CU-13|PATCH /api/v1/mi-expediente/contacto|Usuario|
|**INT-15**<br>**Entorno (solo**<br>**lectura)**|CU-07|GET /api/v1/entorno|Administrador|
|**INT-15**|—|GET /api/v1/salud|Público<br>(liveness para el<br>Balanceador)|
|**INT-15**|—|GET /api/v1/salud/dependencias|Administrador|
|**INT-16 Citas**|CU-12|GET /api/v1/citas/franjas|Usuario|
|**INT-16**|CU-12|POST /api/v1/citas|Usuario|
|**INT-16**|CU-12|GET /api/v1/citas|Usuario (solo<br>las propias)|
|**INT-16**|CU-12|DELETE /api/v1/citas/{cita_id}|Usuario (solo<br>las propias)|
|**INT-17**|RF-13|GET /api/v1/bitacora|Administrador|



38 

#### **Bitácora** 

Todas las respuestas de error de la API usan el formato único del ejemplo de la sección 3.4.1.1.1 — {"error_code","mensaje","detalle","request_id","fecha"}— y el catálogo canónico siguiente. El error_code es estable y lo consumen la PWA y los sistemas externos; el mensaje es para humanos y puede cambiar; detalle lleva datos estructurados del error (por ejemplo los rubros pendientes) y request_id correlaciona con la bitácora. Ninguna respuesta 5xx incluye trazas ni datos internos. 

|**Código**|**HTTP**|**Cuándo se devuelve**|
|---|---|---|
|**ERR_SOLICITUD_INVALIDA**|400|Cuerpo mal formado,<br>campo faltante, tipo<br>incorrecto o valor fuera<br>de rango|
|**ERR_FOTO_FORMATO_INVALIDO**|400|La foto no es JPG/PNG<br>(RN-14)|
|**ERR_FOTO_TAMANO_EXCEDIDO**|400|La foto supera 5 MB<br>(RN-14, AJ-14)|
|**ERR_NO_AUTENTICADO**|401|Token ausente o<br>malformado|
|**ERR_TOKEN_EXPIRADO**|401|Token de acceso<br>vencido; la PWA pide<br>renovar la sesión|
|**ERR_TOKEN_INVALIDO**|401|Token manipulado o<br>con firma inválida|
|**ERR_TOKEN_REVOCADO**|401|Sesión revocada en el<br>Almacén de Sesiones|
|**ERR_CREDENCIAL_SERVICIO_INVALIDA**|401|Credencial de servicio<br>ausente, incorrecta o<br>cliente inactivo (EF-06,<br>RN-21)|
|**ERR_ACCESO_DENEGADO**|403|Rol sin privilegio o<br>recurso ajeno al titular<br>autenticado|
|**ERR_CAMPO_BLOQUEADO**|403|Intento de modificar un<br>campo no editable por<br>el Usuario (RN-19)|
|**ERR_RECURSO_NO_ENCONTRADO**|404|Recurso inexistente en<br>la ruta o en el cuerpo|
|**ERR_METODO_NO_PERMITIDO**|405|Método no permitido<br>para la ruta|
|**ERR_IDENTIFICADOR_DUPLICADO**|409|Identificador<br>institucional<br>ya<br>registrado (FA-3a)|
|**ERR_FOTO_VINCULADA**|409|Eliminar/sustituir foto<br>de un carné EMITIDO|



39 

|||(RN-10)|
|---|---|---|
|**ERR_SIN_CUPO**|409|Franja de atención llena|
|**ERR_TITULAR_INACTIVO**|409|Operación sobre titular<br>en estado INACTIVO<br>(RN-11)|
|**ERR_CITA_DUPLICADA**|409|El titular ya tiene una<br>cita vigente|
|**ERR_CARNE_YA_EMITIDO**|409|Emisión simultánea: ya<br>existe carné vigente|
|**ERR_TRAMITE_NO_ELEGIBLE**|409|El trámite no aplica al<br>estado del titular|
|**ERR_INSOLVENCIA_COLECTURIA**|422|Derecho<br>de<br>carné/matrícula<br>sin<br>pagar (INT-01)|
|**ERR_MULTAS_BIBLIOTECA**|422|Multas de biblioteca<br>pendientes (INT-02)|
|**ERR_REQUISITOS_CARTA_NO_CUMPLIDO**<br>**S**|422|No egresado, carrera no<br>finalizada o CUM < 7.0|
|**ERR_DATOS_ACADEMICOS_INCOMPLETO**<br>**S**|422|Faltan<br>datos<br>académicos exigidos<br>por el trámite (EF-13)|
|**ERR_PRESENCIA_REQUERIDA**|422|RN-05: la confirmación<br>presencial<br>exige<br>presente=true|
|**ERR_ADSCRIPCION_INVALIDA**|422|Código<br>de<br>facultad/escuela/carrera<br>fuera de catálogo<br>(RN-24)|
|**ERR_FOTO_SIN_CONFIRMAR**|422|El carné exige foto<br>confirmada<br>presencialmente<br>(RN-05)|
|**ERR_FRANJA_NO_DISPONIBLE**|422|Franja inactiva o fuera<br>de horario|
|**ERR_DEMASIADAS_PETICIONES**|429|Límite de peticiones<br>excedido (rate limiting<br>del Balanceador)|
|**ERR_INTERNO**|500|Error no previsto; sin<br>detalle técnico al<br>cliente|
|**ERR_CONFIGURACION_INVALIDA**|503|Configuración inválida<br>o incompleta; se<br>conserva la última|



40 

|||válida (EF-08)|
|---|---|---|
|**ERR_BD_NO_DISPONIBLE**|503|PostgreSQL<br>no<br>responde (EF-03)|
|**ERR_SESIONES_NO_DISPONIBLE**|503|Almacén de Sesiones<br>no responde; falla<br>cerrada (EF-11)|
|**ERR_FOTOS_NO_DISPONIBLE**|503|Almacén de imágenes<br>no responde; no se<br>confirman<br>cambios<br>(EF-10)|
|**ERR_COLECTURIA_NO_DISPONIBLE**|503|INT-01 no responde; no<br>se presume solvencia|
|**ERR_BIBLIOTECA_NO_DISPONIBLE**|503|INT-02 no responde; no<br>se presume ausencia de<br>multas|
|**ERR_IDENTIDAD_NO_DISPONIBLE**|503|IdP no responde<br>(INT-04/INT-06,<br>EF-05)|
|**ERR_CATALOGOS_NO_DISPONIBLE**|503|Catálogos no responden<br>(INT-07, EF-12)|



### _INT-09 Sesión_ 

El inicio de sesión lo hace el IdP (OIDC con código de autorización y PKCE, INT-04); la API actúa como cliente confidencial (AJ-20) y solo registra y revoca la sesión. 

POST /sesion recibe {"code": "<código de autorización>", "code_verifier": "<verifier>"} y canjea el código en el endpoint de token del IdP con su client_secret (AJ-20). Con los tokens recibidos crea sesion:{sid} en el Almacén de Sesiones (8 h, con sub, rol y jti del access token), registra revocado:{jti} al cerrar e responde 201 con {"access_token","token_type":"Bearer","expires_in":900}; el refresh token y el sid viajan en cookies HttpOnly, Secure y SameSite=Strict con prefijo __Host-. 

POST /sesion/cierre elimina sesion:{sid} y escribe revocado:{jti} con TTL igual a la vida restante del token de acceso, y borra las cookies. Respuesta 204. Desde ese momento cualquier nodo responde 401 ERR_TOKEN_REVOCADO. 

Errores: 401 (ERR_NO_AUTENTICADO, ERR_TOKEN_EXPIRADO, ERR_TOKEN_INVALIDO, ERR_TOKEN_REVOCADO), 429 (/sesion limitada a RATE_LOGIN_POR_MIN=5 por minuto por IP en el Balanceador), 503 ERR_SESIONES_NO_DISPONIBLE (EF-11), 503 ERR_IDENTIDAD_NO_DISPONIBLE (EF-05). 

### _INT-10 Titulares (CU-03)_ 

Request de POST /titulares (alta del titular junto con su carta de respaldo): 

{ 

"identificador": "ST24001", 

"tipo": "ESTUDIANTE", 

"nombre_completo": "Nombre Apellido", 

41 

"correo": "correo@dominio.edu.sv", 

"telefono": "7000-0000", 

"direccion": "San Salvador", 

"facultad_codigo": "FIA", 

"escuela_codigo": "SIS", 

"carrera_codigo": null, 

"carta": { "tipo_carta": "NUEVO_INGRESO", "referencia": "CNI-2026-0145", "cuota_mensual": 25.00 } 

} 

Response 201: 

{ "id": 1501, "identificador": "ST24001", "estado": "ACTIVO", "calidad": "ESTUDIANTE", "cuenta": "ACTIVO" } 

Reglas: 

Estado ACTIVO y calidad ESTUDIANTE los asigna el servidor (RN-01, RN-02, CA-03.1) 

Para estudiante carta.tipo_carta debe ser NUEVO_INGRESO y para docente o empleado CONTRATACION (RN-03); carta.cuota_mensual solo aplica a estudiantes (RN-04). El alta en el IdP (INT-06) ocurre dentro de la misma transacción; si falla, ROLLBACK 

|**Error**|**HTTP**|**Cuándo**|
|---|---|---|
|**ERR_SOLICITUD_INVALIDA**|400|Campo faltante o inválido (formato de<br>identificador, nombres, adscripción)|
|**401**<br>**(ERR_NO_AUTENTICADO,**<br>**ERR_TOKEN_EXPIRADO,**<br>**ERR_TOKEN_INVALIDO**<br>**o**<br>**ERR_TOKEN_REVOCADO)**|401|Token ausente, vencido, manipulado o<br>revocado|
|**ERR_ACCESO_DENEGADO**|403|Rol Usuario (no tiene acceso a titulares)|
|**ERR_RECURSO_NO_ENCONTRADO**|404|{identificador} inexistente (GET/PATCH)|
|**ERR_IDENTIFICADOR_DUPLICADO**|409|Identificador ya registrado (FA-3a)|
|**ERR_ADSCRIPCION_INVALIDA**|422|Código fuera del catálogo (RN-24)|
|**ERR_CATALOGOS_NO_DISPONIBL**<br>**E**|503|INT-07 caído (EF-12, EX-2a)|
|**ERR_IDENTIDAD_NO_DISPONIBLE**|503|INT-06 caído; ROLLBACK (EF-05, EX-6a)|
|**ERR_BD_NO_DISPONIBLE**|503|PostgreSQL caído (EF-03)|
|**ERR_SESIONES_NO_DISPONIBLE**|503|Redis caído (EF-11)|
|**ERR_DEMASIADAS_PETICIONES**|429|Rate<br>limit<br>del<br>Balanceador<br>(RATE_API_POR_SEG)|



42 

### _INT-11 Fotografías (CU-01)_ 

POST /api/v1/titulares/{identificador}/fotografias (multipart/form-data, campos archivo y origen = CARGA_PREVIA o TOMA_PRESENCIAL). Respuesta 201: 

{ "fotografia_id": 4021, "estado": "CARGADA", "origen": "CARGA_PREVIA", "formato": "PNG", "tamano_bytes": 184320 } 

GET /api/v1/titulares/{identificador}/fotografias responde 200 con {"vigente": {"fotografia_id":4021,"estado":"CONFIRMADA"}, "historial": [ ... ]}. POST /api/v1/fotografias/{foto_id}/confirmacion lleva cuerpo {"presente": true} (RN-05) y pasa la foto a CONFIRMADA y registra confirmada_por y confirmada_en; responde 200 {"fotografia_id":4021,"estado":"CONFIRMADA"}. DELETE /api/v1/fotografias/{foto_id} responde 204. 

Reglas: el Usuario solo opera sobre su propio titular (403 si no); la confirmación es siempre presencial y solo del Encargado (RN-05); la renovación de una foto exige derecho de carné vigente en Colecturía (INT-01, RN-06, CA-05.1); la primera emisión no exige pago (CA-05.2); eliminar solo si no está vinculada a un carné EMITIDO (RN-10). 

|**Error**|**HTTP**|**Cuándo**|
|---|---|---|
|**ERR_FOTO_FORMATO_INVALIDO,**<br>**ERR_FOTO_TAMANO_EXCEDIDO**|400|RN-14|
|**401**<br>**(ERR_NO_AUTENTICADO,**<br>**ERR_TOKEN_EXPIRADO,**|401|Token ausente, vencido, manipulado o<br>revocado|
|**ERR_TOKEN_INVALIDO**<br>**o**<br>**ERR_TOKEN_REVOCADO)**|||
|**ERR_ACCESO_DENEGADO**|403|Foto o titular ajeno; Usuario intentando<br>confirmar|
|**ERR_RECURSO_NO_ENCONTRADO**|404|Titular o foto inexistente|
|**ERR_FOTO_VINCULADA**|409|Eliminar foto de un carné EMITIDO<br>(RN-10)|
|**ERR_COLECTURIA_NO_DISPONIBL**<br>**E**|503|INT-01 caído (EF-04)|
|**ERR_FOTOS_NO_DISPONIBLE**|503|Almacén de archivos de fotos caído<br>(BYTEA en la misma BD; EF-10);<br>ROLLBACK, se mantiene el estado previo<br>(EF-10)|
|**ERR_PRESENCIA_REQUERIDA**|422|presente no es true (RN-05)|
|**ERR_BD_NO_DISPONIBLE,**<br>**ERR_SESIONES_NO_DISPONIBLE**|503|EF-03, EF-11|
|**ERR_DEMASIADAS_PETICIONES**|429|Rate<br>limit<br>del<br>Balanceador<br>(RATE_API_POR_SEG)|



_INT-12 Carnés (CU-02, CU-14)_ Request de POST /carnes: 

{ "titular_id": 1501, "tipo_tramite": "RENOVACION" } 

43 

Response 201: 

{ 

"codigo": "SE26101", 

"tipo_tramite": "RENOVACION", 

"monto_derecho": 3.00, 

"fecha_emision": "2026-11-30", 

"fecha_vencimiento": "2027-11-30", 

"datos_qr": "SE26101|ST24001|2027-11-30", 

"imprimible_url": "/api/v1/carnes/SE26101/imprimible" 

} 

Reglas: una sola transacción con bloqueo del titular; exige titular Activo con datos completos y foto confirmada (RN-11); para estudiantes consulta multas (INT-02) y solvencia (INT-01) (RN-08); el monto es 0.00 en primera emisión y 3.00 (estudiante) o 5.00 (docente o empleado) en renovación (RN-06, RN-22); el carné anterior pasa a SUSTITUIDO en la misma transacción y la bitácora registra la emisión (RF-13). Acepta la cabecera Idempotency-Key (AJ-19): un reintento con la misma clave devuelve el carné ya emitido sin duplicar. 

GET /api/v1/titulares/{identificador}/carne responde 200 con el carné EMITIDO y su QR (404 si no hay). GET /api/v1/carnes/{codigo}/verificacion responde 200 {"existe":true,"vigente":true,"estado":"EMITIDO","tipo_titular":"ESTUDIANTE"}; un carné vencido o de titular Inactivo devuelve vigente:false (RN-16, RF-12). 

|**Error**|**HTTP**|**Cuándo**|
|---|---|---|
|**ERR_SOLICITUD_INVALIDA**|400|tipo_tramite fuera de EMISION o<br>RENOVACION|
|**401 (tokens) / 403 ERR_ACCESO_DENEGADO**|401 /<br>403|Sin token; rol Usuario intentando<br>emitir|
|**ERR_RECURSO_NO_ENCONTRADO**|404|titular_id inexistente|
|**ERR_TITULAR_INACTIVO**|409|Titular Inactivo (RN-11)|
|**ERR_CARNE_YA_EMITIDO**|409|Emisión simultánea; el segundo no<br>genera un segundo carné vigente|
|**ERR_DATOS_ACADEMICOS_INCOMPLETO**<br>**S**|422|Datos incompletos (RN-11)|
|**ERR_FOTO_SIN_CONFIRMAR**|422|Sin foto confirmada activa (FA-2a)|
|**ERR_MULTAS_BIBLIOTECA,**<br>**ERR_INSOLVENCIA_COLECTURIA**|422|Impedimentos (RN-08)|
|**ERR_BIBLIOTECA_NO_DISPONIBLE,**<br>**ERR_COLECTURIA_NO_DISPONIBLE**|503|EF-04; no se presume solvencia|
|**ERR_BD_NO_DISPONIBLE,**<br>**ERR_SESIONES_NO_DISPONIBLE**|503|EF-03, EF-11|



44 

**ERR_DEMASIADAS_PETICIONES** 429 Rate limit del Balanceador (RATE_API_POR_SEG) 

_INT-13 Cartas de egresado (CU-05)_ 

Request de POST /api/v1/cartas-egresado: { "titular_id": 1503 }. Response 201: 

{ "numero": "CE-00000012", "fecha_emision": "2026-11-30", "cum_al_emitir": 7.1, "calidad_al_emitir": "EGRESADO", "documento_url": 

"/api/v1/cartas-egresado/CE-00000012/documento" } 

Reglas: calidad Egresado, carrera finalizada, CUM mayor o igual que 7.0, y solvencia de matrícula, mensualidades y multas (RN-17, RN-18). La carta guarda una copia del CUM y la calidad (solo se agrega; no se actualiza ni se borra). Acepta la cabecera Idempotency-Key (AJ-19). La API no llama a Proceso de Grado: ese sistema consulta los datos por INT-05. 

|**Error**|**HTTP**|**Cuándo**|
|---|---|---|
|**401 (tokens) / 403 ERR_ACCESO_DENEGADO**|401 /<br>403|Sin token; rol Usuario|
|**ERR_RECURSO_NO_ENCONTRADO**|404|titular_id inexistente|
|**ERR_REQUISITOS_CARTA_NO_CUMPLIDO**<br>**S**|422|No Egresado, carrera no finalizada<br>o CUM menor que 7.0 (FA-2a)|
|**ERR_DATOS_ACADEMICOS_INCOMPLETO**<br>**S**|422|CUM o finalización sin registrar<br>(EF-13)|
|**ERR_INSOLVENCIA_COLECTURIA,**<br>**ERR_MULTAS_BIBLIOTECA**|422|FA-3a|
|**ERR_COLECTURIA_NO_DISPONIBLE,**<br>**ERR_BIBLIOTECA_NO_DISPONIBLE**|503|EF-04|
|**ERR_BD_NO_DISPONIBLE,**<br>**ERR_SESIONES_NO_DISPONIBLE**|503|EF-03, EF-11|
|**ERR_DEMASIADAS_PETICIONES**|429|Rate limit del Balanceador<br>(RATE_API_POR_SEG)|



### _INT-14 Expediente (CU-04, CU-13)_ 

GET /api/v1/mi-expediente no lleva parámetros: la API resuelve el titular por el sub del token (RNF-11, CA-14.1). Response 200: 

{ 

"identificador": "ST24001", 

"nombre_completo": "Nombre Apellido", 

"tipo": "ESTUDIANTE", 

"estado": "ACTIVO", 

"contacto": { "correo": "correo@dominio.edu.sv", "telefono": "7000-0000", "direccion": "San Salvador" }, 

"adscripcion": { "facultad_codigo": "FIA", "escuela_codigo": "SIS", "carrera_codigo": null }, 

45 

"datos_academicos": { "calidad": "ESTUDIANTE", "cum": 8.5, "carrera_finalizada": false }, "fotografia": { "fotografia_id": 4021, "estado": "CONFIRMADA" }, 

"carne": { "codigo": "SE26101", "estado": "EMITIDO", "fecha_vencimiento": "2027-11-30" } } 

Para docente o empleado, datos_academicos es null. PATCH /api/v1/mi-expediente/contacto acepta solo correo, telefono y direccion (RN-19) y responde 200 con el bloque contacto; cualquier otro campo en el cuerpo devuelve 403 ERR_CAMPO_BLOQUEADO (campo no editable, EX-3a de CU-13) y no modifica nada. 

|**Error**|**HTTP**|**Cuándo**|
|---|---|---|
|**ERR_SOLICITUD_INVALIDA**|400|Formato de correo o teléfono inválido<br>(FA-3a)|
|**401**<br>**(ERR_NO_AUTENTICADO,**<br>**ERR_TOKEN_EXPIRADO,**<br>**ERR_TOKEN_INVALIDO**<br>**o**<br>**ERR_TOKEN_REVOCADO)**|401|Sesión expirada: la PWA pide iniciar sesión<br>(EF-06)|
|**ERR_CAMPO_BLOQUEADO**|403|Intento de modificar un campo bloqueado<br>(RN-19)|
|**ERR_RECURSO_NO_ENCONTRAD**<br>**O**|404|El sub no tiene titular (FA-3a de CU-04); rol<br>sin expediente|
|**ERR_BD_NO_DISPONIBLE**|503|EF-03|
|**ERR_SESIONES_NO_DISPONIBLE**|503|EF-11; no se acepta el token|
|**ERR_DEMASIADAS_PETICIONES**|429|Rate<br>limit<br>del<br>Balanceador<br>(RATE_API_POR_SEG)|



### _INT-15 Entorno y salud (CU-07)_ 

GET /api/v1/entorno (Administrador) responde 200 con el modo y las URL no secretas: 

{ "modo": "INTRANET", "cdn_url": "https://cdn.interno/", "identidad_url": "https://idp.interno/", "integraciones": { "colecturia": "https://colecturia.interno/", "biblioteca": "https://biblioteca.interno/", "catalogos": "https://catalogos.interno/" } } 

Nunca devuelve secretos ni cadenas de conexión. Errores: 401, 403 (ERR_ACCESO_DENEGADO para quien no tiene rol Administrador), 429 (ERR_DEMASIADAS_PETICIONES) y 503 ERR_CONFIGURACION_INVALIDA si el archivo de entorno es inválido (EF-08; se conserva la última configuración funcional). GET /api/v1/salud responde 200 {"estado":"OK"} y 503 si falla PostgreSQL o Redis; solo lo consulta el Balanceador para sacar un nodo del reparto (EF-01). 

### _INT-16 Citas (CU-12)_ 

GET /api/v1/citas/franjas?desde=2026-12-01&hasta=2026-12-07 responde 200 con {"items": [{"franja_id":67,"fecha":"2026-12-02","hora_inicio":"08:00","hora_fin":"10:00","cupos_libres":0}]}. POST /api/v1/citas recibe { "franja_id": 68 } (el titular sale del token) y responde 201 {"comprobante":"CIT-00000031","franja_id":68,"estado":"CONFIRMADA"}. El cupo se descuenta con un UPDATE atómico dentro de la misma transacción (RN-15). 

|**Error**|**HTTP**|**Cuándo**|
|---|---|---|
|**ERR_RECURSO_NO_ENCONTRAD**|46<br>404|Franja inexistente|



#### **O** 

|**ERR_SIN_CUPO**|409|Franja llena (FA-3a de CU-12)|
|---|---|---|
|**ERR_FRANJA_NO_DISPONIBLE**|422|Franja inactiva (activo=false)|
|**ERR_TITULAR_INACTIVO**|409|Titular Inactivo|
|**ERR_BD_NO_DISPONIBLE**|503|EF-03; no se reserva turno (EX-4a de CU-12)|
|**401**<br>**(ERR_NO_AUTENTICADO,**<br>**ERR_TOKEN_EXPIRADO,**<br>**ERR_TOKEN_INVALIDO**<br>**o**<br>**ERR_TOKEN_REVOCADO)**|401|Token ausente, vencido, manipulado o<br>revocado|
|**ERR_DEMASIADAS_PETICIONES**|429|Rate<br>limit<br>del<br>Balanceador<br>(RATE_API_POR_SEG)|



### 3.4.1.3 Interfaces ofrecidas 

Las invocan Colecturía, Proceso de Grado y Biblioteca; entran por el Balanceador y pasan por el middleware de Credencial de servicio, no por el de usuario. Son de solo lectura (RN-20): cada una expone solo GET y nunca modifica el expediente. Cada cliente puede usar solo su propia interfaz; con otra recibe 403. 

|**INT**|**Cliente**<br>**autorizado**|**Método y ruta**|**Headers**<br>**requeridos**|**Caso**<br>**de uso**|
|---|---|---|---|---|
|**INT**<br>**-03**|colecturia|GET /api/v1/estudiantes/{identificador}/cuota-<br>mensual|Authorization:<br>Bearer <clave<br>de servicio>|CU-10<br>(RF-10<br>)|
|**INT**<br>**-05**|proceso_grado|GET /api/v1/estudiantes/{identificador}/datos-<br>academicos|Authorization:<br>Bearer <clave<br>de servicio>|CU-11<br>(RF-16<br>)|
|**INT**<br>**-08**|biblioteca|GET /api/v1/carnes/{codigo}/vigencia|Authorization:<br>Bearer <clave<br>de servicio>|CU-14<br>(RF-20<br>)|



### _INT-03 - Response 200 (cuota mensual)_ 

{ "identificador": "ST24001", "estado": "ACTIVO", "calidad": "ESTUDIANTE", "cuota_mensual": 25.00 } 

### _INT-05 - Response 200 (datos académicos, RN-20)_ 

{ "identificador": "EG24070", "estado": "ACTIVO", "calidad": "EGRESADO", "cum": 7.0, "carrera_finalizada": true } 

Si el CUM no consta, cum es null y la condición se informa tal cual; la decisión final de inscripción es de Proceso de Grado (RN-17). 

### _INT-08 - Response 200 (vigencia del carné)_ 

{ "codigo": "SE26101", "vigente": true, "estado": "EMITIDO", "estado_titular": "ACTIVO", "tipo_titular": "ESTUDIANTE", "fecha_vencimiento": "2027-11-30" } 

Un carné vencido o de un titular Inactivo devuelve "vigente": false (RN-16, RN-23). 

**Error (las tres interfaces) HTTP Cuándo** 

47 

|**ERR_CREDENCIAL_SERVICIO_INVALID**<br>**A**|401|Credencial ausente, incorrecta o<br>cliente con activo = false (EF-06,<br>RN-21)|
|---|---|---|
|**ERR_ACCESO_DENEGADO**|403|Cliente válido que invoca la interfaz<br>de otro cliente|
|**ERR_RECURSO_NO_ENCONTRADO**|404|Estudiante o carné inexistente|
|**ERR_DEMASIADAS_PETICIONES**|429|Límite del Balanceador excedido|
|**ERR_BD_NO_DISPONIBLE**|503|PostgreSQL caído; no se entregan<br>datos no verificados (EF-03)|



Cada consulta se registra en bitacora_auditoria con el cliente de servicio como actor (RF-13). Modo Intranet: los tres sistemas invocan al Balanceador por su dirección interna, con certificado de la CA interna (ver 3.2.4). 

### 3.4.1.4 Interfaces consumidas 

La API consume 5 interfaces. Las rutas y los formatos son supuestos hasta que cada grupo confirme su contrato; los timeouts y reintentos coinciden con la sección 3.2.4. Un reintento solo se hace si la operación es idempotente (lecturas); la espera crece (1 s, luego 2 s). 

|**INT**|**Sistema externo**|**Método y ruta**<br>**(supuesto)**|**Request**<br>**→**<br>**Response**<br>**(supuesto)**|**Auth. sali**<br>**(supuesto)**|**ente**|
|---|---|---|---|---|---|
|**INT-01**|Colecturía|GET /solvencia?<br>identificador=&r<br>ol=&tipo_tramite<br>=|{"solvente":false,<br>"rubros":<br>[{"concepto":"me<br>nsualidad","mont<br>o":25.00}]}|Authorization<br>Bearer<br><credencial<br>servicio<br>cliente>|:<br>de<br>del|
|**INT-02**|Biblioteca|GET<br>/multas?<br>identificador=|{"solvente":true,"<br>multas":[]}|Credencial<br>servicio|de|
|**INT-04**|Identidad (login<br>OIDC)|GET /authorize<br>(código+PKCE);<br>POST /token|code<br>+<br>code_verifier →<br>tokens|Cliente<br>confidencial<br>(BFF): el bac<br>canjea el có<br>con client_s<br>(AJ-20)|kend<br>digo<br>ecret|
|**INT-06**|Identidad (altas y<br>bajas)|POST /cuentas,<br>POST<br>/cuentas/{sub}/in<br>activacion|alta/baja<br>de<br>cuenta<br>→<br>confirmación o<br>rechazo|Credencial<br>servicio (API<br>hasheada<br>revocación,<br>AJ-19)|de<br>key<br>con|
|**INT-07**|Catálogos|GET /facultades,<br>GET /escuelas?<br>facultad=, GET<br>/carreras?<br>escuela=|{"items":<br>[{"codigo":"FIA"<br>,"nombre":"Ingen<br>iería<br>y<br>Arquitectura"}]}|Credencial<br>servicio|de|



|_3.4.1.4._|_1 Interfaces_|_y sus tiempos_||
|---|---|---|---|
|**INT**||**Timeout**<br>**Reintentos**|**Si la interfaz falla o HTTP al usuario**|



48 

||||**no está di**|**sponible**||
|---|---|---|---|---|---|
|**INT-01**|5 s|2, con espera<br>creciente|Trámite<br>no se<br>solvencia,<br>en bitácor|bloqueado,<br>presume<br>incidente<br>a (EF-04)|503<br>ERR_COLECTURIA_NO<br>_DISPONIBLE|
|**INT-02**|5 s|2, con espera<br>creciente|Trámite<br>no se<br>ausencia<br>(EF-04)|bloqueado,<br>presume<br>de multas|503<br>ERR_BIBLIOTECA_NO_<br>DISPONIBLE|
|**INT-04**|5 s|0|No se cre<br>(EF-05);<br>vigentes<br>porque el<br>en caché|an sesiones<br>las sesiones<br>siguen<br>JWKS está|Cliente confidencial (BFF):<br>el backend canjea el código<br>con client_secret (AJ-20)|
|**INT-06**|5 s|0 (no es<br>idempotente)|ROLLBA<br>BD: no q<br>huérfano<br>activa<br>CA-18.1)|CK de la<br>ueda titular<br>ni cuenta<br>(EF-05,|Credencial de servicio (API<br>key<br>hasheada<br>con<br>revocación, AJ-19)|
|**INT-07**|5 s|2, con espera<br>creciente|No se<br>adscripció<br>verificar (|registra<br>n<br>sin<br>EF-12)|503<br>ERR_CATALOGOS_NO_<br>DISPONIBLE|



Modo Intranet. Ninguna interfaz usa modo diferido: las cinco interfaces se consumen por su dirección interna definida en .env (sin salida a Internet) y las pruebas usan stubs que simulan los casos de solvencia, deuda, multa y timeout. Con respuesta inválida (JSON que no cumple el formato esperado) se trata igual que sin respuesta: 503 y registro en bitácora. 

**Cada llamada saliente** lleva X-Request-Id (el mismo del request original) para poder rastrearla en la bitácora de ambos sistemas. 

## **3.4.2 Diagramas de Secuencia (UML)** 

**Insumos de la Etapa 1:** CU-01 a CU-14 (pasos, flujos alternativos y excepciones), INT-01 a INT-08, EF-01 a EF-13 y las RN citadas en cada diagrama. Los diagramas siguen UML 2.5.1 [16]. 

Los diagramas de secuencia muestran la interacción entre los actores, la PWA, el API Backend (con sus tres nodos tras el Balanceador), el Almacén de Sesiones, la base de datos y los sistemas externos para los casos de uso principales. Las líneas de vida identifican cada participante; las llamadas síncronas llevan el X-Request-Id para correlación y las operaciones críticas se ejecutan en una única transacción. 

49 



<!-- Start of picture text -->
PWA (Rcact) (INT-04) Nginx app2 (Almacén de Sesiones) (PostgreSQL 16)<br>1. Inicio de sesión (OIDC Autheorization Code + PKCE; camje BFF, AJ-20)<br>3 302 redirect con code + stite<br>POST ap/vlisesion<br>POST okin (grant_euhrization_code,<br>acccs_tokes(15 min)<br>-sin JWT_SICRET<br>alt [token inválido o expirado]<br>9 401 ERR_TOKEN_INVALIDO/ERR_TOKEN_EXPIRADO<br>[válido]<br>SET sesion: [sid)<br>INSERT/UPDATE cuntas (rb)<br>12 Secue, SameSae-Sie)<br>El code y el code _verifier viajan una sola vez<br>en POST /sesion; el backend<br>navegador: viven en cookies HpOrly (nunca en JS.<br>IndexedDB ni CacheStornge).<br>2. Petición autenticada en OTRO nodo (sesiéan compartida, RESTR-05)<br>GET/api/v1/mi-expediente<br>14 prony (least_on lige app2)<br>16 EXISTS s<br>AUTED0<br>19 200 expodiente<br>3. Renovaciéa de token (access de 15 min)<br>POST /api/v1/sesion/re<br>21 prosy<br>(5-05:<br>CSRF: cookie SameSite=Strict +<br>X-Roquested-With obligtorio en<br>/renovar y /cierre.<br>4. Cierre de sesión (revocación de la familia, C-03)<br>27 POST /xpi/vl/scien/stieme Cookie came sesion<br>carne seon y care rt espirads<br>La PWA purga memoria e IndexedDB;<br>Sin coneión purga local imeiata +<br>al reconctar reteta POST seionieemarcador revocue pendnte en locaStorage<br>porqe solo el servidor peode borarla).(la cooki HtpOnly sobrevive a la purgn JS<br>5. Intento con token revocado en otro nodo<br>GET/pi/v1/mi-expediente<br>33 prosy a OTRO nodo (app?)<br>(   )   ()<br><!-- End of picture text -->

Figura 10. Inicio de sesión y ciclo de sesión (CU-06, INT-04/INT-09): el backend canjea el código OIDC en el IdP como cliente confidencial (AJ-20), el backend crea la sesión en el Almacén de Sesiones compartido y emite las cookies; la renovación y el cierre usan el mismo sid. 

50 



<!-- Start of picture text -->
Idempotency-Key (uuid)<br>Autenticación y autorización<br>rol ENCARGADO<br>[sin sesión / rol insuficiete]<br>403 ERR_ACCESO_DENEGADO401 ERR_NO_AUTENTICADO/<br>[titular no existe]<br>8 404 ERR_RECURSO_NO_ENCONTRADO<br>[titular INACTIVO]<br>9 409 ERR_TITULAR_INACTIVO (RN-11)<br>EMISION con carné próvio /<br>RENOVACION sin carné EMITIDO]<br> 409 ERR TRAMITE NO ELÉGIBLE<br>[foto no CONFIRMADA (RN-11)]<br>I1 422 ERR_FOTO_SIN_CONFIRMAR<br>(datos académicos incompletos (estudiante)]<br>12 422 ERR_DATOS_ACADEMICOS_INCOMPLETOS<br>Solvencias externas (solo si elegible)<br>ltipo_tramte=RENOVACION o estudiante]<br>anlidad segin trimitc)<br>allt [timeout / no disponible (EF-04)]<br>14X (sin respucsta)<br>15 ROLLBACK + biticora ERROR<br>16 503 ERR_COLECTURIA_NO DISPONIBLE<br>esta con rubros adeudados]<br>17<br>18 ROLLBACK + biticora RECHAZO<br>422 ERR_INSOLVENCIA_COLECTURIA<br>[solvente]<br>20[solvente:true]<br>opt [titular es ESTUDIANTE]<br>cout 5 s, 2 reintentos<br>[timeout (EF-04)]<br>22 X<br>23 ROLLBACK + bticon ERROR<br>24 503 ERR_BIBLIOTECA_NO_DISPONIBLE<br>nulta pendiente]<br>15<br>26 ROLLBACK + biticor RECHAZO<br>27 422 ERR_MULTAS_BIBLIOTÉCA<br>Emisión (misma transacción)<br>si RENOVACION (RN-06, RN-22)empleado<br>UPDATE cames SET estado-SUSTITUIDOY,<br>INSERT INTO cames (oodigo=2L+AAANNN,<br>das qQ v1 fimado 1MAC<br>INSERT bitacor _andioriavetto=CARNÉ_EMITIDO, reseltado-EXITO,<br>33 COMMIT<br>201 (codigo, estade:EMITIDO,<br>Concurrencia: el FOR UPDATE serializa<br>emisiones del mismo titular; Ia UNIQUE parcial<br>cames(titlar d) WHERE estdo-EMITID es la<br>Reintento con mismo ldempoteney-Key200 conred de seguridad > 409 ERR_CARNE_YA_EMITIDO.<br><!-- End of picture text -->

_Figura 11. Emisión de carné (CU-02, INT-01/INT-12): el Encargado solicita el carné; el API verifica solvencia en Colecturía, multas en Biblioteca, estado del titular y foto confirmada antes de emitir dentro de una sola transacción._ 

51 



<!-- Start of picture text -->
Usuario / Encargado PWA Nginx Aplicación (Redis 7) (PostgreSQL 16) (INT-01)<br>A. Carga previa (Usuario, sobre su propio titular)<br>selecciona JPG/PNG <= FOTO_MAX_MB<br>POST/api/v1/itulares/(id)/fotografias<br>multipart [archivo, origen-CARGA_PREVIA.<br>JWT + sesión; titular_id del token<br>(RNF-11: nunca de la ruta)<br>5 BEGIN; SELECT titular FOR UPDATE<br>alt [formato no JPG/PNG o tamaño excedido (RN-14)]<br>400 ERR_FOTO_FORMATO_INVALIDO /<br>ERR_FOTO_TAMANO_EXCEDIDO<br>[tipo_tramite=RENOVACION (RN-09)]<br>7 GET solvencia derecho de camé (INT-01)<br>alt [timeout]<br>9 ROLLBACK + bitácora ERROR<br>10 503 ERR_COLECTURIA_NO_DISPONIBLE<br>[sin pago del derecho]<br>{solvente:false}<br>12 ROLLBACK + biticora RECHAZO<br>13 422 ERR_INSOLVENCIA_COLECTURIA<br>[solvente]<br>14 {solvente:true}<br>INSERT fotografias estado=CARGADA,<br>15es_activa-false + fotografia_archivos<br>(contenido BYTEA, checksum_sha256) + bitioora<br>16 COMMIT<br>formato, tamano_bytes}<br>B. Confirmación presencial (solo Encargado, RN-05)<br>18 Encargado confirma imagen en unidad<br>POST /api/v1/fotografias/(fid)/confimacion<br>{presente:true)<br>21 RBAC: ENCARGADO/ADMINISTRADOR<br>alt [rol Usuario]<br>22 403 ERR_ACCESO_DENEGADO<br>[pre�ente != true (RN-05)]<br>23 422 ERR_SOLICITUD_INVALIDA<br>[foto ya CONFIRMADA o vinculada]<br>24 409 ERR_FOTO_VINCULADA<br>BEGIN<br>UPDATE fotografias SET estado=CONFIRMλDA',<br>coninmd en coimada por, es_acvarue<br>25UPDATE fotograflas SET es activa-false<br>WHERE tinular dsame AND es activa hstrial)+ bitácora FOTO_CONFIRMADA<br>26 COMMIT<br>27 200 {fotografia_id, stado:CONFIRMADA}<br>C. Consulta del historial<br>28GET/api/v1/titulares/{id)/fotografias<br>29 peoxy<br>ORDER BY id DESC<br>200 (vigente: {fotografia_id,estado,origen).<br>EF-10: la capa de repositorio de blobs puede<br>fallar de forma controlada -> 503 ERR_FOTOS_NO_DISPONIBLE.<br>No hay almacén externo: el blob vive en BYTEA.<br>carme EMITIDO (RN-10) > 204; si no, 409.<br>Usuario / Encargado PWA Balanceador Nodo de Almacén de Sesiones Base de Datos Colecturia<br>Nginx Aplicación (Redis 7) (PostgreSQL 16) (INT-01)<br><!-- End of picture text -->

_Figura 12. Gestión de fotografía (CU-01, INT-11): subida del binario con validación de formato/tamaño, confirmación presencial por el Encargado y control de solvencia en renovación._ 

52 



<!-- Start of picture text -->
Alta de titular con carta de respaldo<br>datos personales + carta<br>{tipo_carta, referencia, cuota_mensual}<br>4 JWT + sesión + RBAC ENCARGADO<br>alt [Catálogos no disponible (EF-12)]<br>7 503 ERR_CATALOGOS_NO_DISPONIBLE<br>[códigos no publicados]<br>9 422 ERR_ADSCRIPCION_INVÀLIDA<br>[válidos]<br>19 valores oficiales<br>11SELECT 1 FROM titulares WHERE identificador=S1BEGIN<br>alt [identificador ya registrado (dedup)]<br>12 409 ERR_IDENTIFICADOR_DUPLICADO<br>13 INSERT titulares (estado=ACTIVO po defecto, RN-01; tipo_carta segin tipo RN-03) +<br>datos_academicos si ESTUDIANTE (cjlidad=ESTUDIANTE, RN-02)<br>14 POST /cuentas (alta, INT-06) ntificador, nombre, correo, rol)<br>out 5 s, 0 reintentos (no dmotene)<br>alt [IdP no disponible / error (EF-05)]<br>15 X / 5xx<br>16 ROLLBACK — no queda titular huérfano<br>17 503 ERR_IDENTIDAD_NO_DISPONIBLE<br>[alta exitosa]<br>18 [sab]<br>UPDATE cuentas SET sub=Ssub+ biton TULAR CREADO; COMMIT<br>201 [id, identificador, estado:ACTIVO,<br>caldadESTUDIANTEa:ACTIVO]<br>Atomicidad (C-06): Ia llamada a INT-06 es HTTP,<br>no se rvierte sola Estrtegia si el COMMT local<br>falla tras el alta remota, el reintento con el mismo<br>identificador recibe del IdP aya existe» (idempotente<br>por clave externa = identificador) y se reconcilia<br>sub sin duplicar CA-18.1: si Identidad falla, no se<br>reporta la cuenta como activa.<br>Edición de datos (Encargado)<br>21 PATCH /api/v1/titleres/([id)<br>(campos permitidos)<br>22 pooxy<br>UPDATE titlores/danos_academicos<br>(sin tocar estado ni tipo)<br>24 biticora ITULAR_EDITADO<br>25 200 titular actualizado<br>Inactivación (RN-01)<br>26 POST/api/v1/titulares/[id)/inctivacion<br>27 peony<br>BEGIN; UPDATE titulares SET estado'INACTIVO<br>(motivo en bitácora)<br>(20-1N) e/(s)/e/ 1 6<br>alt [IdP falla]<br>30 X<br>politica: la inactivación local<br>se conserva (fuente de verdad) y la<br>desincronización quoda en bitácora ERROR<br>para reconciliación—decisión [SUPUESTO]<br>pendiente de confirmar con el grupo.<br>31 bitácora TITULAR_INACTIVADO; CÓMMIT<br>32 200 [estado:INACTIVO]<br>Los carmés EMITIDO del titular inactivo<br>dejan de ser vigentes en verificación (RN-23:<br>vigente = EMITIDO + fecha ok + titular ACTIVO).<br>PWA Balanceador Nodo de Almacén de Sesiones Base de Datos Catálogos<br>Nginx Aplicación (Redis 7) (PostgreSQL 16) (INT-07) IdP (INT-06)<br><!-- End of picture text -->

_Figura 13. Gestión de titulares (CU-03, INT-06/INT-07/INT-10): alta con verificación de catálogos y creación de cuenta en el IdP con compensación ROLLBACK si falla._ 

53 



<!-- Start of picture text -->
Balanceador Nodo de Almacén de Sesiones Base de Datos<br>Usuario PWA Nginx Aplicación (Redis 7) (PostgreSQL 16)<br>Consulta del propio expediente (RNF-11, CA-14.1)<br>1 abre «Mi expedienteo<br>GET /api/v1/mi-expediente<br>Authorization: Bearer <access><br>proxy<br>4 validar JWT (firma, exp) con JWKS<br> GET sesion:{sid) (jti vigente)<br>alt [sin sesión / token vencido]<br>401 ERR_NO_AUTENTICADO/<br>ERR_TOKEN_EXPIRADO<br>resolver cuenta por sub del token → titular_id<br>(RNF-11: la identidad nunca viene del cliente)<br>alt [cuenta sin titular (personal de unįdad, CU-04/FA-2a)]<br>404 ERR_RECURSO_NO_ENCONTRADO<br>(la PWA muestra el aviso de ausencia)<br>[titular encontrado]<br>SELECT titular + datos_academicos<br>+ foto activa + camé EMITIDO<br>(solo campos del DTO, sin secretos)<br>200 (identificador, nombre_completo,<br>tipo, estado, contacto {..},<br>10adscripcion{.}).<br>datos_academicosll<br>focall<br>Edición de contacto (CU-13, RN-19)<br>edita corro/telefono/direccion<br>PATCH /api/v1/mi-expediente/contacto<br>{correo?, telefono?, direccion?}<br>proxy<br>15 titular por sub del token<br>alt<br>(identificador, nombre, facultad, calidad,<br>CUM, estado...)]<br>16 403 ERR_CAMPO_BLOQUEADO<br>(nada se modifica, EX-3a de CU-13)<br>[solo campos de contacto]<br>BEGIN; UPDATE titulares SET<br>correo/telefono/direccion WHERE id=sub<br>+ bitácora EXPEDIENTE_EDITADO;COMMIT<br>18 200 {contacto actualizado}<br>Intento de acceder a un expediente ajeno (RN-25)<br>19expediente de otro titular<br>20 GET /api/v1/titulares/{otro_identificador}<br>Authorization: Bearer <access><br>21 proxy<br>RBAC: la ruta exige ENCARGADO;<br>22el rol del token es Usuario (RN-25)<br>23 403 ERR_ACCESO_DENEGADO<br>(la pertenencia se valida por sub, no por rutà)<br>Sin conexión: la vista muestra sólo el shell<br>y el aviso «Sin conexión»; ningún dato personal se<br>guarda en el dispositivo (3.5.4.5). El expediente no<br>se encola: la lectura siempre va a la red.<br>Usuario PWA Balanceador Nodo de Almacén de Sesiones Base de Datos<br>Nginx Aplicación (Redis 7) (PostgreSQL 16)<br><!-- End of picture text -->

_Figura 14. Consulta de expediente (CU-04/INT-14): el Usuario consulta su propio expediente; el API valida sesión y titular antes de devolver solo los datos permitidos._ 

54 



<!-- Start of picture text -->
Balanceador Nodo de Almacén de Sesiones Base de Datos Colecturia<br>Encargado PWA Nginx Aplicación (Redis 7) (PostgreSQL 16) (INT-01) Biblioteca (INT-02)<br>solicita carta para titular<br>[tular_id],ldempotency-Key<br>POST/api/v1/cartas-egresado<br>3 proxy<br>4 GET sesion: {sid) (jti vigente)<br>5 JWT válido + RBAC ENCARGADO<br>BEGIN; SELECT titular +<br>datos_academicos FOR UPDATE<br>Requisitos de la carta (RN-17, RN-18, EF-13)<br>alt [calidad  EGRESADO o<br>carrera_finalizada  true]<br>422 ERR_REQUISITOS_CARTA_NO_CUMPLIDOS<br>[cum IS NULL o carrera_finalizada IS NULL (EF-13)]<br>8 422 ERR_DATOS_ACADEMICOS_INCOMPLETOS<br>[cum < 7.0]<br>422 ERR_REQUISITOS_CARTA_NO_CUMPLIDOS<br>isitos:[cum>=7.0], cum:6.9]}<br>Solvencias (RN-18)<br>10 GET solvencia matricula + sualidades (INT-01)<br>neout 5 s, 2 reintentos<br>alt<br>11 X<br>12 ROLLBACK + biticora ERROR<br>13 503 ERR_COLECTURIA_NO DISPONIBLE<br>[rubiros adeudados]<br>{solvente:false, rubeos:]<br>15 ROLLBACK + biticora RECHAZO<br>16 422 ERR_INSOLVENCIA_COLECTURIA<br>[solvente]<br>17 {solvente:true]<br>18 GET multas (INT-02)<br>alt [timeout]<br>20 ROLLBACK + bitácora ERROR<br>21 503 ERR_BIBLIOTECA_NO_DISPONIBLE<br>[multa pendiente]<br>22 {solvente:false, multas:[..]}<br>23 ROLLBACK + biticora RECHAZO<br>24 422 ERR_MULTAS_BIBLIOTECA<br>[sin jmultas]<br>25 [soventetroc, mulus]]<br>Emisión (misma transacción)<br>INSERT cartas_egresado<br>26calidad_al_emitir-EGRESADO.cum_al_emitir=valor vigente,<br>idempotency_key) + bitácora<br>CARTA_EGRESADO_EMITIDA: COMMIT<br>201 {numero, calidad_al_emitiz, cum_al_emitir,<br>27fecha_emision, documento_url:<br>La carta es inmutable: solo INSERT<br>(app_user sin UPDATE/DELETE). El snapshot<br>del CUM y la calidad quedan congelados al emitir<br>(RN-18). Proceso de Grado NO participa en CU-05:<br>es consumidor de INT-05, no proveedor.<br>numero ya emitido. PNF-01 cubre doble<br>envio; EF-13 cubre CUM/finalizada NULL.<br>Encargado PWA Balanceador Nodo de Almacén de Sesiones Base de Datos Colecturia Biblioteca<br>Nginx Aplicación (Redisg) (sG) (INT-01) (INT-02)<br><!-- End of picture text -->

_Figura 15. Emisión de carta de egresado (CU-05, INT-05/INT-13): el API exige CUM ≥ 7.0 y carrera finalizada (INT-05), verifica solvencia y emite la carta en transacción._ 

## **3.5 DISEÑO DE ARQUITECTURA DE INFORMACIÓN E INTERFAZ (PWA)** 

<u>Actores internos y sus roles:</u> 

55 

Usuario: tiene una división de roles entre Estudiante, Docente y Empleado, ya que cada uno solicita diferentes documentos de validación para la generación del carné y un expediente distinto. 

Encargado: es la persona que puede generar el carné de identidad dependiendo del tipo de usuario, genera cartas de egreso, verifica los carnés, gestiona titulares, fotos y citas. 

Administrador: es el perfil del Encargado con privilegios adicionales: es el único rol con acceso a la configuración del entorno (/admin/entorno) y a la bitácora (/admin/bitacora). 

## **3.5.1 Mapa del Sitio y Navegación** 

**Insumos de la Etapa 1:** actores internos y roles (3.5 intro), CU-01 a CU-14 e INT-09 a INT-17 (rutas del API). 

La PWA tiene 3 zonas de acceso: pública (/login y páginas de error), autenticada para cualquier rol (6 vistas: /inicio, /mi-expediente, /mi-fotografia, /mi-carne, /carnes/verificar y /citas) y por rol (Encargado y Administrador). Cada ruta se protege en dos capas: el guardián de rutas del cliente decide qué menú y qué vista se muestran, y el servidor vuelve a validar el token y el rol en cada llamada (RNF-11). Ocultar un menú nunca sustituye la validación del servidor. 

### 3.5.1.1 Reglas de navegación 

Sin sesión, cualquier ruta que no sea pública redirige a /login?next=<ruta>; tras autenticarse se vuelve a next. 

Con sesión pero sin el rol requerido, la ruta muestra /error/403 y no revela si el recurso existe. 

Un token vencido (401 ERR_TOKEN_EXPIRADO) purga el almacenamiento local y envía a /login (ver 3.5.4.6). 

Sin red, el shell carga desde caché; las vistas de datos muestran /sin-conexion o el aviso de la vista (ver 3.5.4.3). 

El menú se construye con el rol del token: Usuario (Estudiante, Docente, Empleado) ve Inicio, Mi expediente, Mi fotografía y Mi carné; el Encargado agrega Titulares, Confirmar fotografía, Generar carné y Cartas de egresado; el Administrador ve lo mismo que el Encargado y además Ambiente y Bitácora. 

### 3.5.1.2 Tabla de rutas 

|**Ruta**|**Vista**|**Caso**<br>**de uso**|**Acceso**|**Roles permitidos**|
|---|---|---|---|---|
|**/login**|Inicio de sesión (OIDC<br>con el IdP)|—|Público|Todos|
|**/sin-conexion**|Aviso de falta de red<br>(shell en caché)|—|Público|Todos|
|**/error/403**|Acceso denegado|—|Público|Todos|
|**/error/404**|Ruta inexistente|—|Público|Todos|
|**/inicio**|Panel inicial con accesos<br>según rol|—|Autenticad<br>o|Todos los roles|
|**/mi-expediente**|Mi expediente (lectura +<br>contacto editable)|CU-0<br>4|Autenticad<br>o|Estudiante,<br>Docente,<br>Empleado|
|**/mi-fotografia**|Mi fotografía: subir,|CU-0|Autenticad|Estudiante,|



56 

||consultar,<br>renovar,<br>eliminar|1|o|Docente,<br>Empleado|
|---|---|---|---|---|
|**/mi-fotografia/nueva**|Capturar<br>o<br>subir<br>fotografía|CU-0<br>1|Autenticad<br>o|Estudiante,<br>Docente,<br>Empleado|
|**/mi-carne**|Mi carné digital (QR) y<br>versión imprimible|CU-0<br>2|Autenticad<br>o|Estudiante,<br>Docente,<br>Empleado|
|**/titulares**|Lista y búsqueda de<br>titulares|CU-0<br>3|Por rol|Encargado<br>(incluye<br>Administrador)|
|**/titulares/nuevo**|Registrar titular con carta<br>de respaldo|CU-0<br>3|Por rol|Encargado|
|**/titulares/:id**|Detalle del titular|CU-0<br>3|Por rol|Encargado<br>(incluye<br>Administrador)|
|**/titulares/:id/editar**|Actualizar datos, calidad<br>y CUM; inactivar|CU-0<br>3|Por rol|Encargado|
|**/fotografias/confirmar**|Confirmar<br>fotografía<br>presencial|CU-0<br>1|Por rol|Encargado|
|**/carnes/generar**|Generar o renovar carné<br>(verificar requisitos)|CU-0<br>2|Por rol|Encargado|
|**/cartas-egresado**|Verificar requisitos y<br>emitir carta de egresado|CU-0<br>5|Por rol|Encargado|
|**/cartas-egresado/:id**|Carta emitida: descargar o<br>imprimir|CU-0<br>5|Por rol|Encargado|
|**/admin/ambiente**|Ambiente activo (solo<br>lectura; el cambio se hace<br>por<br>configuración,<br>CU-07)|CU-0<br>7|Por rol|Administrador|
|**/admin/bitacora**|Bitácora de auditoría<br>(solo lectura)|—|Por rol|Administrador|



En la columna de roles, «Encargado» incluye al perfil Administrador (Etapa 1, sección 2.3). Además, /carnes/verificar (CU-14) es una vista autenticada para cualquier rol: el Usuario o el Encargado ingresa o escanea el código y la PWA muestra si el carné está vigente. 

57 



<!-- Start of picture text -->
PWA (SPA + Service Worker)<br>ZONA PÚBLICA ZONAAUTENTICADA POR ROL: ENCARGADO POR ROL: ADMINISTRADOR<br>4 vistas · sin sesión cualquier rol · 6 vistas incluye ADMINISTRADOR perfil del Encargado + CU-07<br>/login /inicio /titulares /admin/ambiente<br>Inicio de sesión (OIDC) Panel inicial - todos los roles Lista y básqueda · CU-03 Solo lectura · CU-07<br>/sin-conexion /mi-expediente /titulares/nuevo /admin/bitacora<br>Aviso de falta de red CU-04 · CU-13 Alta con carta - CU-03 Solo lectura · RF-13<br>/error/403 /mi-fotografia /titulares/:id<br>Acceso denegado CU-01 Detalle · CU-03<br>/error/404 /mi-fotografia/nueva /titulares/:id/editar<br>Ruta inexistente CU-01 Actualizar e inactivar · CU-03<br>/mi-carne /fotografias/confirmar<br>CU-02 (lectura) Confimmación presencial · CU-01<br>/carnes/verificar /carnes/generar<br>CU-14 Generar o renovar · CU-02<br>/cartas-egresado<br>Verificar y emitir · CU-05<br>/cartas-egresado/:id<br>Descargar o imprimir · CU-05<br><!-- End of picture text -->

Figura 16. Mapa del sitio de la PWA: zonas pública, autenticada y por rol con sus rutas. 

## **3.5.2 Matriz de Permisos por Rol y Vista** 

**Insumos de la Etapa 1:** actores internos (3.5 intro), CU-01 a CU-14, RF-01 a RF-20, RN-13, RN-19 y RN-25; roles de servicio de INT-03/05/08/16/17. 

Cada celda indica las operaciones permitidas: **C** crear, **R** leer, **U** actualizar, **D** eliminar; — significa sin acceso. Aplica mínimo privilegio: lo que no aparece como permitido está denegado y el servidor responde 403 ERR_ACCESO_DENEGADO. En el sistema no hay borrado físico de titulares ni carnés (RN-01): **D** sobre un titular significa inactivación lógica, y en fotografía significa eliminar una foto que no está vinculada a un carné. 

|**Vista / recurso**|**Ruta**|**Usuario**<br>**(Estudiante,**<br>**Docente,**<br>**Empleado)**|**Encargado**|**Administrador**<br>**(Encargado +**<br>**CU-07)**|
|---|---|---|---|---|
|**Panel inicial**|/inicio|R|R|R|
|**Mi expediente:**<br>**datos**<br>**personales,**<br>**institucionales,**<br>**académicos**|/mi-expediente|R (solo el<br>propio)|—|—|
|**Mi expediente:**<br>**contacto (correo,**<br>**teléfono,**<br>**dirección)**|/mi-expediente|U (solo el<br>propio)|—|—|
|**Mi fotografía**|/mi-fotografia|C R U D (solo<br>la propia; D<br>solo si no está<br>vinculada)|—|—|



58 

|**Gestión**<br>**y**<br>**confirmación de**<br>**fotografía**<br>**presencial**|/fotografias/confirmar|—|C R U D<br>(confirmar<br>es U)|C R U D|
|---|---|---|---|---|
|**Mi carné (QR e**<br>**imprimible)**|/mi-carne|R (solo<br>propio)|el<br>R|R|
|**Generar**<br>**o**<br>**renovar carné**|/carnes/generar|—|C<br>U<br>(renovar)|C U|
|**Verificar**<br>**autenticidad de**<br>**un**<br>**carné**<br>**(CU-14)**|/carnes/verificar|R|R|R|
|**Titulares (lista,**<br>**detalle)**|/titulares, /titulares/:id|—|R|R|
|**Titulares (alta**<br>**con carta de**<br>**respaldo)**|/titulares/nuevo|—|C|C|
|**Titulares (datos,**<br>**calidad, CUM)**|/titulares/:id/editar|—|U|U|
|**Titulares**<br>**(inactivar)**|/titulares/:id/editar|—|D (lógico)|D (lógico)|
|**Carta**<br>**de**<br>**egresado**|/cartas-egresado, /cartas-<br>egresado/:id|—|C R|C R|
|**Ambiente activo**<br>**(CU-07)**|/admin/ambiente|—|—|R|
|**Bitácora**<br>**de**<br>**auditoría**|/admin/bitacora|—|—|R|



#### **Reglas que no se ven en la tabla** 

Pertenencia: para el rol Usuario, el servidor toma el titular del token y nunca de la ruta ni del cuerpo; así nadie lee ni modifica el expediente, la foto o el carné de otro titular cambiando un identificador. 

Campos bloqueados: calidad, CUM, carrera finalizada y estado solo los modifica el Encargado (RN-19); el Usuario solo edita contacto. 

Administrador: no es un actor aparte; es el perfil del Encargado (Etapa 1, sección 2.3). Hereda todos sus permisos y es el único que accede a la configuración del entorno (CU-07) y a la bitácora. 

Todo C, U o D (incluida la inactivación) queda en bitacora_auditoria con actor, fecha y recurso. 

#### **Clientes de servicio (sistemas externos, no son actores internos)** 

|**Cliente**|**Operación**|**Permi**|
|---|---|---|
|||**so**|
|**Colecturía**|Consultar estado, calidad y cuota mensual de un estudiante (INT-03)|R|



**Proceso de** Consultar datos académicos: estado, calidad, CUM y finalización R 

59 

|**Grado**|(INT-05, RN-20)|
|---|---|
|**Biblioteca**|Consultar vigencia del carné, estado y tipo de titular (INT-08)<br>R|



## **3.5.3 Wireframes de Baja Fidelidad** 

**Insumos de la Etapa 1:** CU-01 a CU-05 (los cinco CU principales de la Etapa 1, AJ-22), CU-06 y CU-13; RF, CA y RN citados en cada pantalla. 

### 3.5.3.1 Pantalla de Gestionar foto 

#### **<u>Actor involucrado:</u>** 

- Encargado 

#### **<u>Caso de uso:</u>** 

- CU-01: Gestionar foto: Agrupa las 4 operaciones CRUD de fotografía (subir/capturar, consultar, renovar/confirmar y eliminar foto no vinculada). 

#### **<u>Requerimientos funcionales:</u>** 

- RF-04 | Prioridad: Alta | CU asociados: CU-01, CU-02 

   - Descripción: El sistema deberá mostrar el estado de la fotografía del titular y registrar su toma o confirmación final durante la atención presencial en la unidad. 

   - Criterio de aceptación: 

      - CA-04.1: Dado un titular presente en la unidad con fotografía previa apta, cuando el Encargado confirma la imagen, entonces queda validada para emitir el carné. 

- RF-05 | Prioridad: Media | CU asociados: CU-01 

   - Descripción: El sistema deberá permitir las operaciones CRUD de fotografía (cargar, consultar, sustituir/renovar y eliminar) respetando la restricción de solvencia de derecho de carné en renovaciones y la no vinculación al eliminar. 

   - Criterio de aceptación: 

      - CA-05.1: Dada una renovación sin pago del derecho de carné, cuando el Usuario intenta subir o renovar la fotografía, entonces se bloquea el cambio y se conserva la imagen anterior. 

      - CA-05.2: Dada una primera emisión, se permite subir la foto sin restricción financiera. 

      - CA-05.3: Una foto no vinculada a carné emitido puede eliminarse. 

#### **<u>Requerimientos no funcionales:</u>** 

- RNF-07 | Categoría: Instalación móvil (PWA - Comportamiento Offline) | Prioridad: Alta `o` Métrica: Carga su interfaz en caché sin red; sin conexión no confirma emisiones. 

   - Método de verificación: Instalar por HTTPS y activar modo avión. 

   - Condición de medición: Dispositivo móvil con certificado confiable y caché poblada. 

#### **<u>Reglas de negocio:</u>** 

- RN-05 (Límite - Alta): El usuario debe presentarse físicamente a la unidad para la confirmación/toma de fotografía y la generación del carné. La carga previa no sustituye la atención presencial. 

- RN-10( Límite -Media): Solo se permite eliminar una fotografía previa que aún no haya sido vinculada a un carné emitido. 

60 

- RN-11 (Estado- Alta ): La generación del carné únicamente procede para un titular en estado Activo con datos completos y fotografía confirmada. 

- RN-14 (Límite - Media): Las fotografías cargadas o sustituidas deben cumplir formato JPG o PNG y no superar el tamaño máximo configurado. 

#### **Estados clave:** 

- **Estado sin conexión:** Operación exclusiva en modo consulta; las acciones de toma presencial, validación e inactivación de la fotografía permanecen inhabilitadas. 

- **Almacén de imágenes inaccesible:** Se suspende la validación, reemplazo o eliminación de archivos. 



<!-- Start of picture text -->
A Web Page<br>× https://<br>Gestionar fotografia<br>1  El títular está presente<br>2 Buscar<br>Apellido:<br>Nombre<br>Facultad:<br>Tipo:<br>3 Tomar Fotografía 5 Confirmar cambios Eliminar 4<br><!-- End of picture text -->

Figura 17. Wireframe de la pantalla Gestionar foto (Encargado). 

|**#**|**Componente UI**|**Evento**|
|---|---|---|
|**1**|Checklist de presencia del<br>solicitante|Habilita el botón de “Confirmar”, siempre y cuando<br>exista una foto cargada previamente, de esta forma<br>cumplir con RN-05.|
|**2**|Buscador de titular|Se escribe el identificador y solo muestra los titulares<br>activos.|
|**3**|Botón “Tomar fotografía”|Permite la opción de subir una foto en formato JPG o<br>PNG, siguiendo RN-14.|
|**4**|Botón “Eliminar”|Se encontrará desactivada si el sistema detecta que es un<br>carné ya emitido.|



61 

**5** Botón de “Confirmar cambios” 

Válida la emisión correcta del carné con los datos correctos y completos. 

### 3.5.3.2 Pantalla Mi fotografía (Usuario) **<u>Actor involucrado:</u>** 

- Usuario (Estudiante, Docente, Empleado) 

#### **<u>Caso de uso:</u>** 

- CU-01: Gestionar foto (autoservicio): el Usuario consulta el estado de su fotografía, sube una nueva, solicita cita presencial y elimina una foto no vinculada. La confirmación final siempre es presencial (RN-05). 

#### **<u>Requerimientos funcionales:</u>** 

- RF-04 | Prioridad: Alta | CU asociados: CU-01 

   - Descripción: El sistema deberá mostrar al Usuario el estado de su fotografía vigente y permitirle subir o sustituirla cuando el trámite lo permita, registrando la operación en bitácora. 

   - Criterio de aceptación: 

      - CA-04.1: Dado un Usuario autenticado, cuando ingresa a Mi fotografía, el sistema muestra su foto vigente, su estado (CARGADA/CONFIRMADA) y el historial. 

      - CA-05.1: En renovación, subir o sustituir foto exige el derecho de carné vigente en Colecturía (INT-01); sin solvencia la operación se bloquea con ERR_INSOLVENCIA_COLECTURIA y se conserva la foto anterior. 

      - CA-05.2: En primera emisión la subida no exige solvencia. 

      - CA-05.3: Solo puede eliminarse una foto no vinculada a un carné emitido (RN-10). 

#### **<u>Requerimientos no funcionales:</u>** 

- RNF-07 | Categoría: Instalación móvil (PWA - Comportamiento Offline) | Prioridad: Alta 

   - Métrica: La pantalla carga desde el shell en caché sin red; la foto y sus acciones requieren conexión. 

   - Método de verificación: Instalar la PWA, activar modo avión y comprobar que la pantalla muestra el aviso de sin conexión sin exponer datos. 

#### **<u>Reglas de negocio:</u>** 

- RN-05 (Límite - Alta): La confirmación/toma presencial es obligatoria; la foto subida queda en estado CARGADA hasta que el Encargado la confirma. 

- RN-10 (Límite - Media): Solo se elimina una fotografía no vinculada a un carné emitido. 

- RN-14 (Límite - Media): Formato JPG o PNG, máximo 5 MB; se valida en el cliente y otra vez en el servidor. 

#### **<u>Estados clave:</u>** 

- Estado sin conexión: solo lectura del shell; la foto y las acciones muestran aviso de sin conexión (ver 3.5.4.3). 

- Almacén de imágenes inaccesible: la subida se rechaza con ERR_FOTOS_NO_DISPONIBLE y se conserva la foto anterior. 

#### **<u>Componentes de la pantalla:</u>** 

62 

|**#**|**Componente UI**|**Evento**|
|---|---|---|
|**1**|Miniatura de la foto vigente|Muestra la imagen confirmada<br>o el marcador de pendiente|
|**2**|Insignia de estado|Indica CONFIRMADA /<br>CARGADA y vigencia|
|**3**|Botón Subir fotografía|Abre selector de archivo; valida<br>formato y tamaño antes de<br>enviar|
|**4**|Botón Cita presencial|Navega a /citas para agendar la<br>confirmación|
|**5**|Enlace Eliminar|Solo visible si la foto no está<br>vinculada; pide confirmación|
|**6**|Historial de fotos|Lista estados y fechas de las<br>fotografías anteriores|



63 

ST24001 - Estudiante 

# Mi fotografía 



<!-- Start of picture text -->
[IMG] foto vigente<br>Fotografia actual<br>(m)<br>JPG · 184 KB<br>CONFIRMADA·vigente<br>La fotografia fue confirmada presencialmente el 12/11/2026. Para<br>sustituirla en renovación necesitas el derecho de carné vigente en<br>Colecturía.<br>Acciones<br>Subir fotografía (JPG/PNG, máx. 5 MB)<br>Solicitar cita presencial para foto<br><!-- End of picture text -->

Figura 18. Wireframe de la pantalla Mi fotografía (Usuario): estado, acciones de autoservicio e historial. 

### 3.5.3.3 Pantalla de Generar carné **<u>Actor involucrado:</u>** 

- Encargado 

#### **<u>Caso de uso:</u>** 

- CU-02: Generar carné: Emite (primera vez) o renueva la credencial digital con código QR y versión imprimible tras validar requisitos y solvencias. 

#### **<u>Requerimientos funcionales:</u>** 

- RF-04 | Prioridad: Alta | CU asociados: CU-01, CU-02 `o` Descripción: El sistema deberá mostrar el estado de la fotografía del titular y registrar su toma o confirmación final durante la atención presencial en la unidad. 

64 

   - Criterio de aceptación: 

      - CA-04.1: Dado un titular presente en la unidad con fotografía previa apta, cuando el Encargado confirma la imagen, entonces queda validada para emitir el carné. 

- RF-07 | Prioridad: Alta | CU asociados: CU-01, CU-02, CU-05, CU-08 

   - Descripción: El sistema deberá consultar al Sistema de Colecturía la solvencia de los pagos aplicables al tipo de titular (derecho de carné en renovaciones; matrícula y mensualidades para estudiantes). 

   - Criterio de aceptación: 

      - CA-07.1: Dado un estudiante con mensualidad o matrícula pendiente, cuando se consulta su solvencia durante la emisión del carné, entonces se informa el rubro adeudado y se bloquea la emisión. 

- RF-08 | Prioridad: Alta | CU asociados: CU-02, CU-05, CU-09 

   - Descripción: El sistema deberá consultar al Sistema de Biblioteca la existencia de multas pendientes antes de emitir o renovar el carné o emitir carta de egresado a un estudiante. 

   - Criterio de aceptación: 

      - CA-08.1: Dado un estudiante con multa pendiente en Biblioteca, cuando el sistema consulta durante la emisión del carné o carta de egresado, entonces se informa el impedimento y se bloquea el documento. 

- RF-09 | Prioridad: Alta | CU asociados: CU-02 

   - Descripción: El sistema deberá generar y conservar un carné universitario digital con código QR con los datos del titular y proveer una versión apta para impresión. 

   - Criterio de aceptación: 

      - CA-09.1: Dado un titular Activo presente en la unidad con fotografía confirmada y solvencias aprobadas, cuando el Encargado genera el carné, entonces se registra la emisión y se habilita el carné digital con QR y su versión imprimible. 

- RF-13 | Prioridad: Media | CU asociados: CU-02, CU-05, CU-07, CU-08, CU-09, CU-10 

   - Descripción: El sistema deberá registrar en bitácora de auditoría las emisiones de carné, cartas de egresado, consultas a sistemas externos y cambios de configuración. 

   - `o` Criterio de aceptación: 

      - CA-13.1: Dada una emisión confirmada de carné o carta de egresado, cuando el sistema finaliza la generación, entonces persiste un evento de auditoría con fecha, actor y resultado. 

#### **<u>Reglas de negocio:</u>** 

- RN-05 | Tipo: Límite | Prioridad: Alta | RF asociados: RF-04, RF-06, RF-09 

   - Regla: El usuario debe presentarse físicamente a la unidad para la confirmación/toma de fotografía y la generación del carné. La carga previa no sustituye la atención presencial. 

- RN-06 | Tipo: Cálculo | Prioridad: Alta | RF asociados: RF-07, RF-09 `o` Regla: La emisión del carné por primera vez es gratuita ($0.00). La renovación requiere estar solvente del pago de derechos de carné en Colecturía. 

- RN-07 | Tipo: Cálculo | Prioridad: Alta | RF asociados: RF-07 

   - Regla: El valor de la matrícula es uniforme de $10.00 por ciclo para todo estudiante. 

- RN-08 | Tipo: Estado | Prioridad: Alta | RF asociados: RF-07, RF-08, RF-09 

   - Regla: Para emitir o renovar el carné de un estudiante se exige solvencia de matrícula, mensualidades (Colecturía) y multas de Biblioteca. 

- RN-09 | Tipo: Límite | Prioridad: Media : 

65 

   - Regla: En primera emisión el usuario puede subir su fotografía previa sin restricción financiera. En renovación, subir o sustituir la foto exige solvencia del pago de derecho de carné. 

- RN-11 | Tipo: Estado | Prioridad: Alta | RF asociados: RF-04, RF-09 

   - Regla: La generación del carné únicamente procede para un titular en estado Activo con datos completos y fotografía confirmada. 

- RN-12 | Tipo: Límite | Prioridad: Alta | RF asociados: RF-09, RF-12 

   - Regla: El carné digital debe incorporar un código QR con los datos del usuario y ofrecer una versión lista para impresión. 

- RN-22 | Tipo: Cálculo | Prioridad: Alta | RF asociados: RF-07, RF-09 `o` Regla: El arancel de renovación recaudado en Colecturía es de $3.00 para estudiantes y $5.00 para docentes o empleados; la primera emisión es gratuita. 

#### **<u>Estados clave:</u>** 

- **No se puede generar el carné.** Rubros adeudados: matrícula, mensualidades y multas de Biblioteca. Regularice en Colecturía y Biblioteca. 

- **Colecturía no responde:** No se presume solvencia y el trámite queda bloqueado. El incidente se registra en bitácora. 

- **Sin conexión.** Generar carné no está disponible sin conexión; no se guarda nada en este dispositivo. 

- **Base de datos no disponible.** No se confirma la emisión ni se registra el carné. Intente más tarde. 

- **Carné emitido:** En el momento en que el sistema logra validar todos los datos y solvencias importantes, el sistema habilita únicamente el botón de “Imprimir”; el modelo permite un solo carné vigente por titular, por lo que no se ofrece generar otro (RN-16, AJ-10). 



<!-- Start of picture text -->
A Web Page<br>凸 https://<br>Generar Carné<br> El títular está presente<br>1 Buscar<br>Apellldo:<br>Nombre<br>Facultad:<br>7 Ver fotografia<br>Tippo.<br>2 Renovación O Primera emisión<br>Requisitos<br>Consultar 4<br>3<br>Resumen del trámite<br>Tippo. 5<br>Monto:<br>Conteo de requisitos:<br>6 Generar Imprimir<br><!-- End of picture text -->

Figura 19. Wireframe de la pantalla Generar carné. 

66 

|**#**|**Componente UI**|**Evento**|
|---|---|---|
|**1**|Buscador de identificador|Debe de existir el identificador antes para poder emitir el<br>carné.|
|**2**|Selección del tipo de trámite|Define qué se exige: en primera emisión no hay pago de<br>derecho (RN-06); docentes y empleados no pagan en<br>primera emisión|
|**3**|Requisitos de comprobación|Al abrir verifica: foto confirmada (CU-01, FA-2a),<br>solvencia en INT-01 (CU-08) y multas en INT-02<br>(CU-09, solo estudiantes). Cada fila: Cumple, No cumple<br>o Sin respuesta. Todo se audita (RF-13).|
|**4**|Botón “Consultar”|Nunca se asume solvencia si no hay respuesta, por lo<br>tanto el sistema verifica los requisitos.|
|**5**|Resumen del trámite|Arancel de renovación $3.00 (estudiante) o $5.00<br>(docente o empleado); primera emisión $0.00 (RN-06,<br>RN-22).|
|**6**|Botón “Generar”|Genera una transacción que crea el carné y el QR.|
|**7**|Botón “Ver fotografía”|Muestra la fotografia actual abriendo la pantalla de<br>“Gestionar fotografia”.|



### 3.5.3.4 Pantalla de Gestionar datos personales **<u>Actor involucrado:</u>** 

- Encargado 

- Usuario 

#### **<u>Caso de uso:</u>** 

- CU-03: Gestionar datos personales: Agrupa las 4 operaciones CRUD de titulares: registrar con carta, consultar, actualizar datos/calidad/CUM e inactivar estado. 

#### **<u>Requerimientos funcionales:</u>** 

- RF-02 | Prioridad: Alta | CU asociados: CU-03 

   - Descripción: El sistema deberá permitir al Encargado registrar, consultar, actualizar e inactivar (CRUD) los datos personales e institucionales de estudiantes, docentes y empleados respaldados por la carta correspondiente. 

   - Criterio de aceptación: 

      - CA-02.1: Dada una carta de nuevo ingreso con facultad, escuela-carrera y cuota mensual y un identificador no registrado, cuando el Encargado guarda los datos completos, entonces se crea un único registro con los datos institucionales y la cuota indicada. 

- RF-03 | Prioridad: Alta | CU asociados: CU-03 

   - Descripción: El sistema deberá almacenar el estado institucional (Activo/Inactivo) de cada titular y, para estudiantes, su calidad académica (Estudiante/Egresado/Graduado), finalización de carrera y CUM, permitiendo su actualización autorizada. 

   - Criterio de aceptación: 

      - CA-03.1: Dado un estudiante nuevo, cuando se registra, entonces queda automáticamente con estado Activo y calidad Estudiante. 

   - CA-03.2: Cuando el Encargado actualiza su calidad a Egresado e ingresa el CUM, el sistema persiste ambos valores. 

67 

- RF-18 | Prioridad: Alta | CU asociados: CU-03 

   - Descripción: El sistema deberá notificar al IdP las altas, inactivaciones y cambios de rol derivados de la gestión de titulares. 

   - Criterio de aceptación: 

      - CA-18.1: Dado un nuevo registro confirmado, cuando se solicita el alta en Identidad, se almacena la confirmación; si Identidad falla, no se reporta la cuenta como activa. 

- RF-19 | Prioridad: Media | CU asociados: CU-03 

   - Descripción: El sistema deberá obtener del servicio institucional de Catálogos las facultades, escuelas y carreras disponibles para adscribir a las personas registradas. 

   - Criterio de aceptación: 

   - CA-19.1: Con el servicio de Catálogos disponible, el Encargado selecciona facultad, escuela y carrera únicamente de los valores oficiales publicados. 

#### **<u>Reglas de negocio:</u>** 

- RN-01 | Tipo: Estado | Prioridad: Alta | RF asociados: RF-03 

   - Regla: Todo usuario (estudiante, docente o empleado) registrado inicia en estado Activo y posteriormente puede pasar a Inactivo. 

- RN-02 | Tipo: Estado | Prioridad: Alta | RF asociados: RF-03 

   - Regla: La calidad académica inicial del estudiante es Estudiante; al finalizar toda la carrera pasa a Egresado y al completar la graduación pasa a Graduado. 

- RN-03 | Tipo: Límite | Prioridad: Alta | RF asociados: RF-02 

   - Regla: En la primera solicitud de carné se debe presentar carta de nuevo ingreso (estudiante) o carta de contratación (docente o empleado). 

- RN-04 | Tipo: Límite | Prioridad: Alta | RF asociados: RF-02, RF-10 

   - Regla: La carta de contratación indica facultad y escuela; la carta de nuevo ingreso indica facultad, escuela-carrera y valor de cuota mensual, dato que es consultado por Colecturía. 

- RN-24 | Tipo: Estado | Prioridad: Alta | RF asociados: RF-19 



<!-- Start of picture text -->
o Regla: Las facultades, escuelas y carreras provienen del sistema institucional de<br>Catálogos y no se duplican como catálogo independiente.<br>A Web Page<br>× https://<br>Registrar títular<br>1 Estado:<br>Datos<br>Apelldo: Nombre:<br>Correo electrónico: Número de teléfono:<br>Tipo de usuario: ComboBox Identificador: 3<br>2 Generar<br>Adscripción<br>Facultad: ComboBox 4<br>Carrera ComboBox<br>Presenta:<br> Presenta x documento 5<br>Presenta:<br>Calidad de estudiante: ComboBox 6<br>CUM:  Carrera finalizada<br>7 Guardar Editar<br><!-- End of picture text -->

68 

Figura 20. Wireframe de la pantalla Gestionar datos personales. 

|**#**|**Componente UI**|**Evento**|
|---|---|---|
|**1**|Label de “Estado”|Al crear a un titular: estado Activo y calidad Estudiante<br>los asigna el sistema (RN-01, RN-02). Si en algún<br>momento se necesita cambiar de estado se puede<br>desactivar.|
|**2**|ComboBox tipo de usuario|Estudiante, Docente o Empleado. Muestra u oculta cuota<br>mensual y datos académicos.|
|**3**|TextBox de identificador y<br>botón “Generar”|El TextBox muestra el identificador del titular (dato de<br>entrada; el sistema lo asigna, no se genera en el cliente).<br>Al presionar el botón el sistema genera un carné único<br>que no se repita, siguiendo la normativa de estructura del<br>carné. El TextBox se muestra deshabilitado ante las<br>ediciones.|
|**4**|ComboBox de facultad y<br>carrera|Solo valores oficiales (RN-24). Son datos precargados<br>que provienen del servicio de Catálogos (INT-07,<br>RN-24).|
|**5**|CheckList de los documentos a<br>presentar.|Obligatoria en el alta: nuevo ingreso (estudiante) o<br>contratación (docente o empleado) (RN-03, RN-04). De<br>la carta salen facultad, escuela-carrera y cuota mensual.|
|**6**|Container de datos académicos|Calidad, carrera finalizada y CUM los edita solo el<br>Encargado al actualizar (RF-03, CA-03.2, RN-02).<br>Rango del CUM 0.0 a 10.0 es un supuesto.|
|**7**|Botón “Guardar”|Valida los datos para la creación exitosa de un nuevo<br>titular.|



#### **<u>Eventos claves:</u>** 

- **Servicio de Catálogos no disponible.** No se registra la adscripción sin verificarla. Sin conexión, el formulario queda en solo lectura. 

- **Fallo en el servidor.** No permite el registro correcto del carné por fallos en el servidor. 

### 3.5.3.5 Pantalla de Consultar expediente 

#### **<u>Casos de uso:</u>** 

- CU-04: Consultar expediente: Permite al Usuario autenticado visualizar su expediente personal, institucional y académico. 

#### **<u>Requerimientos funcionales:</u>** 

- RF-13: El sistema deberá registrar en bitácora de auditoría las emisiones de carné, cartas de egresado, consultas a sistemas externos y cambios de configuración. 

- RF-14: El sistema deberá permitir a cada Usuario autenticado consultar su propio expediente personal e institucional de acuerdo con su rol. 

- RF-15: El sistema deberá permitir al Usuario editar únicamente sus datos permitidos (contacto) manteniendo bloqueados los campos institucionales y académicos. 

#### **<u>Reglas de negocio:</u>** 

- RN-19: Los titulares solo pueden editar sus datos de contacto; identificador, nombre, facultad, escuela-carrera, estado, calidad académica y CUM quedan bloqueados. 

69 



<!-- Start of picture text -->
A Web Page<br>× https://<br>Información Documentos<br>Información General<br>Nombre<br>Apellido<br>Fecha de nacimiento<br>Dirección<br>DUI<br>NIE<br>Estado Laboral ComboBox<br>País<br>Facultad:<br>Carrera<br>Guardar Editar<br><!-- End of picture text -->

Figura 21. Wireframe de la pantalla Consultar expediente. 



<!-- Start of picture text -->
A Web Page<br>x https://<br>Información Documentos<br>Documento solicitado Documento solicitado<br>Subir Eliminar Subir Eliminar<br>Documento solicitado Documento solicitado<br>Subir Eliminar Subir Eliminar<br><!-- End of picture text -->

Figura 22. Wireframe de la pantalla Consultar expediente (segunda vista). 

70 

|**#**|**Componente UI**|**Evento**|
|---|---|---|
|**1**|Pestaña “Información” única<br>con los datos del titular.|Ayuda a dividir el tipo de información que se quiere<br>almacenar del titular.|
|||Permite cambios en la información que se agrega.|
|**2**|TextBox en el apartado<br>“Información”|Muestra toda la información previamente ingresadas, se<br>le permite editar la información personal al Encargado y<br>al Usuario, sin embargo, no se le permite cambiar el<br>carné y el estado asignado al Usuario. Además hay un<br>apartado que permite ver el CUM del estudiante.|
|**3**|Botón “Subir” y “Eliminar”|Permite agregar documentos en pdf de manera digital.|



#### **<u>Estados clave:</u>** 

- **Tu sesión expiró.** Inicia sesión de nuevo para ver tu expediente. 

- **Sin conexión.** El expediente no se guarda en el dispositivo. Conéctate para consultarlo. 

**Servicio no disponible.** No se pudo leer la base de datos. Reintente en unos minutos. 

### 3.5.3.6 Pantalla de Emitir carta de egresado **<u>Actor:</u>** 

- Encargado 

#### **<u>Caso de uso:</u>** 

- CU-05: Emitir carta de egresado: Genera la carta de egresado tras verificar calidad Egresado, carrera finalizada, CUM >= 7.0 y solvencias vigentes. 

#### **<u>Requerimientos funcionales:</u>** 

- RF-07: El sistema deberá consultar al Sistema de Colecturía la solvencia de los pagos aplicables al tipo de titular (derecho de carné en renovaciones; matrícula y mensualidades para estudiantes). 

- RF-08: El sistema deberá consultar al Sistema de Biblioteca la existencia de multas pendientes antes de emitir o renovar el carné o emitir carta de egresado a un estudiante. 

- RF-13: El sistema deberá registrar en bitácora de auditoría las emisiones de carné, cartas de egresado, consultas a sistemas externos y cambios de configuración. 

- RF-16: El sistema deberá exponer una API autenticada para que el Sistema de Proceso de Grado consulte los datos académicos e institucionales del estudiante (CUM, calidad, estado y finalización). 

- RF-17:El sistema deberá emitir la carta de egresado únicamente para estudiantes con calidad Egresado, carrera finalizada, CUM mayor o igual a 7.0 y solvencia de matrícula, mensualidades y multas de biblioteca. 

71 



<!-- Start of picture text -->
A Web Page<br>× https://<br>Carta de egresado<br>7Estado:<br>Datos<br>Identificador: search 1<br>Requisitos para emitir<br>Estado del titular: 2<br>Calidad de egresado:<br>Carrera finaliza:<br>CUM:<br>Solvenia de colecturía:<br>Solvencia de biblioteca vigente:<br>Emitir 3<br><!-- End of picture text -->

Figura 23. Wireframe de la pantalla Emitir carta de egresado. 

|**#**|**Componente UI**|**Evento**|
|---|---|---|
|**1**|Buscador de identificador|Se ingresa el identificador para verificar la vigencia del<br>carné.|
|**2**|Container de “Requisitos por<br>emitir”.|Debe de mostrar aprobadas las consultas sobre los<br>requerimientos de emisión de la carta de egresado, como:<br>el CUM adecuado, solvencia de colecturía y vigencia de<br>la biblioteca.|
|**3**|Botón “Emitir”.|Realiza una verificación completa de los requerimientos<br>evaluado para poder emitir exitosamente el proceso.|
|**4**|Label de “Estado”.|Muestra el estado activo o inactivo del estudiante.|
|**Accion**|**es clave:**||



No todos los requisitos cumplen: **No se puede emitir.** Faltan 2 requisitos (FA-2a, FA-3a). No se genera la carta. 

- **Servicio de Colecturía no disponible.** No se puede verificar la solvencia; no se emite la carta. 

- **Datos académicos incompletos o no disponibles (EF-13). No se registra la carta.** 

- **Sin conexión.** No hay emisión sin red; el sistema no encola la solicitud. 

- **Carta de egresado emitida.** Registrada con fecha y número. 

## **3.5.4 Diseño del Comportamiento Offline y Seguridad Local (PWA)** 

**Insumos de la Etapa 1:** RNF-06 y RNF-07; RESTR-04, RESTR-05, RESTR-06, RESTR-08, RESTR-09 y RESTR-11; EF-07 y EF-11. 

Con el RNF-07 la PWA carga su interfaz desde caché sin conexión, pero no emite nada sin red y no guarda datos personales en el dispositivo. La estrategia: se guarda en caché solo código público (el shell); los datos de la API van siempre a la red; no hay cola de escrituras. 

72 

### 3.5.4.1 Contexto seguro 

El origen se sirve solo por HTTPS con certificado confiable (Let's Encrypt en Internet, CA interna en Intranet). Sin HTTPS no se registra el Service Worker ni se puede instalar la PWA. En Intranet, el certificado raíz de la CA interna debe estar instalado en cada dispositivo móvil; si no, el navegador no lo trata como contexto seguro. 

### 3.5.4.2 Estrategia de caché (Service Worker con Workbox) 

|**Recurso**|**Estrategia**|**Qué**<br>**se**<br>**guarda**|**Nota**|
|---|---|---|---|
|**Shell: index.html, JS, CSS,**<br>**fuentes, íconos, manifiesto**|Precache + Cache-<br>First, versionado<br>por hash|Sí, en Cache<br>Storage|Se actualiza al desplegar;<br>el SW nuevo toma control<br>al cerrar las pestañas|
|**Navegación a rutas de la**<br>**SPA**|Respuesta<br>del<br>index.html<br>precacheado|Solo el shell|Las rutas por rol se<br>resuelven en el cliente; el<br>servidor valida igual|
|**API de datos personales**<br>**(/mi-expediente,**<br>**/api/v1/titulares,**<br>**/fotografias,**<br>**/carnes,**<br>**/cartas-egresado)**|NetworkOnly|Nada|El servidor responde<br>Cache-Control: no-store;<br>el SW no la intercepta ni<br>la guarda|
|**API**<br>**de**<br>**sesión**<br>**(/api/v1/sesion*)**|NetworkOnly|Nada|Nunca se cachea|
|**Catálogos públicos de**<br>**adscripción**|NetworkOnly (sin<br>respaldo: la sesión<br>vive<br>en<br>el<br>servidor)|Solo catálogo,<br>sin<br>datos<br>personales|Solo para precargar<br>selectores; si no hay red el<br>formulario queda en solo<br>lectura (EF-12)|



Se descarta Network-First para la API de datos personales: ante una falla de red devolvería una copia vieja con datos de una persona, y eso exigiría guardarla en el dispositivo. 

### 3.5.4.3 Vistas y datos disponibles sin conexión 

|**Vista**||**Sin conexión**|
|---|---|---|
|**/login,**<br>**conexion,**<br>**/error/403, /err**|**/sin-**<br>**or/404**|Cargan completas desde el shell. El login falla con aviso, porque<br>requiere al IdP|
|**Cualquier**<br>**autenticada**|**vista**|El shell y el menú cargan; la zona de datos muestra «Sin conexión» y<br>ningún dato personal. Un dato que ya estaba en pantalla permanece solo<br>en memoria de la pestaña abierta|
|**Carné digital y**|**QR**|No se guardan para uso offline (decisión de seguridad: un carné<br>guardado no se puede revocar a distancia)|



### 3.5.4.4 Clasificación de operaciones 

Ninguna operación se encola para sincronizar. Las escrituras de este sistema dependen de sistemas externos (Identidad, Colecturía, Biblioteca, Proceso de Grado) y de reglas de negocio (solvencias, CUM, estado Activo) que se validan en el momento; una escritura diferida podría aplicarse sobre un estado que ya cambió. Por eso no hay conflictos que resolver al reconectar. La guía general pedía una cola de sincronización; se descarta de forma explícita porque toda escritura depende de una validación 

73 

externa o de un estado que pudo cambiar durante la desconexión, y una escritura encolada podría aplicar un trámite sobre datos obsoletos (solvencia, CUM, estado del titular). 

|**Operación**|**Caso de**|**uso**|**Sin conexión**|
|---|---|---|---|
|**Abrir la aplicación, ver**<br>**menú y pantallas de error**|—||Disponible (shell)|
|**Consultar**<br>**expediente,**<br>**fotografía, carné, titulares,**<br>**cartas**|CU-04,<br>CU-02,<br>CU-05|CU-01,<br>CU-03,|No disponible: los datos personales no se<br>guardan en el dispositivo|
|**Subir, renovar o eliminar**<br>**fotografía;**<br>**confirmar**<br>**fotografía**|CU-01||No disponible|
|**Generar o renovar carné**|CU-02||No disponible (RNF-07: sin emisión offline)|
|**Registrar, actualizar o**<br>**inactivar titular**|CU-03||No disponible|
|**Editar contacto**|CU-04||No disponible|
|**Emitir carta de egresado**|CU-05||No disponible|
|**Cerrar sesión**|—||Disponible: purga local de inmediato; si no<br>hay red, la revocación del refresco se intenta<br>una vez y, en su defecto, el token queda<br>invalidado localmente y expira por su TTL<br>(≤ 8 h, S-05)|



Categorías: ninguna operación es «solo lectura offline» ni «encolada»; todas las de datos son «no disponible sin conexión». Si el grupo decide guardar el carné para mostrarlo offline, esa operación pasaría a «solo lectura» y exigiría cifrado local y vencimiento corto. 

**Conflictos con datos centrales.** Al no haber escrituras diferidas, el único caso es una pantalla que quedó abierta con datos que cambiaron mientras el dispositivo perdía red. El servidor es la fuente de verdad: cada escritura se valida contra el estado actual y responde 409 (estado en conflicto, p. ej. titular ya inactivado) o 422 (regla de negocio, p. ej. CUM menor a 7.0). La interfaz muestra el mensaje, descarta la pantalla vieja y recarga los datos; nunca se reintenta automáticamente una escritura. 

### 3.5.4.5 Datos locales prohibidos y almacenamiento permitido 

|**Dato**|**Dónde vive**|**Regla**|
|---|---|---|
|**Token de acceso (JWT, 15**<br>**min)**|Solo en memoria de la p|estaña<br>Nunca<br>en<br>localStorage,<br>sessionStorage, IndexedDB ni<br>Cache Storage|
|**Token de refresco (8 h)**|Cookie HttpOnly;<br>SameSite=Strict, no<br>desde JavaScript|Secure;<br>legible<br>Se revoca en el servidor (lista<br>en Redis) al cerrar sesión|
|**Datos**<br>**personales,**<br>**fotografías, carnés, cartas,**<br>**QR**|No se guardan|Respuestas Cache-Control: no-<br>store; el SW no las intercepta|
|**Preferencias de interfaz**<br>**sin datos personales**|localStorage|Permitido;<br>no<br>contiene<br>identificadores de titular|



74 

**Marcador de expiración** localStorage Permitido; no es un secreto ni **de sesión (solo fecha y hora** identifica a nadie **de vencimiento)** 

### 3.5.4.6 Protocolo de purga automática 

La purga borra localStorage, sessionStorage, IndexedDB y todas las cachés de datos, y **conserva el precache del shell** (borrarlo dejaría la app sin poder abrirse offline). 

|**Disparador**||**Cómo se detecta**|**Acción**|
|---|---|---|---|
|**Cierre**<br>**sesión**<br>**voluntario**|**de**|Clic en «Cerrar sesión»|Purga<br>inmediata;<br>POST<br>/api/v1/sesion/cierre revoca el<br>refresco (si no hay red, ver fila<br>anterior); BroadcastChannel cierra<br>las demás pestañas|
|**Token**<br>**expirado**<br>**red**|**con**|Respuesta<br>401<br>ERR_TOKEN_EXPIRADO y refresco<br>rechazado|Purga y redirección a /login|
|**Token**<br>**expirado**<br>**red, al abri**<br>**aplicación**|**sin**<br>**r la**|No se puede consultar al servidor: se<br>compara la hora actual con el marcador<br>de vencimiento guardado; si pasó, o si el<br>marcador no existe, se trata como sesión<br>vencida|Purga y /login; sin conexión el<br>login muestra el aviso de red|
|**Token**<br>**expirado**<br>**red, con la**<br>**ya abierta**|**sin**<br>**app**|Temporizador interno que dispara al<br>llegar el vencimiento|Purga y pantalla de sesión vencida;<br>la memoria de la pestaña se limpia|
|**Cambio**<br>**usuario**<br>**sesión**<br>**revocada**|**de**<br>**o**|401 ERR_TOKEN_REVOCADO|Purga y /login|
|**Reloj**<br>**dispositivo**<br>**adelantado**<br>**atrasado**|**del**<br> <br>**o**|La hora local no es confiable: se usa la<br>hora del encabezado Date de la última<br>respuesta del servidor como referencia|Ante la duda, se trata como vencida|



La detección sin conexión se basa en el marcador local, que no es un secreto; un atacante que lo cambie no gana acceso, porque sin token en memoria ningún dato se muestra y el servidor rechaza cualquier llamada sin token válido. 

Los TTL de tokens (15 min de acceso, 8 h de refresco) y la decisión de no guardar el carné para uso offline son supuestos declarados S-05 y S-07 del anexo «Supuestos y riesgos», pendientes de confirmación con el grupo del IdP. 

75 

## **3.6 DISEÑO ALGORÍTMICO DE PRUEBAS DIRIGIDAS POR DATOS (DATA-DRIVEN TESTING) [1][15]** 

## **3.6.1 Enfoque Metodológico y Herramientas de Ejecución (Locales/Offline)** 

### 3.6.1.1 Enfoque metodológico 

Para el diseño de las pruebas del Sistema de Emisión y Renovación de Carné Universitario se aplicará la metodología de pruebas dirigidas por datos (Data-Driven Testing), siguiendo las especificaciones de documentación de pruebas del estándar ISO/IEC/IEEE 29119-3:2021. 

Se separan las instrucciones de ejecución de las pruebas de los datos de entrada y resultados esperados. De esta manera, un mismo guion de ejecución podrá utilizarse con diferentes conjuntos de datos, reduciendo la repetición de instrucciones y facilitando su posterior automatización. 

Las pruebas funcionales se organizarán en suites identificadas mediante la nomenclatura ST-XX, cada una asociada a los requisitos, criterios de aceptación, casos de uso y reglas de negocio correspondientes. Cada suite contará con un guion de ejecución atómico y una matriz de datasets (DS-XX.n) que contendrá los valores de entrada y los resultados esperados. 

Antes de ejecutar cada dataset, se restaurará la base de datos al estado semilla y se capturará su estado inicial, de modo que los resultados obtenidos puedan verificarse sin depender del orden de ejecución de las pruebas. 

Para la selección de los datos de entrada se aplicarán las siguientes técnicas, conforme al estándar ISO/IEC/IEEE 29119-4:2021: 

**Partición de equivalencia:** se identificarán grupos de datos válidos e inválidos que produzcan comportamientos equivalentes en el sistema, seleccionando valores representativos de cada grupo. 

**Análisis de valores límite:** se comprobarán los valores ubicados en los límites establecidos por las reglas de negocio, así como los inmediatamente inferiores y superiores, con el propósito de detectar errores en las condiciones de validación. 

Asimismo, se contemplarán escenarios de acceso no autorizado, datos incorrectos, fallos de sistemas externos y combinaciones de entradas válidas e inválidas, según corresponda a cada funcionalidad. 

Los fallos de infraestructura que requieran intervenir los servicios o servidores reales se verificarán mediante los protocolos de pruebas no funcionales. 

### 3.6.1.2 Herramientas de ejecución 

Las herramientas seleccionadas se ajustan a las tecnologías del proyecto y a la necesidad de ejecutar las pruebas tanto en modo Internet como en modo Intranet sin acceso a servicios externos. 

|**Nivel de prueba**|**Herramienta**|**Aplicación en el sistema**|
|---|---|---|
|**Pruebas unitarias**|Pytest|Validación de reglas de negocio y funciones individuales<br>del backend mediante pruebas parametrizadas.|
|**Pruebas**<br>**de**<br>**integración**<br>**y**<br>**contratos API**|Postman<br>y<br>Newman CLI|Verificación de endpoints RESTful, estructuras JSON,<br>códigos HTTP, mecanismos de autenticación y respuestas<br>de error mediante datasets en formato JSON o CSV.|
|**Pruebas**<br>**funcionales End-**<br>**to-End (E2E)**|Playwright|Automatización de flujos de interacción con la PWA,<br>verificando formularios, navegación, validaciones y<br>resultados visibles para el usuario.|
|**Pruebas**<br>**de**<br>**rendimiento, carga**|Grafana k6|Simulación de usuarios simultáneos, medición de tiempos<br>de respuesta, tasas de error y verificación del|



76 

|**y concurrencia**|||comportamiento del sistema bajo carga.|
|---|---|---|---|
|**Pruebas**<br>**de**|Pytest|+|Verificación de restricciones CHECK, UNIQUE,|
|**integración con la**<br>**base de datos**<br>**(DDL)**|psycopg||integridad referencial, dominios de valores, permisos de<br>acceso y consistencia de los datos semilla en PostgreSQL.|



## **3.6.2 Estructura Obligatoria de cada Suite Funcional (ST-XX)** 

### 3.6.2.1 Convenciones comunes y preparación reproducible 

PARA CADA fila DS: asignar parámetros de la fila y valores por defecto antes de usarlos; RESTAURAR, PREPARAR, CAPTURAR, ejecutar, afirmar resultados y FINALIZAR. En negativos de acceso enviar directamente la petición protegida y comprobar ausencia de cambios; en arreglos comprobar cada respuesta en orden. Resolver IDs BIGINT por código/identificador. D = fecha base del poblado (America/El_Salvador). 

|**Rutina**|**Definición operativa**|
|---|---|
|**RESTAURAR()**|Comprobar APP_ENTORNO=PRUEBAS y BD aislada; detener ejecución<br>paralela. Ejecutar seed_data_v2.py con SEED_DATABASE_URL del<br>migrador, exigir salida 0; restaurar IdP de pruebas, Redis (solo prefijo de<br>pruebas), stubs_map.json, configuración y contexto de navegador.<br>Congelar fecha D y verificar registros requeridos. AbortAR si falla la<br>preparación.|
|**PREPARAR(ajustes**<br>**)**|Aplicar solo los ajustes explícitos de la fila mediante migrador, commit y<br>verificar lectura. Para fallos de repositorio/servicio usar inyección local<br>controlada; no modificar producción. Los datos inválidos que se prueban<br>por API no se insertan directamente. Los ajustes válidos deben respetar FK<br>y restricciones.|
|**CAPTURAR(tablas)**|Leer filas completas ordenadas por PK, filtradas por titular/recurso bajo<br>prueba; incluir conteo, estado y checksum cuando aplique. Guardar<br>auditoría inicial por request_id y registros previos; excluir auditoría de la<br>comparación de datos de negocio. Para altas, capturar ausencia del<br>identificador.|
|**CRED(actor, modo)**|Persona: obtener token válido del IdP local por sub de prueba; modo SIN<br>omite credencial, EXP usa token legítimo vencido, MAN altera firma, ROL<br>usa cuenta válida sin permiso. Servicio: usar clave de prueba generada por<br>seed (Authorization: Bearer); SIN omite, MAN cambia clave, REV usa<br>servicio_revocado_test. EXP aplica a JWT, no a API key sin TTL.|
|**EJECUTAR**<br>**/**<br>**VERIFICAR**|Enviar petición con request_id único, esperar respuesta; para E2E actuar en<br>interfaz y capturar respuesta de red protegida mediante Playwright. Afirmar<br>HTTP exacto, valor/estado esperado y error_code exacto (ausente en éxito).<br>Verificar BD según la fila, ausencia de secretos/trazas y, cuando<br>corresponda, auditoría con actor, fecha, resultado y request_id. En error no<br>debe existir cambio de negocio, excepto lo expresamente indicado.|
|**FINALIZAR()**|Guardar evidencia de petición/respuesta saneada, aserciones, captura E2E<br>y diferencias de BD. Restablecer stubs, contexto, configuración y fallos<br>inyectados incluso si una aserción falla. La siguiente fila vuelve a<br>RESTAURAR().|
|Formato<br>de<br>e<br>{…},"request_id":"…","|rror<br>definitivo:<br>{"error_code":"ERR_…","mensaje":"…","detalle":<br>fecha":"…"}. Los éxitos no incluyen error_code (se representa por —). Los|



77 

HTTP 401/403 se prueban por separado; en E2E se observa el endpoint protegido, no el estado HTTP de la página HTML. En cancelaciones sin petición se usa N/A y se comprueba ausencia de escritura. Para servicios con API key, no se inventa expiración de JWT; se prueba revocación y se documenta N/A de expiración hasta acordar el mecanismo. 

3.6.2.2 Datos base y dependencias de integración 

|**Elemento**|**Datos del script / preparación**|
|---|---|
|**Actores**|estudiante_test → ST24001; docente_test → DO24001; empleado_test →<br>EM24001; encargado_test → EN24001; admin_test → AD24001. El script<br>no crea contraseñas del IdP: preparar cuentas locales con esos sub y<br>credenciales de prueba fuera del documento.|
|**Académicos**|ST24001: ESTUDIANTE, 8.5, false, $25.00; ST00003: cuota 0.00; SC00001:<br>CUM 0.0; SC00002: CUM 10.0; EG24069/70/71/72: EGRESADO, carrera<br>finalizada, CUM 6.9/7.0/7.1/null; ST24074: ESTUDIANTE, 9.0, false.|
|**Solvencias**|ST24075 deuda matrícula; ST24076 deuda mensualidad; ST24077 multa;<br>ST24078 timeout Colecturía. Otros: solvente/sin_multa por defecto. Stubs<br>adicionales indicados por fila: deuda derecho, respuesta inválida, timeout<br>Biblioteca, catálogo/IdP indisponible.|
|**Carnés**|EM26001 (EM24001 vigente); ST26081 (ST24081 EMITIDO pero vencido<br>por fecha); ST26082 (ST24082 ANULADO). ST24001, DO24001, ST24079<br>y ST24080 sin carné. IN24076 inactivo.|
|**Fotos**|ST24079 y ST24080 tienen foto forzada en el primer registro, no<br>necesariamente en el activo: normalizar foto activa en PREPARAR cuando<br>sea necesario. Usar imágenes reales JPG/PNG generadas localmente,<br>checksum SHA-256 y longitud real.|
|**Citas**|D+2 a las 08:00: 1/1; a las 10:00: 2/5. ST24001, DO24001 y EM24001 sin<br>citas aleatorias. Para último cupo preparar 4/5 con citas consistentes. Resolver<br>franja por fecha/hora.|
|**Servicios**|colecturia_test, biblioteca_test, proceso_grado_test y servicio_revocado_test<br>(activo=false); obtener claves del stubs_map.json generado, no de<br>producción.|
|**Ajustes**<br>**pendientes**|Definir vigencia y renovación anterior, FOTO_MAX_MB, finalización nula,<br>respuesta a fallo de Identidad, IdP y roles (definitivos). Para este diseño el<br>límite efectivo es 5 MB (5 242 880 bytes, AJ-14); el DDL conserva el tope<br>físico de 20 MiB, renovación anula documento previo, finalización ausente<br>representable (nullable o indicador equivalente), rollback de alta ante fallo de<br>Identidad. No se cambia silenciosamente Etapa 1.|



Ajustes: después de RESTAURAR y antes de CAPTURAR; sin ajuste, usar semilla. «Sin cambios» se refiere a datos de negocio, no a auditoría de error. Cada DS es independiente. 

### 3.6.2.3 Suites 

### _ST-01: Autenticación y control de acceso_ **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** E2E / Playwright  • **CU:** CU-06 

**RF / CA:** RF-01 | CA-01.1  • **RN / INT:** RN-13 | INT-04 

78 

**EF / RNF:** EF-05, EF-06, EF-11 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-06/EX-4a → PNF-02; sesión compartida y revocación → PNF-06 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: IdP OIDC local; GET /api/v1/sesion/actual (sesión y rol), GET /api/v1/entorno (administrador), POST /api/v1/sesion/cierre. El flujo de login se realiza mediante la pantalla IdP; HTTP de sesión corresponde al endpoint protegido. 

1. Asignar ${actor}, ${modo}, ${accion}, ${stub}, ${http}, ${valor}, ${error} desde la fila; actor por defecto estudiante_test, modo VAL, acción LOGIN, stub NORMAL. 

2. RESTAURAR(); PREPARAR(stub de IdP y cuenta activa/inactiva según fila); capturar cuentas, titulares, número de sesiones Redis del actor y auditoría. 

3. SI accion=LOGIN: abrir PWA, iniciar flujo OIDC, introducir credenciales de prueba del actor (en INVALIDA usar contraseña incorrecta); interceptar callback y GET sesión. SI se rechaza en IdP, comprobar mensaje y ausencia de sesión; intentar GET sesión para verificar 401. SI accion=ENTORNO: autenticar y abrir ruta administrativa o efectuar petición protegida. SI accion=LOGOUT: autenticar, cerrar sesión, volver a solicitar GET sesión con token previo. 

4. Afirmar HTTP, error_code y resultado de fila; para éxito LOGIN comprobar sub/rol exacto, sesión Redis vigente y panel correspondiente. Para fallo comprobar que no se crea sesión nueva; para LOGOUT comprobar eliminación/invalidez de sesión y purga de caché sensible. Verificar que ningún expediente se modifica. FINALIZAR(). 

**<u>Bloque C. Matriz de datasets</u>** 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**HT**<br>**TP**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-0**<br>**1.1**|CU-06<br>principal|LOGIN<br>estudiante_t<br>est|200|rol<br>ESTUDIANTE;<br>sesión creada|—|
|**DS-0**<br>**1.2**|CU-06<br>principal|LOGIN<br>docente_test|200|rol DOCENTE;<br>sesión creada|—|
|**DS-0**<br>**1.3**|CU-06<br>principal|LOGIN<br>empleado_te<br>st|200|rol EMPLEADO;<br>sesión creada|—|
|**DS-0**<br>**1.4**|CU-06<br>principal|LOGIN<br>encargado_t<br>est|200|rol<br>ENCARGADO;<br>sesión creada|—|
|**DS-0**<br>**1.5**|CU-06<br>principal|LOGIN<br>admin_test|200|rol<br>ADMINISTRAD<br>OR; sesión creada|—|
|**DS-0**<br>**1.6**|CU-06/<br>FA-3a|LOGIN<br>estudiante_t<br>est;<br>contraseña<br>incorrecta|401|Sin sesión|ERR_NO_AUTENTICADO|
|**DS-0**<br>**1.7**|CU-06/<br>FA-3a|LOGIN<br>estudiante_t|401|Sin sesión|ERR_NO_AUTENTICADO|



79 

|||est; IdP y<br>cuenta<br>inactivos||||
|---|---|---|---|---|---|
|**DS-0**<br>**1.8**|CU-06/<br>EX-2a;<br>EF-05|LOGIN; IdP<br>timeout<br>simulado|503|Sin sesión|ERR_IDENTIDAD_NO_DISPON<br>IBLE|
|**DS-0**<br>**1.9**|CA-01.1<br>; RN-13|ENTORNO<br>estudiante_t<br>est VAL|403|Sesión<br>válida;<br>panel denegado|ERR_ACCESO_DENEGADO|
|**DS-0**<br>**1.10**|Ajuste<br>logout;<br>EF-06|LOGOUT<br>estudiante_t<br>est;<br>reutilizar<br>token|401|Sesión revocada;<br>caché purgada|ERR_TOKEN_REVOCADO|
|**DS-0**<br>**1.11**|EF-06;<br>RNF-04|GET sesión;<br>actor<br>estudiante_t<br>est; modo<br>SIN|401|Sin cambios de<br>negocio|ERR_NO_AUTENTICADO|
|**DS-0**<br>**1.12**|EF-06;<br>RNF-04|GET sesión;<br>actor<br>estudiante_t<br>est; modo<br>EXP|401|Sin cambios de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-0**<br>**1.13**|EF-06;<br>RNF-04|GET sesión;<br>actor<br>estudiante_t<br>est; modo<br>MAN|401|Sin cambios de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-0**<br>**1.14**|RNF-11;<br>RBAC|GET sesión;<br>modo ROL:<br>GET<br>entorno con<br>estudiante_t<br>est|403|Sin cambios de<br>negocio|ERR_ACCESO_DENEGADO|
|**DS-0**<br>**1.15**|RNF-04;<br>fuerza<br>bruta|LOGIN con<br>6 intentos<br>fallidos<br>consecutivos<br>desde<br>la<br>misma IP|429|ERR_DEMASIA<br>DAS_PETICION<br>ES|Límite<br>RATE_LOGIN_POR_MIN=5;<br>PNF-06|



### _ST-02: Gestión de datos personales y titulares_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** API / Postman / Newman CLI  • **CU:** CU-03 

**RF / CA:** RF-02, RF-03, RF-18, RF-19 | CA-02.1, CA-03.1, CA-03.2, CA-18.1, CA-19.1  • **RN / INT:** RN-01, RN-02, RN-03, RN-04, RN-24 | INT-06, INT-07 

80 

**EF / RNF:** EF-03, EF-05, EF-12, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-03/EX-6a (BD real) → PNF-02 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: POST /api/v1/titulares; GET /api/v1/titulares/{identificador}; PATCH /api/v1/titulares/{identificador}; POST /api/v1/titulares/{identificador}/inactivacion. Campos del diccionario. Altas: base ESTUDIANTE = 

{identificador:PR26099,tipo:ESTUDIANTE,nombre_completo:Persona 

Prueba,facultad_codigo:FING,escuela_codigo:null,carrera_codigo:ISC,tipo_carta:NUEVO_INGRES O,carta_referencia:CNI-TEST-99,cuota_mensual:25.00}; docentes/empleados cambian tipo, escuela EISI, carrera null, carta CONTRATACION, referencia CC-TEST-99 y omiten cuota. Catálogo local de prueba: FING, EISI, ISC válidos; XXX inválido. 

1. Asignar ${op}, ${id}, ${cambios}, ${stub}, ${actor}, ${modo}, ${http}, ${valor}, ${error}; por defecto actor encargado_test, modo VAL, stub NORMAL. RESTAURAR(); PREPARAR ajustes de fila y stubs INT-06/07. Capturar titulares, datos_academicos, cuentas del id y llamadas stub. 

2. SI op=ALTA construir cuerpo base y sobreescribir campos indicados; POST. SI op=CONSULTA GET por id. SI op=EDITAR PATCH con cambios de fila. SI op=ESTADO POST /inactivacion con estado solicitado. Para lote MIXTO ejecutar cada elemento en orden, registrar resultados individuales. 

3. Afirmar HTTP y error por elemento. En alta exitosa comprobar exactamente una fila nueva, estado ACTIVO, datos académicos solo si estudiante (calidad ESTUDIANTE) y confirmación INT-06; verificar solicitud de catálogo oficial. En edición comprobar valores exactos y resto intacto. En baja comprobar estado INACTIVO, cuenta inactiva y aviso IdP; en consulta comparar datos sin modificar. Ante error comprobar estado anterior, sin alta activa; fallo IdP debe revertir según definitivo. FINALIZAR(). 

#### **<u>Bloque C. Matriz de datasets</u>** 

|**Data**<br>**set**|**Referen**<br>**cia**<br>**/**<br>**caso**|**Entrada / ajuste**|**HTTP**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-0**<br>**2.1**|CA-02.<br>1;<br>CA-03.<br>1;<br>CA-18.<br>1;<br>CA-19.<br>1|ALTA PR26099 base<br>estudiante|201|+1 titular<br>ACTIVO;<br>ESTUDIA<br>NTE;<br>cuota<br>25.00; alta<br>IdP<br>confirmada|—|
|**DS-0**<br>**2.2**|RN-03/<br>04|ALTA PR26099 tipo<br>DOCENTE|201|+1 docente<br>ACTIVO;<br>sin datos<br>académico<br>s|—|
|**DS-0**<br>**2.3**|RN-03/<br>04|ALTA PR26099 tipo<br>EMPLEADO|201|+1<br>empleado<br>ACTIVO;<br>sin datos<br>académico<br>s|—|



81 

|**DS-0**<br>**2.4**|CU-03<br>lectura|CONSULTA<br>ST24001|200|nombre<br>Estudiante<br>Prueba;<br>cuota<br>25.00;<br>CUM 8.5|—|
|---|---|---|---|---|---|
|**DS-0**<br>**2.5**|CU-03/<br>FA-3a|ALTA<br>ST24001<br>(duplicado)|409|Sin<br>cambios de<br>negocio|ERR_IDENTIFICADOR_DU<br>PLICADO|
|**DS-0**<br>**2.6**|CU-03/<br>FA-3a;<br>RN-03|ALTA PR26099 sin<br>carta_referencia|400|Sin<br>cambios de<br>negocio|ERR_SOLICITUD_INVALID<br>A|
|**DS-0**<br>**2.7**|CU-03/<br>FA-3a;<br>RN-03|ALTA estudiante con<br>tipo_carta<br>CONTRATACION|400|Sin<br>cambios de<br>negocio|ERR_SOLICITUD_INVALID<br>A|
|**DS-0**<br>**2.8**|CU-03/<br>FA-3a;<br>RN-24|ALTA<br>facultad_codigo<br>XXX|422|Sin<br>cambios de<br>negocio|ERR_ADSCRIPCION_INVA<br>LIDA|
|**DS-0**<br>**2.9**|CU-03/<br>FA-3a|ALTA<br>tipo<br>ALUMNO|400|Sin<br>cambios de<br>negocio|ERR_SOLICITUD_INVALID<br>A|
|**DS-0**<br>**2.10**|CA-03.<br>2;<br>RN-02|EDITAR ST24001<br>calidad EGRESADO,<br>cum<br>7.0,<br>carrera_finalizada<br>true|200|calidad<br>EGRESA<br>DO; cum<br>7.0;<br>finalizada<br>true|—|
|**DS-0**<br>**2.11**|RN-02|EDITAR EG24070<br>calidad<br>GRADUADO|200|calidad<br>GRADUA<br>DO|—|
|**DS-0**<br>**2.12**|RN-01;<br>RF-18|ESTADO ST24001<br>INACTIVO|200|titular y<br>cuenta<br>inactivos;<br>baja IdP|—|
|**DS-0**<br>**2.13**|RN-01;<br>PATCH<br>intenta<br>reactiva<br>r<br>un<br>titular<br>INACTI<br>VO<br>(operaci<br>ón no<br>definida<br>en<br>contrato|ESTADO IN24076<br>INACTIVO; PATCH<br>{"estado":"ACTIVO"<br>}|422|Sin<br>cambios;<br>el estado<br>solo<br>cambia por<br>POST<br>/inactivaci<br>on|ERR_SOLICITUD_INVALID<br>A|



82 

||)||||||
|---|---|---|---|---|---|---|
|**DS-0**<br>**2.14**|CU-03/<br>EX-2a;<br>EF-12|ALTA<br>catálogo ti|PR26099;<br>meout|503|Sin<br>cambios de<br>negocio|ERR_CATALOGOS_NO_DIS<br>PONIBLE|
|**DS-0**<br>**2.15**|CU-03/<br>EX-6a;<br>CA-18.<br>1;<br>EF-05|ALTA PR<br>timeout|26099; IdP|503|No queda<br>alta activa;<br>rollback|ERR_IDENTIDAD_NO_DISP<br>ONIBLE|
|**DS-0**<br>**2.16**|CU-03/<br>FA-3a|EDITAR<br>cum -0.1|ST24001|400|Sin<br>cambios de<br>negocio|ERR_SOLICITUD_INVALID<br>A|
|**DS-0**<br>**2.17**|RN-17/<br>18;<br>rango<br>físico|EDITAR<br>cum 0.0|ST24001|200|cum 0.0|—|
|**DS-0**<br>**2.18**|RN-17/<br>18;<br>rango<br>físico|EDITAR<br>cum 0.1|ST24001|200|cum 0.1|—|
|**DS-0**<br>**2.19**|RN-17/<br>18;<br>rango<br>físico|EDITAR<br>cum 9.9|ST24001|200|cum 9.9|—|
|**DS-0**<br>**2.20**|RN-17/<br>18;<br>rango<br>físico|EDITAR<br>cum 10.0|ST24001|200|cum 10.0|—|
|**DS-0**<br>**2.21**|CU-03/<br>FA-3a|EDITAR<br>cum 10.1|ST24001|400|Sin<br>cambios de<br>negocio|ERR_SOLICITUD_INVALID<br>A|
|**DS-0**<br>**2.22**|RN-04|EDITAR<br>cuota_men|ST24001<br>sual -0.01|400|Sin<br>cambios de<br>negocio|ERR_SOLICITUD_INVALID<br>A|
|**DS-0**<br>**2.23**|RN-04|EDITAR<br>cuota_men|ST24001<br>sual 0.00|200|cuota 0.00|—|
|**DS-0**<br>**2.24**|RN-04|EDITAR<br>cuota_men|ST24001<br>sual 0.01|200|cuota 0.01|—|
|**DS-0**<br>**2.25**|RN-04|EDITAR<br>cuota_men<br>99999999.|ST24001<br>sual<br>98|200|cuota<br>99999999.<br>98|—|
|**DS-0**<br>**2.26**|RN-04|EDITAR<br>cuota_men<br>99999999.|ST24001<br>sual<br>99|200|cuota<br>99999999.<br>99|—|
|**DS-0**|RN-04|EDITAR|ST24001|400|Sin|ERR_SOLICITUD_INVALID|



83 

|**2.27**||cuota_mensual<br>100000000.00|||cambios de<br>negocio|A|
|---|---|---|---|---|---|---|
|**DS-0**<br>**2.28**|CU-03/<br>FA-3a;<br>mixto|CONSULTA<br>[ST24001,ZZ99<br>DO24001]|999,|200/404<br>/200|dos<br>titulares<br>correctos;<br>ninguna<br>modificaci<br>ón|—/<br>ERR_RECURSO_NO_ENCO<br>NTRADO/—|
|**DS-0**<br>**2.29**|EF-06;<br>RNF-04|CONSULTA<br>ST24001;<br>encargado_test;<br>modo SIN|actor<br>|401|Sin<br>cambios de<br>negocio|ERR_NO_AUTENTICADO|
|**DS-0**<br>**2.30**|EF-06;<br>RNF-04|CONSULTA<br>ST24001;<br>encargado_test;<br>modo EXP|actor<br>|401|Sin<br>cambios de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-0**<br>**2.31**|EF-06;<br>RNF-04|CONSULTA<br>ST24001;<br>encargado_test;<br>modo MAN|actor<br>|401|Sin<br>cambios de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-0**<br>**2.32**|RNF-11<br>; RBAC|CONSULTA<br>ST24001;<br>ROL: estudiante|modo<br>_test|403|Sin<br>cambios de<br>negocio|ERR_ACCESO_DENEGADO|



### _ST-03: Gestión de expedientes_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** E2E / Playwright  • **CU:** CU-04, CU-13 

**RF / CA:** RF-14, RF-15 | CA-14.1, CA-15.1  • **RN / INT:** RN-19, RN-21 | INT-04 

**EF / RNF:** EF-06, EF-03 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-04/EX-2a y CU-13/EX-4a → PNF-02 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: GET /api/v1/mi-expediente; PATCH /api/v1/mi-expediente/contacto; GET /api/v1/titulares/{identificador} y PATCH /api/v1/titulares/{identificador} para Encargado. Pantallas: Mi expediente, Editar datos permitidos, Guardar y Cancelar. El titular solo modifica telefono, correo y direccion; el Encargado modifica campos autorizados según CU-03. 

1. Asignar ${actor}, ${op}, ${id}, ${cambios}, ${modo}, ${http}, ${valor}, ${error}; por defecto estudiante_test, ST24001, VAL. RESTAURAR(); PREPARAR ajuste de fila; CAPTURAR titulares, datos_academicos y cuentas del objetivo y actor. 

2. Autenticar con CRED. Abrir Mi expediente o expediente administrativo según op; capturar respuesta GET. SI EDITAR llenar campos y pulsar Guardar; SI CANCELAR pulsar Cancelar y comprobar que no existe PATCH. SI BLOQUEADO o AJENO intentar petición desde contexto autenticado, además de verificar controles bloqueados en pantalla. 

3. Afirmar resultado visible, HTTP y error; GET compara identidad y campos con BD. PATCH exitoso verifica solo columnas autorizadas y exactitud; error o cancelación deja filas intactas. Para expediente ausente usar stub de repositorio de consulta que retorna ninguno, sin romper FK. FINALIZAR(). 

84 

**<u>Bloque C. Matriz de datasets</u>** 

|**Datas**<br>**et**|**Referenc**<br>**ia / caso**|**Entrada / ajuste**|**HTT**<br>**P**|**Resultad**<br>**o**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-03**<br>**.1**|CA-14.1|CONSULTAR<br>estudiante_test<br>ST24001|200|expedient<br>e propio;<br>CUM 8.5|—|
|**DS-03**<br>**.2**|CU-04<br>principal|CONSULTAR<br>docente_test<br>DO24001|200|expedient<br>e propio;<br>sin<br>sección<br>académic<br>a<br>estudiante|—|
|**DS-03**<br>**.3**|CU-04<br>principal|CONSULTAR<br>empleado_test<br>EM24001|200|expedient<br>e propio;<br>sin<br>sección<br>académic<br>a<br>estudiante|—|
|**DS-03**<br>**.4**|CA-14.1;<br>RNF-11|AJENO<br>estudiante_test<br>DO24001|403|Sin<br>cambios<br>de<br>negocio|ERR_ACCESO_DENEGADO|
|**DS-03**<br>**.5**|CU-04/<br>FA-2a|CONSULTAR;<br>stub<br>devuelve<br>expediente ausente|404|Mensaje<br>de<br>ausencia;<br>sin datos<br>ajenos|ERR_RECURSO_NO_ENCONT<br>RADO|
|**DS-03**<br>**.6**|CA-15.1;<br>RN-19|EDITAR teléfono<br>7123-4567, correo<br>prueba@example.t<br>est, dirección Calle<br>1|200|tres<br>campos<br>exactos;<br>resto<br>intacto|—|
|**DS-03**<br>**.7**|CU-13;<br>ajuste<br>roles|EDITAR<br>encargado_test<br>ST24001<br>nombre_completo<br>Estudiante<br>Actualizado|200|nombre<br>actualizad<br>o; resto<br>intacto|—|
|**DS-03**<br>**.8**|CU-13/<br>FA-3a|EDITAR correo<br>sin-arroba|400|Sin<br>cambios<br>de<br>negocio|ERR_SOLICITUD_INVALIDA|
|**DS-03**<br>**.9**|CU-13/<br>FA-2a|CANCELAR<br>teléfono<br>7999-|N/A|Sin<br>PATCH;|—|



85 

|||9999||teléfono<br>7000-<br>0000||
|---|---|---|---|---|---|
|**DS-03**<br>**.10**|CU-13/<br>EX-3a;<br>RN-19|BLOQUEADO<br>estudiante_test;<br>PATCH cum 9.9|403|Sin<br>cambios<br>de<br>negocio|ERR_CAMPO_BLOQUEADO|
|**DS-03**<br>**.11**|CU-13/<br>EX-3a;<br>RN-19|BLOQUEADO<br>estudiante_test;<br>PATCH<br>estado<br>INACTIVO<br>y<br>teléfono válido|403|Ni estado<br>ni<br>teléfono<br>cambian|ERR_CAMPO_BLOQUEADO|
|**DS-03**<br>**.12**|CU-13/<br>FA-3a|EDITAR teléfono<br>de 31 caracteres|400|Sin<br>cambios<br>de<br>negocio|ERR_SOLICITUD_INVALIDA|
|**DS-03**<br>**.13**|CU-13/<br>EX-3a|EDITAR correo<br>válido; token EXP|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-03**<br>**.14**|EF-06;<br>RNF-04|CONSULTAR;<br>actor<br>estudiante_test;<br>modo SIN|401|Sin<br>cambios<br>de<br>negocio|ERR_NO_AUTENTICADO|
|**DS-03**<br>**.15**|EF-06;<br>RNF-04|CONSULTAR;<br>actor<br>estudiante_test;<br>modo EXP|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-03**<br>**.16**|EF-06;<br>RNF-04|CONSULTAR;<br>actor<br>estudiante_test;<br>modo MAN|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-03**<br>**.17**|RNF-11;<br>RBAC|CONSULTAR;<br>modo<br>ROL:<br>AJENO<br>estudiante_test<br>DO24001|403|Sin<br>cambios<br>de<br>negocio|ERR_ACCESO_DENEGADO|



### _ST-04: Gestión de fotografías_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** API / Postman / Newman CLI  • **CU:** CU-01, CU-08 

**RF / CA:** RF-04, RF-05, RF-07, RF-13 | CA-04.1, CA-05.1, CA-05.2, CA-05.3  • **RN / INT:** RN-05, RN-09, RN-10, RN-11, RN-14; RN-06/22 en consulta | INT-01 

**EF / RNF:** EF-04, EF-10, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** Caída real de BD/repositorio BYTEA → PNF-02; error lógico de repositorio → DS 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

86 

Contrato y preparación: GET /api/v1/titulares/{identificador}/fotografias; POST multipart a la misma ruta (archivo, origen); POST /api/v1/fotografias/{foto_id}/confirmacion {presente:true}; DELETE /api/v1/fotografias/{foto_id}. El usuario opera sobre su foto; Encargado confirma presencialmente. 

1. Asignar ${op}, ${id}, ${actor}, ${modo}, ${trámite}, ${archivo}, ${stub}, ${http}, ${valor}, $ {error} de fila; por defecto encargado_test, ST24079, VAL, EMISION, stub NORMAL. RESTAURAR(); PREPARAR foto activa requerida, vinculación y respuesta de Colecturía. CAPTURAR fotografias, fotografia_archivos, carnes, llamadas INT-01 y bitácora. 

2. Crear archivo local JPG/PNG decodificable de tamaño exacto solicitado (relleno en metadatos válidos; verificar decodificación y longitud); para inválido usar GIF real o archivo vacío. Calcular checksum. SI CONSULTA GET; SI CARGA POST; SI SUSTITUYE PUT; SI CONFIRMA PATCH; SI BORRA DELETE. Usar CRED del actor. 

3. Afirmar HTTP y error_code. En carga/sustitución exitosa comprobar nueva foto activa y blob idéntico (longitud, SHA-256), una sola foto activa y conservación de fotos vinculadas; en confirmación estado CONFIRMADA, origen y actor registrado; en borrado ausencia de metadato y blob, sin borrar carné. En renovación comprobar llamada INT-01 con id, tipo y trámite, resultado y auditoría; primera emisión no exige derecho. En fallos comparar estado previo, ninguna modificación de archivo y ningún éxito falso. FINALIZAR(). 

**<u>Bloque C. Matriz de datasets</u>** 

|**Datas**<br>**et**|**Referen**<br>**cia**<br>**/**<br>**caso**|**Entrada / ajuste**|**HTT**<br>**P**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-0**<br>**4.1**|CU-01<br>principal|CONSULTA<br>ST24079;<br>normalizar activa<br>CARGADA|200|foto activa<br>CARGADA;<br>historial<br>intacto|—|
|**DS-0**<br>**4.2**|CA-05.2<br>; RN-09|CARGA ST24001<br>como<br>estudiante_test;<br>EMISION; PNG<br>1024 bytes; stub<br>deuda derecho|201|foto activa<br>CARGADA;<br>sin<br>verificación<br>derecho|—|
|**DS-0**<br>**4.3**|CA-05.1<br>;<br>CU-01/F<br>A-3a;<br>CU-08/F<br>A-3a|SUSTITUYE<br>EM24001 como<br>empleado_test;<br>RENOVACION;<br>JPG 2048 bytes;<br>deuda derecho|422|foto anterior<br>intacta|ERR_INSOLVENCIA_COLEC<br>TURIA|
|**DS-0**<br>**4.4**|RN-09;<br>CU-08<br>principal|SUSTITUYE<br>EM24001 como<br>empleado_test;<br>RENOVACION;<br>JPG 2048 bytes;<br>solvente|200|nueva activa<br>CARGADA;<br>carné previo<br>conserva foto|—|
|**DS-0**<br>**4.5**|CA-04.1<br>; RN-05|CONFIRMA<br>ST24079 activa<br>CARGADA;|200|CONFIRMA<br>DA;<br>confirmado|—|



87 

|||presente true||por EN24001||
|---|---|---|---|---|---|
|**DS-0**<br>**4.6**|CU-01<br>principal|CARGA<br>DO24001;<br>TOMA_PRESEN<br>CIAL; presente<br>true; JPG 2048<br>bytes|201|foto<br>presencial<br>CONFIRMA<br>DA|—|
|**DS-0**<br>**4.7**|RN-05|CONFIRMA<br>ST24079; presente<br>false|422|Sin cambios<br>de negocio|ERR_PRESENCIA_REQUERID<br>A|
|**DS-0**<br>**4.8**|CU-01/<br>FA-4a;<br>RN-14|CARGA GIF real<br>1024 bytes|400|Sin cambios<br>de negocio|ERR_FOTO_FORMATO_INVA<br>LIDO|
|**DS-0**<br>**4.9**|CU-01/<br>FA-4a;<br>RN-14|CARGA archivo<br>vacío 0 bytes|422|Sin cambios<br>de negocio|ERR_FOTO_FORMATO_INVA<br>LIDO|
|**DS-0**<br>**4.10**|RN-14;<br>AJ-14|CARGA PNG 5<br>242 879 bytes;<br>FOTO_MAX_MB<br>=5|201|foto activa<br>CARGADA|—|
|**DS-0**<br>**4.11**|RN-14;<br>AJ-14|CARGA PNG 5<br>242 880 bytes (=5<br>MB<br>exactos);<br>FOTO_MAX_MB<br>=5|201|foto activa<br>CARGADA|—|
|**DS-0**<br>**4.12**|CU-01/<br>FA-4a;<br>RN-14;<br>AJ-14|CARGA PNG 5<br>242 881 bytes;<br>FOTO_MAX_MB<br>=5|400|Sin cambios<br>de negocio|ERR_FOTO_TAMANO_EXCE<br>DIDO|
|**DS-0**<br>**4.13**|CA-05.3<br>; RN-10|BORRA ST24079;<br>foto<br>activa<br>CARGADA sin<br>vínculo|204|foto y blob<br>eliminados;<br>sin carné|—|
|**DS-0**<br>**4.14**|CU-01/<br>FA-6a;<br>RN-10|BORRA<br>foto<br>vinculada<br>a<br>EM26001|409|Sin cambios<br>de negocio|ERR_FOTO_VINCULADA|
|**DS-0**<br>**4.15**|CU-01/<br>EX-1a;<br>EF-10|CONSULTA;<br>repositorio de fotos<br>simula fallo|503|Sin cambios<br>de negocio|ERR_FOTOS_NO_DISPONIBL<br>E|
|**DS-0**<br>**4.16**|CU-01/<br>EX-1a;<br>EF-10|SUSTITUYE<br>EM24001;<br>solvente;<br>repositorio falla al<br>guardar|503|Sin cambios<br>de negocio|ERR_FOTOS_NO_DISPONIBL<br>E|
|**DS-0**|CU-01/<br>EX-3a;|SUSTITUYE<br>EM24001; stub|503|Sin cambios|ERR_COLECTURIA_NO_DISP|



88 

|**4.17**|CU-08/E<br>X-2a|timeout Colecturía||de negocio|ONIBLE|
|---|---|---|---|---|---|
|**DS-0**<br>**4.18**|CU-08/<br>EX-2a;<br>EF-04|SUSTITUYE<br>EM24001; stub<br>JSON<br>inválido<br>Colecturía|503|Sin cambios<br>de negocio|ERR_COLECTURIA_NO_DISP<br>ONIBLE|
|**DS-0**<br>**4.19**|EF-06;<br>RNF-04|CONSULTA<br>ST24079; actor<br>encargado_test;<br>modo SIN|401|Sin cambios<br>de negocio|ERR_NO_AUTENTICADO|
|**DS-0**<br>**4.20**|EF-06;<br>RNF-04|CONSULTA<br>ST24079; actor<br>encargado_test;<br>modo EXP|401|Sin cambios<br>de negocio|ERR_TOKEN_EXPIRADO|
|**DS-0**<br>**4.21**|EF-06;<br>RNF-04|CONSULTA<br>ST24079; actor<br>encargado_test;<br>modo MAN|401|Sin cambios<br>de negocio|ERR_TOKEN_INVALIDO|
|**DS-0**<br>**4.22**|RNF-11;<br>RBAC|CONSULTA<br>ST24079; modo<br>ROL:<br>estudiante_test<br>consulta foto ajena|403|Sin cambios<br>de negocio|ERR_ACCESO_DENEGADO|



### _ST-05: Gestión de citas fotográficas_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** E2E / Playwright  • **CU:** CU-12 

**RF / CA:** RF-06 | CA-06.1  • **RN / INT:** RN-05, RN-15 | N/A 

**EF / RNF:** EF-03, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-12/EX-4a → PNF-02 (falla real BD); carrera por último cupo → PNF-01 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: GET /api/v1/citas/franjas?desde={fecha}; POST /api/v1/citas {franja_id}; pantalla Solicitar foto, selector fecha/hora, Confirmar, comprobante. La franja se identifica por fecha D+2 y hora, no por PK fija. 

1. Asignar ${actor}, ${hora}, ${ajuste}, ${modo}, ${http}, ${valor}, ${error}; defecto estudiante_test, 10:00, ninguno, VAL. RESTAURAR(); PREPARAR cupos/citas coherentes de fila. Resolver $ {franja_id} por D+2 y hora. CAPTURAR franja, citas del titular y fotografías. 

2. Abrir Solicitar foto con CRED; consultar fecha D+2, seleccionar franja y confirmar. Si franja llena aparece deshabilitada, comprobar el aviso y forzar POST desde contexto autenticado para verificar rechazo servidor. Para auth negativa interceptar solicitud protegida con CRED correspondiente. 

3. Afirmar HTTP, error y mensaje; en éxito comprobar +1 cita CONFIRMADA, cupos_ocupados = inicial+1, comprobante no vacío y único, fecha/hora exactas, fotografía sin cambios. En fallo confirmar mismo conteo/cupos y ningún comprobante nuevo. FINALIZAR(). 

#### **<u>Bloque C. Matriz de datasets</u>** 

89 

|**Datase**<br>**t**|**Referenci**<br>**a / caso**|**Entrada**<br>**/**<br>**ajuste**|**HTT**<br>**P**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-05.**<br>**1**|CA-06.1;<br>RN-15|D+2 10:00;<br>inicial 2/5|201|3/5;<br>+1<br>cita;<br>comproban<br>te fecha<br>D+2 10:00|—|
|**DS-05.**<br>**2**|RN-15;<br>frontera|D+2 10:00;<br>preparar 4/5<br>con dos citas<br>adicionales de<br>otros titulares|201|5/5; +1 cita|—|
|**DS-05.**<br>**3**|CU-12/<br>FA-3a;<br>RN-15|D+2 08:00; 1/1|409|1/1; sin cita<br>nueva|ERR_SIN_CUPO|
|**DS-05.**<br>**4**|RN-15;<br>diseño<br>físico|D+2 10:00;<br>preparar cita<br>CONFIRMAD<br>A de ST24001<br>en otra franja|409|Sin<br>cambios de<br>negocio|ERR_CITA_DUPLICADA|
|**DS-05.**<br>**5**|RN-15|D+2 10:00;<br>activo=false|422|Sin<br>cambios de<br>negocio|ERR_FRANJA_NO_DISPONIBLE|
|**DS-05.**<br>**6**|RN-15|POST<br>franja_id<br>inexistente<br>(resolver<br>max(id)+1)|404|Sin<br>cambios de<br>negocio|ERR_RECURSO_NO_ENCONTR<br>ADO|
|**DS-05.**<br>**7**|RN-05|D+2 10:00;<br>preparar foto<br>activa<br>CARGADA|201|cita<br>confirmada<br>; foto sigue<br>CARGAD<br>A|—|
|**DS-05.**<br>**8**|EF-06;<br>RNF-04|POST cita D+2<br>10:00; actor<br>estudiante_test<br>; modo SIN|401|Sin<br>cambios de<br>negocio|ERR_NO_AUTENTICADO|
|**DS-05.**<br>**9**|EF-06;<br>RNF-04|POST cita D+2<br>10:00; actor<br>estudiante_test<br>; modo EXP|401|Sin<br>cambios de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-05.**<br>**10**|EF-06;<br>RNF-04|POST cita D+2<br>10:00; actor<br>estudiante_test<br>; modo MAN|401|Sin<br>cambios de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-05.**|RNF-11;|POST cita D+2<br>10:00; modo|403|90<br>Sin<br>cambios de|ERR_ACCESO_DENEGADO|



|**11**|RBAC|ROL: cliente<br>servicio|negocio|
|---|---|---|---|
|||biblioteca_test||
|||sin permiso de<br>usuario||



### _ST-06: Emisión y renovación de carné_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** API / Postman / Newman CLI  • **CU:** CU-02, CU-08, CU-09 

**RF / CA:** RF-04, RF-07, RF-08, RF-09, RF-13 | CA-04.1, CA-07.1, CA-08.1, CA-09.1, CA-13.1  • **RN / INT:** RN-05, RN-06, RN-07, RN-08, RN-11, RN-12, RN-22 | INT-01, INT-02 

**EF / RNF:** EF-03, EF-04, EF-10, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-02/EX-5a (BD real) → PNF-02; concurrencia de emisión → PNF-01 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: POST /api/v1/carnes {titular_id,tipo_tramite}; GET /api/v1/carnes/{codigo}/imprimible. Respuesta {codigo,estado,monto_derecho,datos_qr,fecha_vencimiento,documento_url}. Las solvencias se obtienen por INT-01/02, no por INT-03. Renovación conserva historial y anula anterior . 

1. Asignar ${id}, ${trámite}, ${presente}, ${ajuste}, ${stubC}, ${stubB}, ${actor}, ${modo}, ${http}, ${valor}, ${error}; defecto ST24080, EMISION, true, foto activa CONFIRMADA, encargado_test, VAL, stubs según semilla. RESTAURAR(); PREPARAR foto confirmada/no confirmada y ausencia/presencia de carné de acuerdo con fila; preservar registros existentes y usar un documento previo vigente cuando se indique renovación. CAPTURAR carnes, fotos, titular, datos académicos, bitácora y trazas stubs. 

2. Enviar POST con CRED; comprobar solicitudes INT-01 según rol/trámite y INT-02 solo para estudiante; verificar matrícula 10.00, mensualidades y derecho según corresponda. En caso de rechazo verificar rubro exacto y no asumir solvencia. 

3. Afirmar HTTP/error y delta de emisión. Si 201: +1 carné EMITIDO, monto exacto 0/3/5, foto vinculada del titular confirmada, QR decodificable con código/nombre/tipo/vigencia coherentes, documento GET 200 y versión imprimible legible; auditoría CARNÉ_EMITIDO con actor y resultado. En renovación comprobar anterior no vigente y conservación histórica. Si falla: ninguna emisión nueva ni cambio del anterior; consultas fallidas auditadas, sin evento de emisión exitosa. FINALIZAR(). 

#### **<u>Bloque C. Matriz de datasets</u>** 

|**Datas**<br>**et**|**Referenc**<br>**ia / caso**|**Entrada / ajuste**|**HTT**<br>**P**|**Resultad**<br>**o**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-0**|CA-09.1;|ST24080|201|+1|—|
|**6.1**|CA-13.1;<br>RN-06|EMISION;<br>solvente/sin_mul<br>ta||EMITIDO<br>$0.00; QR<br>y<br>document<br>o||
|**DS-0**|CU-02/|DO24001|201|+1|—|
|**6.2**|FA-4b;|EMISION; foto<br>confirmada; stub||EMITIDO<br>$0.00; sin||



91 

||RN-06|deuda derecho||consulta<br>de<br>pago/mult<br>a||
|---|---|---|---|---|---|
|**DS-0**<br>**6.3**|CU-02/<br>FA-4b|EM24001<br>EMISION;<br>preparar<br>sin<br>carné<br>previo<br>(fixture aislado)|201|+1<br>EMITIDO<br>$0.00; sin<br>consulta<br>de<br>pago/mult<br>a|—|
|**DS-0**<br>**6.4**|RN-22;<br>CU-08<br>principal|ST24081<br>RENOVACION;<br>solvente/sin_mul<br>ta|201|+1<br>EMITIDO<br>$3.00;<br>anterior<br>sin<br>vigencia|—|
|**DS-0**<br>**6.5**|RN-22|EM24001<br>RENOVACION;<br>solvente|201|+1<br>EMITIDO<br>$5.00;<br>EM26001<br>sin<br>vigencia|—|
|**DS-0**<br>**6.6**|RN-22|DO24001<br>RENOVACION;<br>preparar carné<br>previo vigente de<br>prueba|201|+1<br>EMITIDO<br>$5.00;<br>anterior<br>sin<br>vigencia|—|
|**DS-0**<br>**6.7**|CU-02/<br>FA-1a;<br>RN-11|IN24076<br>EMISION|422|Sin<br>cambios<br>de<br>negocio|ERR_TITULAR_INACTIVO|
|**DS-0**<br>**6.8**|CU-02/<br>FA-1a|ST24080<br>EMISION;<br>preparar<br>expediente<br>incompleto (stub<br>de lectura)|422|Sin<br>cambios<br>de<br>negocio|ERR_DATOS_ACADEMICOS_INC<br>OMPLETOS|
|**DS-0**<br>**6.9**|CU-02/<br>FA-2a;<br>CA-04.1|ST24079<br>EMISION;<br>activa<br>CARGADA, sin<br>confirmación|422|Sin<br>cambios<br>de<br>negocio|ERR_FOTO_SIN_CONFIRMAR|
|**DS-0**<br>**6.10**|RN-05|ST24080<br>EMISION;<br>presente=false|422|Sin<br>cambios<br>de<br>negocio|ERR_PRESENCIA_REQUERIDA|



92 

|**DS-0**<br>**6.11**|CU-02/<br>FA-4a;<br>CA-07.1;<br>RN-07|ST24075<br>EMISION;<br>deuda_matricula|422|matrícula<br>$10.00<br>pendiente;<br>sin<br>emisión|ERR_INSOLVENCIA_COLECTURI<br>A|
|---|---|---|---|---|---|
|**DS-0**<br>**6.12**|CU-02/<br>FA-4a;<br>CA-07.1|ST24076<br>EMISION;<br>deuda_mensuali<br>dad|422|mensualid<br>ad<br>pendiente;<br>sin<br>emisión|ERR_INSOLVENCIA_COLECTURI<br>A|
|**DS-0**<br>**6.13**|CU-02/<br>FA-4a;<br>CU-08/F<br>A-3a|EM24001<br>RENOVACION;<br>deuda derecho|422|derecho<br>$5.00<br>pendiente;<br>sin<br>emisión|ERR_INSOLVENCIA_COLECTURI<br>A|
|**DS-0**<br>**6.14**|CU-02/<br>FA-3a;<br>CA-08.1|ST24077<br>EMISION;<br>multa_pendiente|422|Sin<br>cambios<br>de<br>negocio|ERR_MULTAS_BIBLIOTECA|
|**DS-0**<br>**6.15**|CU-09/<br>FA-3a|ST24080<br>EMISION;<br>Biblioteca sin<br>historial<br>confirma<br>0<br>multas|201|+1<br>EMITIDO<br>$0.00|—|
|**DS-0**<br>**6.16**|CU-09/<br>FA-3a|ST24080<br>EMISION;<br>Biblioteca sin<br>historial,<br>sin<br>confirmación de<br>cero|503|Sin<br>cambios<br>de<br>negocio|ERR_BIBLIOTECA_NO_DISPONI<br>BLE|
|**DS-0**<br>**6.17**|CU-02/<br>EX-4a;<br>CU-08/E<br>X-2a|ST24078<br>EMISION;<br>timeout<br>Colecturía|503|Sin<br>cambios<br>de<br>negocio|ERR_COLECTURIA_NO_DISPONI<br>BLE|
|**DS-0**<br>**6.18**|CU-02/<br>EX-3a;<br>CU-09/E<br>X-2a|ST24080<br>EMISION;<br>Biblioteca<br>timeout|503|Sin<br>cambios<br>de<br>negocio|ERR_BIBLIOTECA_NO_DISPONI<br>BLE|
|**DS-0**<br>**6.19**|EF-04;<br>CU-08/E<br>X-2a|ST24080<br>EMISION;<br>Colecturía JSON<br>inválido|503|Sin<br>cambios<br>de<br>negocio|ERR_COLECTURIA_NO_DISPONI<br>BLE|
|**DS-0**<br>**6.20**|CU-02/<br>EX-5a;<br>EF-10|ST24080<br>EMISION; fallo<br>de lectura blob|503|Sin<br>cambios<br>de<br>negocio|ERR_FOTOS_NO_DISPONIBLE|



93 

|**DS-0**<br>**6.21**|EF-06;<br>RNF-04|POST emisión<br>ST24080; actor<br>encargado_test;<br>modo SIN|401|Sin<br>cambios<br>de<br>negocio|ERR_NO_AUTENTICADO|
|---|---|---|---|---|---|
|**DS-0**<br>**6.22**|EF-06;<br>RNF-04|POST emisión<br>ST24080; actor<br>encargado_test;<br>modo EXP|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-0**<br>**6.23**|EF-06;<br>RNF-04|POST emisión<br>ST24080; actor<br>encargado_test;<br>modo MAN|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-0**<br>**6.24**|RNF-11;<br>RBAC|POST emisión<br>ST24080; modo<br>ROL:<br>estudiante_test|403|Sin<br>cambios<br>de<br>negocio|ERR_ACCESO_DENEGADO|
|**DS-0**<br>**6.25**|AJ-19;<br>CU-02|POST /carnes<br>con<br>Idempotency-<br>Key K; repetir la<br>misma petición<br>con K|200|Una sola<br>emisión;<br>la segunda<br>devuelve<br>el mismo<br>carné sin<br>duplicar|—|
|**DS-0**<br>**6.26**|RN-11;<br>CU-02/E<br>X|POST /carnes<br>para titular que<br>ya tiene carné<br>EMITIDO|409|Sin<br>cambios<br>de<br>negocio|ERR_CARNE_YA_EMITIDO|



### _ST-07: Emisión de carta de egresado_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** API / Postman / Newman CLI  • **CU:** CU-05, CU-08, CU-09 

**RF / CA:** RF-07, RF-08, RF-13, RF-17 | CA-08.1, CA-13.1, CA-17.1, CA-17.2  • **RN / INT:** RN-02, RN-08, RN-17, RN-18 | INT-01, INT-02 

**EF / RNF:** EF-03, EF-04, EF-13, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-05/EX-5a → PNF-02 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: POST /api/v1/cartas-egresado {titular_id}; GET /api/v1/cartas-egresado/{numero}/documento. Respuesta {numero,identificador,cum,fecha_emision,documento_url}. Se compara incremento, pues la semilla ya contiene cartas para estudiantes elegibles. 

1. Asignar ${id}, ${ajuste}, ${stubC}, ${stubB}, ${actor}, ${modo}, ${http}, ${valor}, ${error}; defecto EG24070, sin ajustes, solvente/sin_multa, encargado_test, VAL. RESTAURAR(); PREPARAR datos académicos y stubs según fila. CAPTURAR datos_academicos, titulares, cartas_egresado del titular y bitácora. 

94 

2. POST con identificador; capturar llamadas de Colecturía y Biblioteca y resultado. Afirmar HTTP/error_code y motivo. Para 201: comprobar calidad EGRESADO, finalizada true, cum>=7.0, ambas consultas solventes; +1 carta, snapshot CUM/calidad exactos y número único, fecha y actor; GET documento 200 y descarga imprimible; evento CARTA_EGRESADO_EMITIDA. 

3. En rechazo comprobar mismo conteo de cartas, expediente intacto, ningún evento de emisión exitosa; si falla servicio verificar incidente auditado. FINALIZAR(). 

**<u>Bloque C. Matriz de datasets</u>** 

|**Data**<br>**set**|**Refere**<br>**ncia /**<br>**caso**|**Entrada / ajuste**|**HT**<br>**TP**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-0**<br>**7.1**|CU-05/<br>FA-2a;<br>CA-17.<br>2;<br>RN-18|EG24069 (6.9)|422|CUM<br>insuficient<br>e; sin carta<br>nueva|ERR_REQUISITOS_CARTA_NO_CU<br>MPLIDOS|
|**DS-0**<br>**7.2**|CA-17.<br>1;<br>CA-13.<br>1;<br>RN-18|EG24070 (7.0)|201|+1 carta;<br>cum_al_e<br>mitir 7.0|—|
|**DS-0**<br>**7.3**|RN-18|EG24071 (7.1)|201|+1 carta;<br>cum_al_e<br>mitir 7.1|—|
|**DS-0**<br>**7.4**|RN-18|EG24070;<br>preparar cum 10.0|201|+1 carta;<br>cum_al_e<br>mitir 10.0|—|
|**DS-0**<br>**7.5**|CU-05/<br>FA-2a;<br>CA-17.<br>2|ST24074;<br>ESTUDIANTE<br>9.0;<br>finalizada=false|422|Sin<br>cambios<br>de<br>negocio|ERR_REQUISITOS_CARTA_NO_CU<br>MPLIDOS|
|**DS-0**<br>**7.6**|CU-05/<br>FA-2a;<br>RN-02|EG24070; calidad<br>GRADUADO|422|Sin<br>cambios<br>de<br>negocio|ERR_REQUISITOS_CARTA_NO_CU<br>MPLIDOS|
|**DS-0**<br>**7.7**|CU-05/<br>FA-2a;<br>RN-18|EG24070;<br>carrera_finalizada<br>=false|422|Sin<br>cambios<br>de<br>negocio|ERR_REQUISITOS_CARTA_NO_CU<br>MPLIDOS|
|**DS-0**<br>**7.8**|CU-05/<br>EX-2a;<br>EF-13|EG24072<br>(cum=null)|422|Sin<br>cambios<br>de<br>negocio|ERR_DATOS_ACADEMICOS_INCO<br>MPLETOS|
|**DS-0**<br>**7.9**|CU-05/<br>EX-2a;<br>EF-13|EG24070; simular<br>finalización<br>ausente mediante<br>adaptador<br>de|422|Sin<br>cambios<br>de|ERR_DATOS_ACADEMICOS_INCO<br>MPLETOS|



95 

|||lectura (actual BD<br>NOT NULL)||negocio||
|---|---|---|---|---|---|
|**DS-0**<br>**7.10**|CU-05/<br>FA-3a;<br>CA-17.<br>2;<br>CU-08/<br>FA-3a|EG24070; stub<br>deuda_matricula|422|Sin<br>cambios<br>de<br>negocio|ERR_INSOLVENCIA_COLECTURIA|
|**DS-0**<br>**7.11**|CU-05/<br>FA-3a;<br>CA-17.<br>2|EG24070; stub<br>deuda_mensualid<br>ad|422|Sin<br>cambios<br>de<br>negocio|ERR_INSOLVENCIA_COLECTURIA|
|**DS-0**<br>**7.12**|CU-05/<br>FA-3a;<br>CA-08.<br>1|EG24070; stub<br>multa_pendiente|422|Sin<br>cambios<br>de<br>negocio|ERR_MULTAS_BIBLIOTECA|
|**DS-0**<br>**7.13**|CU-05/<br>EX-3a;<br>CU-08/<br>EX-2a|EG24070; timeout<br>Colecturía|503|Sin<br>cambios<br>de<br>negocio|ERR_COLECTURIA_NO_DISPONIB<br>LE|
|**DS-0**<br>**7.14**|CU-05/<br>EX-3a;<br>CU-09/<br>EX-2a|EG24070; timeout<br>Biblioteca|503|Sin<br>cambios<br>de<br>negocio|ERR_BIBLIOTECA_NO_DISPONIBL<br>E|
|**DS-0**<br>**7.15**|CU-05/<br>FA-3a;<br>RN-18|EG24070;<br>matrícula<br>y<br>mensualidad<br>pendientes|422|detalle<br>ambos<br>rubros; sin<br>carta<br>nueva|ERR_INSOLVENCIA_COLECTURIA|
|**DS-0**<br>**7.16**|CU-05/<br>FA-2a|EG24069; además<br>deuda_matricula y<br>multa|422|rechazo<br>académico<br>previo; sin<br>carta<br>nueva|ERR_REQUISITOS_CARTA_NO_CU<br>MPLIDOS|
|**DS-0**<br>**7.17**|EF-06;<br>RNF-0<br>4|POST<br>carta<br>EG24070; actor<br>encargado_test;<br>modo SIN|401|Sin<br>cambios<br>de<br>negocio|ERR_NO_AUTENTICADO|
|**DS-0**<br>**7.18**|EF-06;<br>RNF-0<br>4|POST<br>carta<br>EG24070; actor<br>encargado_test;<br>modo EXP|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-0**<br>**7.19**|EF-06;<br>RNF-0<br>4|POST<br>carta<br>EG24070; actor<br>encargado_test;<br>modo MAN|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-0**|RNF-1|POST<br>carta|403|Sin|ERR_ACCESO_DENEGADO|



96 

|**7.20**|1;|EG24070; modo|cambios|
|---|---|---|---|
||RBAC|ROL:|de|
|||estudiante_test|negocio|



_ST-08: Consulta externa de datos del estudiante_ **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** API / Postman / Newman CLI  • **CU:** CU-10, CU-11 

**RF / CA:** RF-10, RF-13, RF-16 | CA-10.1, CA-16.1  • **RN / INT:** RN-04, RN-17, RN-20, RN-21 | INT-03, INT-05 

**EF / RNF:** EF-03, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-10/EX-3a y CU-11/EX-3a → PNF-02 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: GET /api/v1/estudiantes/{identificador}/cuota-mensual (Colecturía, INT-03) devuelve {identificador,estado,calidad,cuota_mensual}; GET /api/v1/estudiantes/{identificador}/datos-academicos (Proceso de Grado) devuelve {identificador,estado,calidad,cum,carrera_finalizada}. Header Authorization: Bearer según semilla, sin body. 

1. Asignar ${ruta}, ${ids}, ${servicio}, ${modo}, ${http}, ${valor}, ${error}, ${ajuste}; defecto ids=[ST24001], modo VAL; servicio colecturia_test para CUOTA y proceso_grado_test para ACADEMICOS. RESTAURAR(); PREPARAR ajuste; CAPTURAR titulares, datos_academicos y bitácora de cada id. 

2. PARA CADA id EN ids: resolver ruta, obtener clave de servicio con CRED, enviar GET, guardar HTTP, JSON, error_code y request_id. Comparar valores exactos indicados o consulta previa de BD para campos no fijos; comprobar que no se envía decisión de inscripción. 

3. Afirmar cada resultado en orden; comparar expediente sin cambios para todos los ids. En consulta cuota exitosa verificar evento CONSULTA_CUOTA_MENSUAL con cliente autorizado y request_id; rechazos sin datos protegidos. FINALIZAR(). 

#### **<u>Bloque C. Matriz de datasets</u>** 

En INT-03 e INT-05 se usa API key hasheada con revocación (AJ-19): se cubre clave ausente, alterada, revocada y cliente sin permiso. Si el contrato adopta JWT, añadir dataset de token expirado por endpoint. 

|**Data**<br>**set**|**Refere**<br>**ncia /**<br>**caso**|**Entrada / ajuste**|**HTTP**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-**<br>**08.1**|CA-10.<br>1;<br>RN-04|CUOTA ST24001<br>colecturia_test|200|ACTIVO;<br>ESTUDIANTE<br>; 25.00|—|
|**DS-**<br>**08.2**|RN-04|CUOTA ST00003<br>colecturia_test|200|0.00 exacto|—|
|**DS-**<br>**08.3**|RN-04;<br>límite|CUOTA ST24001;<br>preparar cuota 0.01|200|0.01 exacto|—|
|**DS-**|CA-16.<br>1;|ACADEMICOS<br>ST24001|200|ACTIVO;<br>ESTUDIANTE|—|



97 

|**08.4**|RN-17/<br>20|proceso_grado_test||; 8.5; false||
|---|---|---|---|---|---|
|**DS-**<br>**08.5**|RN-17|ACADEMICOS<br>EG24069|200|EGRESADO;<br>6.9; true; sin<br>decisión|—|
|**DS-**<br>**08.6**|RN-17|ACADEMICOS<br>EG24070|200|EGRESADO;<br>7.0; true; sin<br>decisión|—|
|**DS-**<br>**08.7**|RN-17|ACADEMICOS<br>EG24071|200|EGRESADO;<br>7.1; true; sin<br>decisión|—|
|**DS-**<br>**08.8**|CU-11/<br>FA-3b|ACADEMICOS<br>EG24072|200|EGRESADO;<br>cum=null;<br>finalizada=true|—|
|**DS-**<br>**08.9**|CU-11/<br>FA-3b|ACADEMICOS<br>EG24070;<br>stub<br>finalización<br>ausente|200|carrera_finaliz<br>ada=null; sin<br>inventar false|—|
|**DS-**<br>**08.1**<br>**0**|CU-10/<br>FA-3a|CUOTA ZZ99999|404|Sin cambios de<br>negocio|ERR_RECURSO_NO_ENCO<br>NTRADO|
|**DS-**<br>**08.1**<br>**1**|CU-11/<br>FA-3a|ACADEMICOS<br>ZZ99999|404|Sin cambios de<br>negocio|ERR_RECURSO_NO_ENCO<br>NTRADO|
|**DS-**<br>**08.1**<br>**2**|CU-10/<br>FA-2a;<br>EF-06|CUOTA ST24001;<br>clave ausente|401|Sin cambios de<br>negocio|ERR_CREDENCIAL_SERVI<br>CIO_INVALIDA|
|**DS-**<br>**08.1**<br>**3**|CU-10/<br>FA-2a|CUOTA ST24001;<br>clave alterada|401|Sin cambios de<br>negocio|ERR_CREDENCIAL_SERVI<br>CIO_INVALIDA|
|**DS-**<br>**08.1**<br>**4**|CU-10/<br>FA-2a;<br>RN-21|CUOTA ST24001;<br>proceso_grado_test|403|Sin cambios de<br>negocio|ERR_ACCESO_DENEGADO|
|**DS-**<br>**08.1**<br>**5**|CU-11/<br>EX-2a|ACADEMICOS<br>ST24001;<br>clave<br>ausente|401|Sin cambios de<br>negocio|ERR_CREDENCIAL_SERVI<br>CIO_INVALIDA|
|**DS-**<br>**08.1**<br>**6**|CU-11/<br>EX-2a|ACADEMICOS<br>ST24001;<br>clave<br>alterada|401|Sin cambios de<br>negocio|ERR_CREDENCIAL_SERVI<br>CIO_INVALIDA|
|**DS-**<br>**08.1**<br>**7**|CU-11/<br>EX-2a|ACADEMICOS<br>ST24001;<br>servicio_revocado_<br>test|401|Sin cambios de<br>negocio|ERR_CREDENCIAL_SERVI<br>CIO_INVALIDA|
|**DS-**<br>**08.1**|CU-11/<br>EX-2a;|ACADEMICOS<br>ST24001;|403|Sin cambios de|ERR_ACCESO_DENEGADO|



98 

|**8**|RN-21|colecturia_test||negocio||
|---|---|---|---|---|---|
|**DS-**|CU-10/|CUOTA|200/404|25.00<br>/|—/|
|**08.1**|FA-3a;|[ST24001,ZZ9999|/200|ausencia / 0.00|ERR_RECURSO_NO_ENCO|
|**9**|mixto|9,ST00003]|||NTRADO/—|



### _ST-09: Verificación de autenticidad y vigencia_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** API / Postman / Newman CLI  • **CU:** CU-14 

**RF / CA:** RF-12, RF-20 | CA-12.1, CA-20.1  • **RN / INT:** RN-12, RN-16, RN-21, RN-23 | INT-08 

**EF / RNF:** EF-03, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-14/EX-2a → PNF-02 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: GET /api/v1/carnes/{codigo}/verificacion (usuario autenticado; ficha para UI) y GET /api/v1/carnes/{codigo}/vigencia (Biblioteca; JSON {existe,vigente,estado_institucional,tipo_titular}). No devuelve fotografía ni datos extra a Biblioteca. El código se obtiene del QR o se ingresa manualmente; prueba de decodificación complementaria a ST-06. 

1. Asignar ${canal}, ${codigos}, ${actor}, ${modo}, ${ajuste}, ${http}, ${valor}, ${error}; defecto BIBLIOTECA, [EM26001], biblioteca_test, VAL. RESTAURAR(); PREPARAR ajuste de vigencia/estado por fila y fecha D; CAPTURAR carnes, titulares, fotos. 

2. PARA CADA codigo EN codigos: SI canal=QR decodificar QR de documento de prueba y extraer código; SI canal=MANUAL usar código de fila; SI canal=BIBLIOTECA usar endpoint de integración; obtener CRED y GET. 

3. Afirmar HTTP, JSON y error exactos por código. Si existe, vigencia = estado EMITIDO y fecha_vencimiento>=D y titular ACTIVO (frontera inclusiva); comprobar estado y tipo; en ficha humana comprobar datos del titular y fotografía vinculada; en integración solo campos pactados, sin aplicar políticas de préstamo. Si inexistente mostrar inválido; en todos los casos comparar negocio sin cambios. FINALIZAR(). 

#### **<u>Bloque C. Matriz de datasets</u>** 

|**Data**<br>**set**|**Refere**<br>**ncia /**<br>**caso**|**Entrada / ajuste**|**HTTP**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-0**<br>**9.1**|CA-20.<br>1;<br>RN-23|BIBLIOTECA<br>EM26001|200|existe=tru<br>e;<br>vigente=tr<br>ue;<br>ACTIVO;<br>EMPLEA<br>DO|—|
|**DS-0**<br>**9.2**|RF-12;<br>RN-12|QR EM26001 actor<br>empleado_test|200|código<br>decodifica<br>do<br>EM26001;<br>ficha|—|



99 

|||||vigente||
|---|---|---|---|---|---|
|**DS-0**<br>**9.3**|RF-12|MANUAL EM26001<br>actor encargado_test|200|ficha<br>vigente;<br>datos<br>correctos|—|
|**DS-0**<br>**9.4**|CA-12.<br>1;<br>CU-14/<br>FA-2a|MANUAL ZZ99999<br>actor empleado_test|404|mensaje<br>carné<br>inválido|ERR_RECURSO_NO_ENCON<br>TRADO|
|**DS-0**<br>**9.5**|CU-14/<br>FA-2a|BIBLIOTECA<br>ZZ99999|404|sin datos<br>del titular|ERR_RECURSO_NO_ENCON<br>TRADO|
|**DS-0**<br>**9.6**|CU-14/<br>FA-2b;<br>RN-16|BIBLIOTECA<br>ST26081|200|existe=tru<br>e;<br>vigente=fa<br>lse;<br>ACTIVO;<br>ESTUDIA<br>NTE|—|
|**DS-0**<br>**9.7**|RN-16|BIBLIOTECA<br>ST26082|200|existe=tru<br>e;<br>vigente=fa<br>lse;<br>ANULAD<br>O en BD|—|
|**DS-0**<br>**9.8**|CU-14/<br>FA-2b|BIBLIOTECA<br>EM26001;<br>titular<br>INACTIVO|200|vigente=fa<br>lse;<br>INACTIV<br>O;<br>EMPLEA<br>DO|—|
|**DS-0**<br>**9.9**|RN-16;<br>frontera|BIBLIOTECA<br>EM26001;<br>vencimiento D-1|200|vigente=fa<br>lse|—|
|**DS-0**<br>**9.10**|RN-16;<br>frontera|BIBLIOTECA<br>EM26001;<br>vencimiento D|200|vigente=tr<br>ue|—|
|**DS-0**<br>**9.11**|RN-16;<br>frontera|BIBLIOTECA<br>EM26001;<br>vencimiento D+1|200|vigente=tr<br>ue|—|
|**DS-0**<br>**9.12**|CU-14/<br>EX-1a|BIBLIOTECA<br>EM26001;<br>clave<br>ausente|401|Sin<br>cambios<br>de<br>negocio|ERR_CREDENCIAL_SERVICI<br>O_INVALIDA|
|**DS-0**<br>**9.13**|CU-14/<br>EX-1a|BIBLIOTECA<br>EM26001;<br>clave<br>alterada|401|Sin<br>cambios<br>de|ERR_CREDENCIAL_SERVICI<br>O_INVALIDA|



100 

|||||negocio||
|---|---|---|---|---|---|
|**DS-0**<br>**9.14**|CU-14/<br>EX-1a|BIBLIOTECA<br>EM26001;<br>servicio_revocado_te<br>st|401|Sin<br>cambios<br>de<br>negocio|ERR_CREDENCIAL_SERVICI<br>O_INVALIDA|
|**DS-0**<br>**9.15**|RN-21|BIBLIOTECA<br>EM26001;<br>colecturia_test|403|Sin<br>cambios<br>de<br>negocio|ERR_ACCESO_DENEGADO|
|**DS-0**<br>**9.16**|CU-14/<br>FA-2a;<br>mixto|BIBLIOTECA<br>[EM26001,ZZ99999,<br>ST26081]|200/404<br>/200|vigente /<br>inexistent<br>e / sin<br>vigencia|—/<br>ERR_RECURSO_NO_ENCON<br>TRADO/—|
|**DS-0**<br>**9.17**|EF-06;<br>RNF-0<br>4|MANUAL<br>EM26001;<br>actor<br>empleado_test; modo<br>SIN|401|Sin<br>cambios<br>de<br>negocio|ERR_NO_AUTENTICADO|
|**DS-0**<br>**9.18**|EF-06;<br>RNF-0<br>4|MANUAL<br>EM26001;<br>actor<br>empleado_test; modo<br>EXP|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_EXPIRADO|
|**DS-0**<br>**9.19**|EF-06;<br>RNF-0<br>4|MANUAL<br>EM26001;<br>actor<br>empleado_test; modo<br>MAN|401|Sin<br>cambios<br>de<br>negocio|ERR_TOKEN_INVALIDO|
|**DS-0**<br>**9.20**|RNF-1<br>1;<br>RBAC|MANUAL<br>EM26001;<br>modo<br>ROL:<br>servicio<br>colecturia_test sin<br>permiso de ficha<br>humana|403|Sin<br>cambios<br>de<br>negocio|ERR_ACCESO_DENEGADO|



### _ST-10: Información administrativa del entorno_ 

#### **<u>Bloque A. Ficha de trazabilidad</u>** 

**Nivel / herramienta:** E2E / Playwright  • **CU:** CU-07 (ajuste) 

**RF / CA:** RF-01, RF-11, RF-13 | CA-01.1, CA-11.1 (ajuste)  • **RN / INT:** RN-13 | N/A 

**EF / RNF:** EF-08, EF-06 | RNF-04, RNF-10, RNF-11 (según aplique)  • **Remisión de fallos reales:** CU-07/FA-3a y EX-5a; CA-11.1 aplicación externa → PNF-03; instalación y permisos de secretos → PNF-04 

#### **<u>Bloque B. Guion de ejecución atómico</u>** 

Contrato y preparación: GET /api/v1/entorno (solo ADMINISTRADOR), respuesta {modo,cdn_url,identidad_url,integraciones:{colecturia,biblioteca,catalogos}}; no retorna credenciales ni URLs con secretos. No existe endpoint de edición desde PWA. El cambio de modo se realiza por .env/configuración externa (acuerdo). 

101 

1. Asignar ${actor}, ${modo}, ${accion}, ${entorno}, ${http}, ${valor}, ${error}; defecto admin_test, VAL, CONSULTA, intranet. RESTAURAR(); PREPARAR perfil de entorno de prueba mediante configuración externa y reinicio controlado (no desde UI); capturar hash de archivos de configuración, estado de servicios y cuentas. 

2. Abrir panel administrativo con CRED y capturar GET. SI ESCRIBIR intentar PATCH /api/v1/entorno {modo:internet} desde sesión de administrador; comprobar ausencia de controles de edición, sin invocar script. 

3. Afirmar HTTP/error, valor visible del modo, lista de servicios y ausencia de secretos en HTML, JSON y almacenamiento local; comprobar hash configuración idéntico antes/después de consulta o intento de escritura. No se registra cambio de configuración por una consulta. FINALIZAR(). 

**<u>Bloque C. Matriz de datasets</u>** 

|**Datas**<br>**et**|**Referenci**<br>**a / caso**|**Entrada /**<br>**ajuste**|**HTT**<br>**P**|**Resultado**<br>**esperado**|**error_code**|
|---|---|---|---|---|---|
|**DS-10**<br>**.1**|CU-07<br>ajustado;<br>RN-13|CONSULTA<br>admin_test;<br>intranet|200|modo<br>intranet;<br>panel solo<br>lectura|—|
|**DS-10**<br>**.2**|CU-07<br>ajustado|CONSULTA<br>admin_test;<br>internet|200|modo<br>internet;<br>panel solo<br>lectura|—|
|**DS-10**<br>**.3**|CA-01.1;<br>RN-13|CONSULTA<br>estudiante_te<br>st|403|Sin cambios<br>de negocio|ERR_ACCESO_DENEGADO|
|**DS-10**<br>**.4**|RN-13|CONSULTA<br>encargado_te<br>st|403|Sin cambios<br>de negocio|ERR_ACCESO_DENEGADO|
|**DS-10**<br>**.5**|CU-07<br>ajustado;<br>guía 3.5.3|ESCRIBIR<br>admin_test;<br>PATCH<br>modo internet|405|sin control<br>de edición;<br>configuració<br>n intacta|ERR_METODO_NO_PERMITID<br>O|
|**DS-10**<br>**.6**|RNF-04;<br>RN-13|CONSULTA<br>admin_test;<br>stub<br>Biblioteca no<br>disponible|200|servicio<br>Biblioteca<br>no<br>disponible;<br>no expone<br>secreto|—|
|**DS-10**<br>**.7**|EF-06;<br>RNF-04|CONSULTA<br>entorno; actor<br>admin_test;<br>modo SIN|401|Sin cambios<br>de negocio|ERR_NO_AUTENTICADO|
|**DS-10**<br>**.8**|EF-06;<br>RNF-04|CONSULTA<br>entorno; actor<br>admin_test;<br>modo EXP|401|Sin cambios<br>de negocio|ERR_TOKEN_EXPIRADO|



102 

|**DS-10**<br>**.9**|EF-06;<br>RNF-04|CONSULTA<br>entorno; actor<br>admin_test;<br>modo MAN|401|Sin cambios<br>de negocio|ERR_TOKEN_INVALIDO|
|---|---|---|---|---|---|
|**DS-10**<br>**.10**|RNF-11;<br>RBAC|CONSULTA<br>entorno;<br>modo ROL:<br>estudiante_te<br>st|403|Sin cambios<br>de negocio|ERR_ACCESO_DENEGADO|



### _ST-11: Dominio de TITULARES (DDL)_ 

**Bloque A.** Ficha de trazabilidad 

Nivel / herramienta: BDD / pytest + psql (suite de base de datos)  •  CU: CU-03 

RF / CA: RF-02, RF-03 | CA-02.x  •  RN / INT: RN-01, RN-03, RN-24 | INT-07 (catálogos externos) 

EF / RNF: EF-02 | RNF-08  •  Remisión de fallos reales: inconsistencias de datos → revisión §3.2.6 

**Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Restricciones de la tabla titulares: dominio de tipo (ESTUDIANTE/DOCENTE/EMPLEADO, RF-03), estado inicial ACTIVO (RN-01), tipo de carta según tipo (RN-03) y adscripción exigida por la carta de respaldo. 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre titulares (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de titulares descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**1.14**|dedup<br>CU-07/F<br>A-3a: el<br>identific<br>ador no<br>puede<br>repetirse.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st11_titulares<br>.py|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.1**|camino<br>feliz:|_base("EST|acep<br>tado|ver<br>test_st11_titulares|tests/unit/test_st11_titulares.py|



103 

||estudiant<br>e con<br>carrera<br>(sin<br>escuela)|UDIANTE")<br>, "OK"||.py||
|---|---|---|---|---|---|
|**DS-1**<br>**1.2**|frontera:<br>estudiant<br>e con<br>escuela y<br>sin<br>carrera|_base("EST<br>UDIANTE",<br>esc="EISI",<br>car=None),<br>"OK"|acep<br>tado|ver<br>test_st11_titulares<br>.py|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.3**|docente:<br>escuela<br>obligator<br>ia, carta<br>CONTR<br>ATACI<br>ON|_base("DOC<br>ENTE"),<br>"OK"|acep<br>tado|ver<br>test_st11_titulares<br>.py|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.4**|emplead<br>o: igual<br>que<br>docente|_base("EMP<br>LEADO"),<br>"OK"|acep<br>tado|ver<br>test_st11_titulares<br>.py|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.5**|tipo<br>fuera de<br>dominio<br>(RN-FK<br>de tipos)|_base(tipo="<br>ALUMNO")<br>, "CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|FK|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.6**|estado<br>fuera de<br>dominio|_base("EST<br>UDIANTE",<br>estado="SU<br>SPENDIDO<br>"),<br>"CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|CHECK"|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.7**|estudiant<br>e SIN<br>escuela<br>NI<br>carrera<br>(viola<br>ck_titula<br>r_adscri<br>pcion)|_base("EST<br>UDIANTE",<br>esc=None,<br>car=None),<br>"CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|ck_titular_adscrip<br>cion|tests/unit/test_st11_titulares.py|



104 

|**DS-1**<br>**1.8**|docente<br>SIN<br>escuela<br>(viola<br>ck_titula<br>r_adscri<br>pcion)|_base("DOC<br>ENTE",<br>esc=None),<br>"CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|ck_titular_adscrip<br>cion|tests/unit/test_st11_titulares.py|
|---|---|---|---|---|---|
|**DS-1**<br>**1.9**|estudiant<br>e con<br>carta<br>CONTR<br>ATACI<br>ON<br>(viola<br>ck_titula<br>r_tipo_c<br>arta)|_base("EST<br>UDIANTE",<br>tcarta="CO<br>NTRATACI<br>ON"),<br>"CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|ck_titular_tipo_ca<br>rta|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.10**|docente<br>con carta<br>NUEVO<br>_INGRE<br>SO<br>(viola<br>ck_titula<br>r_tipo_c<br>arta)|_base("DOC<br>ENTE",<br>tcarta="NU<br>EVO_INGR<br>ESO"),<br>"CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|ck_titular_tipo_ca<br>rta|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.11**|tipo_cart<br>a fuera<br>de<br>dominio|_base("EST<br>UDIANTE",<br>tcarta="REI<br>NGRESO"),<br>"CHECK"|rech<br>azad<br>o<br>por<br>restr<br>icció<br>n<br>CHE<br>CK|CHECK"|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.12**|estado<br>límite<br>inferior<br>del<br>dominio:<br>INACTI<br>VO es<br>válido<br>(RN-11)|_base("EST<br>UDIANTE",<br>estado="IN<br>ACTIVO"),<br>"OK"|acep<br>tado|ver<br>test_st11_titulares<br>.py|tests/unit/test_st11_titulares.py|
|**DS-1**<br>**1.13**|carta_ref<br>erencia<br>vacía es<br>NOT<br>NULL...|_base("EST<br>UDIANTE",<br>carta=None)<br>,|rech<br>azad<br>o<br>por<br>NO|ver<br>test_st11_titulares<br>.py|tests/unit/test_st11_titulares.py|



105 

usar "NOTNULL T NULL " NU directo LL 

### _ST-12: DATOS_ACADEMICOS (DDL + trigger)_ 

**Bloque A.** Ficha de trazabilidad 

Nivel / herramienta: BDD / pytest + psql  •  CU: transversal (soporta CU-03 y CU-05) 

RF / CA: RF-03, RF-04 | CA-02.x  •  RN / INT: RN-02, RN-04, RN-17, RN-18 | INT-05 

EF / RNF: EF-13 | RNF-03  •  Remisión de fallos reales: inconsistencias académicas → revisión §3.2.6 

**Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Tabla datos_academicos: calidad, límites de CUM [0.0, 10.0] con un decimal (RN-17/RN-18, supuesto S-11), regla 1:1 solo-estudiantes (RN-02/RF-03) y los datos que exige la carta de egresado. 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre datos_academicos (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de datos_academicos descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**2.12**|trigger<br>tg_datos<br>_academ<br>icos_est<br>udiante<br>(RN-02/<br>RF-03):|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|trigger|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.13**|titular_id<br>es PK:<br>una sola<br>fila de<br>datos<br>académi<br>cos por|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|



106 

titular. 

|**DS-1**<br>**2.14**|el trigger<br>dispara<br>ANTES<br>que la<br>FK: un<br>titular_id<br>inexisten<br>te|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|trigger|tests/unit/<br>test_st12_datos_academicos.py|
|---|---|---|---|---|---|
|**DS-1**<br>**2.1**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 8.5,<br>False, 25.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.2**|dataset<br>parametr<br>izado|"EGRESAD<br>O",<br>7.0,<br>True, 40.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.3**|dataset<br>parametr<br>izado|"GRADUA<br>DO", 9.9,<br>True, 60.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.4**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 0.0,<br>False, 10.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.5**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 10.0,<br>False, 10.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.6**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE",<br>None, False,<br>10.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.7**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", -0.1,<br>False, 10.00,<br>"FAIL",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|



107 

||||STA<br>TE<br>2351<br>4)|||
|---|---|---|---|---|---|
|**DS-1**<br>**2.8**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 10.1,<br>False, 10.00,<br>"FAIL",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.9**|dataset<br>parametr<br>izado|"BACHILL<br>ER", 8.0,<br>False, 10.00,<br>"FAIL",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.10**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 8.0,<br>False, -0.01,<br>"FAIL",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|
|**DS-1**<br>**2.11**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 8.0,<br>False, 0.00,<br>"OK", None|acep<br>tado|ver<br>test_st12_datos_a<br>cademicos.py|tests/unit/<br>test_st12_datos_academicos.py|



_ST-13: FRANJAS_ATENCION y CITAS_FOTO (DDL)_ **Bloque A.** Ficha de trazabilidad 

108 

Nivel / herramienta: BDD / pytest + psql  •  CU: transversal (soporta CU-02 y CU-03) 

RF / CA: RF-06 | CA-06.1  •  RN / INT: RN-15 | INT-16 

EF / RNF: EF-07 | RNF-03  •  Remisión de fallos reales: sobreventa de cupos → PNF-01 

**Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Tablas franjas_atencion y citas_foto: cupo (RN-15: cupos_ocupados nunca supera cupo_max), horarios válidos, máquina de estados de la cita, unicidad de cita vigente por titular y formato del comprobante. 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre franjas_atencion y citas_foto (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de franjas_atencion y citas_foto descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**3.1**|camino<br>feliz:<br>franja<br>futura<br>con<br>cupo.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.9**|uq_franj<br>a:<br>no<br>puede<br>haber<br>dos<br>franjas<br>mismo<br>fecha+h<br>ora_inici<br>o.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|uq_franja:|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.10**|camino<br>feliz.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|



109 

|**DS-1**<br>**3.17**|uq_cita_<br>confirma<br>da_titula<br>r<br>(RN-15):<br>un titular<br>no<br>acumula<br>dos|SELECT de<br>verificación|e<br>pres<br>ente<br>y<br>conf<br>orm<br>e|uq_cita_confirma<br>da_titular|tests/unit/test_st13_franjas_citas.py|
|---|---|---|---|---|---|
|**DS-1**<br>**3.18**|la cita<br>exige<br>franja<br>existente<br>(FK).|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|FK|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.2**|dataset<br>parametr<br>izado|{"cupo":<br>0}, "23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.3**|dataset<br>parametr<br>izado|{"cupo":<br>-3}, "23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.4**|dataset<br>parametr<br>izado|{"ocup": 6,<br>"cupo": 5},<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL|110<br>ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|



||||STA<br>TE<br>2351<br>4)|||
|---|---|---|---|---|---|
|**DS-1**<br>**3.5**|dataset<br>parametr<br>izado|{"ocup": -1,<br>"cupo": 5},<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.6**|dataset<br>parametr<br>izado|{"ocup": 5,<br>"cupo": 5},<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st13<br>_fra<br>njas<br>_cita<br>s.py|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.7**|dataset<br>parametr<br>izado|{"hi":<br>time(10, 0),<br>"hf": time(8,<br>0)}, "23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.8**|dataset<br>parametr<br>izado|{"hi":<br>time(8, 0),<br>"hf": time(8,<br>0)}, "23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL|111<br>ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|



||||STA<br>TE<br>2351<br>4)|||
|---|---|---|---|---|---|
|**DS-1**<br>**3.11**|dataset<br>parametr<br>izado|"CONFIRM<br>ADA",<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st13<br>_fra<br>njas<br>_cita<br>s.py|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.12**|dataset<br>parametr<br>izado|"ATENDID<br>A", None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st13<br>_fra<br>njas<br>_cita<br>s.py|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.13**|dataset<br>parametr<br>izado|"CANCELA<br>DA", None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st13<br>_fra<br>njas<br>_cita<br>s.py|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.14**|dataset<br>parametr<br>izado|"NO_ASIST<br>IO", None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st13<br>_fra<br>njas<br>_cita|112<br>ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|



||||s.py|||
|---|---|---|---|---|---|
|**DS-1**<br>**3.15**|dataset<br>parametr<br>izado|"PENDIEN<br>TE",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|
|**DS-1**<br>**3.16**|dataset<br>parametr<br>izado|"confirmada<br>", "23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st13_franjas_<br>citas.py|tests/unit/test_st13_franjas_citas.py|



### _ST-14: FOTOGRAFIAS y FOTOGRAFIA_ARCHIVOS (DDL)_ 

**Bloque A.** Ficha de trazabilidad 

Nivel / herramienta: BDD / pytest + psql  •  CU: transversal (soporta CU-03 y CU-04) 

RF / CA: RF-04, RF-05 | CA-04.1, CA-05.x  •  RN / INT: RN-05, RN-10, RN-11, RN-14 | INT-11, INT-12 

EF / RNF: EF-10 | RNF-06  •  Remisión de fallos reales: archivos huérfanos → revisión §3.2.6 

**Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Tablas fotografias y fotografia_archivos: formato/tamaño (RN-14), origen y estado (RN-05/RN-11), unicidad de foto activa por titular (índice uq_foto_activa_titular) y borrado en cascada del archivo. 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre fotografias y fotografia_archivos (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

113 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de fotografias y fotografia_archivos descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**4.13**|uq_foto_<br>activa_ti<br>tular<br>(CU-04):<br>solo una<br>foto<br>es_activ<br>a.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|uq_foto_activa_tit<br>ular|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.14**|el<br>archivo<br>BYTEA<br>muere<br>con su<br>metadata<br>(ON<br>DELET<br>E<br>CASCA<br>DE);|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.15**|checksu<br>m_sha25<br>6<br>es<br>CHAR(6<br>4): uno<br>de 65<br>chars es<br>rechazad<br>o|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.16**|la foto<br>exige<br>titular<br>existente<br>.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.1**|dataset<br>parametr<br>izado|{}, None|segú<br>n<br>data<br>set|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**|dataset|{"formato":|ver|ver|tests/unit/test_st14_fotografias.py|



114 

|**4.2**|parametr<br>izado|"JPG"},<br>None|resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st14<br>_fot<br>ogra<br>fias.<br>py|test_st14_fotograf<br>ias.py||
|---|---|---|---|---|---|
|**DS-1**<br>**4.3**|dataset<br>parametr<br>izado|{"formato":<br>"GIF"},<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.4**|dataset<br>parametr<br>izado|{"formato":<br>"png"},<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.5**|dataset<br>parametr<br>izado|{"tam": 0},<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**|dataset<br>parametr|{"tam": -5},|rech<br>azad|115<br>ver<br>test_st14_fotograf|tests/unit/test_st14_fotografias.py|



|**4.6**|izado|"23514"|o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ias.py||
|---|---|---|---|---|---|
|**DS-1**<br>**4.7**|dataset<br>parametr<br>izado|{"tam":<br>20971520},<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st14<br>_fot<br>ogra<br>fias.<br>py|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.8**|dataset<br>parametr<br>izado|{"tam":<br>20971521},<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.9**|dataset<br>parametr<br>izado|{"origen":<br>"TOMA_PR<br>ESENCIAL<br>"}, None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st14<br>_fot<br>ogra<br>fias.<br>py|ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|
|**DS-1**<br>**4.10**|dataset<br>parametr<br>izado|{"origen":<br>"CAMARA<br>"}, "23514"|rech<br>azad<br>o|116<br>ver<br>test_st14_fotograf<br>ias.py|tests/unit/test_st14_fotografias.py|



(viol ació n CHE CK, SQL STA TE 2351 4) **DS-1** dataset {"estado": ver ver tests/unit/test_st14_fotografias.py **4.11** parametr "CONFIRM resul test_st14_fotograf izado ADA"}, tado ias.py None espe rado en test_ st14 _fot ogra fias. py **DS-1** dataset {"estado": rech ver tests/unit/test_st14_fotografias.py **4.12** parametr "RECHAZA azad test_st14_fotograf izado DA"}, o ias.py "23514" (viol ació n CHE CK, SQL STA TE 2351 4) 

### _ST-15: CARNES y CARTAS_EGRESADO (DDL)_ 

**Bloque A.** Ficha de trazabilidad 

Nivel / herramienta: BDD / pytest + psql  •  CU: transversal (soporta CU-05 y CU-06) 

RF / CA: RF-11, RF-12, RF-17 | CA-11.x, CA-12.x, CA-17.x  •  RN / INT: RN-06, RN-16, RN-18, RN-22 | INT-12, INT-13 

EF / RNF: EF-11 | RNF-06  •  Remisión de fallos reales: doble emisión → PNF-01 

#### **Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Tablas carnes y cartas_egresado: formato de código, trámite/estado, monto del derecho (RN-06/RN-22: $0.00 primera emisión, $3.00/$5.00 renovación), unicidad del carné EMITIDO vigente por titular y copia de CUM al emitir (RN-18). 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

117 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre carnes y cartas_egresado (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de carnes y cartas_egresado descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**5.13**|codigo<br>es<br>UNIQU<br>E<br>(identific<br>a<br>al<br>documen<br>to<br>físico).|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|UNIQUE|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.14**|uq_carne<br>_emitido<br>_titular<br>(RN-11):<br>a<br>lo<br>sumo un<br>carné<br>EMITID<br>O;|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|uq_carne_emitido<br>_titular|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.20**|cartas_e<br>gresado<br>es<br>append-<br>only|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
||para<br>app_user<br>||e|||
||:<br>UPDAT<br>E/DELE<br>TE|||||
|**DS-1**<br>**5.1**|dataset<br>parametr<br>izado|"AB26100",<br>"EMISION"<br>,<br>"EMITIDO"|ver<br>resul<br>tado<br>espe<br>rado|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|



118 

|||, 0.00, None|en<br>test_<br>st15<br>_car<br>nes_<br>carta<br>s.py|||
|---|---|---|---|---|---|
|**DS-1**<br>**5.2**|dataset<br>parametr<br>izado|"CD26101",<br>"RENOVA<br>CION",<br>"EMITIDO"<br>, 3.00, None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st15<br>_car<br>nes_<br>carta<br>s.py|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.3**|dataset<br>parametr<br>izado|"EF26102",<br>"RENOVA<br>CION",<br>"EMITIDO"<br>, 5.00, None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st15<br>_car<br>nes_<br>carta<br>s.py|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.4**|dataset<br>parametr<br>izado|"GH26103",<br>"EMISION"<br>,<br>"ANULAD<br>O", 0.00,<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st15<br>_car<br>nes_<br>carta<br>s.py|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.5**|dataset<br>parametr<br>izado|"ab26104",<br>"EMISION"<br>,<br>"EMITIDO"<br>,<br>0.00,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL|119<br>ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|



||||STA<br>TE<br>2351<br>4)|||
|---|---|---|---|---|---|
|**DS-1**<br>**5.6**|dataset<br>parametr<br>izado|"ABC26105<br>",<br>"EMISION"<br>,<br>"EMITIDO"<br>,<br>0.00,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.7**|dataset<br>parametr<br>izado|"AB2610",<br>"EMISION"<br>,<br>"EMITIDO"<br>,<br>0.00,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.8**|dataset<br>parametr<br>izado|"AB-26100"<br>,<br>"EMISION"<br>,<br>"EMITIDO"<br>,<br>0.00,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.9**|dataset<br>parametr<br>izado|"AB26100",<br>"TRASPAS<br>O",<br>"EMITIDO"<br>,<br>0.00,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL|120<br>ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|



||||STA<br>TE<br>2351<br>4)|||
|---|---|---|---|---|---|
|**DS-1**<br>**5.10**|dataset<br>parametr<br>izado|"AB26100",<br>"EMISION"<br>,<br>"PERDIDO"<br>,<br>0.00,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.11**|dataset<br>parametr<br>izado|"AB26100",<br>"EMISION"<br>,<br>"EMITIDO"<br>,<br>-0.01,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.12**|dataset<br>parametr<br>izado|"AB26100",<br>"EMISION"<br>,<br>"EMITIDO"<br>, 0.00, None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st15<br>_car<br>nes_<br>carta<br>s.py|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.15**|dataset<br>parametr<br>izado|"EGRESAD<br>O",<br>7.0,<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st15<br>_car<br>nes_|121<br>ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|



||||carta<br>s.py|||
|---|---|---|---|---|---|
|**DS-1**<br>**5.16**|dataset<br>parametr<br>izado|"EGRESAD<br>O",<br>9.5,<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st15<br>_car<br>nes_<br>carta<br>s.py|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.17**|dataset<br>parametr<br>izado|"EGRESAD<br>O",<br>6.9,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.18**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", 8.0,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|
|**DS-1**<br>**5.19**|dataset<br>parametr<br>izado|"GRADUA<br>DO", 8.0,<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE|ver<br>test_st15_carnes_<br>cartas.py|tests/unit/<br>test_st15_carnes_cartas.py|



122 

2351 4) 

_ST-16: CUENTAS, CLIENTES_SERVICIO y BITACORA_AUDITORIA (DDL + grants)_ **Bloque A.** Ficha de trazabilidad 

Nivel / herramienta: BDD / pytest + psql (incluye verificación de grants con rol app_user)  •  CU: transversal 

RF / CA: RF-01, RF-13 | CA-01.x, CA-13.x  •  RN / INT: RN-13, RN-21 | INT-03, INT-05, INT-08, INT-17 

EF / RNF: EF-05 | RNF-04, RNF-10  •  Remisión de fallos reales: permisos → revisión §3.2.5.4 

**Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Tablas cuentas, clientes_servicio y bitacora_auditoria: roles RBAC, unicidad del sub del IdP, credenciales de servicio (RN-21) y el append-only de la bitácora (RF-13) junto al mínimo privilegio de app_user. 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre cuentas, clientes_servicio y bitacora_auditoria (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de cuentas, clientes_servicio y bitacora_auditoria descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada**<br>**ajuste**|**/**<br>**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**6.8**|`sub` es<br>UNIQU<br>E: un<br>mismo<br>sujeto<br>IdP no<br>tiene dos<br>cuentas.|SELECT<br>verificació|de<br>n<br>pres<br>ente<br>y<br>conf<br>orm<br>e|UNIQUE:|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.9**|titular_id<br>es<br>UNIQU<br>E<br>en<br>cuentas|SELECT<br>verificació|de<br>n<br>pres<br>ente<br>y<br>conf<br>orm|UNIQUE|tests/unit/<br>test_st16_cuentas_bitacora.py|



123 

||(una<br>cuenta<br>por<br>titular).||e|||
|---|---|---|---|---|---|
|**DS-1**<br>**6.14**|nombre<br>de<br>servicio<br>UNIQU<br>E (un<br>cliente<br>por<br>sistema).|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|UNIQUE|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.14b**|app_user<br>solo<br>LEE<br>clientes_<br>servicio<br>(RN-21):<br>el alta de|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.15**|ck_bitac<br>ora_acto<br>r: como<br>máximo<br>un actor<br>(cuenta<br>XOR<br>servicio)<br>.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ck_bitacora_actor<br>:|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.16**|app_user<br>no puede<br>UPDAT<br>E/DELE<br>TE en<br>bitacora<br>(RF-13,<br>RESTR-<br>02).|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.17**|app_user<br>no puede<br>crear<br>tablas<br>(sin<br>privilegi<br>o DDL,<br>RESTR-<br>02).|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.1**|dataset<br>parametr<br>izado|"ESTUDIA<br>NTE", None|ver<br>resul<br>tado<br>espe|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|



124 

||||rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|||
|---|---|---|---|---|---|
|**DS-1**<br>**6.2**|dataset<br>parametr<br>izado|"DOCENTE<br>", None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.3**|dataset<br>parametr<br>izado|"EMPLEAD<br>O", None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.4**|dataset<br>parametr<br>izado|"ENCARG<br>ADO",<br>None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.5**|dataset<br>parametr<br>izado|"ADMINIS<br>TRADOR",|ver<br>resul<br>tado|125<br>ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|



|||None|espe<br>rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|||
|---|---|---|---|---|---|
|**DS-1**<br>**6.6**|dataset<br>parametr<br>izado|"SUPERUS<br>UARIO",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.7**|dataset<br>parametr<br>izado|"admin",<br>"23514"|rech<br>azad<br>o<br>(viol<br>ació<br>n<br>CHE<br>CK,<br>SQL<br>STA<br>TE<br>2351<br>4)|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.10**|dataset<br>parametr<br>izado|"servicio_alf<br>a_test",<br>True, None|ver<br>resul<br>tado<br>espe<br>rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
|**DS-1**<br>**6.11**|dataset<br>parametr|"servicio_be|ver<br>resul|126<br>ver<br>test_st16_cuentas|tests/unit/<br>test_st16_cuentas_bitacora.py|



||izado|ta_test",<br>True, None|tado<br>espe<br>rado<br>en<br>test_<br>st16<br>_cue<br>ntas<br>_bita<br>cora.<br>py|_bitacora.py||
|---|---|---|---|---|---|
|**DS-1**<br>**6.12**|dataset<br>parametr<br>izado|"servicio_ga<br>mma_test",<br>False, None|ver<br>resul<br>tado<br>espe<br>rado|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
||||en<br>test_<br>st16|||
||||_cue<br>ntas<br>_bita<br>cora.|||
||||py|||
|**DS-1**<br>**6.13**|dataset<br>parametr<br>izado|None, True,<br>"23502"|rech<br>azad<br>o<br>(NO<br>T<br>NU<br>LL,<br>SQL<br>STA<br>TE|ver<br>test_st16_cuentas<br>_bitacora.py|tests/unit/<br>test_st16_cuentas_bitacora.py|
||||2350<br>2)|||



### _ST-17: CONTRATO DE LA SEMILLA (datos)_ 

**Bloque A.** Ficha de trazabilidad 

Nivel / herramienta: BDD / pytest + psql (verificación de datos, no de restricciones)  •  CU: transversal RF / CA: todos los RF | —  •  RN / INT: RN-21, RN-24 | INT-03, INT-05, INT-07, INT-08 

EF / RNF: EF-02 | RNF-08  •  Remisión de fallos reales: semilla incoherente → bloquea todas las suites 

**Bloque B.** Guion de ejecución atómico 

**Alcance verificado:** Contrato de la semilla: los datos deterministas sembrados por seed_data_v2.py existen con los valores frontera que esperan las demás suites (ST24001, ST24075–82, EG24069–7x), las credenciales están hasheadas y la re-ejecución es idempotente. 

1. RESTAURAR(): recrear el esquema con schema_v2.sql y ejecutar seed_data_v2.py en una base desechable; registrar conteos iniciales. 

127 

2. PREPARAR(): para cada fila de la matriz, abrir una transacción y ejecutar la sentencia SQL indicada sobre datos sembrados (verificación) (INSERT/UPDATE/DELETE) con el rol app_user salvo que la fila indique otro rol. 

3. Ejecutar la sentencia y capturar el resultado: fila afectada, excepción de PostgreSQL (código SQLSTATE) o denegación por permisos. 

4. Afirmar el resultado esperado de la fila: aceptación con el estado resultante, o rechazo con la restricción indicada; verificar además los invariantes nombrados (índices únicos parciales, triggers, grants). Verificar además los invariantes de datos sembrados (verificación) descritos en la ficha. 

5. ROLLBACK de la transacción de la fila; al final de la suite confirmar que los conteos de las tablas coinciden con los iniciales (la suite no deja residuo). 

**Bloque C.** Matriz de datasets 

|**Datas**<br>**et**|**Referen**<br>**cia / caso**|**Entrada /**<br>**ajuste**|**Res**<br>**ulta**<br>**do**|**Restricción**<br>**verificada**|**Notas**|
|---|---|---|---|---|---|
|**DS-1**<br>**7.1**|existen<br>los<br>5<br>titulares<br>de las<br>cuentas<br>del IdP<br>de<br>pruebas.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|
|**DS-1**<br>**7.2**|titulares<br>determin<br>istas de<br>frontera<br>(RN-11,<br>stubs,<br>emisión)<br>.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|
|**DS-1**<br>**7.4**|las dos<br>franjas<br>fijas del<br>día +2:<br>LLENA<br>(1/1) y<br>CON_C<br>UPO<br>(5/2).|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|
|**DS-1**<br>**7.5**|las<br>franjas<br>fijas<br>tienen<br>exactam<br>ente 3<br>citas<br>CONFIR|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|



128 

||MADA.|||||
|---|---|---|---|---|---|
|**DS-1**<br>**7.7**|clientes<br>de<br>servicio<br>del<br>acuerdo<br>con su<br>flag<br>activo.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|
|**DS-1**<br>**7.8**|ST24079<br>con foto<br>CARGA<br>DA sin<br>confirma<br>r;<br>ST24080<br>CONFIR<br>MADA.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|
|**DS-1**<br>**7.9**|la<br>volumetr<br>ía<br>sembrad<br>a<br>coincide<br>con la<br>tabla del<br>documen<br>to 3.3.|SELECT de<br>verificación|pres<br>ente<br>y<br>conf<br>orm<br>e|ver<br>test_st17_seed_fr<br>ontera.py|tests/unit/<br>test_st17_seed_frontera.py|



## **3.6.3 Protocolos de Pruebas No Funcionales, Infraestructura y Seguridad (PNF-XX)** 

PNF-01: Concurrencia y rendimiento 

**Objetivo:** Medir el comportamiento del sistema bajo carga concurrente sobre los volúmenes sembrados (sección 3.3.4) con tres nodos de aplicación. 

RNF / EF / RESTR: RNF-01 (disponibilidad), RNF-03 (rendimiento y concurrencia), RNF-05 (sesión compartida), RESTR-05, RESTR-11, RESTR-17. 

**Precondiciones:** Seed completo (SEMILLA=20261128); tokens de estudiante_load_01..40 en tokens.json; franjas fijas LLENA (FRANJA_LLENA_ID=67, cupo 1/1) y CON_CUPO (FRANJA_CON_CUPO_ID=68, cupo 5). 

Procedimiento: 

1. Sembrar la carga base (sección 3.3.4) y generar tokens de estudiante_load_01..40; arrancar los tres nodos y el balanceador. 

2. Ejecutar k6 con 30 usuarios virtuales durante 5 minutos: 80 % lecturas (expediente, carné, citas) y 20 % escrituras (contacto, solicitud de cita), repartidos por least_conn. 3. Medir percentiles p50/p95/p99 por nodo; criterio: p95 ≤ 10 s en lecturas (RNF-01) y verificar que ninguna sesión se pierde al cambiar de nodo (mismo sid). 4. Escenario de contención: lanzar 20 peticiones concurrentes de reserva de cita sobre la franja CON_CUPO (cupo 5, 2 ocupados → 3 lugares) y 5 sobre la franja LLENA (cupo 1/1 ya lleno). En 

129 

CON_CUPO exactamente 3 deben confirmarse (CONFIRMADA) y las 17 restantes responder 409 ERR_CUPO_AGOTADO; en LLENA las 5 responden 409. Ninguna respuesta 500 y ningún cupo excedido.5. Consultar cupos_ocupados en BD y confirmar que nunca supera cupo_max. 

Umbral de aceptación: ≥ 95 % de las lecturas responden en ≤ 2 s; 0 % de pérdida de escrituras confirmadas; 0 respuestas 500 en todo el escenario; ninguna sesión se pierde al cambiar de nodo; en la contención, cupos_ocupados nunca supera cupo_max. 

**Evidencia:** Reporte k6 con percentiles p50/p95/p99, contadores por nodo y bitácora de auditoría sin inconsistencias. 

### PNF-02: Tolerancia a fallos y sesión compartida 

**Objetivo:** Verificar que la caída de un componente no pierde sesiones ni deja el sistema en estado inconsistente. 

RNF / EF / RESTR: RNF-01 (disponibilidad), RNF-05 (sesión compartida), EF-03 (base de datos), EF-04 (API institucional), EF-10 (fotos), EF-11 (almacén de sesiones), RESTR-05, RESTR-12. 

**Precondiciones:** Sesiones activas en los tres nodos; carga moderada en curso. 

Procedimiento: 

1. Con carga moderada en curso y sesiones activas en los tres nodos, detener un nodo con systemctl stop y comprobar que least_conn redistribuye el tráfico sin perder sesiones. 2. Caída forzada de PostgreSQL: kill -9 del proceso postmaster (o corte de red con iptables DROP hacia el puerto 5432); no usar apagado controlado. Verificar que las operaciones que la requieren responden 503 ERR_BD_NO_DISPONIBLE y ninguna escritura queda confirmada a medias. 

3. Repetir con Redis caído (forzado): las acciones protegidas responden 503 ERR_SESIONES_NO_DISPONIBLE (falla cerrada). 

4. Escenario del Balanceador: verificar que con un nodo detenido least_conn no le envía tráfico nuevo y que un nodo que no responde es marcado como fallido en ≤ 30 s (comportamiento (d) citado en 3.2.4).5. Restaurar cada componente y medir el tiempo de recuperación (≤ 5 min, RNF-02) y la consistencia de bitácora; durante la caída ninguna operación protegida responde éxito. 

Umbral de aceptación: Las sesiones sobreviven a la caída de un nodo; 0 trámites completados con datos no verificados; 0 escrituras confirmadas durante la caída de la BD; recuperación documentada con timestamps. 

**Evidencia:** Logs de cada nodo, respuestas 503 del catálogo y timestamps de recuperación. 

### PNF-03: Conmutación Internet / Intranet 

**Objetivo:** Demostrar que el mismo código opera en ambos modos cambiando solo configuración. 

RNF / EF / RESTR: RNF-06 (operación sin internet), RNF-09 (configurabilidad), RESTR-04, RESTR-11 (Nginx least_conn), RESTR-13, RESTR-15. 

**Precondiciones:** Dos entornos de despliegue con su propio .env y certificados. 

Procedimiento: 

1. Desplegar el mismo build con APP_ENV_MODE=INTERNET y .env de internet; ejecutar humo: login, expediente, emisión simulada y verificación de carné. 2. Cambiar a INTRANET (APP_ENV_MODE=INTRANET) editando solo .env y certificados (sin tocar código); repetir el humo completo. 3. Volver a INTERNET y repetir; comparar resultados entre modos. 

4. Confirmar que no hay peticiones a dominios públicos en modo intranet (revisión de logs y RESTR-04). 

130 

**Umbral de aceptación:** Operación correcta en ambos modos sin modificar el código; los certificados y rutas de cada modo se respetan. 

**Evidencia:** Diff de configuración, certificados usados y resultados de humo en cada modo. 

### PNF-04: Instalabilidad idempotente 

**Objetivo:** Verificar que install.sh deja el sistema operativo en un servidor limpio y que reejecutarlo no tiene efectos secundarios. 

RNF / EF / RESTR: RNF-02 (recuperación del Balanceador), RNF-08 (instalabilidad), RESTR-02 (mínimo privilegio), RESTR-07, RESTR-16. 

Precondiciones: Cuatro servidores limpios (tres nodos de aplicación + balanceador) con SO soportado, Python 3.12, PostgreSQL 16 y Redis 7 instalados; .env completo; ADMIN_DATABASE_URL disponible solo para el primer nodo. El despliegue final es físico con systemd (Docker Compose solo reproduce la PoC, RESTR-16). 

Procedimiento: 

1. En el primer nodo ejecutar install.sh --primer-nodo; medir tiempo y pasos manuales. 2. Ejecutar install.sh --nodo en los otros dos nodos y --balanceador en el frontal; medir cada uno. 3. Verificar permisos: .env con modo 600 y propietario correcto; app_user sin privilegios de DDL. 4. Reejecutar install.sh completo en todos los nodos y comprobar idempotencia (sin cambios de estado ni errores). 

5. Reiniciar el frontal y medir la recuperación del servicio (RNF-02 ≤ 5 min). 

Umbral de aceptación: ≤ 30 minutos totales y ≤ 5 pasos manuales por servidor; la segunda ejecución no cambia el estado ni falla; .env queda en 600 con su propietario; el servicio se recupera ≤ 5 min tras reiniciar el frontal. 

**Evidencia:** Tiempos por paso, salidas del script y verificación de permisos de app_user. 

### PNF-05: Resiliencia offline y purga local PWA 

**Objetivo:** Verificar el comportamiento de la PWA sin conexión: shell en caché, cero escrituras diferidas y purga completa al cerrar sesión. 

RNF / EF / RESTR: RNF-07 (PWA instalable), RNF-10 (manejo de errores), EF-06 (sesión expirada), EF-07 (CDN no disponible), RESTR-06, RESTR-09. 

**Precondiciones:** PWA instalada por HTTPS con caché poblada; sesión activa. 

Procedimiento: 

1. Instalar la PWA por HTTPS con caché poblada y sesión activa. 

2. Activar modo avión y recorrer las vistas: el shell de la app carga desde la caché del service worker; las vistas muestran el estado sin conexión sin datos personales (S-07). 

3. Intentar una escritura (contacto, cita): debe rechazarse con mensaje claro, sin encolarse. 

4. Cerrar sesión y purgar: inspeccionar localStorage, IndexedDB, Cache Storage y cookies; no debe quedar ningún dato personal ni token. 

5. Reconectar y verificar que la sesión se renueva sin estado residual. 

**Umbral de aceptación:** El shell carga; ninguna operación de datos funciona offline; tras el cierre no queda ningún dato personal en el dispositivo. 

**Evidencia:** Capturas del modo avión, inspección de almacenamiento del navegador y log de purga. 

PNF-06: Seguridad, control de acceso y revocación distribuida 

**Objetivo:** Verificar autenticación, autorización, cifrado y revocación efectiva entre nodos. 

131 

RNF / EF / RESTR: RNF-04 (comunicación y acceso), RNF-05 (sesión compartida), RNF-10 (manejo de errores), RNF-11 (control de acceso), EF-06, EF-11, RESTR-05, RESTR-11, RESTR-15; OWASP ASVS 5.0.0 y OWASP Top 10:2025 [2] y ASVS 5.0.0 [17]. 

**Precondiciones:** Sesiones activas en distintos nodos; usuarios de cada rol. 

Procedimiento: 

1. Con sesiones activas en distintos nodos, revocar una sesión en un nodo y comprobar el rechazo inmediato en los otros (≤ 1 petición posterior). 2. Probar acceso cruzado de rol (Usuario→recurso ajeno → 403) y credencial de servicio inválida/revocada → 401 ERR_CREDENCIAL_SERVICIO_INVALIDA. 3. Verificar transporte: HTTP sin cifrar debe redirigir (301) a HTTPS; comprobar cabeceras de seguridad (Strict-Transport-Security, X-Content-Type-Options, X-Frame-Options, Content-SecurityPolicy) y que CORS solo admite orígenes permitidos. 4. Fuerza bruta: ejecutar 6 intentos fallidos consecutivos de login desde la misma IP; el intento 6 debe responder 429 ERR_DEMASIADAS_PETICIONES (RATE_LOGIN_POR_MIN=5). 

5. Escaneo de secretos en salidas y logs: cero credenciales ni tokens expuestos. 

Umbral de aceptación: La revocación surte efecto en ≤ 1 petición posterior en cualquier nodo; 100 % de los accesos sin rol rechazados; HTTP redirige a HTTPS y las cabeceras de seguridad están presentes; CORS rechaza orígenes no permitidos; 429 a partir del 6.º intento de login por IP; cero secretos en salidas. 

**Evidencia:** Matriz de intentos de acceso, logs de revocación y escaneo de secretos en salidas. 

## **3.7 MATRIZ DE TRAZABILIDAD DE DISEÑO Y PRUEBAS** 

## **3.7.1 Tabla D: Cobertura Funcional y de Datos** 

|**RF**|**Criterio de**<br>**aceptación**|**CU**|**Tabla(s) BD**|**Endpoint**<br>**(INT)**|**Suite**<br>**y**<br>**datasets**|
|---|---|---|---|---|---|
|**RF-01**|CA-01.1|CU-06|cuentas|INT-04,<br>INT-09|ST-01<br>(DS-01.1–<br>DS-01.15)|
|**RF-02**|CA-02.1|CU-03|titulares|INT-10,<br>INT-06,<br>INT-07|ST-02<br>(DS-02.1–<br>DS-02.32)|
|**RF-03**|CA-03.1–<br>CA-03.2|CU-03|titulares,<br>datos_academicos|INT-10,<br>INT-06|ST-02,<br>ST-12<br>(DS-03.1–<br>DS-03.17)|
|**RF-04**|CA-04.1|CU-01|fotografias|INT-11|ST-04<br>(DS-04.1–<br>DS-04.15)|
|**RF-05**|CA-05.1–<br>CA-05.3|CU-01|fotografias,<br>fotografia_archivo<br>s|INT-11,<br>INT-01|ST-04<br>(DS-04.1–<br>DS-04.22)|
|**RF-06**|CA-06.1|CU-12|franjas_atencion,<br>citas_foto|INT-16|ST-05<br>(DS-05.1–<br>DS-05.11)|
|**RF-07**|CA-07.1|CU-02|132<br>carnes|INT-12|ST-06|



||||||(DS-06.1–<br>DS-06.24)|
|---|---|---|---|---|---|
|**RF-08**|CA-08.1|CU-02|carnes, fotografias|INT-01,<br>INT-02,<br>INT-12|ST-06<br>(DS-06.1–<br>DS-06.24)|
|**RF-09**|CA-09.1|CU-02|carnes|INT-12|ST-06<br>(DS-06.1–<br>DS-06.24)|
|**RF-10**|CA-10.1|CU-10|— (externo)|INT-03|ST-08<br>(DS-08.1–<br>DS-08.19)|
|**RF-11**|CA-11.1|CU-07|— (configuración)|INT-15|ST-10<br>(DS-10.1–<br>DS-10.10)|
|**RF-12**|CA-12.1|CU-14|carnes|INT-08|ST-09<br>(DS-09.1–<br>DS-09.20)|
|**RF-13**|N/A<br>(transversal:<br>aplica a todos<br>los CU)|CU-02,<br>CU-05,<br>CU-07,<br>CU-08,<br>CU-09,<br>CU-10|bitacora_auditoria|INT-17|ST-16<br>(DS-16.1–<br>DS-16.17)|
|**RF-14**|CA-14.1|CU-04|cuentas, titulares|INT-14,<br>INT-09|ST-03<br>(DS-03.1–<br>DS-03.17)|
|**RF-15**|CA-15.1|CU-13|titulares|INT-14|ST-03<br>(DS-03.1–<br>DS-03.17)|
|**RF-16**|CA-16.1|CU-11|datos_academicos|INT-05|ST-08<br>(DS-08.1–<br>DS-08.19),<br>ST-12|
|**RF-17**|CA-17.1–<br>CA-17.2|CU-05|cartas_egresado|INT-13|ST-07<br>(DS-07.1–<br>DS-07.20)|
|**RF-18**|CA-18.1|CU-03|cuentas, titulares|INT-06|ST-02,<br>ST-16|
|**RF-19**|CA-19.1|CU-03|titulares (códigos<br>de catálogo)|INT-07|ST-02|
|**RF-20**|CA-20.1|CU-14|carnes|INT-08|ST-09<br>(DS-09.1–<br>DS-09.20)|



133 

## **3.7.2 Tabla E: Cobertura de Reglas, Fallos, Seguridad y RNF** 

|**ID (RN/EF/RNF/RESTR)**|**Mecanismo de diseño en**<br>**Etapa 2**|**Verificación (DS / PNF)**|
|---|---|---|
|**RN-01 (estado inicial Activo)**|DEFAULT 'ACTIVO' +<br>CHECK de estado en titulares|DS-11.1–DS-11.14, ST-11|
|**RN-02 (calidad académica)**|CHECK<br>calidad<br>IN<br>(ESTUDIANTE,EGRESADO,<br>GRADUADO)<br>en<br>datos_academicos; la transición<br>la realiza solo el flujo<br>autorizado (INT-05 es solo<br>lectura, RN-20)|DS-12.1–DS-12.14, ST-12|
|**RN-03/RN-04**<br>**(carta**<br>**y**<br>**adscripción)**|ck_titular_tipo_carta<br>+<br>ck_titular_adscripcion;<br>cuota_mensual<br>en<br>datos_academicos (consultada<br>por Colecturía, INT-01)|DS-11.1–DS-11.14,<br>ST-11;<br>DS-12.1–DS-12.14, ST-12|
|**RN-05**<br>**(confirmación**<br>**presencial)**|Cita previa (citas_foto) +<br>confirmación/toma<br>solo<br>presencial por Encargado; foto<br>CARGADA→CONFIRMADA|DS-13.1–DS-13.18,<br>ST-13;<br>DS-14.1–DS-14.16, ST-14|
|**RN-06/RN-22 (montos del**<br>**derecho)**|Aranceles en configuración<br>($0.00 primera emisión,<br>$3.00/$5.00 renovación) +<br>CHECK monto_derecho>=0|DS-15.1–DS-15.20,<br>ST-15;<br>DS-06.1–DS-06.24, ST-06|
|**RN-07 (matrícula uniforme**<br>**$10.00)**|cuota_mensual<br>en<br>datos_academicos; matrícula<br>validada en el flujo de emisión<br>(INT-01)|DS-12.1–DS-12.14,<br>ST-12;<br>DS-06.1–DS-06.24, ST-06|
|**RN-08 (solvencia triple)**|INT-01 (Colecturía) + INT-02<br>(Biblioteca) consultados antes<br>de emitir/renovar carné o carta;<br>bloqueo sin solvencia|DS-06.1–DS-06.24,<br>ST-06;<br>DS-07.1–DS-07.20, ST-07|
|**RN-09 (foto en renovación)**|En renovación, cargar/sustituir<br>foto exige solvencia del derecho<br>de carné (INT-01); primera<br>emisión<br>sin<br>restricción<br>financiera|DS-04.1–DS-04.22,<br>ST-04;<br>DS-06.1–DS-06.24, ST-06|
|**RN-10 (no eliminar foto**<br>**vinculada)**|FK<br>RESTRICT<br>en<br>carnes.fotografia_id bloquea<br>borrar la foto de un carné<br>emitido; app_user no recibe<br>DELETE<br>en<br>tablas<br>dependientes|DS-14.1–DS-14.16, ST-14|
|**RN-11 (requisitos para carné)**|Emisión solo con titular<br>ACTIVO + datos completos +<br>fotografía CONFIRMADA,|DS-06.1–DS-06.24, ST-06|



134 

#### verificado en INT-12 

|**RN-12 (QR e impresión)**|Carné digital con QR de datos<br>del titular + vista de impresión<br>en el cliente PWA|ST-06; ST-06|
|---|---|---|
|**RN-13 (solo Encargado**<br>**modifica parámetros)**|RBAC: INT-15 e INT-17<br>exigen<br>rol<br>ADMINISTRADOR;<br>el<br>Encargado recibe 403|DS-01.1–DS-01.15,<br>ST-01;<br>DS-10.1–DS-10.10, ST-10|
|**RN-14 (formato/tamaño foto)**|Validación JPG/PNG y tamaño<br>≤ FOTO_MAX_MB=5 MB<br>(S-10) en API y cliente; DDL<br>conserva tope físico 20 MiB|DS-04.1–DS-04.22, ST-04|
|**RN-15 (cupo de franja)**|cupos_ocupados<=cupo_max<br>+ uq_franja + índice único de<br>cita CONFIRMADA por titular|DS-13.1–DS-13.18,<br>ST-13;<br>PNF-01|
|**RN-16 (carné sin vigencia)**|INT-08 reporta sin vigencia<br>cuando el carné está vencido o<br>el titular INACTIVO|DS-09.1–DS-09.20, ST-09|
|**RN-17/RN-18 (CUM y carta**<br>**de egresado)**|CUM NUMERIC(3,1) [0,10];<br>carta<br>exige<br>calidad=EGRESADO + carrera<br>finalizada + CUM≥7.0 +<br>solvencias|DS-12.1–DS-12.14,<br>ST-12;<br>DS-07.1–DS-07.20, ST-07|
|**RN-19 (contacto editable)**|PATCH limitado a campos de<br>contacto del propio titular; resto<br>de campos bloqueados|DS-03.1–DS-03.17, ST-03|
|**RN-20 (API académica solo**<br>**lectura)**|INT-05 expone únicamente<br>GET; no existen endpoints de<br>escritura<br>sobre<br>datos_academicos|DS-08.1–DS-08.19, ST-08|
|**RN-21 (credenciales de**<br>**servicio)**|clientes_servicio.credencial_ha<br>sh con Argon2id + flag activo;<br>middleware valida hash (nunca<br>texto plano)|DS-16.1–DS-16.17,<br>ST-16;<br>PNF-06|
|**RN-23 (vigencia comunicada**<br>**a Biblioteca)**|INT-08 informa vigencia,<br>estado y tipo de titular;<br>Biblioteca aplica sus políticas|DS-09.1–DS-09.20, ST-09|
|**RN-24 (catálogos externos)**|facultad/escuela/<br>carrera_codigo<br>validados<br>contra INT-07; no se duplica<br>catálogo local|DS-02.1–DS-02.32, ST-02|
|**RN-25 (pertenencia del**<br>**expediente, nueva)**|titular_id se resuelve del claim<br>sub del token en todos los<br>endpoints de expediente; nunca<br>de la ruta ni del cuerpo|DS-03.1–DS-03.17,<br>ST-03;<br>PNF-06|



135 

|**EF-01 (caída de un nodo de**<br>**aplicación)**|least_conn desvia tráfico a<br>nodos<br>activos;<br>sesiones<br>vigentes sobreviven en Redis<br>central|PNF-01, PNF-02 (a)|
|---|---|---|
|**EF-02 (caída del frontal**<br>**único)**|Reinicio de Nginx con<br>recuperación ≤5 min (RNF-02);<br>sin HA automática, riesgo<br>aceptado (S-08)|PNF-04|
|**EF-03 (base de datos no**<br>**disponible)**|503<br>ERR_BD_NO_DISPONIBLE;<br>ninguna escritura se confirma<br>sin persistencia|PNF-02 (b)|
|**EF-04 (API institucional sin**<br>**respuesta)**|Timeout + reintentos con<br>backoff (S-09); no se presume<br>solvencia; evento ERROR en<br>bitácora|PNF-02, ST-06|
|**EF-05 (IdP no disponible)**|No se crean sesiones nuevas ni<br>altas; rollback de operaciones<br>dependientes del IdP|PNF-02, ST-02|
|**EF-06 (sesión expirada o**<br>**credencial inválida)**|401<br>ERR_TOKEN_EXPIRADO/E<br>RR_TOKEN_INVALIDO +<br>purga local PWA; 401<br>ERR_CREDENCIAL_SERVI<br>CIO_INVALIDA en credencial<br>de servicio inválida/revocada|DS-01.1–DS-01.15,<br>ST-01;<br>PNF-05, PNF-06|
|**EF-07 (CDN no disponible)**|Recursos<br>esenciales<br>empaquetados<br>localmente<br>(Bootstrap 5 local, shell PWA<br>en caché)|PNF-05; RESTR-08|
|**EF-08**<br>**(configuración**<br>**inválida)**|503<br>ERR_CONFIGURACION_IN<br>VALIDA; se conserva la última<br>configuración válida|ST-10; PNF-06|
|**EF-09**<br>**(instalación**<br>**interrumpida)**|install.sh idempotente: la<br>reejecución completa pasos<br>pendientes sin destruir datos|PNF-04|
|**EF-10 (repositorio de fotos no**<br>**disponible)**|503<br>ERR_FOTOS_NO_DISPONIB<br>LE;<br>sin<br>confirmar<br>carga/sustitución/borrado/emisi<br>ón; estado previo intacto|PNF-02, ST-04|
|**EF-11 (almacén de sesiones**<br>**Redis no disponible)**|503<br>ERR_SESIONES_NO_DISPO<br>NIBLE; falla cerrada: ninguna<br>acción protegida sin validar<br>sesión|PNF-02 (c), PNF-06|



136 

|**EF-12**<br>**(Catálogos**<br>**disponible)**|**no**|503<br>ERR_CATALOGOS_NO_DIS<br>PONIBLE; no se registra<br>adscripción sin verificar contra<br>el catálogo|PNF-02, ST-02|
|---|---|---|---|
|**EF-13 (datos académi**<br>**incompletos)**|**cos**|422<br>ERR_DATOS_ACADEMICO<br>S_INCOMPLETOS; bloquea la<br>carta de egresado|DS-12.1–DS-12.14,<br>ST-12;<br>DS-07.1–DS-07.20, ST-07|
|**RNF-01 (disponibilidad**<br>**nodos)**|**de**|Balanceador + 3 nodos físicos<br>independientes + Redis central;<br>conmutación ≤10 s|PNF-01, PNF-02 (a)|
|**RNF-02 (recuperación**<br>**Balanceador)**|**del**|Reinicio<br>de<br>Nginx<br>documentado con recuperación<br>≤5 min; verificado en<br>instalación limpia|PNF-04; S-08|
|**RNF-03 (rendimiento**<br>**concurrencia)**|**y**|Prueba de carga k6: 30 usuarios<br>simultáneos 5 min; objetivo<br>≥95% lecturas ≤2 s y 0%<br>pérdida de escrituras|PNF-01; RESTR-17|
|**RNF-04 (comunicación**<br>**acceso)**|**y**|HTTPS obligatorio en todos los<br>endpoints; rechazo 401/403 del<br>100% de peticiones sin<br>credencial válida|PNF-06, PNF-03|
|**RNF-05 (sesión compartid**|**a)**|sid estable + jti vigente en Redis<br>central; peticiones consecutivas<br>a los 3 nodos sin<br>reautenticación ni afinidad|PNF-02<br>(c),<br>PNF-06;<br>RESTR-05|
|**RNF-06 (operación**<br>**internet)**|**sin**|Modo intranet completo: IdP<br>local, sin CDN públicos ni<br>servicios de internet|PNF-03, PNF-05; RESTR-04,<br>RESTR-13|
|**RNF-07 (PWA instalable)**||Manifiesto + Service Worker<br>(vite-plugin-pwa); shell y datos<br>de lectura en caché sin red|PNF-05;<br>RESTR-06,<br>RESTR-09|
|**RNF-08 (instalabilidad)**||install.sh + systemd + venv por<br>nodo; ≤30 min, ≤5 pasos<br>manuales,<br>reejecución<br>idempotente|PNF-04; RESTR-07|
|**RNF-09 (configurabilidad)**||Diferencias internet/intranet<br>solo en .env (los overrides de<br>compose aplican únicamente a<br>la PoC con Docker); un solo<br>build y código|PNF-03; RESTR-13|
|**RNF-10 (manejo de errore**|**s)**|Formato de error único<br>{error_code, mensaje, detalle,<br>request_id,<br>fecha};<br>0%<br>operaciones<br>fallidas|PNF-06; revisión §3.2.5.4|



137 

||confirmadas como exitosas;<br>bitácora sin secretos||
|---|---|---|
|**RNF-11 (control de acceso a**<br>**expedientes)**|RBAC + RN-25 + credenciales<br>de servicio con hash; 100% de<br>accesos ajenos rechazados|PNF-06; ST-01, ST-16|
|**RESTR-01 (topología)**|1 Balanceador Nginx + 3<br>nodos de aplicación en<br>máquinas<br>físicamente<br>independientes (systemd +<br>venv)|Figura 5, Figura 6; PNF-01,<br>PNF-04|
|**RESTR-02 (BD centralizada)**|PostgreSQL 16 única y<br>autohospedada; app_user con<br>mínimo privilegio|ST-11..17; PNF-02 (b)|
|**RESTR-03**<br>**(APIs**<br>**programadas a mano)**|Routers FastAPI propios; sin<br>generadores de endpoints|§3.4.1; backend/app/api/v1|
|**RESTR-04 (intranet sin CDN**<br>**ni identidad internet)**|Modo intranet por .env:<br>estáticos<br>locales,<br>IdP<br>institucional local|PNF-03, PNF-05|
|**RESTR-05**<br>**(sesiones**<br>**centralizadas sin afinidad)**|Redis único para sesiones;<br>balanceador sin sticky sessions|PNF-02 (c), PNF-06|
|**RESTR-06 (PWA instalable)**|Manifiesto web + Service<br>Worker con vite-plugin-pwa|PNF-05; §3.5.4|
|**RESTR-07**<br>**(instalación**<br>**automatizada)**|install.sh propio por nodo con<br>systemd y venv|PNF-04|
|**RESTR-08 (stack frontend**<br>**local)**|React 18 + Vite + Bootstrap 5<br>empaquetado localmente, sin<br>CDN en ejecución|§3.5.4; PNF-05|
|**RESTR-09 (Workbox y base**<br>**configurable)**|vite-plugin-pwa + Workbox; el<br>cliente se compila una vez y la<br>URL de estáticos se resuelve en<br>ejecución desde config.json<br>(VITE_CDN_BASE_URL es<br>solo el valor por defecto de<br>compilación)|PNF-05; .env|
|**RESTR-10 (stack backend)**|Python 3.12 + FastAPI +<br>Uvicorn (ASGI)|§3.4.1; install.sh|
|**RESTR-11**<br>**(Nginx**<br>**least_conn)**|Nginx como Balanceador<br>HTTPS y balanceador con<br>estrategia least_conn hacia los 3<br>nodos|Figura 5; PNF-01, PNF-03|
|**RESTR-12 (Redis 7 +**<br>**PostgreSQL 16)**|Sesiones en Redis 7;<br>persistencia en PostgreSQL 16<br>con SQLAlchemy y Alembic|PNF-02; ST-11..17|
|**RESTR-13 (integración por**|INT-01..INT-08 configurables<br>por variables de entorno en|PNF-03; §3.2.5|



138 

|**entorno)**|ambos mo|dos||
|---|---|---|---|
|**RESTR-14 (OpenAPI y**<br>**timeouts)**|Integracio<br>con Ope<br>adjunto<br>definidos|nes documentadas<br>nAPI (openapi.yaml<br>[18]) + timeouts<br>por INT|§3.4.1.3; anexo de artefactos|
|**RESTR-15 (HTTPS siempre)**|TLS obli<br>en inte<br>(mkcert/s|gatorio; Let's Encrypt<br>rnet, CA interna<br>tep-ca) en intranet|PNF-03, PNF-06|
|**RESTR-16 (Docker solo PoC)**|Docker<br>reproduci<br>final usa<br>systemd|Compose<br>para<br>r la PoC; el despliegue<br>nodos físicos con|§3.2.4; PNF-04|
|**RESTR-17 (k6 para carga)**|k6 con no<br>nodo para|des.js reporta hits por<br>validar el balanceo|PNF-01; §3.6.1.2|
|**RESTR-18**<br>**(separación**<br>**institucional)**|El sistem<br>oficiales<br>directos|a no duplica catálogos<br>ni procesa cobros|INT-07; §3.4.1.2|



139 

## **4. GLOSARIO** 

## **4.1 Términos técnicos** 

**Adaptador Externo:** Componente de la API encargado de consumir las interfaces externas del sistema. 

**Almacén de Sesiones** : Servicio centralizado que almacena las sesiones de los usuarios y controla la revocación de tokens. En el proyecto se utiliza Redis. 

**Balanceador** : Componente que distribuye las solicitudes entre los Nodos de Aplicación y realiza la terminación TLS. 

**Contenedor (C4)** : Aplicación o almacén de datos que puede desplegarse de manera independiente. No equivale necesariamente a un contenedor Docker. 

**Dataset (DS)** : Conjunto de datos de entrada y resultados esperados utilizado en la ejecución de una suite de pruebas. 

**Data-Driven Testing (DDT)** : Enfoque de pruebas que separa el guion de ejecución de los datos utilizados para comprobar el comportamiento del sistema. 

**Endpoint** : Ruta específica de una API mediante la cual se accede a un recurso o funcionalidad. 

**Hash** : Resultado de una función criptográfica unidireccional utilizado, entre otras aplicaciones, para verificar credenciales sin almacenar su valor original. 

**Idempotencia** : Propiedad de una operación que, al ejecutarse repetidamente bajo las mismas condiciones, conserva el mismo efecto esperado. 

**Intranet** : Red privada en la que el sistema puede operar sin depender del acceso a Internet. 

**Modelo C4** : Modelo de representación arquitectónica que describe un sistema mediante diferentes niveles de abstracción: contexto, contenedores, componentes y código. 

**Nodo de Aplicación** : Instancia ejecutable de la API Backend alojada en un servidor. 

**Poblado masivo sintético (Data Seeding):** Generación e inserción de datos artificiales para preparar el estado inicial de la base de datos destinado a las pruebas. 

**Punto único de falla (SPOF)** : Componente cuya indisponibilidad puede interrumpir el funcionamiento total o parcial del sistema debido a la ausencia de redundancia. 

**Rate Limiting** : Mecanismo que limita la cantidad de solicitudes que un cliente puede realizar durante un intervalo determinado. 

**Service Worker** : Componente de una aplicación web que opera en segundo plano y gestiona funciones como el almacenamiento en caché y el comportamiento sin conexión. 

**Servicios de Dominio** : Capa de la API en la que se implementan las reglas de negocio del sistema. 

**Stub** : Componente de prueba que simula respuestas de una dependencia externa bajo condiciones controladas. 

**Suite funcional (ST)** : Conjunto organizado de pruebas destinadas a verificar una funcionalidad mediante un guion de ejecución y diferentes datasets. 

**Wireframe** : Representación de baja fidelidad que muestra la estructura, distribución y componentes de una interfaz de usuario. 

140 

**Titular:** Persona registrada en el sistema (estudiante, docente o empleado) con su expediente institucional. 

**Carné:** Documento digital universitario con QR y versión de impresión; a lo sumo uno vigente por titular. 

**Expediente:** Conjunto de datos personales e institucionales de un titular; cada usuario solo accede al propio (RN-25). 

**Calidad académica:** Condición del estudiante: Estudiante, Egresado o Graduado (RN-02). 

**Cache Storage:** Almacén del Service Worker para la shell y recursos de la PWA; nunca contiene tokens. 

**IndexedDB: Base de datos del navegador; en este diseño la PWA no la usa para datos personales ni para cola de escrituras (3.5.4).** 

**JWKS:** JSON Web Key Set: conjunto de claves públicas del IdP para verificar la firma de los JWT. 

**sid:** Identificador estable de sesión emitido por el backend; agrupa los jti vigentes en Redis. 

**jti:** JWT ID: identificador único de cada token; se valida contra el almacén de sesiones. 

**least_conn:** Estrategia del balanceador Nginx que envía cada petición al nodo con menos conexiones activas. 

## **4.2 Siglas y abreviaturas** 

**ASVS:** Application Security Verification Standard — Estándar de Verificación de Seguridad de Aplicaciones. 

**CDN:** Content Delivery Network — Red de Distribución de Contenidos. 

**CORS:** Cross-Origin Resource Sharing — Intercambio de Recursos entre Orígenes. 

**CSRF:** Cross-Site Request Forgery — Falsificación de Solicitudes entre Sitios. 

**CUM:** Coeficiente de Unidades de Mérito. 

**DS:** Dataset o conjunto de datos de prueba. 

**E2E:** End-to-End — Pruebas de extremo a extremo. 

**FK:** Foreign Key — Llave Foránea. 

**IdP:** Identity Provider — Proveedor de Identidad. 

**INT:** Interfaz Externa. 

**JSON:** JavaScript Object Notation — Formato de intercambio de datos. 

**JWT:** JSON Web Token — Formato de token utilizado para transmitir declaraciones de identidad y autorización. 

**OIDC:** OpenID Connect — Protocolo de autenticación basado en OAuth 2.0. 

**ORM:** Object-Relational Mapping — Mapeo Objeto-Relacional. 

**OWASP:** Open Worldwide Application Security Project. 

**PK:** Primary Key — Llave Primaria. 

**PNF:** Protocolo de Pruebas No Funcionales. 

141 

**PWA:** Progressive Web App — Aplicación Web Progresiva. **RBAC:** Role-Based Access Control — Control de Acceso Basado en Roles. **REST:** Representational State Transfer — Transferencia de Estado Representacional. **RESTR:** Restricción de diseño o tecnológica. **ST:** Suite de Pruebas. **TLS:** Transport Layer Security — Seguridad de la Capa de Transporte. **TTL:** Time to Live — Tiempo de vida de un recurso o token. **UML:** Unified Modeling Language — Lenguaje Unificado de Modelado. **VPN:** Virtual Private Network — Red Privada Virtual. **XSS:** Cross-Site Scripting — Inyección de scripts entre sitios. **RF:** Requisito Funcional (Etapa 1). **CU:** Caso de Uso (Etapa 1). 

**FA:** Flujo Alternativo de un caso de uso. 

**EX:** Excepción de un caso de uso. **CA:** Criterio de Aceptación (Etapa 1). **RN:** Regla de Negocio (Etapa 1). **RNF:** Requisito No Funcional (Etapa 1). **EF:** Escenario de Fallo (Etapa 1). 

142 

## **5. REFERENCIAS** 

[1] ISO/IEC/IEEE 29119-3:2021, _Software and systems engineering—Software testing—Part 3: Test documentation_ , ISO/IEC/IEEE, 2021. 

[2] OWASP Foundation, _OWASP Top 10:2025 [2] y ASVS 5.0.0 [17]_ , 2025. [En línea]. Disponible: https://owasp.org/www-project-top-ten/ 

[3] IEEE Standards Association, IEEE Standard for Software Design Descriptions (IEEE Std 10162009), IEEE, 2009. 

[4] S. Brown, _Software Architecture for Developers: Technical guidance for sustainable, scalable, and modern architectures_ (modelo C4), Leanpub, 2021. 

[5] OpenID Foundation, _OpenID Connect Core 1.0_ , 2014. [En línea]. Disponible: https://openid.net/specs/openid-connect-core-1_0.html 

[6] FastAPI, _FastAPI documentation_ , versión del proyecto, 2026. [En línea]. Disponible: https://fastapi.tiangolo.com 

[7] Meta Open Source, _React documentation_ , versión 18, 2026. [En línea]. Disponible: https://react.dev 

[8] Google Chrome Team, _Workbox: libraries for progressive web apps_ , 2026. [En línea]. Disponible: https://developer.chrome.com/docs/workbox 

[9] The PostgreSQL Global Development Group, _PostgreSQL 16 Documentation_ , 2026. [En línea]. Disponible: https://www.postgresql.org/docs/16/ 

[10] Docker Inc., _Docker Compose documentation_ , 2026. [En línea]. Disponible: https://docs.docker.com/compose/ 

[11] Nginx Inc., _nginx documentation_ (proxy_pass, least_conn), 2026. [En línea]. Disponible: https://nginx.org/en/docs/ 

[12] Grafana Labs, _k6 documentation_ , 2026. [En línea]. Disponible: https://grafana.com/docs/k6/ 

[13] Let's Encrypt, _Let's Encrypt documentation_ (ACME, certificados), 2026. [En línea]. Disponible: https://letsencrypt.org/docs/ 

[14] Eclipse Foundation, _PlantUML documentation_ , 2026. [En línea]. Disponible: https://plantuml.com/ 

[15] ISO/IEC/IEEE 29119-4:2021, Software and systems engineering—Software testing—Part 4: Test techniques, ISO/IEC/IEEE, 2021. 

[16] Object Management Group, OMG Unified Modeling Language (UML), Version 2.5.1, 2017. 

[17] OWASP Foundation, OWASP Application Security Verification Standard (ASVS) 5.0.0, 2025. 

[18] OpenAPI Initiative, OpenAPI Specification v3.1, 2024. 

143 

## **6. ANEXOS** 

## **6.1 Archivo env.example.txt** 

.env 

· EXAMPLE # 

======================================================================== ===== 

# .env.example - Sistema de Emisión y Renovación de Carné Universitario 

# TPI115 · Grupo 2 · Etapa 2 · Sección 3.2.5 # 

# Uso: copiar a .env, completar los valores propios (hosts, URLs, tokens de 

# otros grupos) y DEJAR INTACTOS los placeholders *_GENERAR__: install.sh los 

# reemplaza por secretos aleatorios distintos. NUNCA versionar el .env. 

# Los comentarios van en línea propia (systemd no admite comentarios al final 

# de una línea con valor). 

# Los valores marcados [CONFIRMAR] dependen de los grupos 1 y 3 (Identidad). 

# 

======================================================================== ===== 

# --- MODO Y ENTORNO --------------------------------------------------------- 

# Modo de operación: INTERNET | INTRANET (RNF-09). Es lo único que cambia el 

# comportamiento de certificados y URLs; el código no se modifica. 

APP_ENV_MODE=INTRANET 

# Entorno: PRODUCCION | PRUEBAS | DESARROLLO (seed_data_v2.py solo corre en PRUEBAS o DESARROLLO) 

APP_ENTORNO=PRODUCCION 

APP_FQDN=carne.ejemplo.local 

# Identifica al nodo en logs y en las pruebas de RNF-05. install.sh lo ajusta 

# al nombre del servidor en cada nodo, aunque el .env se haya copiado. 

APP_NODE_ID=nodo1 

# Correo para Let's Encrypt (solo modo INTERNET, en el Balanceador) 

ACME_EMAIL= 

144 

# --- TOPOLOGÍA (RESTR-01: exactamente 3 nodos) -------------------------------- 

# Lista de nodos de aplicación (host:puerto) detrás del Balanceador. Solo la usa el Balanceador. NODOS_APP=10.10.20.21:8443,10.10.20.22:8443,10.10.20.23:8443 # Nombre común incluido en el certificado de cada nodo; el Balanceador lo verifica. NODOS_SAN_COMUN=carne-nodos.interno 

# --- BASE DE DATOS CENTRALIZADA (RESTR-02) ----------------------------------# Usuario de aplicación con mínimo privilegio; el usuario de migraciones NO va aquí. DB_HOST=10.10.20.50 DB_PORT=5432 DB_NAME=carne_db DB_USER=app_user DB_PASS=__DB_PASS_GENERAR__ DB_SSLMODE=verify-full DB_SSLROOTCERT=/etc/ssl/carne/ca-raiz.crt 

# --- ALMACÉN DE SESIONES (RESTR-05) ------------------------------------------REDIS_HOST=10.10.20.51 REDIS_PORT=6379 REDIS_PASS=__REDIS_PASS_GENERAR__ REDIS_TLS=true REDIS_CA_FILE=/etc/ssl/carne/ca-raiz.crt 

# --- IDENTIDAD (INT-04, INT-06, INT-07) [CONFIRMAR con grupos 1 y 3] ----------# Los tokens los emite el IdP y la API los valida con su clave pública (JWKS); # por eso no existe JWT_SECRET. AUTH_ISSUER=https://identidad.ejemplo.local/realms/ues AUTH_JWKS_URL=https://identidad.ejemplo.local/realms/ues/certs AUTH_AUDIENCE=carne-api AUTH_CLIENT_ID=carne-pwa # TTL: deben coincidir con los configurados en el IdP AUTH_ACCESS_TTL_MIN=15 

145 

AUTH_REFRESH_TTL_HOURS=8 

# Secreto del cliente confidencial del backend para canjear el código OIDC (AJ-20, BFF). 

# Lo genera el grupo de Identidad; nunca va en el frontend ni en el repositorio. AUTH_CLIENT_SECRET=__PROPORCIONADO_POR_IDENTIDAD__ 

# TTL de la sesión en el Almacén = vida del refresh (8 h * 3600) 

SESSION_TTL_SECONDS=28800 IDENTIDAD_API_URL=https://identidad.ejemplo.local/api CATALOGOS_API_URL=https://identidad.ejemplo.local/catalogos 

# --- SISTEMAS EXTERNOS (INT-01, INT-02) --------------------------------------- 

COLECTURIA_API_URL=https://colecturia.ejemplo.local/api 

# Lo entrega el grupo de Colecturía; no se genera COLECTURIA_API_TOKEN=__PROPORCIONADO_POR_COLECTURIA__ BIBLIOTECA_API_URL=https://biblioteca.ejemplo.local/api 

# Lo entrega el grupo de Biblioteca; no se genera 

BIBLIOTECA_API_TOKEN=__PROPORCIONADO_POR_BIBLIOTECA__ 

# REAL | STUB (STUB solo en PRUEBAS o DESARROLLO; la API lo rechaza en PRODUCCION) INTEGRACION_MODO=REAL 

INTEGRACION_TIMEOUT_MS=5000 

# Reintentos de las consultas GET con espera creciente. INT-06 nunca reintenta (no es idempotente). INTEGRACION_REINTENTOS_GET=2 

# --- SEGURIDAD Y REGLAS CONFIGURABLES ------------------------------------------ 

# Lista blanca estricta; nunca "*" 

CORS_ALLOWED_ORIGINS=https://carne.ejemplo.local 

# Tamaño máximo de foto (RN-14): límite efectivo 5 MB, supuesto S-10; el DDL fija el tope físico de 20 MiB 

FOTO_MAX_MB=5 

# Rate Limiting: se aplica solo en el Balanceador (nginx), no en la API RATE_LOGIN_POR_MIN=5 

RATE_API_POR_SEG=30 

# --- CARNÉ / ARANCELES (AJ-18, RN-06, RN-07, RN-22) ---------------------------- 

146 

# Clave HMAC (32 bytes) que firma el payload del QR del carné; sin ella no se emite QR. CARNE_QR_HMAC_SECRET=__GENERAR_32_BYTES__ 

# Aranceles en USD configurables sin tocar código (S-06) ARANCEL_MATRICULA=10.00 ARANCEL_RENOVACION_ESTUDIANTE=3.00 ARANCEL_RENOVACION_DOCENTE_EMPLEADO=5.00 ARANCEL_PRIMERA_EMISION=0.00 

# --- ESTÁTICOS (RESTR-09) ------------------------------------------------------- 

# INTERNET: CDN público. INTRANET: servidor de estáticos propio. 

VITE_CDN_BASE_URL=https://carne.ejemplo.local/static 

147 

## **6.2 Script DDL completo** 

Script idempotente de creación de las once tablas, índices, restricciones y permisos de mínimo privilegio. Se ejecuta con el usuario de migraciones; app_user no tiene DDL. 

-- ============================================================================ -- schema.sql — Sistema de Emisión y Renovación de Carné Universitario -- TPI115 · Grupo 2 · Etapa 2 · Versión 2.0 (sección 3.3.3 del documento de diseño) 

-- -- Motor: PostgreSQL 16 (RESTR-12). Script IDEMPOTENTE: puede reejecutarse. 

-- Precondición: el rol de aplicación `app_user` ya existe (lo crea el -- instalador con su contraseña; ver install.sh, sección 3.2.5). Este script NO crea -- roles ni contraseñas: los secretos nunca van en el DDL. 

-- -- Ejecución: SIEMPRE con el usuario de MIGRACIONES (dueño del esquema), -- nunca con app_user (app_user no tiene DDL ni TRUNCATE por diseño). 

-- Convención: cada restricción lleva el ID de la RN/RF que la origina. 

-- ============================================================================ 

DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_user') THEN RAISE EXCEPTION 'El rol app_user no existe: créelo con la contraseña del entorno antes de aplicar el DDL (ver install.sh).'; END IF; END $$; 

-- ============================================================================ -- 1. TITULARES — estudiantes, docentes y empleados registrados (CU-03, RF-02, RF-03) -- ============================================================================ CREATE TABLE IF NOT EXISTS titulares ( id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, identificador    VARCHAR(20) NOT NULL UNIQUE,                                   -- identificador institucional único (CU-03/FA-3a) tipo             VARCHAR(20) NOT NULL CHECK (tipo IN ('ESTUDIANTE', 'DOCENTE', 'EMPLEADO')),        -- dominio de tipos (RF-02) estado           VARCHAR(20) NOT NULL DEFAULT 'ACTIVO' CHECK (estado IN ('ACTIVO', 'INACTIVO')),                      -- RN-01: inicia Activo nombre_completo  VARCHAR(150) NOT NULL, fecha_nacimiento DATE, telefono         VARCHAR(30),                                                   -- RN-19: contacto editable por el titular correo           VARCHAR(150),                                                  -- RN-19 direccion        VARCHAR(200),                                                  -- RN-19 facultad_codigo  VARCHAR(20) NOT NULL,                                          -- catálogo externo INT-07 (RN-24: no se duplica) escuela_codigo   VARCHAR(20),                                                   -- catálogo externo INT-07 (RN-24) carrera_codigo   VARCHAR(20),                                                   -- catálogo externo INT-07 (RN-24) tipo_carta       VARCHAR(20) NOT NULL CHECK (tipo_carta IN ('NUEVO_INGRESO', 'CONTRATACION')),       -- RN-03 carta_referencia VARCHAR(50) NOT NULL,                                          -- número de la carta de respaldo (RN-03/RN-04) creado_en        TIMESTAMPTZ NOT NULL DEFAULT now(), creado_por       BIGINT,                                                        -- FK->cuentas añadida al final (circular) modificado_en    TIMESTAMPTZ, modificado_por   BIGINT,                                                        -- FK->cuentas añadida al final (circular) ip_origen        INET, -- RN-03/RN-04: la carta de nuevo ingreso respalda facultad + (escuela o carrera); -- la de contratación respalda facultad + escuela. CONSTRAINT ck_titular_adscripcion CHECK ( facultad_codigo IS NOT NULL AND ( (tipo = 'ESTUDIANTE' AND (escuela_codigo IS NOT NULL OR carrera_codigo IS NOT NULL)) OR (tipo IN ('DOCENTE', 'EMPLEADO') AND escuela_codigo IS NOT NULL) ) ), -- RN-03: estudiante -> carta de nuevo ingreso; docente/empleado -> contratación. CONSTRAINT ck_titular_tipo_carta CHECK ( (tipo = 'ESTUDIANTE') = (tipo_carta = 'NUEVO_INGRESO') ) ); 

CREATE INDEX IF NOT EXISTS idx_titulares_tipo_estado ON titulares(tipo, estado); CREATE INDEX IF NOT EXISTS idx_titulares_facultad ON titulares(facultad_codigo); 

-- ============================================================================ 

-- 2. CUENTAS — enlace entre la identidad externa (OIDC `sub`) y el titular. 

--    Rol RBAC de la persona (Etapa 1 §3.4 / acuerdo de roles). 

148 

-- ============================================================================ CREATE TABLE IF NOT EXISTS cuentas ( id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, sub              VARCHAR(255) NOT NULL UNIQUE,                                  -- 'sub' emitido por el IdP (INT-04) titular_id       BIGINT UNIQUE REFERENCES titulares(id) ON DELETE RESTRICT,                   -- NULL solo para personal sin expediente (AJ-09, CU-04/FA-2a) rol              VARCHAR(20) NOT NULL CHECK (rol IN ( 'ESTUDIANTE', 'DOCENTE', 'EMPLEADO', 'ENCARGADO', 'ADMINISTRADOR' )),                                                            -- RF-01, RN-13 activa           BOOLEAN NOT NULL DEFAULT TRUE, ultimo_acceso_en TIMESTAMPTZ, creado_en        TIMESTAMPTZ NOT NULL DEFAULT now(), modificado_en    TIMESTAMPTZ, ip_origen        INET, CONSTRAINT ck_cuenta_titular CHECK ( titular_id IS NOT NULL OR rol IN ('ENCARGADO', 'ADMINISTRADOR') ) ); -- RN-21: clientes de servicio autorizados a consumir las APIs ofrecidas -- (INT-03 cuota mensual -> COLECTURIA, INT-05 datos académicos -> PROCESO_GRADO, --  INT-08 vigencia de carné -> BIBLIOTECA). La autorización real es la -- credencial válida + activo=TRUE; el servicio solo valida el hash (Argon2id). CREATE TABLE IF NOT EXISTS clientes_servicio ( id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, nombre          VARCHAR(30) NOT NULL UNIQUE,                                    -- COLECTURIA | BIBLIOTECA | PROCESO_GRADO (+pruebas) credencial_hash VARCHAR(255) NOT NULL,                                          -- hash Argon2id/bcrypt, nunca texto plano (RN-21, RNF-04) activo          BOOLEAN NOT NULL DEFAULT TRUE, creado_en       TIMESTAMPTZ NOT NULL DEFAULT now(), modificado_en   TIMESTAMPTZ ); -- FK circular: titulares.creado_por/modificado_por -> cuentas.id DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_constraint WHERE conname = 'fk_titulares_creado_por') THEN ALTER TABLE titulares ADD CONSTRAINT fk_titulares_creado_por FOREIGN KEY (creado_por) REFERENCES cuentas(id) ON DELETE RESTRICT; END IF; IF NOT EXISTS (SELECT FROM pg_constraint WHERE conname = 'fk_titulares_modificado_por') THEN ALTER TABLE titulares ADD CONSTRAINT fk_titulares_modificado_por FOREIGN KEY (modificado_por) REFERENCES cuentas(id) ON DELETE RESTRICT; END IF; END $$; -- ============================================================================ -- 3. DATOS ACADÉMICOS — 1:1 solo para titulares ESTUDIANTE (RF-03, RN-02, RN-04, --    RN-17, RN-18). El trigger impide filas para docentes/empleados. -- ============================================================================ CREATE TABLE IF NOT EXISTS datos_academicos ( titular_id         BIGINT PRIMARY KEY REFERENCES titulares(id) ON DELETE RESTRICT, calidad            VARCHAR(20) NOT NULL DEFAULT 'ESTUDIANTE' CHECK (calidad IN ('ESTUDIANTE', 'EGRESADO', 'GRADUADO')),  -- RN-02 cum                DECIMAL(3, 1) CHECK (cum IS NULL OR cum BETWEEN 0.0 AND 10.0),              -- dominio del CUM (AJ-06, aclaración de RF-03); NULL = no registrado (EF-13) carrera_finalizada BOOLEAN,                                                       -- RN-18; NULL = no registrado (EF-13, CU-11/FA-3b) cuota_mensual      DECIMAL(10, 2) NOT NULL CHECK (cuota_mensual >= 0),                                  -- RN-04: valor de la carta de nuevo ingreso creado_en          TIMESTAMPTZ NOT NULL DEFAULT now(), modificado_en      TIMESTAMPTZ, modificado_por     BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, ip_origen          INET ); 

149 

CREATE OR REPLACE FUNCTION fn_datos_academicos_solo_estudiante() RETURNS trigger LANGUAGE plpgsql AS $$ DECLARE t VARCHAR; BEGIN SELECT tipo INTO t FROM titulares WHERE id = NEW.titular_id; IF t IS DISTINCT FROM 'ESTUDIANTE' THEN RAISE EXCEPTION 'datos_academicos solo aplica a titulares tipo ESTUDIANTE (RN-02/RF-03)'; END IF; RETURN NEW; END $$; DROP TRIGGER IF EXISTS tg_datos_academicos_estudiante ON datos_academicos; CREATE TRIGGER tg_datos_academicos_estudiante BEFORE INSERT OR UPDATE ON datos_academicos FOR EACH ROW EXECUTE FUNCTION fn_datos_academicos_solo_estudiante(); 

-- ============================================================================ -- 4. CITAS FOTOGRÁFICAS — franjas de atención con cupo (RN-15, CU-12, RF-06) -- ============================================================================ CREATE TABLE IF NOT EXISTS franjas_atencion ( id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, fecha          DATE NOT NULL, hora_inicio    TIME NOT NULL, hora_fin       TIME NOT NULL, cupo_max       INTEGER NOT NULL CHECK (cupo_max > 0),                           -- RN-15 cupos_ocupados INTEGER NOT NULL DEFAULT 0 CHECK (cupos_ocupados >= 0 AND cupos_ocupados <= cupo_max),      -- RN-15: invariante de cupo activo         BOOLEAN NOT NULL DEFAULT TRUE, creado_en      TIMESTAMPTZ NOT NULL DEFAULT now(), CONSTRAINT uq_franja UNIQUE (fecha, hora_inicio), CONSTRAINT ck_franja_horario CHECK (hora_fin > hora_inicio) ); 

CREATE SEQUENCE IF NOT EXISTS seq_comprobante_cita; 

CREATE TABLE IF NOT EXISTS citas_foto ( id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, titular_id    BIGINT NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT, franja_id     BIGINT NOT NULL REFERENCES franjas_atencion(id) ON DELETE RESTRICT, estado        VARCHAR(20) NOT NULL DEFAULT 'CONFIRMADA' CHECK (estado IN ('CONFIRMADA', 'ATENDIDA', 'CANCELADA', 'NO_ASISTIO')), comprobante   VARCHAR(20) NOT NULL UNIQUE DEFAULT ('CIT-' || lpad(nextval('seq_comprobante_cita')::text, 8, '0')), solicitada_en TIMESTAMPTZ NOT NULL DEFAULT now(), atendida_en   TIMESTAMPTZ, creada_por    BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, ip_origen     INET ); -- RN-15 (aclaración AJ-17): a lo sumo una cita vigente (CONFIRMADA) por titular. CREATE UNIQUE INDEX IF NOT EXISTS uq_cita_confirmada_titular ON citas_foto(titular_id) WHERE estado = 'CONFIRMADA'; CREATE INDEX IF NOT EXISTS idx_citas_franja ON citas_foto(franja_id); CREATE INDEX IF NOT EXISTS idx_citas_titular ON citas_foto(titular_id); 

-- ============================================================================ -- 5. FOTOGRAFÍAS — metadatos + archivo en BYTEA (decisión del equipo: sin MinIO; --    EF-10 se simula con falla controlada del almacén de archivos). --    RN-05 (atención presencial), RN-10 (borrado condicionado), RN-14 (formato/tamaño). -- ============================================================================ CREATE TABLE IF NOT EXISTS fotografias ( id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, titular_id     BIGINT NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT, formato        VARCHAR(10) NOT NULL CHECK (formato IN ('JPG', 'PNG')),          -- RN-14 tamano_bytes   BIGINT NOT NULL CHECK (tamano_bytes > 0 AND tamano_bytes <= 20971520),           -- RN-14: tope físico; el límite efectivo es config (FOTO_MAX_MB) origen         VARCHAR(20) NOT NULL CHECK (origen IN ('CARGA_PREVIA', 'TOMA_PRESENCIAL')),           -- RN-05 estado         VARCHAR(20) NOT NULL DEFAULT 'CARGADA' CHECK (estado IN ('CARGADA', 'CONFIRMADA')),                       -- RN-05/RN-11 

150 

es_activa      BOOLEAN NOT NULL DEFAULT TRUE,                                   -- foto vigente; las demás son historial (CU-01, operación Leer) cita_id        BIGINT REFERENCES citas_foto(id) ON DELETE RESTRICT,             -- toma presencial asociada (RN-05) subida_por     BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, confirmada_en  TIMESTAMPTZ, confirmada_por BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, ip_origen      INET, creado_en      TIMESTAMPTZ NOT NULL DEFAULT now(), modificado_en  TIMESTAMPTZ, modificado_por BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, -- RN-05/RF-04: una foto CONFIRMADA registra cuándo se confirmó. CONSTRAINT ck_foto_confirmada CHECK (estado <> 'CONFIRMADA' OR confirmada_en IS NOT NULL) ); -- A lo sumo una fotografía activa por titular. CREATE UNIQUE INDEX IF NOT EXISTS uq_foto_activa_titular ON fotografias(titular_id) WHERE es_activa; CREATE INDEX IF NOT EXISTS idx_fotos_titular ON fotografias(titular_id); CREATE TABLE IF NOT EXISTS fotografia_archivos ( fotografia_id   BIGINT PRIMARY KEY REFERENCES fotografias(id) ON DELETE CASCADE,                 -- el archivo muere con su metadata contenido       BYTEA NOT NULL, checksum_sha256 CHAR(64) NOT NULL                                               -- integridad del blob ); 

-- ============================================================================ -- 6. CARNÉS — emisión y renovación (CU-02, RF-09, RN-05..RN-12, RN-22; vigencia RN-16/RN-23) -- ============================================================================ CREATE SEQUENCE IF NOT EXISTS seq_carta_egresado; CREATE TABLE IF NOT EXISTS carnes ( id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, codigo            VARCHAR(10) NOT NULL UNIQUE CHECK (codigo ~ '^[A-Z]{2}[0-9]{5}$'),                        -- formato carné UES: 2 letras + año(2) + correlativo(3) titular_id        BIGINT NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT, fotografia_id     BIGINT NOT NULL REFERENCES fotografias(id) ON DELETE RESTRICT, -- RN-10/RN-12: la foto queda vinculada tipo_tramite      VARCHAR(20) NOT NULL CHECK (tipo_tramite IN ('EMISION', 'RENOVACION')),              -- RN-06 estado            VARCHAR(20) NOT NULL DEFAULT 'EMITIDO' CHECK (estado IN ('EMITIDO', 'SUSTITUIDO', 'ANULADO')),       -- AJ-10: el vencimiento se deriva de la fecha sustituido_por    BIGINT REFERENCES carnes(id) ON DELETE RESTRICT,              -- carné que lo reemplazó en una renovación idempotency_key   UUID UNIQUE,                                                  -- AJ-19: reintentos de POST /carnes fecha_emision     TIMESTAMPTZ NOT NULL DEFAULT now(), fecha_vencimiento DATE NOT NULL,                                                -- vigencia; RN-16/RN-23, INT-08 monto_derecho     DECIMAL(10, 2) NOT NULL DEFAULT 0.00 CHECK (monto_derecho >= 0),                                   -- RN-06/RN-22: 0.00 1ra emisión; 3.00/5.00 renovación datos_qr          TEXT NOT NULL,                                                -- contenido QR v1 firmado (RN-12, AJ-18) emitido_por       BIGINT NOT NULL REFERENCES cuentas(id) ON DELETE RESTRICT, ip_origen         INET, creado_en         TIMESTAMPTZ NOT NULL DEFAULT now(), modificado_en     TIMESTAMPTZ, modificado_por    BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, CONSTRAINT ck_carne_sustitucion CHECK ((estado = 'SUSTITUIDO') = (sustituido_por IS NOT NULL)), CONSTRAINT ck_carne_vigencia CHECK (fecha_vencimiento > fecha_emision::date) ); 

-- A lo sumo un carné EMITIDO por titular (la renovación marca el anterior SUSTITUIDO en la misma transacción). CREATE UNIQUE INDEX IF NOT EXISTS uq_carne_emitido_titular ON carnes(titular_id) WHERE estado = 'EMITIDO'; CREATE INDEX IF NOT EXISTS idx_carnes_titular ON carnes(titular_id); CREATE INDEX IF NOT EXISTS idx_carnes_vencimiento ON carnes(fecha_vencimiento) WHERE estado = 'EMITIDO'; -- ============================================================================ -- 7. CARTAS DE EGRESADO — documento emitido (CU-05, RF-17, RN-18) --    Solo se inserta; nunca se edita ni se elimina. -- ============================================================================ CREATE TABLE IF NOT EXISTS cartas_egresado ( id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, numero            VARCHAR(30) NOT NULL UNIQUE DEFAULT ('CE-' || lpad(nextval('seq_carta_egresado')::text, 8, '0')), titular_id        BIGINT NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT, calidad_al_emitir VARCHAR(20) NOT NULL CHECK (calidad_al_emitir = 'EGRESADO'),                       -- RN-18: solo egresados cum_al_emitir     DECIMAL(3, 1) NOT NULL 

151 

CHECK (cum_al_emitir BETWEEN 7.0 AND 10.0),                   -- RN-18: CUM mínimo 7.0 (copia al emitir) fecha_emision     TIMESTAMPTZ NOT NULL DEFAULT now(), idempotency_key   UUID UNIQUE,                                                  -- AJ-19: reintentos de POST /cartas-egresado emitida_por       BIGINT NOT NULL REFERENCES cuentas(id) ON DELETE RESTRICT, ip_origen         INET, creado_en         TIMESTAMPTZ NOT NULL DEFAULT now() ); 

CREATE INDEX IF NOT EXISTS idx_cartas_titular ON cartas_egresado(titular_id); -- Una sola carta por titular (vigente; las cartas son append-only y no expiran). CREATE UNIQUE INDEX IF NOT EXISTS uq_carta_titular ON cartas_egresado(titular_id); 

-- ============================================================================ -- 8. BITÁCORA DE AUDITORÍA — RF-13, solo adición (append-only) -- ============================================================================ CREATE TABLE IF NOT EXISTS bitacora_auditoria ( id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY, creado_en         TIMESTAMPTZ NOT NULL DEFAULT now(), actor_cuenta_id   BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT, actor_servicio_id BIGINT REFERENCES clientes_servicio(id) ON DELETE RESTRICT, actor_sistema     VARCHAR(60),                                                  -- usuario del SO para eventos del instalador (CONFIG_APLICADA, RF-13) evento            VARCHAR(50) NOT NULL,                                         -- CARNÉ_EMITIDO, SOLVENCIA_CONSULTADA, CONSULTA_CUOTA, CONSULTA_DATOS_ACADEMICOS, CONSULTA_VIGENCIA, CONFIG_CONSULTADA, ... resultado         VARCHAR(10) NOT NULL DEFAULT 'EXITO' CHECK (resultado IN ('EXITO', 'RECHAZO', 'ERROR')),            -- CA-13.1: fecha, actor y resultado entidad           VARCHAR(40),                                                  -- p.ej. 'carnes', 'titulares', 'cuentas' entidad_id        VARCHAR(40), detalle           JSONB,                                                        -- resumen del evento (sin datos sensibles) ip_origen         INET, request_id        UUID, CONSTRAINT ck_bitacora_actor CHECK ( num_nonnulls(actor_cuenta_id, actor_servicio_id, actor_sistema) <= 1        -- un solo actor por evento ) ); 

CREATE INDEX IF NOT EXISTS idx_bitacora_creado_en ON bitacora_auditoria(creado_en); CREATE INDEX IF NOT EXISTS idx_bitacora_evento ON bitacora_auditoria(evento); CREATE INDEX IF NOT EXISTS idx_bitacora_entidad ON bitacora_auditoria(entidad, entidad_id); 

-- ============================================================================ -- 9. ÍNDICES de apoyo a las consultas críticas de los RNF (RNF-03/RNF-11) --    (sub e identificador ya tienen índice por su restricción UNIQUE) -- ============================================================================ CREATE INDEX IF NOT EXISTS idx_carnes_codigo_estado ON carnes(codigo, estado); CREATE INDEX IF NOT EXISTS idx_franjas_fecha ON franjas_atencion(fecha) WHERE activo; 

-- ============================================================================ -- 10. MÍNIMO PRIVILEGIO — app_user solo ejecuta DML; sin DDL, TRUNCATE ni --     SUPERUSER (RESTR-02, 3.3.3). DELETE únicamente donde una RN lo permite. -- ============================================================================ REVOKE CREATE ON SCHEMA public FROM PUBLIC; DO $$ BEGIN EXECUTE format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database()); EXECUTE format('GRANT CONNECT ON DATABASE %I TO app_user', current_database()); END $$; REVOKE ALL ON ALL TABLES IN SCHEMA public FROM app_user; REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM app_user; 

GRANT USAGE ON SCHEMA public TO app_user; GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user; -- Tablas de negocio: SELECT + INSERT + UPDATE según los CU. GRANT SELECT, INSERT, UPDATE ON titulares TO app_user; GRANT SELECT, INSERT, UPDATE ON cuentas TO app_user; GRANT SELECT, INSERT, UPDATE ON datos_academicos TO app_user; GRANT SELECT, INSERT, UPDATE ON franjas_atencion TO app_user; GRANT SELECT, INSERT, UPDATE ON citas_foto TO app_user; GRANT SELECT, INSERT, UPDATE ON carnes TO app_user; 

-- RN-10: la única tabla con DELETE es fotografias (borrado de foto no vinculada). -- El archivo BYTEA cae por ON DELETE CASCADE; no se concede DELETE directo. GRANT SELECT, INSERT, UPDATE, DELETE ON fotografias TO app_user; 

152 

GRANT SELECT, INSERT ON fotografia_archivos TO app_user; 

-- Documentos emitidos y bitácora: de solo adición (no se editan ni borran). GRANT SELECT, INSERT ON cartas_egresado TO app_user; GRANT SELECT, INSERT ON bitacora_auditoria TO app_user; 

-- Los clientes de servicio solo leen su credencial para validarla (RN-21); -- el alta/baja/rotación de credenciales es una tarea de migración/admin. GRANT SELECT ON clientes_servicio TO app_user; 

## **6.3 Mapa de stubs de sistemas externos (stubs_map.json)** 

Define los escenarios de stub para las pruebas locales/offline: respuestas controladas de Colecturía y Biblioteca (INT-01/INT-02) por identificador de titular, más el procedimiento de generación de credenciales de servicio (el archivo no contiene secretos; se escriben solo en database/secrets/, gitignored). 

{ "descripcion": "Mapa determinista de resultados de los stubs INT-01/INT-02 (Colecturía: solvencias; Biblioteca: multas) por identificador de titular. Todo titular no listado responde 'solvente' y 'sin_multa'. Generado por seed_data_v2.py — no editar a mano.", "escenarios": { "solvente": "pago al día en todos los conceptos del trámite", "deuda_matricula": "adeuda la matrícula del ciclo ($10.00, RN-07)", "deuda_mensualidad": "adeuda mensualidad(es) registrada(s)", "multa_pendiente": "multa de biblioteca sin pagar (INT-02)", "timeout": "el stub no responde (simula EF-04)" }, "stubs": { "ST24075": { "colecturia": "deuda_matricula", "biblioteca": "sin_multa" }, "ST24076": { "colecturia": "deuda_mensualidad", "biblioteca": "sin_multa" }, "ST24077": { "colecturia": "solvente", "biblioteca": "multa_pendiente" }, "ST24078": { "colecturia": "timeout", "biblioteca": "sin_multa" } }, 

"credenciales_servicio": "NO incluidas: el seed genera svc_<nombre>_<sufijo_aleatorio> por ejecucion, guarda solo el hash Argon2id en clientes_servicio y escribe las credenciales en claro unicamente en database/secrets/service_credentials.local.txt (gitignored).", 

"procedimiento_credenciales": "Generadas por seed_data en cada ejecucion con sufijo aleatorio (o TPI_SERVICIO_SUFijo para fijarlo); rotar = reejecutar el seed o regenerar el hash con hash_credencial().", 

"cuentas_idp_pruebas": { "estudiante_test": "ST24001", "docente_test": "DO24001", "empleado_test": "EM24001", "encargado_test": "EN24001", "admin_test": "AD24001", "estudiante_load_XX": "LOAD0001..LOAD0040 — 40 estudiantes ACTIVO sin citas previas, una cuenta por VU de PNF-01" } } 

## **6.4 Artefactos del repositorio (no impresos)** 

Los archivos citados en el texto se entregan en el repositorio del proyecto: database/schema_v2.sql (anexo «Script DDL completo»), database/seed_data_v2.py (poblado semilla), install.sh (instalador por nodo), deploy/docker-compose.yml (solo PoC, RESTR-16), tests/unit/test_st11..test_st17 (datasets DS-11.x a DS-17.x), openapi.yaml (exportado de /api/docs de la API FastAPI [18]) y database/stubs_map.json (contrato de stubs; sin credenciales). 

153 

## **6.5 Supuestos y riesgos pendientes de confirmación externa** 

Los puntos que el documento no puede cerrar por sí mismo se declaran aquí como supuestos con su riesgo. Cada uno tiene responsable (grupo propietario del sistema externo) y debe confirmarse antes de la entrega; si cambia, se actualizan el contrato INT correspondiente y las suites citadas. 

|**ID · Sistema**<br>**externo / origen**|**Supuesto adoptado en**<br>**este documento**|**Riesgo si no se confirma**|
|---|---|---|
|**S-01**<br>**·**<br>**Colecturía**<br>**(INT-01,**<br>**INT-03)**|Contrato de solvencia en<br>GET /solvencia (base<br>URL de Colecturía<br>según .env) con campos<br>documentados; el derecho<br>de carné se asume<br>consultable por separado<br>de la mensualidad.|Cambio de ruta o campos rompe INT-03 y ST-06; se<br>mitiga con timeout y error controlado.|
|**S-02**<br>**·**<br>**Biblioteca**<br>**(INT-02,**<br>**INT-08)**|Contrato de multas en<br>GET /multas y de<br>vigencia<br>en<br>GET<br>/carnes/{codigo}/vigenci<br>a (base URL según .env)<br>con los campos del<br>contrato definitivo.|Cambio de contrato rompe INT-02/INT-08 y ST-09;<br>la emisión se bloquea sin asumir solvencia (RN-08).|
|**S-03 · Proceso**<br>**de**<br>**Grado**<br>**(INT-05)**|Contrato<br>de<br>datos<br>académicos con campos<br>estado, calidad, CUM<br>registrado y condición de<br>finalización de carrera.|Campos ausentes bloquean RF-16 y la carta de<br>egresado<br>(EF-13,<br>ERR_DATOS_ACADEMICOS_INCOMPLETOS).|
|**S-04**<br>**·**<br>**Catálogos**<br>**(INT-07)**|Fuente y formato de<br>facultades, escuelas y<br>carreras como catálogo<br>REST con códigos<br>estables; actualización<br>bajo demanda.|Sin catálogo no hay adscripción (EF-12); se mitiga<br>cacheando la última respuesta válida.|
|**S-05 · IdP**<br>**(INT-04,**<br>**INT-06,**<br>**INT-09)**|TTL de tokens: acceso 15<br>min, refresco 8 h; claims<br>sub y rol; API de<br>altas/bajas idempotente<br>por sub.|Pendiente de confirmación del grupo IdP; si difieren,<br>solo cambian constantes de configuración.|
|**S-06**<br>**·**<br>**Colecturía**<br>**(INT-01)**|Aranceles:<br>matrícula<br>$10.00<br>por<br>ciclo,<br>renovación<br>$3.00<br>estudiante<br>/<br>$5.00<br>docente-empleado,<br>primera emisión $0.00<br>(RN-07, RN-22).|Un arancel distinto cambia montos en carnés y<br>mensajes; los valores viven en configuración.|
|**S-07 · Decisión**<br>**propia**|El carné emitido no se<br>guarda para uso offline:<br>sin conexión no se<br>muestra ni se reimprime|El usuario debe reconectar para imprimir; se<br>documenta en §3.5.4 como decisión, no como<br>omisión.|



154 

||un carné ya emitido.||
|---|---|---|
|**S-08 · UES**<br>**(operación)**|Dominios público e<br>interno, CA emisora (Let's<br>Encrypt en internet, CA<br>interna en intranet),<br>ventana de mantenimiento<br>y contacto de soporte.|Afecta PNF-03, PNF-04 y PNF-06; valores<br>concretos se fijan al instalar en cada entorno.|
|**S-09 · Decisión**<br>**propia**|Timeout y reintentos de<br>llamadas externas: 5 s de<br>timeout, 2 reintentos con<br>backoff<br>exponencial<br>(configurable por INT).|Timeout distinto solo cambia .env; el<br>comportamiento de fallo ya está especificado<br>(EF-04).|
|**S-10 · Decisión**<br>**propia**|FOTO_MAX_MB=5 (5<br>242 880 bytes) como<br>límite efectivo; el DDL<br>conserva el tope físico de<br>20 MiB.|Un límite menor rechaza fotos válidas hoy aceptadas;<br>el valor es configurable sin tocar código.|
|**S-11 · Decisión**<br>**propia**|Dominio del CUM [0.0,<br>10.0] con un decimal<br>(NUMERIC(3,1)); NULL<br>= no registrado (EF-13).|Un dominio distinto exige migración del CHECK y<br>ajuste de RN-17/RN-18.|



155 

