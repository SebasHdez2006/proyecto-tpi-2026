# **Etapa 3: Implementación del núcleo y pruebas — Guía y rúbrica**

**PPI115 / TPI115 · Una sola entrega por grupo · Entrega: fecha que defina el docente en el aula virtual · Informe en Word y PDF \+ repositorio de código**

## **1\. Objetivo y alcance**

Con los planos de la Etapa 2, el grupo construirá el **núcleo funcional** del sistema y ejecutará de forma automatizada las pruebas que diseñó (ST-XX, DS-XX.n, PNF-XX). Esta etapa evalúa **código y pruebas**, no documentación.

**Regla de alcance(núcleo crítico).** Por el tiempo disponible, solo se construye y prueba, no documentación:

* Los **3 o 4 CU principales** de la Etapa 1 (si el grupo implementa solo 3, indica cuál omite y por qué), más el **inicio y cierre de sesión** (el CU de soporte de la Etapa 1), indispensable para operarlos.  
* Las interfaces INT-XX ofrecidas que esos CU usan, y los adaptadores a las INT-XX consumidas que necesiten (pueden operar contra un *stub* local).  
* La base de datos, la API y la PWA necesarias para esos CU.

**Lo que NO se exige** (se declara como *diferido* en el informe, ver 3.1): manuales de usuario o de instalación, script instalador (PNF-04), conmutación Internet/Intranet completa (PNF-03), comportamiento offline completo de la PWA (PNF-05), HTTPS con CA interna, y los CU de soporte u opcionales que no sean necesarios para operar el núcleo.

**Lo que NO es negociable** (viene de las RESTR de la Etapa 1): el núcleo corre con **balanceador, al menos 2 Nodos de Aplicación activos a la vez** (o los que fije su enunciado), **BD centralizada** y **Almacén de Sesiones compartido**. Puede levantarse en una sola máquina solo en casos excepcionales(por ejemplo con Docker Compose o procesos en puertos distintos), pero la arquitectura distribuida debe existir, porque PNF-06 la necesita.

**Regla de continuidad.** Conserven sin cambios los identificadores de las Etapas 1 y 2 (RF, CU, CU-XX/FA, CU-XX/EX, CA, RN, INT, RNF, EF, RESTR, ST, DS, PNF) con su formato de dos dígitos, y usen los términos del glosario de la Etapa 2 (Nodo de Aplicación, Balanceador, Almacén de Sesiones, Servicios de Dominio, Adaptador Externo, IdP). Si al programar tuvieron que cambiar un contrato, un esquema o un paso de un CU, regístrenlo en la bitácora de ajustes; nunca cambien un ID en silencio.

### **1.1 Condiciones de entrega**

1. **Informe técnico** en .docx y .pdf (mismo contenido), breve y basado en evidencias.  
2. **Repositorio** (enlace con acceso para el docente, o .zip sin node\_modules, venv ni credenciales reales) con un README.md de pocas líneas: comandos para levantar la BD y los servicios, cargar el poblado y correr las pruebas. Debe incluir .env.example y el .env real excluido del control de versiones.  
3. **Demostración en vivo:** el sistema se ejecuta localmente frente al docente, se operan los CU principales desde la PWA y se corren las suites automatizadas.

## **2\. Puente de trazabilidad: de la Etapa 2 a la Etapa 3**

| Artefacto de la Etapa 2 | Se materializa en la Etapa 3 en… |
| :---- | :---- |
| schema.sql, usuario app\_user y script de poblado | BD operativa con PK/FK/UNIQUE/CHECK activos, app\_user sin permisos de DDL, y datos semilla deterministas con contraseñas hasheadas. |
| Contratos INT-XX, diagramas de secuencia y C4 Nivel 3 | Código del backend: controladores, middleware JWT/RBAC, Servicios de Dominio (RN-XX), acceso a datos y Adaptadores Externos. |
| Seguridad transversal y sesión compartida | Validación de token, revocación en el Almacén de Sesiones visible desde cualquier Nodo de Aplicación, .env para la configuración. |
| Wireframes y matriz de permisos de los CU principales | Vistas de la PWA de esos CU y del login, con manejo de errores 401, 403, 409, 422 y 503. |
| Suites ST-XX y datasets DS-XX.n | Código de prueba automatizado (Pytest, Jest, Newman, Playwright u otra de la Etapa 2\) contra la API y la PWA reales. |
| Protocolos PNF-01, PNF-02, PNF-06 | Ejecución real con evidencia (ver 3.4). |

## **3\. Estructura del informe técnico**

### **3.1 Carátula, cobertura y ajustes**

