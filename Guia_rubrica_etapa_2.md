# **Etapa 2: Diseño técnico, arquitectura y casos de prueba — Guía y rúbrica Sáb.28**/11/26-Reunión 9pm [https\://meet.google.com/dux-hwbc-ttk](https://meet.google.com/dux-hwbc-ttk) 

**PPI115 / TPI115 · Una sola entrega por grupo · Versión 7 de la guía**

# **1\. Objetivo y para qué sirve este documento**

A partir del documento de requisitos aprobado en la **Etapa 1**, el grupo traducirá el *qué* hará el sistema en el cómo se construirá y cómo se comprobará que funciona correctamente, antes de escribir el código de producción.

Este documento establece los planos técnicos del sistema: su arquitectura distribuida mediante acercamiento progresivo (zoom-in), controles transversales de seguridad, el modelo de dominio y diseño relacional de su base de datos, la estrategia de poblado masivo sintético, los contratos exactos de sus APIs, la arquitectura de información de la interfaz (PWA) y el diseño algorítmico de los casos de prueba dirigidos por datos (*Data-Driven Testing*) que luego serán automatizados.

**Estándares de referencia (indicar la edición en la bibliografía del documento entregado):** estructura inspirada y adaptada del estándar **IEEE 1016** (*Software Design Description*, edición vigente), apoyada en **UML 2.5.1** (OMG), el **Modelo C4** para vistas arquitectónicas progresivas, **OWASP ASVS 5.0.0** y **OWASP Top 10:2025** para controles de seguridad, e **ISO/IEC/IEEE 29119-3:2021** (documentación de pruebas) junto con ISO/IEC/IEEE 29119-4:2021 (técnicas de diseño de pruebas: partición de equivalencia, valores límite) para la especificación y el diseño de las pruebas.

Regla de continuidad: Todos los identificadores de la Etapa 1 (`RF-XX`, `CU-XX`, `FA` y `EX` de cada CU, `CA-XX.n`, `RN-XX`, `INT-XX`, `RNF-XX`, `EF-XX`, `RESTR-XX`) deben conservarse exactamente iguales y con el mismo formato (numérico de dos dígitos, p. ej. `RNF-03`; las variantes como `RNF-SEG` no son válidas). Los flujos alternativos y excepciones se citan como CU-XX/FA-Na y CU-XX/EX-Na, tal como se definieron en la Etapa 1\. Si en esta etapa descubren un vacío o inconsistencia en la Etapa 1, deben registrarlo en una sección de Control de Cambios, nunca alterar silenciosamente los IDs previos.

**Identificadores nuevos de esta etapa:** `ST-XX` (suite funcional), `DS-XX.n` (dataset *n* de la suite `ST-XX`) y `PNF-XX` (protocolo no funcional). Se numeran de forma correlativa y sin repetirse.

"CU principales": cuando esta guía pide diagramas o wireframes de los 4 CU principales, se refiere a los 4 casos de uso de mayor criticidad para el negocio según la Etapa 1\. Si la Etapa 1 no los marcó, el grupo propone los 4 y los acuerda antes de proceder al diseño.

## **1.1 Condiciones de entrega**

* **Formato:** un archivo `.docx` y su equivalente `.pdf` (mismo contenido). Los artefactos técnicos (`schema.sql`, `seed_data.py`, `install.sh`, `.env.example`, colecciones de prueba, OpenAPI si se usa) se adjuntan como archivos aparte(anexos y/o el link) y/o se citan desde el documento.  
* **Diagramas:** deben elaborarse con una herramienta de diagramación (p. ej. draw.io, PlantUML, Mermaid, Structurizr) y exportarse como imagen legible. Los diagramas en arte ASCII de los anexos son solo ilustrativos.  
* **Nombre del archivo y fecha límite(**30/11/2026**):** los define el docente en el aula virtual; el grupo debe indicar *en el nombre del archivo*: tema-abreviado, número de grupo y versión.

## **1.2 Glosario de términos obligatorios**

Para evitar ambigüedad, el documento debe usar **un solo término** para cada concepto:

| Término | Significado | No usar como sinónimo |
| :---- | :---- | :---- |
| **Nodo de Aplicación** | Instancia ejecutable de la API Backend en un servidor. | "Nodo App", "API Backend (Nodes)" |
| **Balanceador** | Reverse proxy que reparte el tráfico entre nodos y termina TLS. | "Proxy", "Load balancer" (sin definir) |
| **Almacén de Sesiones** | Servicio centralizado (p. ej. Redis) con sesiones y lista de tokens revocados. | "Gestor de Sesiones" |
| **Servicios de Dominio** | Capa de la API donde viven las `RN-XX`. | "Servicios de Negocio" |
| **Adaptador Externo** | Componente de la API que consume una `INT-XX` externa. | "Cliente de integración" |
| **IdP** | Proveedor de identidad (OIDC/OAuth 2.0). | — |
| **Contenedor (C4)** | Aplicación o almacén de datos desplegable por separado; no es un contenedor Docker. | — |
| **Dataset (`DS`)** | Fila de datos de entrada y resultado esperado de una suite. | "Caso de prueba" en prosa |

# **2\. Puente de trazabilidad: De la Etapa 1 a la Etapa 2**

Ningún producto de la Etapa 1 queda sin uso. Todo artefacto diseñado en esta etapa debe declarar explícitamente sus insumos provenientes de la Etapa 1:

| Artefacto de la Etapa 1 | Se transforma en la Etapa 2 en… |
| :---- | :---- |
| **Cambios o vacíos detectados en la Etapa 1** | Bitácora de ajustes (`3.1`). |
| **Actores, INT externas y alcance global** | Vista de Contexto (C4 Nivel 1 — `3.2.1`) y Matriz de Permisos por Rol (`3.5.2`). |
| **RESTR y Entorno de Operación** | Vista de Contenedores (C4 Nivel 2 — `3.2.2`) y Vista de Despliegue Físico Internet/Intranet (`3.2.4`). |
| **RNF de disponibilidad, concurrencia y rendimiento** | Riesgos de disponibilidad (`3.2.4`), `PNF-01` y `PNF-02` (`3.6.3`). |
| **RNF de Seguridad, Sesiones y Roles** | Componentes de Seguridad (C4 Nivel 3 — `3.2.3`), Diseño Transversal de Seguridad (`3.2.6`), permisos BD (`3.3.3`), RBAC en API (`3.4.1`), purga offline (`3.5.4`) y `PNF-06`. |
| **Actores, RF y RN (conceptos del negocio)** | Modelo de Dominio UML (`3.3.1`), Modelo Relacional Físico (`3.3.2`) y Diccionario \+ Script DDL (`3.3.3`). |
| **RN (límites, cálculos, estados) y RNF de carga** | Diseño del Script de Poblado Masivo Sintético (`3.3.4`) y Matrices de Datasets de Prueba (`3.6.2`). |
| **INT (interfaces conceptuales) y EF (fallos)** | Contratos formales de API RESTful (`3.4.1`: rutas, verbos HTTP, payloads JSON, códigos de estado y RBAC) y protocolos `PNF` de fallos (`3.6.3`). |
| **CU (flujos principales, alternativos y excepciones)** | Diagramas de Secuencia UML (`3.4.2`), Arquitectura de Información PWA (`3.5`) y Guiones de Ejecución Atómicos (`3.6.2`). |
| **RF y Criterios de Aceptación (`CA-XX.n`)** | Suites de Pruebas Dirigidas por Datos (`ST-XX` / `DS-XX.n`, `3.6.2`) listas para ejecución sin ambigüedad. |
| **RNF de PWA instalable y operación sin conexión** | Diseño del comportamiento offline y seguridad local (`3.5.4`) y `PNF-05` (`3.6.3`). |
| **RNF de Instalabilidad y Configurabilidad** | Diseño técnico del script instalador idempotente y esquema seguro de variables de entorno (`3.2.5`) y `PNF-03` / `PNF-04` (`3.6.3`). |

# **3\. Estructura obligatoria del documento**

## **3.1 Carátula y Control de Cambios respecto a Etapa 1**

* **Insumos obligatorios de Etapa 1:** Carátula original e identificadores aprobados en la Etapa 1\.  
* **Contenido:**  
  * **Carátula:** Universidad, facultad y carrera; asignatura y código (PPI115 / TPI115); título del proyecto; enunciado o sistema asignado; número de grupo; integrantes (nombre completo y carnet).  
  * **Bitácora de ajustes a Etapa 1 (si aplica):** Tabla breve indicando `ID modificado`, `Qué cambió` y `Justificación técnica` (ej. ajuste en un paso de `CU-XX` o adición de un campo en `INT-XX`).

## **3.2 Diseño de Arquitectura del Sistema (Enfoque Progresivo C4 \+ IEEE 1016\)**

* **Insumos obligatorios de Etapa 1:** Actores, `INT-XX` (externas), `RESTR-XX` (nodos independientes, BD centralizada, sesión compartida, APIs propias, PWA, script instalador), `RNF-XX` (disponibilidad, concurrencia, seguridad, portabilidad, instalabilidad, configurabilidad) y sección *Entorno de Operación*.  
* **Explicación: ¿Cómo aplicar el Modelo C4 en esta sección?** El Modelo C4 funciona como un acercamiento progresivo (*zoom-in*, similar a un mapa digital: *País → Ciudad → Calle*) que permite leer la arquitectura desde lo más general hasta lo más específico sin mezclar conceptos físicos con lógica interna:  
  1. **Nivel 1 — Contexto:** Muestra el sistema completo como una sola caja rodeada de sus usuarios y sistemas externos.  
  2. **Nivel 2 — Contenedores:** Hace *zoom* dentro del sistema para mostrar las aplicaciones y almacenes de datos desplegables por separado (PWA, Balanceador, API Backend, Almacén de Sesiones/Redis, Base de Datos, Servidor de Archivos Estáticos/CDN y Proveedor de Identidad).  
  3. **Nivel 3 — Componentes:** Hace *zoom* dentro de un contenedor clave (el Backend API y la PWA) para mostrar sus módulos lógicos internos (Controladores, Middlewares de Seguridad, Servicios, Repositorios).  
  4. **Vista de Despliegue (diagrama suplementario de C4):** Toma los contenedores del Nivel 2 y los ubica sobre servidores/nodos físicos reales en los modos *Internet* e *Intranet*.


  *(Nota: El Nivel 4 de C4 —Código— es opcional y se omite en esta etapa. El Modelo de Dominio de la Sección 3.3.1 no equivale a ese nivel: es una vista conceptual del negocio que complementa la vista estructural del sistema).*


* **3.2.1 Vista de Contexto del Sistema (C4 Nivel 1 — Vista General):**  
  * Diagrama de alto nivel que ubica el sistema propuesto en el centro (como caja negra), mostrando todos los **actores humanos** (roles internos y externos) y los **sistemas externos (`INT-XX`)** con los que intercambia información, indicando el propósito de cada interacción. El sistema se ve como caja negra un solo bloque representa todo el sistema.  
* **3.2.2 Vista de Contenedores (C4 Nivel 2 — Primer *Zoom-in*):**  
  * Diagrama que abre la caja del sistema y muestra sus unidades ejecutables y de almacenamiento independientes: **Frontend PWA**, **Balanceador / Reverse Proxy**, **API Backend**, **Almacén Centralizado de Sesiones (Redis)**, **Base de Datos Relacional Centralizada**, **Servidor de Archivos Estáticos/CDN** y **Proveedor de Identidad (IdP)**. Los sistemas externos de negocio (`INT-XX`) se dibujan como elementos externos y separados del IdP. Muestra las unidades que integran la caja negra(sistema), sin detallarlas, por ejemplo solo aparece PWA(sin mostrar su interior) solo la relación con las otras unidades. Es en 3.2.3 donde cada unidad mostrada aquí se desglosa.   
  * Debe especificar a cada contenedor su **tecnología**, **responsabilidad principal** y **protocolo de comunicación** entre ellos (ej. HTTPS/REST JSON, TCP/TLS, RESP sobre TLS).  
* **3.2.3 Vista de Componentes Internos (C4 Nivel 3 — Segundo *Zoom-in*):**  
  * Diagramas que hacen *zoom* dentro de los dos contenedores principales de desarrollo propio:  
    * **Interior del Contenedor API Backend:** Capas y módulos internos (Enrutador, *Middlewares* de Autenticación JWT / Autorización RBAC, Controladores REST, Servicios de Dominio donde viven las `RN-XX`, Repositorios/ORM de acceso a datos y Adaptadores Externos para `INT-XX`). Deben dibujarse **todas** las dependencias de cada componente (por ejemplo, el *middleware* de seguridad consulta el Almacén de Sesiones). El *Rate Limiting* puede residir en el Balanceador, en un *middleware* de la API o en ambos; el documento debe decir en cuál(es) vive y por qué.  
    * **Interior del Contenedor Frontend PWA:** Módulos de interfaz (Vistas/Rutas, Gestor de Estado, Cliente HTTP con interceptores de token, *Service Worker* y almacenamiento local *Cache Storage / IndexedDB*).  
* **3.2.4 Vista de Despliegue Físico (Topología Internet vs. Intranet(**sin conexión**)):**  
  * ~~Diagrama de infraestructura que mapea los contenedores del Nivel 2 sobre **nodos/servidores independientes** (balanceador frontal, múltiples nodos de aplicación activos simultáneamente, servidor de BD centralizado, servidor Redis compartido). La cantidad de nodos de aplicación es la que fije el enunciado o las `RESTR` (mínimo dos activos simultáneamente; si el enunciado indica un número, por ejemplo tres, debe respetarse). Si el enunciado incluye acceso remoto a la intranet mediante VPN, debe representarse en esta vista.~~  
  * ~~Debe incluir **dos variantes diagramadas o claramente diferenciadas**:~~  
    * *~~Modo Internet:~~* ~~Uso de CDN externos (si aplica), certificados TLS públicos e identidad externa/centralizada.~~  
    * *~~Modo Intranet (sin salida a internet):~~* ~~Uso de CDN local propio, certificados emitidos por una **CA interna** cuyo certificado raíz esté instalado en los equipos cliente, y proveedor de identidad local sin dependencias externas (`RESTR`).~~  
  * **Sistemas externos(otros grupos) en modo ~~Intranet~~** (sin conexión)**:** cada `INT-XX` externa debe declarar cómo se comporta sin internet(sin conexión): disponible por la red interna, sustituida por un simulador (*stub*) local, o diferida mediante cola con reintentos y estado pendiente. No se admite dejar una `INT` que requiere internet sin tratamiento en modo Intranet(*sin conexión*).  
  * **Riesgos de disponibilidad (puntos únicos de falla):** el documento debe identificar los componentes sin redundancia (balanceador, Almacén de Sesiones, BD centralizada) y, para cada uno, indicar su mitigación (réplica, conmutación, reinicio automático) o declarar el riesgo como aceptado según las `RESTR`, con su impacto y el comportamiento esperado del sistema cuando falle (ver `PNF-02`).  
