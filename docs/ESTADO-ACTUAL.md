# Estado actual del proyecto

> Corte documental: **12-dic-2026** · commit de código/documentación de
> referencia: `e1434db` · rama: `codex/catalogo-dos-niveles-integraciones`.

Este documento es la fuente rápida para la defensa y para operar el despliegue
vigente. Los informes fechados anteriores conservan su valor como evidencia
histórica, pero no sustituyen este corte.

## Despliegue oficial

| Elemento | Estado vigente |
|---|---|
| URL oficial | `https://registro.campus.dpdns.org:8443/` |
| Red | VPN UES `10.77.0.0/16`; servidor `10.77.2.10` |
| Aplicación | `APP_ENV_MODE=INTERNET`, `APP_ENTORNO=PRUEBAS` |
| Integración global | `INTEGRACION_MODO=STUB` |
| Servicios forzados a REAL | `CATALOGOS,COLECTURIA` |
| Frontal | Proxy del ecosistema → nginx `:9443` → app1/app2/app3 |
| Sesiones | Redis centralizado; sin sticky sessions |
| Datos | PostgreSQL centralizado |
| Biblioteca | STUB temporal; cliente y URL REAL conservados |
| Identidad | Login OIDC Campus REAL; INT-06 altas/bajas STUB |
| Proceso de grado | Consume nuestras APIs ofrecidas; no hay llamada saliente |

## Integraciones verificadas

### Login institucional

La cuenta institucional de demostración del administrador (`he24006@ues.edu.sv`)
logra completar el login Campus y entra con rol `ADMINISTRADOR`. Los `sub`,
contraseñas y tokens no se documentan.

### Colecturía — REAL, Grupo 5

El cliente usa:

```text
GET {COLECTURIA_API_URL}/solvencia
  ?identificador=<ID>&rol=<ROL>&tipo_tramite=<EMISION|RENOVACION>
```

La prueba bilateral más reciente desde `app1` obtuvo HTTP 200 y respuesta
solvente para:

| Identificador | Rol | EMISION | RENOVACION |
|---|---|---:|---:|
| `SA24006` | `ESTUDIANTE` | 200, solvente | 200, solvente |
| `RR24028` | `DOCENTE` | 200, solvente | 200, solvente |

El incidente inicial de HTTP 404 quedó resuelto por Grupo 5 mediante la
asociación de los identificadores. La aplicación puede seleccionar esos
titulares desde el panel administrativo y consultar Colecturía REAL.

### Catálogos — REAL, grupos 1/3

La PWA consume el catálogo institucional de dos niveles: **facultad →
carrera**. Las consultas REAL responden; permanecen datos históricos en la BD
con códigos de adscripción que requieren migración/equivalencia antes de un
corte productivo.

### Biblioteca — STUB temporal, grupo 4

Biblioteca no se presenta como integración REAL vigente. El cliente REAL, la
URL y la credencial privada se conservan, pero el modo activo es STUB hasta
que Grupo 4 confirme disponibilidad e identificadores estudiantiles válidos.
Los escenarios `ST24077` (multa) y `ST24078` (timeout) sirven para demostrar
el comportamiento fail-closed.

### APIs ofrecidas por nuestro sistema

Las interfaces INT-03, INT-05 e INT-08 están implementadas y protegidas con
Bearer `svc_*`:

- cuota mensual para Colecturía;
- datos académicos para Proceso de Grado;
- vigencia/verificación de carné para Biblioteca.

## Últimos cambios de código

- La sonda `scripts/opslib/_sonda_cliente.py` ya no envía siempre
  `rol=ESTUDIANTE`. Consulta el tipo del identificador en la BD local y usa
  `ESTUDIANTE`, `DOCENTE` o `EMPLEADO` según corresponda.
- Para un identificador que solo exista en el proveedor externo se puede usar
  el override interno `SONDA_ROL`.
- Este ajuste afecta únicamente la herramienta de verificación; no modifica
  la lógica de negocio, las rutas REST, la configuración oficial ni la base de
  datos.

## Verificación del corte

Comandos operativos:

```powershell
python scripts/ops.py health --espera 6
python scripts/ops.py readiness --red
python scripts/ops.py api
python scripts/ops.py integracion check --activas --identificador SA24006
python scripts/ops.py integracion check --activas --identificador RR24028
python scripts/ops.py integracion ofrecidas --identificador ST24001
```

Resultados del corte:

- salud: nginx, app1/app2/app3, PostgreSQL y Redis operativos;
- API: 25/25 pruebas conformes;
- Colecturía: `SA24006` y `RR24028` conformes en emisión y renovación;
- APIs ofrecidas: conformes con controles de credencial;
- readiness: 0 avisos de configuración;
- la comprobación global puede conservar el aviso independiente de códigos
  históricos de catálogo.

## Guion recomendado de defensa

1. Conectar la VPN y abrir la URL oficial.
2. Iniciar sesión con el administrador institucional.
3. Ir a **Generar carné**, buscar `SA24006` y mostrar Colecturía REAL solvente.
4. Repetir con `RR24028`, mostrando el rol docente y el trámite de primera
   emisión.
5. Cambiar al ambiente STUB aislado (`https://localhost:9444`) para mostrar
   deuda de matrícula, deuda mensual, multa de Biblioteca y timeout sin
   alterar el despliegue oficial.
6. Explicar explícitamente que Biblioteca permanece STUB por disponibilidad del
   proveedor, mientras Colecturía y Catálogos están en REAL.

No resembres la base oficial durante la defensa ni compartas secretos en
capturas, diapositivas o documentación versionada.