* **Carátula:** universidad, facultad y carrera; asignatura y código (PPI115 / TPI115); título del proyecto; enunciado asignado; número de grupo; integrantes (nombre completo y carnet); enlace al repositorio.  
* **Matriz de cobertura del núcleo:** una fila por CU implementado (los principales y el de sesión): CU · RF y CA cubiertos · INT usadas · ST ejecutadas · Estado (Completado / Parcial, con una línea que diga qué falta).  
* **Requisitos diferidos:** tabla breve con los RF, CU, RNF y PNF que quedaron fuera de esta etapa (pueden agruparse por rango, por ejemplo "CU-09 a CU-12"). Así ningún requisito queda huérfano sin explicación.  
* **Bitácora de ajustes (si aplica):** ID modificado · Qué cambió · Justificación. Si no pudieron usar el IdP del diseño y la propia API emite los tokens, regístrenlo aquí con su justificación (ver Etapa 2, 3.2.6).

### **3.2 Arquitectura construida y evidencia en código**

* **Estructura del repositorio:** árbol de directorios comentado, indicando dónde vive cada capa del C4 Nivel 3 (rutas y controladores, middleware de seguridad, Servicios de Dominio con las RN-XX, acceso a datos, Adaptadores Externos, vistas PWA, SQL y poblado, pruebas) y cómo se levantan el Balanceador y los Nodos de Aplicación.  
* **Evidencia de código** (fragmento corto o archivo y líneas) de:  
  1. **Autenticación y autorización:** validación del token, RBAC por rol y revocación mediante el Almacén de Sesiones.  
  2. **Reglas críticas y concurrencia:** al menos una RN-XX crítica aplicada de forma atómica (transacción, bloqueo o UPDATE condicionado) junto con su restricción CHECK/FK en schema.sql.  
  3. **Seguridad de datos:** consultas parametrizadas u ORM; contraseñas con Argon2id o bcrypt; app\_user sin DROP, ALTER ni TRUNCATE.  
  4. **Errores controlados:** formato JSON único (error\_code, mensaje, detalle) con los códigos 400, 401, 403, 409, 422 y 503, sin trazas ni respuestas 500 ante condiciones previstas.  
  5. **Configuración externa:** .env con los parámetros (BD, Almacén de Sesiones, TTL de tokens, modo del stub de cada INT externa, etc.) y .env.example con placeholders.  
* **PWA mínima:** manifest y Service Worker básico que la hagan instalable, y borrado del token y de los datos locales al cerrar sesión. El resto del comportamiento offline queda diferido.

### **3.3 Resultados de las pruebas funcionales (ST-XX / DS-XX.n)**

Para cada CU implementado, la suite ST-XX de la Etapa 2 debe estar convertida en código ejecutable con **un solo comando**, que restaura el estado semilla antes de cada dataset (ninguna fila depende del orden). Debe cubrir, como mínimo:

* camino feliz;  
* valores límite exactos de las RN-XX (frontera inferior, inmediatamente inferior, válido y frontera superior);  
* clases inválidas y combinaciones mixtas;  
* seguridad, cada una en su fila: sin token 401, token expirado 401, token manipulado 401 y rol sin permiso 403;  
* la falla de cada INT externa mediante *stub* (por ejemplo TIMEOUT), con el resultado definido en la Etapa 2 (503 o estado PENDIENTE).

En el informe presenten:

* **Tabla resumen por suite:** ST-XX · herramienta · datasets ejecutados · PASS · FAIL. Si hay FAIL, una fila adicional por dataset fallido con esperado vs. obtenido y la causa.  
* **Evidencia:** salida íntegra de la herramienta o captura legible con el resumen de cada suite, como anexo. No hace falta copiar cada dataset en el cuerpo del informe.

### **3.4 Pruebas no funcionales (tres protocolos obligatorios)**

Usen la plantilla de la Etapa 2 resumida en una tabla por protocolo: ID · Herramienta · Pasos ejecutados · Métrica obtenida vs. umbral del RNF de la Etapa 1 · Evidencia (reporte o bitácora). Si el hardware del grupo no permite el umbral original, ajústenlo y regístrenlo en la bitácora con su justificación.

1. **PNF-01 Concurrencia:** peticiones simultáneas, entrando por el Balanceador hacia nodos distintos, sobre el mismo dato crítico del núcleo (por ejemplo la última existencia o el saldo límite), con k6, JMeter, Locust o un script concurrente. Resultado esperado: sin sobreventa, sin datos corruptos y sin respuestas 500.  
2. **PNF-06 Revocación distribuida:** cierre de sesión en el Nodo A y petición inmediata al Nodo B con el mismo token, que debe responder 401.  
3. **PNF-02 Tolerancia a fallos,** a elección: (a) detener un Nodo de Aplicación durante una carga y verificar que las sesiones vigentes siguen atendidas, o (b) detener la BD de forma abrupta y verificar 503 controlado, sin trazas, y recuperación al restablecerla.

Rate limiting (http 429), cabeceras de seguridad, HTTPS, PNF-03, PNF-04 y PNF-05 son opcionales; si los hacen, se documentan igual, pero no se exigen.