* **3.2.5 Diseño de Configurabilidad e Instalabilidad Segura:**  
  * Esquema completo del archivo de configuración o variables de entorno (`.env` / `config`) que permite alternar entre *Internet* e *Intranet* sin modificar código fuente (cumpliendo el `RNF` de configurabilidad). Debe incluir los parámetros de seguridad de cada servicio compartido (usuario y contraseña de BD y de Redis, modo TLS hacia BD y Redis, TTL de tokens, orígenes CORS). Debe documentarse la política de gestión de secretos (`.env` excluido del control de versiones, uso de `.env.example` con *placeholders* distintos para cada secreto y generación automática de **todos** los secretos aleatorios en despliegue).  
  * Diagrama de flujo o pseudocódigo estructurado del **script de instalación**, detallando cómo garantiza **idempotencia** (ejecutarlo dos veces seguidas sin dañar una instalación existente), creación del usuario de BD de aplicación con mínimo privilegio antes de aplicar el DDL, protección de archivos sensibles (propietario correcto y `chmod 600 .env`), comportamiento según el modo (Internet/Intranet) en la gestión de certificados, y cumplimiento del tiempo y pasos máximos definidos en el `RNF` de instalabilidad. En un despliegue de varios nodos, la migración de BD se ejecuta **una sola vez** y el reinicio de los nodos de aplicación es **gradual**, para no interrumpir el servicio.  
* **3.2.6 Diseño Transversal de Seguridad (Autenticación, Autorización y Cifrado):**  
  * **Identidad, Tokens y Sesión Compartida:** Protocolo empleado (ej. OAuth 2.0 / OIDC / JWT) y **quién emite y quién valida los tokens** (si los emite el IdP, la API los valida con la clave pública del IdP; si los emite la propia API, debe justificarse el uso de un secreto compartido entre nodos). Tiempos de expiración (`TTL`) de tokens de acceso y *refresh tokens* y su relación con el TTL de las entradas en el Almacén de Sesiones, almacenamiento y revocación inmediata (lista negra con TTL igual a la vida restante del token, o invalidación global de sesión entre nodos) y conmutación entre proveedor de identidad externo (*Modo Internet*) y local (*Modo Intranet*). Si el proyecto permite sesión sin estado (*stateless*), el documento debe justificar cómo se cumple la revocación inmediata exigida por el `RNF`.  
  * **Seguridad en Tránsito y en Reposo:** Uso obligatorio de TLS/HTTPS en el balanceador, y TLS y autenticación en las conexiones hacia la BD y el Almacén de Sesiones. En *Modo Intranet* se emplean certificados de CA interna; el certificado autofirmado queda limitado a desarrollo, porque un *Service Worker* no se registra con certificados no confiables y la PWA dejaría de funcionar. Almacenamiento seguro de credenciales mediante *hashing* robusto (`Argon2id` o `bcrypt`) y cifrado o enmascaramiento de datos sensibles en la base de datos.  
  * **Controles Perimetrales y de Aplicación (OWASP Top 10:2025 y ASVS 5.0.0):** Política CORS estricta por entorno, cabeceras de seguridad HTTP (`Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`), prevención de inyección SQL (consultas parametrizadas/ORM), mitigación de XSS, manejo seguro de errores y excepciones (nunca exponer trazas ni responder `500` ante condiciones previstas) y políticas de *Rate Limiting* en el balanceador/API para frenar ataques de fuerza bruta. Cuando se citen requisitos del ASVS, usar el formato `v5.0.0-<capítulo>.<sección>.<requisito>`.  
  * **Almacenamiento del token en la PWA:** justificar dónde se guardan el token de acceso y el *refresh token* (memoria, cookie `HttpOnly`, almacenamiento web) y cómo se mitigan XSS y CSRF según esa decisión.

## **3.3 Diseño de Dominio, Base de Datos y Poblado Masivo Sintético**

* **Insumos obligatorios de Etapa 1:** `RF-XX` (entidades y operaciones), `RN-XX` (límites, cálculos, estados válidos, unicidad), `RNF-XX` (rendimiento, concurrencia y seguridad) y `RESTR-XX` (BD centralizada y operación sin internet).

### **3.3.1 Modelo de Dominio UML (Vista Conceptual)**

* Diagrama de clases de dominio UML que representa los conceptos principales del negocio, sus atributos esenciales (sin tipos SQL aún), asociaciones, composiciones/agregaciones, multiplicidades (`1`, `0..*`, `1..*`) y enumeraciones (`<<enumeration>>`) para los estados válidos y los roles definidos en las `RN-XX`. Debe incluir también las entidades de seguridad y auditoría que luego existirán en la BD (por ejemplo, Usuario y Rol).  
* Establece el vocabulario estructural del negocio en notación UML consistente con los Casos de Uso (Etapa 1\) y los Diagramas de Secuencia (Etapa 2), evitando duplicar diagramas conceptuales. **Todo concepto del dominio debe tener correspondencia en el modelo relacional**, y los nombres que cambien al pasar de uno a otro deben documentarse en el diccionario de datos.

### **3.3.2 Modelo Relacional Físico (Diseño de Base de Datos)**

* Diagrama físico del esquema de base de datos normalizado (mínimo hasta 3FN) adaptado al motor elegido (PostgreSQL, MySQL, SQL Server, etc.), detallando:  
  * Tablas reales, tablas intermedias resultantes de relaciones muchos-a-muchos (`N:M`) y de composiciones con detalle (por ejemplo, líneas de un documento), y estructuras/columnas de **auditoría de seguridad** (`creado_por`, `modificado_por`, `ip_origen` o tabla de bitácora de eventos críticos).  
  * Llaves primarias (`PK`), llaves foráneas (`FK`) con sus políticas de integridad referencial (`ON DELETE` / `ON UPDATE`), tipos de datos exactos (`VARCHAR(n)`, `DECIMAL(10,2)`, `TIMESTAMP WITH TIME ZONE` o equivalente del motor, etc.) e índices para optimizar las consultas críticas exigidas por los `RNF`.

### **3.3.3 Diccionario de Datos, Script DDL y Mínimo Privilegio**

* **Diccionario de Datos por tabla:** Tabla descriptiva con las columnas: `Columna` · `Tipo/Longitud` · `Nulabilidad` · `Restricción física (PK, FK, UNIQUE, CHECK, DEFAULT)` · `RN-XX relacionada` · `Descripción`. Cada `RN-XX` identifica una sola regla; si dos columnas obedecen a reglas distintas, usan `RN-XX` distintos.  
* **Script DDL (`schema.sql`) y Seguridad de Acceso:** Código SQL limpio con las sentencias `CREATE TABLE`, `ALTER TABLE`, restricciones `CHECK` (mapeadas a las `RN-XX`), índices y definición explícita de roles/usuarios de base de datos bajo el **principio de mínimo privilegio** (separando el usuario de migraciones del usuario de aplicación `app_user`, restringido exclusivamente a `SELECT, INSERT, UPDATE, DELETE` sin permisos `DROP`, `ALTER`, `TRUNCATE`, creación de objetos ni superusuario). El permiso `DELETE` se concede únicamente sobre las tablas donde una `RN-XX` permita borrar; los documentos con valor legal o fiscal se anulan (cambio de estado), no se eliminan. Si el motor concede por defecto permisos de creación en el esquema público, deben revocarse explícitamente.

### **3.3.4 Diseño del Script de Poblado Masivo Sintético (*Data Seeding*)**

* **Distinción crítica frente a las pruebas:** El **poblado masivo** tiene como único objetivo preparar el *estado inicial realista y voluminoso* de la base de datos (tablas SQL o archivos CSV/JSON de carga previa) mediante herramientas de generación sintética. No ejecuta flujos de negocio ni valida errores de interfaz; eso corresponde al *Diseño Algorítmico de Pruebas* (`3.6`).  
* **Herramientas recomendadas (aptas para ejecución local/offline en modo Intranet):**  
  * **Faker** (Python: [faker.readthedocs.io](https://faker.readthedocs.io/) / JavaScript: [fakerjs.dev](https://fakerjs.dev/)): Generación programática local con control exacto de rangos numéricos enteros (`random_int(min, max)`), decimales reales (`pyfloat` / `number.float`), textos localizados y semillas reproducibles (`seed`).  
  * **Datafaker** (Java: [datafaker.net](https://www.datafaker.net/)) o **Bogus** (.NET: [github.com/bchavez/Bogus](https://github.com/bchavez/Bogus)): Alternativas locales para ecosistemas JVM y .NET con generación por rangos y expresiones.  
  * **Mockaroo** ([mockaroo.com](https://www.mockaroo.com/)): Utilidad web para diseñar esquemas con rangos numéricos personalizados y exportar datasets estáticos (`SQL`, `CSV`, `JSON`) que luego se versionan en el repositorio para ejecutarse sin internet.  
* **Especificación técnica obligatoria en el documento:**  
  * Tecnología seleccionada ~~y justificación de compatibilidad offline.~~  
  * Orden topológico de inserción respetando llaves foráneas (`FK`) y limpieza idempotente previa (`TRUNCATE ... CASCADE` o equivalente). El *script* se ejecuta con el usuario de migraciones (no con `app_user`) y debe negarse a correr si el entorno es de producción.  
  * **Seguridad en datos sembrados:** Uso obligatorio de *hashes* criptográficos válidos y verificables para credenciales de usuarios sembrados (prohibido almacenar contraseñas en texto plano; el *hash* debe generarse con la librería de *hashing* real, no escribirse a mano) y creación de cuentas de prueba explícitas para **cada rol** del sistema. Estas cuentas existen solo en entornos de prueba.  
  * **Datos deterministas para las pruebas:** los registros que los datasets de `3.6.2` referencian (códigos, precios, existencias, clientes frontera) se siembran con valores **fijos**, no aleatorios, de modo que los resultados esperados (totales, saldos, estados) sean calculables de antemano.  
  * **Tabla de Volumetría y Rangos Sintéticos:** Debe detallar por cada entidad: `Tabla` · `Cantidad de registros` · `Atributos con rango sintético (ej. cantidad entera [1, 50], monto real [10.00, 5000.00])` · `Registros frontera/límite sembrados para apoyar pruebas de RN-XX`. La cantidad indicada debe coincidir con lo que genera el *script*.

## **3.4 Diseño Detallado de Interfaces y Comportamiento**

* **Insumos obligatorios de Etapa 1:** `INT-XX` (APIs ofrecidas y consumidas), `CU-XX` (pasos numerados, flujos alternativos `FA` y excepciones `EX`), `EF-XX` (escenarios de fallo) y `RNF` de seguridad/sesiones.

### **3.4.1 Especificación de Contratos API RESTful (evolución de `INT-XX`)**

* **Interfaces ofrecidas:** por cada una, documentar: `ID (INT-XX)` · `Método HTTP` · `Endpoint/Ruta` · `Roles autorizados (RBAC)` · `Headers requeridos (ej. Authorization: Bearer)` · `Estructura JSON de Request` · `Estructura JSON de Response (éxito)` · `Estructura JSON de Response (error)`, con un formato único para todos los errores (por ejemplo `error_code`, `mensaje`, `detalle`) y un catálogo de `error_code` · `Códigos HTTP de error mapeados exactamente a los EF-XX, EX y controles de seguridad de la Etapa 1`. Deben incluir, cuando apliquen: `400` (solicitud mal formada o valores fuera de rango), `401 Unauthorized` (token ausente, expirado, manipulado o revocado), `403 Forbidden` (privilegios insuficientes), `404`, `409` o `422` (reglas de negocio), `429` (límite de peticiones) y `503` o `5xx` (fallas de infraestructura o de sistemas externos). Una misma clase de error (por ejemplo, un dato que referencia una entidad inexistente) debe tratarse con el mismo código en toda la API. *(Pueden adjuntar archivo OpenAPI/Swagger como anexo).*  
* **Interfaces consumidas (sistemas externos):** documentar `ID (INT-XX)` · `Sistema externo` · `Método y ruta` · `Mecanismo de autenticación saliente` · `Formato de request/response` · `Timeout` · `Política de reintentos` · `Comportamiento del sistema si la interfaz falla o no está disponible (incluido el modo Intranet)` · `Código HTTP o estado que el sistema devuelve al usuario en ese caso`.

### **3.4.2 Diagramas de Secuencia (UML)**

* Elaborar diagramas de secuencia UML para los **4 Casos de Uso Principales** y para el flujo crítico de **autenticación, sesión compartida entre nodos y cierre de sesión/revocación**.  
* Deben mostrar los mensajes síncronos/asíncronos y retornos entre: `Actor` → `PWA` → `Balanceador` → `Nodo de Aplicación` → `Almacén de Sesiones` → `Base de Datos` → `APIs Externas (INT-XX)`. Deben usar fragmentos combinados UML (`alt`, `opt`, `loop`) para representar los flujos alternativos y las excepciones (`FA`, `EX`) y los códigos de error del contrato, y mostrar explícitamente cada operación sobre la base de datos que modifica estado (inserciones, actualizaciones, `COMMIT`/`ROLLBACK`).  
* El diagrama del flujo de sesión debe usar **al menos dos nodos de aplicación**, evidenciando cómo la invalidación de sesión en un nodo impide el uso inmediato del token en cualquier otro nodo.  
* Cuando varios nodos puedan modificar el mismo dato (por ejemplo, una existencia o un saldo), el diagrama debe mostrar el mecanismo que evita condiciones de carrera (transacción con bloqueo, actualización condicionada o restricción de BD) y cómo se traduce su fallo en el código HTTP del contrato.

## **3.5 Diseño de Arquitectura de Información e Interfaz (PWA)**

* **Insumos obligatorios de Etapa 1:** Actores internos y sus roles, **todos los Casos de Uso de la Etapa 1**, `RN-XX` de validación en captura de datos y `RNF` de PWA instalable, seguridad y operación sin conexión.  
* **3.5.1 Mapa del Sitio y Navegación (*Sitemap*):** Jerarquía de vistas y rutas de la aplicación, diferenciando acceso público, autenticado y por roles.  
* **3.5.2 Matriz de Permisos por Rol y Vista:** Tabla cruzando `Actores Internos` × `Vistas / Acciones (Crear, Leer, Actualizar, Eliminar)`.  
* **3.5.3 Wireframes de Baja Fidelidad:** Bocetos estructurales de las pantallas vinculadas a los **4 CU Principales**. Si el proyecto incluye una pantalla de información del entorno (por ejemplo, mostrar el modo activo Internet/Intranet o el estado de los servicios), debe ser de **solo lectura** y accesible solo al rol administrador; el cambio de modo se hace exclusivamente por configuración (`3.2.5`), nunca desde la interfaz. Los wireframes deben indicar qué componentes UI disparan cada acción y mostrar estados clave (carga, error de red/offline PWA, validación de `RN`).  
* **3.5.4 Diseño del Comportamiento Offline y Seguridad Local (PWA):** Estrategia de caché (*Service Workers*: ej. *Cache-First* para estáticos, *Network-First* para API), qué vistas/datos siguen disponibles sin conexión según el `RNF` de PWA, exclusión explícita de datos sensibles/tokens sin cifrar en caché persistente y protocolo de **purga automática de almacenamiento local (`Cache Storage` / `IndexedDB`)** al cerrar sesión o expirar el token (incluyendo cómo se detecta la expiración cuando el dispositivo está sin conexión, por ejemplo al abrir la aplicación). Debe **clasificar cada operación** como disponible solo para lectura sin conexión, encolada para sincronizar al reconectar, o no disponible sin conexión, y definir la estrategia ante conflictos con datos centrales (por ejemplo, existencias que cambiaron mientras el dispositivo estaba desconectado). La PWA requiere un contexto seguro: el origen debe servirse por HTTPS con certificado confiable (ver `3.2.6`).

## **3.6 Diseño Algorítmico de Pruebas Dirigidas por Datos (*Data-Driven Testing*)**

* **Insumos obligatorios de Etapa 1:** `CU-XX` (pasos, `FA`, `EX`), `RF-XX`, `CA-XX.n` (criterios de aceptación), `RN-XX` (valores límite y clases de equivalencia), `INT-XX`, `RNF-XX` y `EF-XX`.

### **3.6.1 Enfoque Metodológico y Herramientas de Ejecución (Locales/Offline)**

A diferencia de las pruebas manuales tradicionales donde se redactan casos repetitivos en prosa, el grupo debe diseñar Pruebas Dirigidas por Datos (Data-Driven Testing). La documentación de las suites sigue las plantillas de ISO/IEC/IEEE 29119-3:2021 (especificación de diseño y de casos de prueba), y la derivación de los datos usa las técnicas de ISO/IEC/IEEE 29119-4:2021 (partición de equivalencia y análisis de valores límite). Esto desacopla la lógica algorítmica de la prueba (pasos, bucles, decisiones y aserciones) de los conjuntos de datos de entrada (Datasets), eliminando cualquier ambigüedad en la fase de ejecución.

* Herramientas recomendadas por nivel de prueba (ejecutables en entorno local/Intranet):  
  * Pruebas Unitarias (lógica de negocio y cálculos de RN): Pytest ([docs.pytest.org](https://docs.pytest.org/)), JUnit 5 ([junit.org/junit5](https://junit.org/junit5/)) o Jest ([jestjs.io](https://jestjs.io/)) mediante pruebas parametrizadas (@pytest.mark.parametrize, @ParameterizedTest, test.each).  
  * Pruebas de Integración y Contratos API (INT-XX): Postman / Newman CLI ([learning.postman.com](https://learning.postman.com/docs/collections/using-newman-cli/command-line-integration-with-newman/)), REST Assured ([rest-assured.io](https://rest-assured.io/)) o Supertest ([github.com/ladjs/supertest](https://github.com/ladjs/supertest)) alimentados con archivos JSON/CSV.  
  * Pruebas Funcionales End-to-End (E2E en navegador/PWA): Playwright ([playwright.dev](https://playwright.dev/)) o Cypress ([cypress.io](https://www.cypress.io/)) para automatizar flujos de usuario con bucles de captura.  
  * Pruebas de Estrés, Carga Masiva y Concurrencia (RNF): Grafana k6 ([grafana.com/docs/k6](https://grafana.com/docs/k6/)), Apache JMeter ([jmeter.apache.org](https://jmeter.apache.org/)) o Locust ([locust.io](https://locust.io/)) para simular decenas o cientos de usuarios ejecutando transacciones simultáneas sobre los datos sembrados en 3.3.4.

### **3.6.2 Estructura Obligatoria de cada Suite Funcional (ST-XX)**

Para cada funcionalidad crítica y caso de uso, el diseño debe presentar tres bloques inseparables:

1. Bloque A — Ficha de Trazabilidad: ID de Suite (ST-XX) · Nivel (Unitaria / API / E2E) · CU-XX · RF-XX y CA-XX.n cubiertos · RN-XX y EF-XX validados · Herramienta.  
2. Bloque B — Guión de Ejecución Atómico (Algoritmo): Instrucciones exactas paso a paso con variables parametrizadas (\${variable}), estructuras de control (PARA CADA elemento EN arreglo, SI condición ENTONCES) y aserciones verificables sin margen de interpretación. Todas las variables que se usan deben haberse asignado en un paso previo. El guión debe restaurar el estado de la BD al estado semilla antes de cada fila del dataset (de modo que ninguna fila dependa del orden de ejecución) y capturar el estado inicial (por ejemplo, existencias y cantidad de documentos) para poder verificar variaciones exactas o la ausencia de cambios.  
3. Bloque C — Matriz de Datasets de Entrada (DS-XX.n): Tabla/arreglo con los valores concretos que alimentan el guion anterior, con columnas separadas para el resultado esperado (código HTTP, valor esperado y código de error esperado), cubriendo obligatoriamente:  
   * Camino feliz (datos válidos).  
   * Valores límite exactos derivados de las RN-XX (frontera inferior, valor inmediatamente inferior y superior a cada frontera, valor válido, frontera superior).  
   * Clases de equivalencia inválidas y combinaciones mixtas (ej. arreglos con códigos correctos e incorrectos en un mismo bucle).  
   * Casos negativos de control de acceso y autenticación, cada uno en su propia fila: petición sin token → 401, token expirado → 401, token manipulado → 401, escalada de privilegios entre roles → 403\.  
   * Fallos de infraestructura o de sistemas externos mapeados a EF-XX: los que puedan simularse con un stub o mock de la dependencia se incluyen como datasets; los que requieran afectar la infraestructura real (caída de BD, nodo o red) se verifican en los protocolos PNF-XX de 3.6.3, y la Tabla E (3.7) indica en cuál.

### **3.6.3 Protocolos de Pruebas No Funcionales, Infraestructura y Seguridad (PNF-XX)**

Cada protocolo se presenta con la siguiente plantilla: Objetivo · RNF / EF / RESTR verificados · Precondiciones (estado inicial y herramientas) · Pasos numerados · Métrica y umbral de aprobación (tomados del RNF correspondiente de la Etapa 1\) · Evidencia a adjuntar.

1. PNF-01 Concurrencia y Rendimiento: Ejecución de carga masiva (k6/JMeter) usando los volúmenes sembrados en 3.3.4, midiendo percentiles de tiempo de respuesta (p95) y tasa de error. Debe incluir peticiones concurrentes desde nodos distintos sobre el mismo dato (por ejemplo, la misma existencia) para verificar que no hay sobreventa ni respuestas 500\.  
2. PNF-02 Tolerancia a Fallos y Sesión Compartida: (a) Detención forzada de un nodo de aplicación en medio de una carga activa, verificando conmutación dentro del tiempo límite del RNF sin pérdida de sesión. (b) Caída forzada de la BD centralizada (detención abrupta del proceso o corte de red, no apagado controlado), verificando la respuesta 503 del EF correspondiente y la recuperación automática al restablecerla. (c) Caída del Almacén de Sesiones, verificando el comportamiento definido en 3.2.4 (cierre seguro o degradación declarada).  
3. PNF-03 Conmutación Internet / Intranet: Cambio de parámetros en .env (sin tocar código) y verificación de operación aislada sin acceso a internet, incluido el comportamiento declarado para cada INT-XX externa (disponible, simulada o diferida).  
4. PNF-04 Instalabilidad Idempotente: Ejecución del script instalador en servidor limpio (midiendo tiempo y pasos manuales) y segunda ejecución consecutiva verificando integridad, permisos y propietario de secretos, y que los datos y usuarios existentes no fueron alterados.  
5. PNF-05 Resiliencia Offline y Purga Local PWA: Desconexión de red en cliente móvil/navegador verificando caché definida en el RNF, el comportamiento de cada operación según la clasificación de 3.5.4 y la limpieza de datos locales sensibles al cerrar sesión.  
6. PNF-06 Seguridad, Control de Acceso y Revocación Distribuida: Verificación de rechazo cruzado de sesión revocada (cierre de sesión en Nodo A y petición inmediata al Nodo B con el mismo token → 401), bloqueo por fuerza bruta (Rate Limiting → 429), rechazo de tráfico HTTP no cifrado y cumplimiento de cabeceras de seguridad / CORS.

## **3.7 Matriz de Trazabilidad de Diseño y Pruebas**

Ampliación de las matrices A, B y C de la Etapa 1 (las definidas en su documento de requisitos) para garantizar cero requisitos huérfanos:

* **Tabla D (Cobertura Funcional y de Datos):** `RF-XX` × `CA-XX.n` × `CU-XX` × `Entidad/Tabla BD` × `Endpoint (INT-XX)` × `Suite/Dataset (ST-XX / DS-XX.n)`. Si un RF no tiene endpoint o no usa BD, se escribe `N/A` con una justificación breve; no se dejan celdas vacías.  
* **Tabla E (Cobertura de Reglas, Fallos, Seguridad y RNF):** `RN-XX / EF-XX / RNF-XX / RESTR-XX` × `Mecanismo de Diseño (DDL / Código / Seguridad / Infra)` × `Prueba que lo verifica (DS-XX.n / PNF-XX)`.

# **4\. Lista de verificación antes de entregar**

- [ ] Todos los IDs de la Etapa 1 (`RF`, `CU`, `FA`, `EX`, `CA`, `RN`, `INT`, `RNF`, `EF`, `RESTR`) coinciden exactamente con los de esta entrega y con su formato numérico (o están justificados en la bitácora de control de cambios).  
- [ ] La carátula, la bitácora de control de cambios y el glosario de términos están incluidos, y el documento usa un solo término para cada concepto.  
- [ ] Cada subsección declara explícitamente sus insumos de la Etapa 1\.  
- [ ] La Sección 3.2 presenta la arquitectura en progresión C4 (*Contexto → Contenedores → Componentes → Despliegue físico*) respetando servidores independientes, sesión centralizada (o justificación de la alternativa sin estado), BD central y funcionamiento dual Internet/Intranet sin cambios de código.  
- [ ] Cada `INT-XX` externa declara su comportamiento en modo Intranet, y se identificaron los puntos únicos de falla con su mitigación o riesgo aceptado.  
- [ ] El diseño transversal de seguridad (`3.2.6`) cubre autenticación (quién emite y quién valida los tokens), TTL, revocación en el Almacén de Sesiones, TLS/HTTPS (con CA interna en Intranet), almacenamiento del token en la PWA, gestión segura de secretos en `.env` y controles OWASP Top 10:2025.  
- [ ] La Sección 3.3 incluye **Modelo de Dominio UML** (con correspondencia completa hacia el modelo relacional), **Modelo Relacional Físico** (con auditoría), **Diccionario de Datos \+ Script DDL** (con principio de mínimo privilegio) y **Script de Poblado Masivo** (con contraseñas hasheadas válidas, roles, rangos sintéticos, datos deterministas para las pruebas y volumetría que coincide con el *script*).  
- [ ] Todas las `INT` de la Etapa 1 tienen su contrato completo: las ofrecidas con ruta, método, roles autorizados, JSON de request, de respuesta y de error, y códigos HTTP mapeados a `EF`, `400`, `401`, `403` y `429`; las consumidas con autenticación, timeout, reintentos y comportamiento ante falla.  
- [ ] Existen diagramas de secuencia UML para los 4 CU principales (con fragmentos `alt` para errores y operaciones de BD explícitas) y para el ciclo completo de autenticación, sesión compartida entre al menos dos nodos y revocación/logout.  
- [ ] La arquitectura de información incluye mapa de navegación, matriz de permisos, wireframes principales, estrategia offline PWA con clasificación de operaciones y purga de caché sensible al cerrar sesión.  
- [ ] Cada `CA-XX.n`, `FA`, `EX` y `RN` está cubierto por un **Guion de Ejecución Atómico (`ST-XX`)** y al menos un **Dataset (`DS-XX.n`)** con valores concretos, incluyendo valores límite inferior y superior y casos negativos `401` (sin token, expirado y manipulado) y `403`, cada uno en su propia fila.  
- [ ] Los guiones restauran el estado de la BD antes de cada fila y capturan el estado inicial antes de verificar variaciones.  
- [ ] Existen protocolos diseñados (`PNF-XX`, con la plantilla completa) para todos los `RNF`, `EF`, `RESTR` y controles de seguridad (`PNF-06`).  
- [ ] Las matrices de trazabilidad **D** y **E** están completas, sin celdas vacías (se usa `N/A` justificado cuando corresponde).  
- [ ] La entrega incluye el `.docx` y el `.pdf`, los diagramas legibles y los artefactos técnicos como archivos adjuntos.

# **5\. Rúbrica de evaluación: Etapa 2 (100 %)**

**Cómo usar los niveles:** cada criterio se califica dentro de una banda continua. *Excelente* corresponde al 90–100 % del puntaje del criterio, Aceptable al 60–89 % y Necesita mejorar a menos del 60 %. Dentro de cada banda, el docente asigna el puntaje según la proporción de elementos exigidos que el documento cumple correctamente.

| Criterio | Excelente (90–100 %) | Aceptable (60–89 %) | Necesita mejorar (menos de 60 %) | Puntaje |
| :---- | :---- | :---- | :---- | :---- |
| **1\. Arquitectura Progresiva C4, Despliegue y Seguridad (20 %)** *(Subpuntos: C4 y despliegue 8 · instalador y `.env` 5 · seguridad transversal 7\)* | Progresión clara C4 (Contexto → Contenedores → Componentes → Despliegue); cumple nodos independientes, sesión central y modos Internet/Intranet (incluida la gestión de cada `INT` externa sin internet); identifica puntos únicos de falla; incluye instalador idempotente, gestión segura de `.env` y diseño transversal de seguridad (tokens, TLS, almacenamiento del token, OWASP). | Arquitectura comprensible pero mezcla niveles C4, o faltan detalles de conmutación Internet/Intranet, sesiones compartidas, instalador, puntos únicos de falla o controles de seguridad. | Viola restricciones de Etapa 1 (monolito, sin nodos independientes), omite niveles C4/seguridad básica o presenta diagramas ambiguos. | / 20 |
| **2\. Dominio UML, BD y Poblado Masivo (20 %)** | Modelo de Dominio UML coherente y con correspondencia completa hacia el Modelo Relacional Físico normalizado con auditoría, Diccionario \+ DDL alineado a `RN` y mínimo privilegio, y diseño completo de seeding offline con hashes válidos, roles, rangos y datos deterministas. | Diagramas correctos pero faltan restricciones `RN`/permisos en DDL, hay desalineación entre dominio y BD, o el diseño de poblado masivo omite rangos, roles o datos límite. | Omite el Modelo de Dominio UML, presenta errores graves de integridad relacional o carece de script de poblado masivo. | / 20 |
| **3\. Contratos de API y Diagramas de Secuencia (15 %)** | Todos los `INT` especificados con rutas, verbos, RBAC, payloads JSON de éxito y de error y códigos HTTP coherentes mapeados a `EF` (`400`/`401`/`403`/`429`); interfaces consumidas con timeout y comportamiento ante falla; diagramas de secuencia UML precisos para los 4 CU principales, con ramas de error, operaciones de BD, sesiones y revocación entre dos nodos. | Contratos API presentes pero faltan roles, códigos de error, payloads de error o criterios consistentes; diagramas de secuencia incompletos, sin ramas alternativas o sin logout/revocación. | Contratos ambiguos (sin formatos JSON ni rutas) o ausencia de diagramas de secuencia. | / 15 |
| **4\. Arquitectura de Información e Interfaz PWA (10 %)** | Sitemap completo, matriz de permisos por rol, wireframes claros de los 4 CU principales y estrategia offline PWA con clasificación de operaciones y purga de datos sensibles al cerrar sesión. | Wireframes y mapa de navegación aceptables, pero falta matriz de permisos o no se detalla el comportamiento/seguridad sin conexión de la PWA. | Pantallas aisladas sin flujo de navegación, sin relación con los CU o ignorando la naturaleza PWA. | / 10 |
| **5\. Diseño Algorítmico de Pruebas (*Data-Driven*), Seguridad y RNF (25 %)** *(Subpuntos: suites `ST`/`DS` 15 · protocolos `PNF-01` a `PNF-06` 10\)* | Guiones atómicos (`ST-XX`) desacoplados de Datasets (`DS-XX.n`), con estado restaurado y capturado, cubriendo todos los `CA`, `FA`, `EX`, valores límite inferior y superior de `RN`, casos `401` (sin token, expirado, manipulado) y `403` por separado y bucles mixtos; protocolos `PNF-01` a `PNF-06` completos con la plantilla (objetivo, pasos, umbral y evidencia). | Casos de prueba escritos pero mezclan lógica con datos, dependen del orden de ejecución, omiten valores límite/casos `401-403` o los protocolos de `RNF`/`PNF-06` son poco detallados. | Casos genéricos en prosa ambigua, sin datasets concretos, sin trazabilidad a `CA` o sin pruebas de infraestructura/seguridad. | / 25 |
| **6\. Continuidad, Trazabilidad y Redacción (10 %)** | Carátula y bitácora de cambios presentes; IDs de Etapa 1 conservados intactos y con su formato; insumos declarados por sección; matrices D y E completas (con `N/A` justificado); glosario aplicado con un término por concepto; sin errores ortográficos o de redacción que dificulten la lectura; siglas definidas. | Errores menores de consistencia en algunos IDs o términos, o matrices con celdas incompletas; redacción aceptable con errores ocasionales. | Cambia IDs de la Etapa 1, rompe la trazabilidad o incumple la estructura solicitada. | / 10 |
| **Nota final** |  |  |  | **/ 100** |

# **Anexos Técnicos de Referencia (Ejemplos Modelo)**

*Nota para los grupos: los siguientes fragmentos ilustran el nivel de precisión técnica esperado usando como ejemplo transversal un **Sistema de Facturación e Inventario**. Los identificadores (`RF`, `CU`, `RN`, `RNF`, `INT`, `EF`, `RESTR`) son **ejemplos**: cada grupo debe usar los de su propia Etapa 1 y adaptar el sistema externo (`INT-05` es un ejemplo, no todos los grupos tendrán una integración fiscal). Los diagramas ASCII son solo ilustrativos; la entrega debe usar una herramienta de diagramación (ver 1.1). Los artefactos de los anexos A.2, A.3, B.2 y B.3 (`.env.example`, `install.sh`, `schema.sql`, `seed_data.py`) fueron ejecutados juntos sobre PostgreSQL 16 y son coherentes entre sí; los grupos deben ajustarlos y probarlos igualmente con su propia pila tecnológica.*

## **Identificadores de ejemplo usados en los anexos**

| ID | Significado en el ejemplo |
| :---- | :---- |
| `RF-02` / `CU-02` | Emitir factura. `CU-02/FA-2a`: el cliente no existe. `CU-02/FA-3a`: SKU inválido o stock insuficiente. |
| `CA-02.1` / `CA-02.2` / `CA-02.3` | Factura emitida con stock descontado / rechazo ante datos inválidos, falta de stock o falta de permisos / factura emitida aunque `INT-05` no esté disponible. |
| `INT-02` / `INT-05` | API ofrecida «Emitir factura» / API consumida del Ministerio de Hacienda para el DTE (sistema externo). |
| `RN-01` a `RN-10` | `RN-01` usuario único · `RN-02` rol válido y `AUDITOR` no emite · `RN-03` código de cliente único · `RN-04` stock nunca negativo · `RN-05` cantidad por línea mayor que 0 · `RN-06` estados válidos de factura · `RN-07` total igual a la suma de los subtotales · `RN-08` límite de crédito entre 0 y 50,000 · `RN-09` precio mayor que 0 · `RN-10` solo se eliminan productos sin movimientos. |
| `RNF-01` / `RNF-03` / `RNF-04` / `RNF-06` | Disponibilidad y tolerancia a fallos / seguridad, control de acceso y revocación / configurabilidad Internet-Intranet / auditoría y trazabilidad. |
| `RESTR-02` / `RESTR-05` | BD centralizada con usuario de mínimo privilegio / sesión compartida entre nodos. |
| `EF-03` / `EF-04` / `EF-05` | Caída de la BD / caída del Almacén de Sesiones / `INT-05` no disponible. |

## **Anexo A: Ejemplo de Arquitectura Progresiva C4, Seguridad e Instalador (Sección 3.2)**

### **A.1 Progresión C4: Nivel 1 (Contexto) → Nivel 2 (Contenedores) → Nivel 3 (Componentes)**

#### **Nivel 1 — Diagrama de Contexto (Vista General: El sistema como caja negra)**

```
   +---------------+           +---------------+           +---------------+
   |     Cajero    |           | Administrador |           |    Auditor    |
   +---------------+           +---------------+           +---------------+
           |                           |                           |
           |                           |                           |
           +---------------------------+---------------------------+
                                       | Emite facturas, gestiona inventario y
                                       | consulta bitácora (HTTPS)
                                       v
             +---------------------------------------------------+
             |     SISTEMA DE FACTURACIÓN E INVENTARIO (PWA)     |
             +---------------------------------------------------+
                        |                               |
  Autentica usuarios    |                               | Envía el DTE (INT-05)
  (OIDC / OAuth 2.0)    |                               | HTTPS; diferible
                        v                               v
         +-----------------------------+   +---------------------------------+
         | Proveedor de Identidad (IdP)|   | API Ministerio de Hacienda (DTE)|
         +-----------------------------+   +---------------------------------+

Sistemas externos (INT-XX) separados del IdP. En Intranet la INT-05 no tiene salida a
internet: se trata en modo DIFERIDO (cola con reintentos), ver A.1 Nivel 2 y C.1.
```

#### **Nivel 2 — Diagrama de Contenedores (Primer *Zoom-in*: Unidades desplegables)**

```
                              [ Cajero / Administrador / Auditor ]
                                                 | usa el navegador
                                                 v
                    +--------------------------------------------------------+
                    |       Frontend PWA (se ejecuta en el navegador)        |
                    |  HTML/JS + Service Worker + Cache Storage / IndexedDB  |
                    +--------------------------------------------------------+

                                                 | HTTPS (443)
                                                 |
                                                 v
                    +--------------------------------------------------------+
                    |              Balanceador / Reverse Proxy               |
                    |          Nginx: TLS + Rate Limiting (por IP)           |
                    +--------------------------------------------------------+
                        | /static/* (entrega la PWA)                      | /api/v1/*
                        |                                                 |
                        v                                                 v
  +------------------------------------------+    +----------------------------------------------+
  |       Servidor de Estáticos / CDN        |    |                 API Backend                  |
  |        (Nginx; local en Intranet)        |    | Nodos de Aplicación 1..N (activos a la vez)  |
  +------------------------------------------+    |             Python / Node / .NET             |
                                                  +----------------------------------------------+
                                                                          |
            +------------------------+------------------------+-----------+------------+
            |                        |                        |                        |
  RESP/TLS + contraseña     SQL/TLS (app_user)          HTTPS (JWKS)            HTTPS (INT-05)
            v                        v                        v                        v
 +---------------------+  +---------------------+  +---------------------+  +---------------------+
 | Almacén de Sesiones |  |    Base de Datos    |  |     Proveedor de    |  |  API Ministerio de  |
 |       (Redis)       |  |     (PostgreSQL)    |  |   Identidad (IdP)   |  |    Hacienda (DTE)   |
 +---------------------+  +---------------------+  +---------------------+  +---------------------+

 Sistema externo a la organización: API de Hacienda (INT-05). En Intranet: DTE_MODO=DIFERIDO.
```

**Decisiones de ejemplo que acompañan al diagrama:**

* **Rate Limiting:** vive **solo en el Balanceador** (por IP); la API no lo repite. Al excederlo responde `429` (ver C.1).  
* **Sistemas externos separados del IdP:** el IdP (identidad) y la API de Hacienda (`INT-05`, negocio) son elementos distintos con propósitos distintos.  
* **Tratamiento de `INT-05` según el modo (3.2.4):**

| Modo | DTE\_MODO | Comportamiento |
| :---- | :---- | :---- |
| Internet | `DIRECTO` | La API envía el DTE a Hacienda (timeout 5 s, 3 reintentos). Si falla, la factura queda `PENDIENTE` y una cola con reintentos la reenvía. |
| Intranet (sin salida a internet) | `DIFERIDO` | La API no intenta salir: toda factura se emite con `dte_estado = PENDIENTE` y queda en cola hasta que exista una salida autorizada. |
| Pruebas | `STUB` | Un simulador local responde en lugar de Hacienda. |

*La validez fiscal de emitir con DTE pendiente depende de la normativa vigente; cada grupo debe confirmar esta regla con su enunciado.*

#### **Nivel 3 — Diagrama de Componentes (Segundo *Zoom-in*: Interior del Contenedor API Backend)**

```
  CONTENEDOR: API BACKEND (Nodo de Aplicación)
+----------------------------------------------------------------+
| [Petición HTTPS desde el Balanceador]                          |
|                              |                                 |
|                              v                                 |      +--------------------------+
|   +--------------------------------------------------------+   |      |   Almacén de Sesiones    |
|   |                Middleware de Seguridad                 |--------->|   (Redis: lista negra)   |
|   | 1. Firma y exp. del JWT (clave pública del IdP)        |   |      +--------------------------+
|   | 2. Lista negra de revocados (Almacén de Sesiones)      |   |      +--------------------------+
|   | 3. Autorización por rol (RBAC)                         |--------->|  Proveedor de Identidad  |
|   +--------------------------------------------------------+   |      |     (JWKS, en caché)     |
|                              |                                 |      +--------------------------+
|                              v                                 |
|   +--------------------------------------------------------+   |
|   |      Controladores REST (FacturasController, ...)      |   |
|   |   Validación de esquema JSON y mapeo a códigos HTTP    |   |
|   +--------------------------------------------------------+   |
|                              |                                 |
|                              v                                 |
|   +--------------------------------------------------------+   |
|   |       Servicios de Dominio (FacturacionService)        |   |
|   |       Reglas RN-XX, transacción y stock atómico        |   |
|   +--------------------------------------------------------+   |
|                +-------------------------+                     |
|                |                         |                     |
|                v                         v                     |
|   +--------------------------+  +--------------------------+   |
|   |    Repositorios / ORM    |  |Adaptador Externo (INT-05)|   |
|   |    SQL parametrizado     |  |timeout 5 s, 3 reintentos;|   |
|   +--------------------------+  | si falla: DTE PENDIENTE  |   |
|                                 +--------------------------+   |
+----------------------------------------------------------------+
                 |                             |
                 |                             |
                 v                             v
      +----------------------+   +----------------------------+
      | PostgreSQL (SQL/TLS) |   | API Ministerio de Hacienda |
      +----------------------+   +----------------------------+
```

#### **Nivel 3 — Diagrama de Componentes (Interior del Contenedor Frontend PWA)**

```
  CONTENEDOR: FRONTEND PWA (navegador)
+----------------------------------------------------------------+
|   +--------------------------------------------------------+   |
|   |       Vistas y Rutas (Sitemap, guardas por rol)        |   |
|   +--------------------------------------------------------+   |
|                                |                               |
|                                v                               |
|   +--------------------------------------------------------+   |
|   |                    Gestor de Estado                    |   |
|   |    (datos de pantalla; token de acceso en memoria)     |   |
|   +--------------------------------------------------------+   |
|                                |                               |
|                                v                               |
|   +--------------------------------------------------------+   |
|   |             Cliente HTTP con interceptores             |   |
|   |  agrega Bearer; renueva con refresh (cookie HttpOnly)  |   |
|   +--------------------------------------------------------+   |
|                                |                               |
|                                v                               |
|   +--------------------------------------------------------+   |
|   |                     Service Worker                     |   |      Balanceador
|   |     Cache-First (estáticos) / Network-First (API)      |--------> (HTTPS)
|   +--------------------------------------------------------+   |
|                  |                           |                 |
|                  v                           v                 |
|   +----------------------------+  +------------------------+   |
|   |       Cache Storage        |  |       IndexedDB        |   |
|   |  (estáticos y respuestas)  |  |(cola de sincronización)|   |
|   +----------------------------+  +------------------------+   |
+----------------------------------------------------------------+

  Al cerrar sesión o expirar el token: purga de Cache Storage e IndexedDB (3.5.4).
```

*Los diagramas de componentes de esta sección dibujan todas las dependencias de cada componente (por ejemplo, el middleware de seguridad consulta el Almacén de Sesiones y el IdP). **Decisión de ejemplo sobre el token en la PWA:** el access token se guarda solo en memoria (se pierde al recargar y se renueva) y el refresh token en una cookie `HttpOnly; Secure; SameSite=Strict`; así un XSS no puede leer el refresh token y `SameSite` mitiga CSRF.*

### **A.2 Archivo `.env.example` para conmutación Internet / Intranet sin cambios de código (Sección 3.2.5)**

```
# MODO DE OPERACIÓN: "INTERNET" | "INTRANET"  (RNF-04)
APP_ENV_MODE=INTRANET
# ENTORNO: "PRODUCCION" | "PRUEBAS" | "DESARROLLO"  (seed_data.py solo corre en PRUEBAS o DESARROLLO)
APP_ENTORNO=PRODUCCION
APP_FQDN=facturacion.empresa.local

# BASE DE DATOS CENTRALIZADA - USUARIO DE APLICACIÓN CON MÍNIMO PRIVILEGIO, CON TLS (RESTR-02)
DB_HOST=10.10.20.50
DB_PORT=5432
DB_NAME=facturacion_db
DB_USER=app_user
DB_PASS=__DB_PASS_GENERAR__
DB_SSLMODE=verify-full
DB_SSLROOTCERT=/etc/ssl/sistema/ca-raiz.crt

# ALMACÉN DE SESIONES Y LISTA DE TOKENS REVOCADOS, CON CONTRASEÑA Y TLS (RESTR-05)
REDIS_HOST=10.10.20.51
REDIS_PORT=6379
REDIS_PASS=__REDIS_PASS_GENERAR__
REDIS_TLS=true
REDIS_CA_FILE=/etc/ssl/sistema/ca-raiz.crt

# TOKENS (RNF-03): los emite el IdP; la API valida la firma con la clave pública (JWKS) del IdP,
# por eso NO existe JWT_SECRET. Los TTL deben coincidir con los configurados en el IdP.
AUTH_ISSUER=https://10.10.20.52:8443/realms/empresa
AUTH_JWKS_URL=https://10.10.20.52:8443/realms/empresa/protocol/openid-connect/certs
AUTH_AUDIENCE=facturacion-api
AUTH_ACCESS_TTL_MIN=15
AUTH_REFRESH_TTL_HOURS=8
# TTL de la sesión en el Almacén = vida del refresh token (8 h * 3600). La entrada de revocación
# de un token en la lista negra dura lo que le reste de vida a ese token.
SESSION_TTL_SECONDS=28800
CORS_ALLOWED_ORIGINS=https://facturacion.empresa.local

# CDN / ESTÁTICOS SEGÚN MODO: en INTERNET puede ser externo; en INTRANET es un servidor interno
CDN_ASSETS_URL=https://10.10.20.10/static-assets

# INT-05 (Ministerio de Hacienda, DTE): "DIRECTO" | "DIFERIDO" (cola con reintentos) | "STUB" (simulador local)
DTE_MODO=DIFERIDO
HACIENDA_API_URL=
HACIENDA_API_TOKEN=__PROPORCIONADO_POR_HACIENDA__
HACIENDA_TIMEOUT_MS=5000
HACIENDA_MAX_REINTENTOS=3
```

**Decisiones de ejemplo que acompañan al archivo:**

* **Quién emite y quién valida los tokens:** los emite el IdP y la API los valida con la clave pública del IdP (`AUTH_JWKS_URL`). Por eso **no existe `JWT_SECRET`**: un secreto compartido solo corresponde cuando la propia API firma los tokens.  
* **TTL:** `AUTH_ACCESS_TTL_MIN` y `AUTH_REFRESH_TTL_HOURS` deben coincidir con el IdP. `SESSION_TTL_SECONDS` iguala la vida del *refresh token* (8 h × 3600). Cada entrada de revocación en el Almacén de Sesiones dura lo que le reste de vida al token revocado, y se elimina sola.  
* **Secretos:** `DB_PASS` y `REDIS_PASS` usan *placeholders* **distintos** y los genera `install.sh`; `HACIENDA_API_TOKEN` lo entrega el proveedor y no se genera.  
* **TLS y credenciales hacia los servicios compartidos:** `DB_SSLMODE=verify-full` y `REDIS_TLS=true` con la CA interna; Redis exige contraseña porque guarda la lista de revocación.  
* **Ruta del IdP:** `/realms/...` corresponde a Keycloak 17 o posterior; en versiones anteriores la ruta lleva el prefijo `/auth/realms/...`. Indique la versión en el documento.  
* **Ejecución según entorno:** `APP_ENTORNO` evita que el *script* de poblado corra en producción (ver B.3).

### **A.3 Script Instalador Idempotente y Seguro (`install.sh` — Sección 3.2.5)**

Estructura de archivos que el instalador espera encontrar junto a él: `install.sh`, `.env.example`, `db/schema.sql`.

```
#!/usr/bin/env bash
# install.sh - Instalador idempotente (Sección 3.2.5). Se ejecuta como root, nodo por nodo.
#   Primer nodo : ADMIN_DATABASE_URL=postgresql://migrador:***@10.10.20.50/facturacion_db ./install.sh --primer-nodo
#   Otros nodos : copiar antes el .env del primer nodo (canal seguro) y ejecutar ./install.sh
#   Opción --dev: certificado autofirmado SOLO para desarrollo/pruebas.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/sistema}";   SSL_DIR="${SSL_DIR:-/etc/ssl/sistema}"
APP_USER="${APP_USER:-sistema}";      SERVICE="${SERVICE:-sistema-api.service}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:8080/api/v1/salud}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PRIMER_NODO=no; DEV=no
for arg in "$@"; do
  case "$arg" in --primer-nodo) PRIMER_NODO=si ;; --dev) DEV=si ;;
    *) echo "Opción desconocida: $arg" >&2; exit 64 ;; esac
done
leer_env() { grep -E "^$1=" "$APP_DIR/.env" | head -n1 | cut -d= -f2-; }

echo "[1/5] Verificando dependencias y usuario de servicio..."
for cmd in openssl psql systemctl curl; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "ERROR: falta '$cmd'. Instálelo con el gestor de paquetes." >&2; exit 1; }
done
id "$APP_USER" >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$APP_DIR" "$SSL_DIR"

echo "[2/5] Configurando .env y secretos (solo si no existe)..."
if [ ! -f "$APP_DIR/.env" ]; then
  [ "$PRIMER_NODO" = si ] || { echo "ERROR: falta $APP_DIR/.env. Cópielo del primer nodo por canal seguro." >&2; exit 1; }
  install -m 600 "$SCRIPT_DIR/.env.example" "$APP_DIR/.env"
  sed -i "s|__DB_PASS_GENERAR__|$(openssl rand -hex 24)|; s|__REDIS_PASS_GENERAR__|$(openssl rand -hex 24)|" "$APP_DIR/.env"
fi
chown "$APP_USER:$APP_USER" "$APP_DIR/.env"; chmod 600 "$APP_DIR/.env"
if grep -q '_GENERAR__' "$APP_DIR/.env"; then echo "ERROR: quedan secretos sin generar en .env" >&2; exit 1; fi

echo "[3/5] Base de datos: rol app_user y migración (una sola vez, en el primer nodo)..."
if [ "$PRIMER_NODO" = si ]; then
  : "${ADMIN_DATABASE_URL:?Defina ADMIN_DATABASE_URL (usuario de migraciones, NO app_user)}"
  DB_APP_PASS="$(leer_env DB_PASS)"; export DB_APP_PASS
  psql "$ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -q <<'SQL'
\set app_pass `printenv DB_APP_PASS`
SELECT format('CREATE ROLE app_user LOGIN PASSWORD %L', :'app_pass')
 WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_user') \gexec
SELECT format('ALTER ROLE app_user PASSWORD %L', :'app_pass') \gexec
SQL
  unset DB_APP_PASS
  psql "$ADMIN_DATABASE_URL" -v ON_ERROR_STOP=1 -q -f "$SCRIPT_DIR/db/schema.sql"
else
  echo "      (omitido: la migración ya la ejecutó el primer nodo)"
fi

echo "[4/5] Certificados TLS según el modo de operación..."
MODO="$(leer_env APP_ENV_MODE)"; FQDN="$(leer_env APP_FQDN)"
if [ "$DEV" = si ]; then                                       # desarrollo: autofirmado CON subjectAltName
  [ -f "$SSL_DIR/server.crt" ] || openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout "$SSL_DIR/server.key" -out "$SSL_DIR/server.crt" \
    -subj "/CN=$FQDN" -addext "subjectAltName=DNS:$FQDN"
elif [ -f "$SSL_DIR/server.crt" ] && [ -f "$SSL_DIR/server.key" ]; then
  openssl x509 -checkend 2592000 -noout -in "$SSL_DIR/server.crt" >/dev/null \
    || echo "AVISO: el certificado vence en menos de 30 días."
else                                                           # producción: se pide a la CA, no se autofirma
  case "$MODO" in
    INTRANET) [ -f "$SSL_DIR/server.key" ] || openssl req -new -newkey rsa:2048 -nodes \
                -keyout "$SSL_DIR/server.key" -out "$SSL_DIR/server.csr" \
                -subj "/CN=$FQDN" -addext "subjectAltName=DNS:$FQDN"
              echo "Firme $SSL_DIR/server.csr con la CA interna, copie server.crt y ca-raiz.crt a $SSL_DIR y repita." >&2 ;;
    *)        echo "Obtenga un certificado público (p. ej. ACME) en $SSL_DIR/server.crt y server.key y repita." >&2 ;;
  esac
  chmod 600 "$SSL_DIR"/server.key 2>/dev/null || true
  exit 2
fi
chmod 600 "$SSL_DIR/server.key"

echo "[5/5] Reinicio del nodo local y verificación de salud (nodo por nodo, nunca todos a la vez)..."
systemctl restart "$SERVICE"
for _ in $(seq 1 30); do
  if curl -fsS "$HEALTH_URL" >/dev/null 2>&1; then echo "Instalación completada."; exit 0; fi
  sleep 2
done
echo "ERROR: el servicio no respondió en $HEALTH_URL; NO continúe con el siguiente nodo." >&2; exit 1
```

**Cómo cumple los requisitos de 3.2.5:**

* **Idempotencia:** el `.env` y los secretos solo se generan si el archivo no existe; `CREATE ROLE` solo se ejecuta si el rol no existe (y la contraseña se resincroniza desde el `.env`); `schema.sql` usa `IF NOT EXISTS`; el certificado no se regenera si ya existe. Ejecutarlo dos veces seguidas deja el mismo `.env`.  
* **Secretos:** se generan **todos** los secretos aleatorios (`DB_PASS`, `REDIS_PASS`) y el script se detiene si queda algún *placeholder*. La contraseña llega a `psql` por variable de entorno, no por línea de comandos ni por interpolación en el SQL.  
* **Mínimo privilegio y orden:** el rol `app_user` se crea **antes** de aplicar el DDL, con el usuario de migraciones (`ADMIN_DATABASE_URL`), que nunca es `app_user`.  
* **Varios nodos:** la migración corre **una sola vez** (`--primer-nodo`); los demás nodos reciben el `.env` por canal seguro. El reinicio es **nodo por nodo** con verificación de salud, para no interrumpir el servicio; si un nodo no responde, el script se detiene y no se debe continuar con el siguiente.  
* **Propietario y permisos:** `.env` con propietario `sistema` y `chmod 600`; la llave privada TLS con `chmod 600`.  
* **Modo Internet/Intranet:** en producción el script **no autofirma**. En Intranet genera la llave y una solicitud de firma (CSR con `subjectAltName`) para la CA interna; en Internet pide el certificado público. El autofirmado (con `subjectAltName`) solo existe con `--dev`, porque un *Service Worker* no se registra con certificados no confiables.  
* **Alcance:** el instalador no instala PostgreSQL, Redis ni el IdP (se asumen desplegados según 3.2.4); la contraseña `REDIS_PASS` debe aplicarse también en el servidor Redis.

## **Anexo B: Ejemplo de Dominio UML, Relacional Físico, DDL y Poblado Masivo (Sección 3.3)**

### **B.1 Modelo de Dominio UML (Representación estructural — Sección 3.3.1)**

```
                                  +------------------------------+            +------------------------------+
                                  |           Cliente            |            |        BitacoraEvento        |
                                  +------------------------------+            +------------------------------+
                                  | - codigoCliente              |            | - evento                     |
                                  | - nombreCompleto             |            | - entidad                    |
                                  | - limiteCredito              |            | - fechaHora                  |
                                  +------------------------------+            | - ipOrigen                   |
                                                  | 1                         +------------------------------+
+--------------------+                            | realiza                                   | 0..*
|  <<enumeration>>   |                            v 0..*                                      | genera
|   EstadoFactura    |            +------------------------------+                            | 0..1
+--------------------+            |           Factura            |            +------------------------------+
| BORRADOR           |            +------------------------------+            |           Usuario            |
| EMITIDA            |<--estado---| - numeroFactura              | emite      +------------------------------+
| ANULADA            |            | - fechaEmision               |0..*-------1| - username                   |
+--------------------+            | - totalNeto                  |            | - rol: RolUsuario            |
                                  | - estado: EstadoFactura      |            | - activo                     |
+--------------------+            | - estadoDte: EstadoDte       |            +------------------------------+
|  <<enumeration>>   |<-estadoDte-| - ipOrigen                   |                            |  rol
|     EstadoDte      |            +------------------------------+                            v
+--------------------+                            <> 1                        +------------------------------+
| PENDIENTE          |                            |  (composición)            |       <<enumeration>>        |
| ENVIADO            |                            v 1..*                      |          RolUsuario          |
| RECHAZADO          |            +------------------------------+            +------------------------------+
+--------------------+            |        DetalleFactura        |            | ADMIN                        |
                                  +------------------------------+            | CAJERO                       |
                                  | - cantidad                   |            | AUDITOR                      |
                                  | - precioUnitarioAplicado     |            +------------------------------+
                                  | - subtotalLinea              |
                                  +------------------------------+
                                                  | 0..*
                                                  | referencia
                                                  v 1
                                  +------------------------------+
                                  |           Producto           |
                                  +------------------------------+
                                  | - codigoSku                  |
                                  | - nombre                     |
                                  | - precioActual               |
                                  | - stockDisponible            |
                                  +------------------------------+
```

**Correspondencia dominio → modelo relacional** (todo concepto del dominio tiene tabla; los nombres que cambian se documentan aquí):

| Concepto del dominio | Tabla | Atributos que cambian de nombre | Relaciones → columna |
| :---- | :---- | :---- | :---- |
| `Cliente` | `clientes` | `codigoCliente → codigo, nombreCompleto → nombre_completo, limiteCredito → limite_credito` | — |
| `Factura` | `facturas` | `fechaEmision → creada_en, totalNeto → total, estadoDte → dte_estado, ipOrigen → ip_origen; numeroFactura → numero_factura (generado por secuencia)` | `realiza → cliente_id; emite → emitida_por` |
| `DetalleFactura` | `detalle_factura` | `precioUnitarioAplicado → precio_unitario_aplicado, subtotalLinea → subtotal_linea` | composición → factura\_id; referencia → producto\_id |
| `Producto` | `productos` | `codigoSku → sku, precioActual → precio, stockDisponible → stock` | — |
| `Usuario` | `usuarios` | — | — |
| `BitacoraEvento` | `bitacora_eventos` | `fechaHora → creado_en, ipOrigen → ip_origen` | `genera → usuario_id` |
| `<<enumeration>>` `RolUsuario`, `EstadoFactura`, `EstadoDte` | restricciones `CHECK` | — | `rol, estado, dte_estado` |

### **B.2 Diccionario de Datos, DDL y Mínimo Privilegio (`schema.sql` — Secciones 3.3.2 y 3.3.3)**

*Fragmento del diccionario (el documento entregado debe cubrir todas las columnas de todas las tablas).*

| Tabla / Columna | Tipo / Longitud | Nulo | Restricción Física | RN Relacionada | Descripción |
| :---- | :---- | :---- | :---- | :---- | :---- |
| `usuarios.id` | `INTEGER (identidad)` | NO | `PK` | — | Identificador interno del usuario. |
| `usuarios.username` | `VARCHAR(50)` | NO | `UNIQUE` | `RN-01` | Nombre de usuario único para autenticación. |
| `usuarios.password_hash` | `VARCHAR(255)` | NO | `NOT NULL` | `RNF-03` | Hash criptográfico (`Argon2id`/`bcrypt`); nunca texto plano. |
| `usuarios.rol` | `VARCHAR(20)` | NO | `CHECK (rol IN ('ADMIN','CAJERO','AUDITOR'))` | `RN-02` | Rol para control de acceso (`RBAC`). |
| `clientes.codigo` | `VARCHAR(15)` | NO | `UNIQUE` | `RN-03` | Código único de negocio del cliente. |
| `clientes.limite_credito` | `DECIMAL(12,2)` | NO | `CHECK (BETWEEN 0 AND 50000), DEFAULT 0` | `RN-08` | Límite de crédito dentro del rango válido. |
| `productos.sku` | `VARCHAR(20)` | NO | `UNIQUE` | — | Código único del producto. |
| `productos.precio` | `DECIMAL(10,2)` | NO | `CHECK (precio > 0)` | `RN-09` | Precio de lista vigente. |
| `productos.stock` | `INTEGER` | NO | `CHECK (stock >= 0)` | `RN-04` | Existencia física; impide inventario negativo. |
| `facturas.numero_factura` | `VARCHAR(20)` | NO | `UNIQUE, DEFAULT generado con la secuencia seq_numero_factura` | — | Número legible de la factura (`F-000123`). |
| `facturas.cliente_id` | `INTEGER` | NO | `FK -> clientes(id) ON DELETE RESTRICT` | — | Cliente al que se factura. |
| `facturas.emitida_por` | `INTEGER` | NO | `FK -> usuarios(id) ON DELETE RESTRICT` | `RNF-06` | Usuario que ejecutó la transacción (auditoría). |
| `facturas.estado` | `VARCHAR(15)` | NO | `CHECK (estado IN ('BORRADOR','EMITIDA','ANULADA'))` | `RN-06` | Ciclo de vida; las facturas se **anulan**, no se eliminan. |
| `facturas.total` | `DECIMAL(12,2)` | NO | `CHECK (total >= 0)` | `RN-07` | Suma de subtotales; la igualdad la garantiza el Servicio de Dominio. |
| `facturas.dte_estado` | `VARCHAR(15)` | NO | `CHECK (IN ('PENDIENTE','ENVIADO','RECHAZADO')), DEFAULT 'PENDIENTE'` | — | Estado del envío del DTE (`INT-05`, `EF-05`). |
| `facturas.modificada_por`, `modificada_en`, `ip_origen` | `INTEGER FK, TIMESTAMPTZ, INET` | SÍ | `FK -> usuarios(id)` | `RNF-06` | Auditoría de cambios (junto con `creada_en`). |
| `detalle_factura.cantidad` | `INTEGER` | NO | `CHECK (cantidad > 0)` | `RN-05` | Unidades de la línea. |
| `detalle_factura.subtotal_linea` | `DECIMAL(12,2)` | NO | `CHECK (= cantidad * precio_unitario_aplicado)` | `RN-07` | Subtotal de la línea. |
| `bitacora_eventos.*` | varios | — | `FK -> usuarios(id) (nulo si no hay usuario)` | `RNF-06` | Bitácora de eventos críticos, de solo adición. |

```
-- schema.sql (PostgreSQL 13+) - Idempotente. Ejecutar con el usuario de MIGRACIONES, nunca con app_user.
-- Precondición: el rol app_user ya existe (lo crea install.sh antes de este script).
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_user') THEN
        RAISE EXCEPTION 'El rol app_user no existe: ejecute install.sh --primer-nodo';
    END IF;
END $$;

CREATE SEQUENCE IF NOT EXISTS seq_numero_factura;

CREATE TABLE IF NOT EXISTS usuarios (
    id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,                                      -- RN-01
    password_hash VARCHAR(255) NOT NULL,                                             -- RNF-03
    rol           VARCHAR(20)  NOT NULL CHECK (rol IN ('ADMIN','CAJERO','AUDITOR')), -- RN-02
    activo        BOOLEAN      NOT NULL DEFAULT TRUE,
    creado_en     TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS clientes (
    id              INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo          VARCHAR(15)   NOT NULL UNIQUE,                                   -- RN-03
    nombre_completo VARCHAR(120)  NOT NULL,
    limite_credito  DECIMAL(12,2) NOT NULL DEFAULT 0.00
                    CHECK (limite_credito BETWEEN 0.00 AND 50000.00),                -- RN-08
    creado_en       TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS productos (
    id        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku       VARCHAR(20)   NOT NULL UNIQUE,
    nombre    VARCHAR(100)  NOT NULL,
    precio    DECIMAL(10,2) NOT NULL CHECK (precio > 0),                             -- RN-09
    stock     INTEGER       NOT NULL CHECK (stock >= 0),                             -- RN-04
    creado_en TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS facturas (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero_factura VARCHAR(20) NOT NULL UNIQUE
                   DEFAULT ('F-' || lpad(nextval('seq_numero_factura')::text, 6, '0')),
    cliente_id     INTEGER NOT NULL REFERENCES clientes(id) ON DELETE RESTRICT,
    emitida_por    INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,      -- auditoría
    estado         VARCHAR(15) NOT NULL
                   CHECK (estado IN ('BORRADOR','EMITIDA','ANULADA')),               -- RN-06
    total          DECIMAL(12,2) NOT NULL DEFAULT 0.00 CHECK (total >= 0),           -- RN-07 (servicio)
    dte_estado     VARCHAR(15) NOT NULL DEFAULT 'PENDIENTE'
                   CHECK (dte_estado IN ('PENDIENTE','ENVIADO','RECHAZADO')),        -- INT-05
    dte_intentos   SMALLINT NOT NULL DEFAULT 0,
    creada_en      TIMESTAMPTZ NOT NULL DEFAULT now(),                               -- auditoría
    modificada_por INTEGER REFERENCES usuarios(id) ON DELETE RESTRICT,               -- auditoría
    modificada_en  TIMESTAMPTZ,                                                      -- auditoría
    ip_origen      INET                                                              -- auditoría
);

CREATE TABLE IF NOT EXISTS detalle_factura (
    id                      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    factura_id              INTEGER NOT NULL REFERENCES facturas(id)  ON DELETE RESTRICT,
    producto_id             INTEGER NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    cantidad                INTEGER NOT NULL CHECK (cantidad > 0),                   -- RN-05
    precio_unitario_aplicado DECIMAL(10,2) NOT NULL CHECK (precio_unitario_aplicado > 0),
    subtotal_linea          DECIMAL(12,2) NOT NULL,
    CONSTRAINT ck_subtotal CHECK (subtotal_linea = cantidad * precio_unitario_aplicado),
    CONSTRAINT uq_detalle UNIQUE (factura_id, producto_id)
);

CREATE TABLE IF NOT EXISTS bitacora_eventos (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id  INTEGER REFERENCES usuarios(id) ON DELETE RESTRICT,  -- NULL si el usuario no se identificó
    evento      VARCHAR(40) NOT NULL,        -- p. ej. LOGIN_FALLIDO, FACTURA_EMITIDA, FACTURA_ANULADA
    entidad     VARCHAR(30),
    entidad_id  INTEGER,
    ip_origen   INET,
    creado_en   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_facturas_cliente    ON facturas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_facturas_creada_en  ON facturas(creada_en);
CREATE INDEX IF NOT EXISTS idx_facturas_dte_pend   ON facturas(id) WHERE dte_estado = 'PENDIENTE';
CREATE INDEX IF NOT EXISTS idx_detalle_factura     ON detalle_factura(factura_id);
CREATE INDEX IF NOT EXISTS idx_detalle_producto    ON detalle_factura(producto_id);

-- Mínimo privilegio para los nodos de aplicación (RESTR-02)
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT  USAGE  ON SCHEMA public TO app_user;
REVOKE ALL ON ALL TABLES    IN SCHEMA public FROM app_user;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM app_user;
GRANT SELECT, INSERT, UPDATE ON usuarios, clientes, productos, facturas, detalle_factura TO app_user;
GRANT SELECT, INSERT         ON bitacora_eventos TO app_user;   -- bitácora de solo adición
GRANT DELETE                 ON productos TO app_user;          -- RN-10: único borrado permitido
GRANT USAGE ON SEQUENCE seq_numero_factura TO app_user;         -- el DEFAULT de numero_factura lo invoca
```

**Notas de diseño:** las marcas de tiempo usan `TIMESTAMPTZ` (correcto en varios nodos y para auditoría); la identidad usa `GENERATED ... AS IDENTITY` en lugar de `SERIAL`; `DELETE` solo se concede sobre productos (RN-10) y la bitácora admite solo SELECT e INSERT; las facturas se anulan por cambio de estado; se revoca CREATE sobre el esquema público (en PostgreSQL 14 o anterior PUBLIC lo tiene por defecto).

### **B.3 Diseño del Script de Poblado Masivo Sintético (`seed_data.py` — Sección 3.3.4)**

* **Herramienta elegida:** Python 3 \+ **Faker** (`pip install faker bcrypt psycopg2-binary`, ejecución 100 % local/offline). `Faker` no incluye un *locale* de El Salvador; se usa `es_MX` para nombres en español.  
* **Tabla de volumetría y rangos sintéticos** (las cantidades coinciden con lo que genera el *script*):

| Tabla | Cantidad de registros | Atributos con rango sintético | Registros frontera / deterministas sembrados |
| :---- | :---- | :---- | :---- |
| `usuarios` | 3 | — (uno por rol, con *hash* generado en la ejecución) | `admin_test`, `cajero_test`, `auditor_test` |
| `clientes` | 1,002 | `limite_credito` real en \[100.00, 15,000.00\] | `CLI-LIM-MIN` (0.00), `CLI-LIM-MAX` (50,000.00) para `RN-08`; `CLI-00015` fijo (5,000.00) usado por `ST-02` |
| `productos` | 503 | `precio` real en \[1.50, 500.00\]; `stock` entero en \[0, 500\] | `PROD-101` (15.00; 1,000), `PROD-102` (15.00; 1,000), `PROD-LIM-STOCK` (20.00; 5\) para `RN-04` |
| `facturas` | 5,000 | fecha dentro del año previo a 2026-01-01; 95 % `EMITIDA`, 5 % `ANULADA` | — |
| `detalle_factura` | ≈ 12,500 | 1 a 4 líneas por factura; `cantidad` entera en \[1, 5\] | — (el total exacto depende de la semilla) |

* **Datos deterministas:** los registros que citan los datasets de `ST-02` tienen valores **fijos** (no aleatorios), de modo que `PROD-101` × 2 \+ `PROD-102` × 1 \= 2 × 15.00 \+ 15.00 \= **45.00** y `PROD-LIM-STOCK` × 5 \= **100.00** sean calculables de antemano. Las facturas históricas no descuentan existencias (el estado semilla se siembra directamente).  
* **Seguridad:** el *hash* de las cuentas de prueba se calcula en cada ejecución con la librería `bcrypt` (nunca se escribe a mano); la contraseña de prueba (`ClaveSegura2026!`) es conocida, así que el *script* se niega a correr si `APP_ENTORNO` no es `PRUEBAS` o `DESARROLLO`. Se ejecuta con el usuario de migraciones, no con `app_user`, porque `TRUNCATE` está fuera del mínimo privilegio.

```py
#!/usr/bin/env python3
"""seed_data.py - Poblado sintético reproducible (Sección 3.3.4).
Requisitos:  pip install faker bcrypt psycopg2-binary      (100 % local, sin internet)
Uso:         APP_ENTORNO=PRUEBAS ADMIN_DATABASE_URL=postgresql://migrador:***@host/db python seed_data.py
"""
import os, random, sys
from datetime import datetime, timedelta, timezone

import bcrypt
import psycopg2
from faker import Faker
from psycopg2.extras import execute_values

SEMILLA = 2026
CLAVE_PRUEBA = "ClaveSegura2026!"           # solo para cuentas de prueba
N_CLIENTES, N_PRODUCTOS, N_FACTURAS = 1000, 500, 5000

fake = Faker("es_MX")    # Faker no ofrece locale es_SV; es_MX genera nombres en español
Faker.seed(SEMILLA)      # semilla fija: el poblado es reproducible
random.seed(SEMILLA)


def validar_entorno():
    """Lista blanca: el seed borra datos y crea cuentas conocidas, así que por defecto NO corre."""
    entorno = os.environ.get("APP_ENTORNO", "").upper()
    if entorno not in ("PRUEBAS", "DESARROLLO"):
        sys.exit(f"ABORTADO: APP_ENTORNO='{entorno}'. El seed solo corre en PRUEBAS o DESARROLLO.")
    if "ADMIN_DATABASE_URL" not in os.environ:
        sys.exit("ABORTADO: defina ADMIN_DATABASE_URL (usuario de migraciones, NO app_user).")
    return os.environ["ADMIN_DATABASE_URL"]


def generar_usuarios():
    # El hash se calcula con la librería real en cada ejecución: nunca se escribe a mano.
    h = bcrypt.hashpw(CLAVE_PRUEBA.encode(), bcrypt.gensalt(rounds=12)).decode()
    return [("admin_test", h, "ADMIN"), ("cajero_test", h, "CAJERO"), ("auditor_test", h, "AUDITOR")]


def generar_clientes():
    # Registros fijos (frontera y apoyo a pruebas): valores deterministas, no aleatorios.
    filas = [("CLI-LIM-MIN", "Cliente Limite Min", 0.00),        # RN-08, frontera inferior
             ("CLI-LIM-MAX", "Cliente Limite Max", 50000.00)]    # RN-08, frontera superior
    for i in range(1, N_CLIENTES + 1):
        if i == 15:
            filas.append(("CLI-00015", "Cliente Prueba Quince", 5000.00))   # usado por ST-02
        else:
            filas.append((f"CLI-{i:05d}", fake.name(), round(random.uniform(100, 15000), 2)))
    return filas


def generar_productos():
    filas = [("PROD-101", "Producto Prueba 101", 15.00, 1000),       # precios y existencias FIJOS
             ("PROD-102", "Producto Prueba 102", 15.00, 1000),       # para que los totales de ST-02
             ("PROD-LIM-STOCK", "Producto Limite Stock", 20.00, 5)]  # sean calculables de antemano
    for i in range(1, N_PRODUCTOS + 1):
        filas.append((f"PROD-{i:04d}", fake.catch_phrase()[:100],
                      round(random.uniform(1.50, 500.00), 2), random.randint(0, 500)))
    return filas


def main():
    url = validar_entorno()
    with psycopg2.connect(url) as con, con.cursor() as cur:
        # Limpieza idempotente (solo el usuario de migraciones tiene TRUNCATE)
        cur.execute("TRUNCATE bitacora_eventos, detalle_factura, facturas, productos, clientes, usuarios "
                    "RESTART IDENTITY CASCADE")
        cur.execute("ALTER SEQUENCE seq_numero_factura RESTART")
        # Orden topológico: usuarios y catálogos -> facturas -> detalle
        execute_values(cur, "INSERT INTO usuarios (username, password_hash, rol) VALUES %s", generar_usuarios())
        execute_values(cur, "INSERT INTO clientes (codigo, nombre_completo, limite_credito) VALUES %s", generar_clientes())
        execute_values(cur, "INSERT INTO productos (sku, nombre, precio, stock) VALUES %s", generar_productos())

        cur.execute("SELECT id FROM usuarios WHERE rol = 'CAJERO'")
        cajero_id = cur.fetchone()[0]
        cur.execute("SELECT id FROM clientes ORDER BY id")
        clientes_ids = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT id, precio FROM productos WHERE sku LIKE 'PROD-0%' ORDER BY id")
        catalogo = cur.fetchall()

        base = datetime(2026, 1, 1, tzinfo=timezone.utc)          # fecha fija: sin dependencia del reloj
        detalles = []
        for _ in range(N_FACTURAS):
            lineas = random.sample(catalogo, random.randint(1, 4))
            items = [(pid, random.randint(1, 5), precio) for pid, precio in lineas]
            total = sum(c * p for _, c, p in items)
            cur.execute(
                "INSERT INTO facturas (cliente_id, emitida_por, estado, total, dte_estado, creada_en) "
                "VALUES (%s, %s, %s, %s, 'ENVIADO', %s) RETURNING id",
                (random.choice(clientes_ids), cajero_id, random.choices(["EMITIDA", "ANULADA"], [95, 5])[0],
                 total, base - timedelta(days=random.randint(0, 364), minutes=random.randint(0, 1439))))
            fid = cur.fetchone()[0]
            detalles += [(fid, pid, c, p, c * p) for pid, c, p in items]
        execute_values(cur, "INSERT INTO detalle_factura (factura_id, producto_id, cantidad, "
                            "precio_unitario_aplicado, subtotal_linea) VALUES %s", detalles)

        for tabla in ("usuarios", "clientes", "productos", "facturas", "detalle_factura"):
            cur.execute(f"SELECT count(*) FROM {tabla}")
            print(f"{tabla:16s} {cur.fetchone()[0]:>6d}")        # debe coincidir con la tabla de volumetría


if __name__ == "__main__":
    main()
```

* **Restaurar el estado semilla antes de cada fila de prueba (ver D.2):** (a) volver a ejecutar `seed_data.py` (idempotente: limpia con `TRUNCATE ... RESTART IDENTITY` y reinicia la secuencia de facturas; reproduce los mismos datos gracias a la semilla fija), o (b) más rápido, crear una vez una base `facturacion_semilla` y clonarla para cada fila con `CREATE DATABASE facturacion_test TEMPLATE facturacion_semilla`.

## **Anexo C: Ejemplo de Contrato API y Diagrama de Secuencia (Sección 3.4)**

### **C.1 Contrato RESTful `INT-02: Emitir Factura` (interfaz ofrecida)**

* **Endpoint:** `POST /api/v1/facturas`  
* **Roles autorizados (`RBAC`):** `CAJERO`, `ADMIN` (denegado para `AUDITOR`, `RN-02`).  
* **Headers:** `Authorization: Bearer <jwt_token>`, `Content-Type: application/json`  
* **Request JSON:** (todos los `sku` del ejemplo existen en el poblado de B.3; las cantidades deben ser enteros mayores que 0\)

```
{
  "cliente_codigo": "CLI-00015",
  "items": [
    { "sku": "PROD-101", "cantidad": 2 },
    { "sku": "PROD-102", "cantidad": 1 }
  ]
}
```

* **Response JSON de éxito (`201 Created`):** (`CA-02.1`)

```
{
  "numero_factura": "F-005001",
  "estado": "EMITIDA",
  "total": 45.00,
  "dte_estado": "ENVIADO",
  "items": [
    { "sku": "PROD-101", "cantidad": 2, "precio_unitario": 15.00, "subtotal": 30.00 },
    { "sku": "PROD-102", "cantidad": 1, "precio_unitario": 15.00, "subtotal": 15.00 }
  ]
}
```

* **Response JSON de error (formato único para todos los errores `4xx` y `5xx`):**

n  
{  
"error\_code": "ERR\_STOCK\_INSUFICIENTE",  
"mensaje": "Stock insuficiente para uno o más productos",  
"detalle": \[ { "sku": "PROD-LIM-STOCK", "disponible": 5, "solicitado": 6 } \]  
}

````

* **Criterio de mapeo:** un dato del cuerpo que referencia una entidad inexistente (cliente o SKU) responde siempre `422`; `404` se reserva para recursos identificados en la ruta (por ejemplo, `GET /api/v1/facturas/{numero}`); un conflicto con el estado actual (stock) responde `409`. Si la Etapa 1 indicaba otro código para `CU-02/FA-2a`, el cambio se registra en la bitácora de ajustes (3.1).

* **Catálogo de errores y mapeo a `EX`, `EF` y seguridad:**

| HTTP | `error_code` | Cuándo ocurre | Origen |
| ----- | ----- | ----- | ----- |
| `400` | `ERR_SOLICITUD_INVALIDA` | JSON mal formado, campo faltante o `items` vacío. | Validación de esquema |
| `400` | `ERR_CANTIDAD_INVALIDA` | Alguna cantidad es 0 o negativa. | `RN-05` |
| `401` | `ERR_NO_AUTENTICADO` | Falta la cabecera `Authorization`. | `RNF-03` |
| `401` | `ERR_TOKEN_EXPIRADO` | El token superó su vigencia. | `RNF-03` |
| `401` | `ERR_TOKEN_INVALIDO` | Token manipulado (firma inválida) o mal formado. | `RNF-03` |
| `401` | `ERR_TOKEN_REVOCADO` | El `jti` está en la lista negra (cierre de sesión en cualquier nodo). | `RNF-03`, `RESTR-05` |
| `403` | `ERR_ACCESO_DENEGADO` | Usuario autenticado con rol `AUDITOR`. | `RN-02` |
| `409` | `ERR_STOCK_INSUFICIENTE` | El stock no alcanza, incluso si otro nodo tomó la última unidad. | `RN-04`, `CU-02/FA-3a` |
| `422` | `ERR_CLIENTE_NO_ENCONTRADO` | El código de cliente no existe. | `CU-02/FA-2a` |
| `422` | `ERR_SKU_INVALIDO` | Algún SKU no existe (se revierte toda la factura). | `CU-02/FA-3a` |
| `429` | `ERR_DEMASIADAS_PETICIONES` | Se superó el límite del Balanceador (incluye `Retry-After`). | `RNF-03`, `PNF-06` |
| `503` | `ERR_BD_NO_DISPONIBLE` | La BD centralizada no responde. | `EF-03` |
| `503` | `ERR_SESIONES_NO_DISPONIBLE` | El Almacén de Sesiones no responde (falla cerrada). | `EF-04` |
| `500` | `ERR_INTERNO` | Error no previsto, sin trazas ni detalles internos. No debe ocurrir ante una condición prevista. | OWASP Top 10:2025 |

#### C.1b Contrato `INT-05: Enviar DTE` (interfaz consumida)

| Campo | Valor del ejemplo |
| ----- | ----- |
| Sistema externo | API de recepción de DTE del Ministerio de Hacienda. |
| Método y ruta | Según la documentación del proveedor (`HACIENDA_API_URL`). |
| Autenticación saliente | Token del proveedor (`HACIENDA_API_TOKEN`, en el `.env`, nunca en el código). |
| Request / response | DTE en JSON firmado / respuesta con el sello de recepción (campos según el proveedor). |
| Timeout | 5 s (`HACIENDA_TIMEOUT_MS`). |
| Política de reintentos | 3 reintentos en línea con espera creciente; luego, una cola reintenta periódicamente hasta que el DTE sea `ENVIADO` o `RECHAZADO`. |
| Si la interfaz falla o no está disponible | La factura **ya está confirmada** en la BD y no se revierte: `dte_estado = PENDIENTE` y se registra en la bitácora (`EF-05`). |
| Modo Intranet | `DTE_MODO=DIFERIDO`: no se intenta la conexión; todas las facturas quedan `PENDIENTE` en cola. |
| Respuesta al usuario en ese caso | `201 Created` con `dte_estado: "PENDIENTE"` (la emisión local fue exitosa); no se devuelve `502` ni `504`. |

#### C.2 Diagramas de Secuencia UML

##### C.2-a `CU-02 Emitir Factura` (flujo principal, `FA`, `EX`, control de carrera y operaciones de BD)

```text
     Cajero (PWA)      Balanceador      Nodo App N      Almacén Ses.    PostgreSQL     API INT-05
           |                |                |                |              |              |
           | POST /api/v1/facturas  (HTTPS + Bearer JWT)      |              |              |
           |--------------->|                |                |              |              |
+-alt [la petición excede el límite de peticiones] ------------------------------------------------------------+
|          | 429 ERR_DEMASIADAS_PETICIONES (Retry-After)      |              |              |                  |
|          |< - - - - - - - |                |                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
           |                | reenvía a un nodo activo        |              |              |
           |                |--------------->|                |              |              |
           |                |                | verifica firma y exp del JWT (clave pública del IdP en caché)
+-alt [JWT ausente / expirado / manipulado] -------------------------------------------------------------------+
|          | 401 ERR_NO_AUTENTICADO / ERR_TOKEN_EXPIRADO / ERR_TOKEN_INVALIDO|              |                  |
|          |< - - - - - - - - - - - - - - - -|                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
           |                |                | EXISTS revocado:{jti}         |              |
           |                |                |--------------->|              |              |
+-alt [el Almacén de Sesiones no responde (EF-04)] ------------------------------------------------------------+
|          | 503 ERR_SESIONES_NO_DISPONIBLE (falla cerrada: no se acepta el token)          |                  |
|          |< - - - - - - - - - - - - - - - -|                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
           |                |                | 0 = vigente, 1 = revocado     |              |
           |                |< - - - - - - - |              |              |
+-alt [revocado = 1] ------------------------------------------------------------------------------------------+
|          | 401 ERR_TOKEN_REVOCADO          |                |              |              |                  |
|          |< - - - - - - - - - - - - - - - -|                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
+-alt [rol == AUDITOR (RN-02)] --------------------------------------------------------------------------------+
|          | 403 ERR_ACCESO_DENEGADO         |                |              |              |                  |
|          |< - - - - - - - - - - - - - - - -|                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
           |                |                | BEGIN; SELECT cliente y productos (precio) por SKU
           |                |                |------------------------------>|              |
+-alt [la BD no responde (EF-03)] -----------------------------------------------------------------------------+
|          | 503 ERR_BD_NO_DISPONIBLE        |                |              |              |                  |
|          |< - - - - - - - - - - - - - - - -|                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
           |                |                | cliente y precios             |              |
           |                |                |< - - - - - - - - - - - - - - -|              |
+-alt [cliente o algún SKU no existe (CU-02/FA-2a, FA-3a)] ----------------------------------------------------+
|          |                |                | ROLLBACK       |              |              |                  |
|          |                |                |------------------------------>|              |                  |
|          | 422 ERR_CLIENTE_NO_ENCONTRADO / ERR_SKU_INVALIDO |              |              |                  |
|          |< - - - - - - - - - - - - - - - -|                |              |              |                  |
+--------------------------------------------------------------------------------------------------------------+
+-loop [para cada ítem, ordenado por SKU (evita bloqueos cruzados)] -------------------------------------------+
|          |                |                | UPDATE productos SET stock=stock-:n WHERE sku=:s AND stock>=:n  |
|          |                |                |------------------------------>|              |                  |
|+-alt [0 filas afectadas: otro nodo tomó el stock (RN-04)] --------------------------------------------------+|
||         |                |                | ROLLBACK       |              |              |                 ||
||         |                |                |------------------------------>|              |                 ||
||         | 409 ERR_STOCK_INSUFICIENTE      |                |              |              |                 ||
||         |< - - - - - - - - - - - - - - - -|                |              |              |                 ||
|+------------------------------------------------------------------------------------------------------------+|
+--------------------------------------------------------------------------------------------------------------+
           |                |                | INSERT facturas + detalle_factura + bitacora_eventos; COMMIT
           |                |                |------------------------------>|              |
           |                |                | COMMIT OK      |              |              |
           |                |                |< - - - - - - - - - - - - - - -|              |
+-alt [DTE_MODO = DIRECTO] ------------------------------------------------------------------------------------+
|          |                |                | POST DTE (timeout 5 s, 3 reintentos)         |                  |
|          |                |                |--------------------------------------------->|                  |
|          |                |                | aceptado       |              |              |                  |
|          |                |                |< - - - - - - - - - - - - - - - - - - - - - - |                  |
|          |                |                | UPDATE facturas SET dte_estado='ENVIADO'     |                  |
|          |                |                |------------------------------>|              |                  |
+--------------------------------------------------------------------------------------------------------------+
+-alt [DTE_MODO = DIFERIDO (Intranet) o INT-05 falla (EF-05)] -------------------------------------------------+
|          |                |                | dte_estado = PENDIENTE; una cola con reintentos lo reenvía      |
+--------------------------------------------------------------------------------------------------------------+
           | 201 Created {numero_factura, total, dte_estado}  |              |              |
           |< - - - - - - - - - - - - - - - -|                |              |              |
````

**Cómo se evita la condición de carrera entre nodos:** la verificación del stock y su descuento son **una sola sentencia atómica** (`UPDATE ... WHERE stock >= :n`). Si dos cajeros, en nodos distintos, intentan vender la última unidad, la segunda transacción espera el bloqueo de fila, encuentra el stock ya descontado, afecta 0 filas y recibe un `409` controlado en lugar de un 500\. Un diseño que primero consulta el stock y después lo actualiza, sin bloqueo, permite vender dos veces la misma unidad sin ningún error. Los ítems se procesan ordenados por SKU para evitar bloqueos cruzados. PNF-01 verifica este comportamiento.

#### **C.2-b Autenticación, sesión compartida entre dos nodos y revocación inmediata**

```
     Cajero (PWA)      Balanceador      Nodo App A       Nodo App B      Almacén Ses.        IdP
           |                |                |                |                |              |
           | 1. Login OIDC (código + PKCE) por HTTPS          |                |              |
           |--------------------------------------------------------------------------------->|
           | access_token (15 min) + refresh_token (8 h, cookie HttpOnly)      |              |
           |< - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - |
           | 2. POST /api/v1/sesion  (vía Balanceador)        |                |              |
           |-------------------------------->|                |                |              |
           |                |                | SET sesion:{jti} EX 28800       |              |
           |                |                |-------------------------------->|              |
           | 204 No Content |                |                |                |              |
           |< - - - - - - - - - - - - - - - -|                |                |              |
           | 3. El usuario cierra sesión: se descarta el token de memoria y se purgan Cache Storage e IndexedDB
           | 4. POST /api/v1/sesion/cierre  (Bearer JWT)      |                |              |
           |-------------------------------->|                |                |              |
           |                |                | SET revocado:{jti} EX <vida restante del token>|
           |                |                |-------------------------------->|              |
           |                |                | OK             |                |              |
           |                |                |< - - - - - - - - - - - - - - - -|              |
           | 204 No Content |                |                |                |              |
           |< - - - - - - - - - - - - - - - -|                |                |              |
           | 5. Petición inmediata con el MISMO token; el Balanceador la dirige al Nodo B     |
           | GET /api/v1/facturas  (Bearer JWT)               |                |              |
           |------------------------------------------------->|                |              |
           |                |                |                | EXISTS revocado:{jti}         |
           |                |                |                |--------------->|              |
           |                |                |                | 1 (revocado)   |              |
           |                |                |                |<- - - - - - - -|              |
           | 401 ERR_TOKEN_REVOCADO          |                |                |              |
           |< - - - - - - - - - - - - - - - - - - - - - - - - |                |              |
           | Redis elimina la entrada al vencer el token (TTL): la lista negra no crece sin límite
```

*La firma y la expiración del JWT se validan localmente con la clave pública del IdP; el Almacén de Sesiones solo se consulta para la lista de tokens revocados.*

## **Anexo D: Ejemplo de Suite de Prueba Dirigida por Datos (*Data-Driven*) (Sección 3.6)**

### **D.1 Bloque A — Ficha de Trazabilidad**

* **ID de Suite:** `ST-02` — Validación de emisión de factura, control de acceso, valores límite y bucle mixto de productos.  
* **Nivel de Prueba:** Integración / API (ejecutable con **Pytest \+ Requests** o **Postman/Newman**).  
* **Trazabilidad Etapa 1:** `CU-02` (Flujo Principal, `FA-2a`, `FA-3a`), `RF-02` (`CA-02.1`, `CA-02.2`, `CA-02.3`), `RN-02`, `RN-04`, `RN-05`, `RN-07`, `RNF-03`, `RNF-06`, `EF-05`, `INT-02` (con `INT-05` simulada mediante un *stub*).

### **D.2 Bloque B — Guion de Ejecución Atómico (Sin ambigüedad)**

t  
ALGORITMO ST-02(fila):          // se ejecuta una vez por cada fila DS-02.n

1. PRECONDICIÓN (antes de CADA fila, sin depender del orden):  
   1.1 Restaurar la BD al estado semilla (ver B.3: re-ejecutar seed\_data.py o clonar la plantilla).  
   1.2 Asignar \${token\_actual} según \${fila.rol\_token}:  
   "CAJERO" / "AUDITOR": iniciar sesión con cajero\_test / auditor\_test en el IdP de pruebas.  
   "EXPIRADO":   token firmado por el IdP de pruebas con exp en el pasado.  
   "MANIPULADO": token de CAJERO válido con un carácter de la firma alterado.  
   "NINGUNO":    \${token\_actual} \= vacío (no se envía la cabecera Authorization).  
   1.3 Configurar el stub de INT-05 con \${fila.stub\_int05} ("OK" responde aceptado; "TIMEOUT" no responde).  
   1.4 Capturar el estado inicial:  
   PARA CADA (sku, cant) EN \${fila.lista\_productos}:  
   stock\_antes\[sku\] \= SELECT stock FROM productos WHERE sku \= sku  
   facturas\_antes \= SELECT COUNT(*) FROM facturas*  
   *bitacora\_antes \= SELECT COUNT(*) FROM bitacora\_eventos  
2. PREPARAR PAYLOAD:  
   * cliente\_codigo \= \${fila.cliente\_codigo}  
   * items \= \[\]  
   * PARA CADA (sku, cant) EN \${fila.lista\_productos}:  
     agregar { "sku": sku, "cantidad": cant } a items  
3. EJECUTAR ACCIÓN:  
   * Enviar POST "/api/v1/facturas" con la cabecera "Authorization: Bearer \${token\_actual}"  
     (omitirla si \${token\_actual} es vacío) y el cuerpo JSON de items.  
4. ASERCIONES OBLIGATORIAS:  
   * Verificar HTTP Status Code \== \${fila.http\_esperado}.  
   * SI \${fila.http\_esperado} \== 201 ENTONCES:  
     Verificar response.json().total \== \${fila.total\_esperado}.  
     Verificar response.json().dte\_estado \== \${fila.dte\_esperado}.  
     PARA CADA (sku, cant) EN \${fila.lista\_productos}:  
     Verificar SELECT stock \== stock\_antes\[sku\] \- cant.  
     Verificar COUNT(facturas) \== facturas\_antes \+ 1 y COUNT(bitacora\_eventos) \== bitacora\_antes \+ 1\.  
   * SI NO (cualquier otro código):  
     Verificar response.json().error\_code \== \${fila.codigo\_error\_esperado}.  
     Verificar COUNT(facturas) \== facturas\_antes.            // atomicidad: no se insertó nada  
     PARA CADA (sku, cant) EN \${fila.lista\_productos} QUE EXISTA EN LA BD:  
     Verificar SELECT stock \== stock\_antes\[sku\].        // el stock no se alteró

```

#### D.3 Bloque C — Matriz de Datasets de Entrada (`DS-02.n`)

*Resultados esperados en columnas separadas. Con el poblado de B.3: `PROD-101` = 15.00, `PROD-102` = 15.00 y `PROD-LIM-STOCK` = 20.00 con stock 5.*

| ID Dataset | Caso / Clase | `rol_token` | `cliente_codigo` | `lista_productos` | `stub_int05` | `http_esperado` | `total_esperado` | `dte_esperado` | `codigo_error_esperado` | Criterio / Regla |
| ----- | ----- | ----- | ----- | ----- | ----- | ----- | ----- | ----- | ----- | ----- |
| `DS-02.1` | Camino feliz (2 ítems válidos) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-101", 2), ("PROD-102", 1)]` | `"OK"` | `201` | `45.00` | `"ENVIADO"` | — | `CA-02.1`, `RN-07`, `RNF-06` |
| `DS-02.2` | Cantidad mínima válida (frontera inferior) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-101", 1)]` | `"OK"` | `201` | `15.00` | `"ENVIADO"` | — | `RN-05` |
| `DS-02.3` | Cantidad 0 (inmediatamente inferior) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-101", 0)]` | `"OK"` | `400` | — | — | `"ERR_CANTIDAD_INVALIDA"` | `RN-05` |
| `DS-02.4` | Cantidad negativa (clase inválida) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-101", -1)]` | `"OK"` | `400` | — | — | `"ERR_CANTIDAD_INVALIDA"` | `RN-05` |
| `DS-02.5` | Stock − 1 (valor válido bajo el límite) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-LIM-STOCK", 4)]` | `"OK"` | `201` | `80.00` | `"ENVIADO"` | — | `RN-04` |
| `DS-02.6` | Stock exacto (frontera superior) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-LIM-STOCK", 5)]` | `"OK"` | `201` | `100.00` | `"ENVIADO"` | — | `RN-04` |
| `DS-02.7` | Excede el stock por 1 unidad | `"CAJERO"` | `"CLI-00015"` | `[("PROD-LIM-STOCK", 6)]` | `"OK"` | `409` | — | — | `"ERR_STOCK_INSUFICIENTE"` | `RN-04`, `CU-02/FA-3a` |
| `DS-02.8` | Bucle mixto (1 válido + 1 SKU inexistente) | `"CAJERO"` | `"CLI-00015"` | `[("PROD-101", 1), ("SKU-NO-EXISTE", 2)]` | `"OK"` | `422` | — | — | `"ERR_SKU_INVALIDO"` | `CU-02/FA-3a` (reversión total) |
| `DS-02.9` | Cliente inexistente | `"CAJERO"` | `"CLI-99999"` | `[("PROD-101", 1)]` | `"OK"` | `422` | — | — | `"ERR_CLIENTE_NO_ENCONTRADO"` | `CU-02/FA-2a` |
| `DS-02.10` | Petición sin token | `"NINGUNO"` | `"CLI-00015"` | `[("PROD-101", 1)]` | `"OK"` | `401` | — | — | `"ERR_NO_AUTENTICADO"` | `RNF-03` |
| `DS-02.11` | Token expirado | `"EXPIRADO"` | `"CLI-00015"` | `[("PROD-101", 1)]` | `"OK"` | `401` | — | — | `"ERR_TOKEN_EXPIRADO"` | `RNF-03` |
| `DS-02.12` | Token manipulado | `"MANIPULADO"` | `"CLI-00015"` | `[("PROD-101", 1)]` | `"OK"` | `401` | — | — | `"ERR_TOKEN_INVALIDO"` | `RNF-03` |
| `DS-02.13` | Escalada de privilegios (rol sin permiso) | `"AUDITOR"` | `"CLI-00015"` | `[("PROD-101", 1)]` | `"OK"` | `403` | — | — | `"ERR_ACCESO_DENEGADO"` | `RN-02`, `RNF-03` |
| `DS-02.14` | `INT-05` no disponible | `"CAJERO"` | `"CLI-00015"` | `[("PROD-101", 1)]` | `"TIMEOUT"` | `201` | `15.00` | `"PENDIENTE"` | — | `CA-02.3`, `EF-05` |

*El token revocado entre nodos no se prueba aquí porque exige dos nodos y acciones previas de cierre de sesión: se verifica en `PNF-06`. Las fallas que requieren afectar la infraestructura real (BD, nodo, Almacén de Sesiones) se verifican en `PNF-02`.*

#### D.4 Ejemplo de protocolo `PNF-XX` con la plantilla de 3.6.3: `PNF-02 (b)` Caída de la BD centralizada

| Campo | Contenido |
| ----- | ----- |
| **Objetivo** | Verificar que, ante la caída abrupta de la BD, el sistema responde `503` controlado (sin `500` ni trazas) y se recupera solo al restablecerla. |
| **`RNF / EF / RESTR` verificados** | `RNF-01`, `EF-03`, `RESTR-02`. |
| **Precondiciones** | 3 nodos de aplicación activos; BD con el poblado de B.3; guion de k6 `emitir_facturas.js` con 20 usuarios virtuales emitiendo facturas válidas (`DS-02.1`); acceso al servidor de BD para detener el proceso de forma abrupta. |
| **Pasos numerados** | 1. Ejecutar la carga durante 2 minutos y registrar la línea base de `p95` y tasa de error. 2. En el minuto 1, detener el proceso de PostgreSQL con `kill -9` (**no** un apagado controlado). 3. Mantener la carga 60 s registrando los códigos HTTP. 4. Reiniciar PostgreSQL. 5. Medir el tiempo hasta que las peticiones vuelvan a `201`. 6. Verificar la integridad: ninguna factura sin detalle y existencias sin valores negativos. |
| **Métrica y umbral de aprobación** | (valores de ejemplo; se toman del `RNF` de la Etapa 1) 100 % de las respuestas durante la caída son `503` con `ERR_BD_NO_DISPONIBLE`; 0 respuestas `500` y 0 trazas; recuperación automática en ≤ 30 s tras restablecer la BD; 0 facturas parciales. |
| **Evidencia a adjuntar** | Reporte de k6 (JSON), bitácora de los nodos de aplicación durante la caída y resultado de la consulta de integridad. |

### Anexo E: Ejemplo de Matrices de Trazabilidad D y E (Sección 3.7)

#### Tabla D (Fragmento de Cobertura Funcional)

| RF | Criterio Aceptación | CU | Tabla BD | Endpoint (`INT`) | Suite y Datasets |
| ----- | ----- | ----- | ----- | ----- | ----- |
| `RF-02` | `CA-02.1` | `CU-02` | `facturas`, `detalle_factura`, `productos`, `bitacora_eventos` | `INT-02` (`POST /api/v1/facturas`) | `ST-02` (`DS-02.1`, `DS-02.2`, `DS-02.5`, `DS-02.6`) |
| `RF-02` | `CA-02.2` | `CU-02` | `facturas`, `productos` | `INT-02` (`POST /api/v1/facturas`) | `ST-02` (`DS-02.3`, `DS-02.4`, `DS-02.7` a `DS-02.13`) |
| `RF-02` | `CA-02.3` | `CU-02` | `facturas` | `INT-02` y `INT-05` (simulada) | `ST-02` (`DS-02.14`) |
| `RF-07` | `CA-07.1` | `CU-07` | `N/A` — consulta sobre datos ya guardados en el dispositivo (`IndexedDB`) | `N/A` — vista local de la PWA, sin endpoint propio | `ST-07` (`DS-07.1`, prueba E2E offline) |

#### Tabla E (Fragmento de Cobertura de Reglas, Fallos, Seguridad y RNF)

| ID (`RN`/`EF`/`RNF`/`RESTR`) | Mecanismo de Diseño en Etapa 2 | Verificación (`DS` / `PNF`) |
| ----- | ----- | ----- |
| `RN-02` (Rol válido; `AUDITOR` no emite) | `CHECK` de rol en `schema.sql` + verificación RBAC en el *middleware* | `DS-02.13` |
| `RN-04` (No stock negativo) | `CHECK (stock >= 0)` + `UPDATE` condicionado dentro de una transacción | `DS-02.5`, `DS-02.6`, `DS-02.7`, `PNF-01` (concurrencia) |
| `RN-05` (Cantidad mayor que 0) | `CHECK (cantidad > 0)` + validación de esquema en el Controlador | `DS-02.2`, `DS-02.3`, `DS-02.4` |
| `RN-07` (Total = suma de subtotales) | Cálculo en el Servicio de Dominio + `CHECK` del subtotal por línea | `DS-02.1`, `DS-02.5`, `DS-02.6` |
| `RN-08` (Rango del límite de crédito) | `CHECK (limite_credito BETWEEN 0 AND 50000)` + validación en la API | `DS-01.3` (suite `ST-01` de clientes, fuera de rango; no desarrollada en este anexo) |
| `RN-10` (Solo se eliminan productos sin movimientos) | `GRANT DELETE` solo sobre `productos` + `FK ... ON DELETE RESTRICT` | `PNF-04` (verificación de privilegios de `app_user`) |
| `EF-03` (Caída de BD) | Captura del error de conexión y respuesta `503 ERR_BD_NO_DISPONIBLE` | `PNF-02 (b)` (detención abrupta del proceso de BD, no apagado controlado) |
| `EF-04` (Caída del Almacén de Sesiones) | Falla cerrada: `503 ERR_SESIONES_NO_DISPONIBLE` | `PNF-02 (c)` |
| `EF-05` (`INT-05` no disponible) | `dte_estado = PENDIENTE` + cola con reintentos; la emisión no se revierte | `DS-02.14`, `PNF-03` |
| `RNF-01` (Disponibilidad) | Varios nodos activos tras el Balanceador | `PNF-02 (a)` |
| `RNF-03` (Control de acceso y revocación) | JWT validado con la clave pública del IdP + RBAC + lista negra en el Almacén de Sesiones + TLS | `DS-02.10` a `DS-02.13`, `PNF-06` |
| `RNF-04` (Configurabilidad Internet/Intranet) | `.env` (`APP_ENV_MODE`, `DTE_MODO`) sin cambios de código | `PNF-03` |
| `RNF-06` (Auditoría) | Columnas de auditoría en `facturas` + tabla `bitacora_eventos` | `DS-02.1` (verifica el registro en bitácora) |
| `RESTR-02` (BD central con mínimo privilegio) | Rol `app_user` sin DDL ni `TRUNCATE`, creado por `install.sh` | `PNF-04` |
| `RESTR-05` (Sesión compartida entre nodos) | Almacén de Sesiones con revocación inmediata | `PNF-02 (c)`, `PNF-06` |
```