### **3.5 Defectos y limitaciones (máximo 1-2 páginas)**

* **Defectos reales:** de 3 a 5 que realmente ocurrieron al programar o al correr las suites: ID · Suite o CU donde surgió · Causa raíz · Solución aplicada.  
* **Limitaciones conocidas:** lo que no funciona o quedó diferido y su impacto.

## **4\. Lista de verificación antes de entregar**

* ☐ El repositorio tiene backend, PWA, schema.sql, poblado y pruebas; no contiene credenciales reales; incluye .env.example y un README.md con los comandos para levantar y probar.  
* ☐ El sistema corre con Balanceador, al menos 2 Nodos de Aplicación, BD centralizada y Almacén de Sesiones compartido.  
* ☐ Los 3 o 4 CU principales y el inicio y cierre de sesión funcionan de extremo a extremo, de la PWA a la BD.  
* ☐ La BD aplica las restricciones físicas de la Etapa 2 y el poblado usa datos deterministas y contraseñas hasheadas.  
* ☐ Cada ST-XX de los CU implementados se ejecuta con un solo comando, restaura el estado semilla entre datasets e incluye límites, 401 (sin token, expirado, manipulado) y 403.  
* ☐ Hay evidencia real de PNF-01, PNF-06 y PNF-02 (a o b).  
* ☐ El informe conserva los IDs de las Etapas 1 y 2, incluye la matriz de cobertura, los requisitos diferidos, la bitácora de ajustes y los defectos, y se entrega en .docx y .pdf.

## **5\. Rúbrica de evaluación: Etapa 3 (100 %)**

**Cómo usar los niveles:** Excelente corresponde al 90–100 % del puntaje del criterio, Aceptable al 60–89 % y Necesita mejorar a menos del 60 %. Dentro de cada banda, el docente asigna el puntaje según la proporción de elementos exigidos que se cumple.

| Criterio | Excelente (90–100 %) | Aceptable (60–89 %) | Necesita mejorar (menos de 60 %) | Puntaje |
| :---- | :---- | :---- | :---- | :---- |
| **1\. Implementación funcional del núcleo (35 %)** *(backend, BD y PWA de los 3–4 CU principales y la sesión)* | Los CU implementados operan de extremo a extremo sin errores críticos; la BD respeta CHECK/FK; las RN-XX están en los Servicios de Dominio y las críticas son atómicas; la PWA consume la API y muestra los errores. | Los CU funcionan en su flujo básico, pero fallan en validaciones borde, la interfaz está incompleta o alguna RN-XX solo se valida en el frontend. | No arranca, faltan CU principales o los datos se guardan sin integridad relacional. | / 35 |
| **2\. Arquitectura y seguridad en código (20 %)** | Código modular fiel al diseño; Balanceador, 2 o más Nodos de Aplicación y Almacén de Sesiones compartido; JWT y RBAC activos; revocación funcional; consultas parametrizadas; contraseñas con hash robusto; app\_user con mínimo privilegio; errores JSON estandarizados sin trazas; configuración en .env. | Autenticación y controles básicos, pero con un código de error mal mapeado, mensajes técnicos expuestos, secretos en el código o un solo nodo funcionando. | Sin control de acceso por rol, contraseñas en texto plano, inyección SQL posible o 500 sin controlar. | / 20 |
| **3\. Pruebas automatizadas ST-XX / DS-XX.n (25 %)** | Suites ejecutables con un solo comando para todos los CU implementados; cubren camino feliz, límites de RN-XX, 401 (sin token, expirado, manipulado), 403, falla de INT externa con stub y restauración del estado semilla; todo en PASS con evidencia en el informe y en la demostración. | Pruebas parciales (solo camino feliz, sin límites o sin 401/403), dependen del orden de ejecución o requieren pasos manuales. | Sin código de pruebas automatizadas, solo pruebas manuales aisladas, o las pruebas fallan. | / 25 |
| **4\. Pruebas no funcionales (10 %)** | PNF-01, PNF-06 y PNF-02 ejecutados con herramienta, métrica vs. umbral y evidencia real: sin condiciones de carrera, revocación 401 entre nodos y fallo controlado. | Solo 1 o 2 protocolos, o evidencia incompleta. | No se ejecuta ninguno. | / 10 |
| **5\. Informe, trazabilidad y repositorio (10 %)** | Informe breve con evidencias reales, IDs intactos, matriz de cobertura, requisitos diferidos, bitácora de ajustes y defectos; repositorio limpio con README.md claro. | Informe comprensible con inconsistencias menores en IDs, repositorio desordenado o sin registro de defectos. | Informe con relleno teórico y sin evidencias, o repositorio inaccesible o incompleto. | / 10 |
| **Nota final** |  |  |  | **/ 100** |

