# Procedimientos (runbooks)

> Estado: **Aprobado**. Manuales paso a paso para operar el sistema sin
> depender del equipo de desarrollo. Cada archivo es un caso de uso
> independiente — abre solo el que necesites.
>
> **Regla de oro**: todo cambio en el servidor se hace en el equipo del
> coordinador (`10.77.2.10`), con la VPN conectada y Docker Desktop
> encendido. Los comandos asumen `cd deploy` salvo que se indique otra ruta.

## Índice — ¿qué manual uso?

| Situación | Manual |
|---|---|
| **El docente respondió** con dominio/cert/cliente OIDC | [`01-integracion-docente.md`](01-integracion-docente.md) · checklist ejecutable: [`13-checklist-credenciales-docente.md`](13-checklist-credenciales-docente.md) |
| **El docente no respondió** y hay que defender igual | [`02-plan-b-sin-docente.md`](02-plan-b-sin-docente.md) — *superado parcialmente: la ruta `registro.campus.dpdns.org:8443` ya está asignada* |
| Quiero **cambiar la app** (texto, pantalla, endpoint, regla) | [`03-modificar-la-app.md`](03-modificar-la-app.md) |
| Quiero **cambiar la red** (usuarios VPN, DNS, puertos, firewall) | [`04-modificar-la-red.md`](04-modificar-la-red.md) |
| No entiendo la diferencia **intranet vs internet** o qué modo está activo | [`05-entornos-intranet-internet.md`](05-entornos-intranet-internet.md) |
| La app está **caída / algo no responde** | [`06-emergencias.md`](06-emergencias.md) |
| Voy a **hacer la defensa** y necesito el guion de demo | [`07-defensa.md`](07-defensa.md) |
| Un **compañero nuevo** se une al grupo | [`08-nuevo-integrante.md`](08-nuevo-integrante.md) |
| Quiero **respaldar o restaurar** datos | [`09-respaldo-y-restauracion.md`](09-respaldo-y-restauracion.md) |
| Quiero **actualizar** el sistema desplegado (git pull + rebuild) | [`10-actualizacion.md`](10-actualizacion.md) |
| Quiero **reconstruir imágenes Docker**, desplegar solo una parte o limpiar/volver atrás a nivel imagen | [`11-imagenes-docker.md`](11-imagenes-docker.md) |
| Necesito **entrar a la app**: VPN, localhost, dev server, PWA o acceso internet futuro | [`12-acceso-app.md`](12-acceso-app.md) |
| Tengo las **credenciales del docente** y quiero la lista de tareas marca-por-marca | [`13-checklist-credenciales-docente.md`](13-checklist-credenciales-docente.md) |
| Quiero hacer **commits, push, pull** o deshacer cambios en git | [`14-devops-git.md`](14-devops-git.md) |
| Acabo de **clonar el repo** y quiero montar mi entorno de desarrollo | [`15-devops-entorno-desarrollo.md`](15-devops-entorno-desarrollo.md) |
| Quiero **crear/editar/borrar cuentas u objetos** en la BD sin la app, o **ver quién consume la API** | [`16-monitor-crud.md`](16-monitor-crud.md) |
| **Apagué/prendí el PC** — orden de arranque, escenarios de apagado, la IP VPN cambió | [`17-arranque-y-apagado.md`](17-arranque-y-apagado.md) |
| Hubo un **incidente** y hay que analizarlo sin culpar a nadie | [`18-postmortem.md`](18-postmortem.md) |
| Voy a **liberar una versión** — decidir si se despliega y documentar el cambio | [`19-liberacion.md`](19-liberacion.md) |
| Quiero **operar con un solo comando** — levantar, probar, respaldar, verificar integración, arranque desatendido, CI | [`20-automatizacion-operativa.md`](20-automatizacion-operativa.md) |

> Los manuales `05` a `10` están en `docs/procedimientos/` con sus nombres
> reales de archivo (ver la tabla).

## Datos que siempre necesitas a la mano

| Dato | Valor |
|---|---|
| URL de la app (oficial) | `https://registro.campus.dpdns.org:8443` — proxy del ecosistema, cert válido |
| URL de la app (fallback VPN) | `https://10.77.2.10:9443` — acceso directo, cert autofirmado |
| IP del equipo | `10.77.2.10` (verificar con `ipconfig` tras reconectar VPN) |
| Puerto HTTP (redirect) | `8080` |
| Puerto HTTPS (app) | `9443` |
| Login OIDC (Keycloak `tpi115`) | `oidc.estudiante` / `oidc.encargado` / `oidc.admin` — claves en `secrets/credenciales.md` §4 |
| Login STUB (solo si `IDENTIDAD_API_URL` vacío) | `estudiante_test`, `docente_test`, `empleado_test`, `encargado_test`, `admin_test`, `staff_test` o cualquier identificador `ST24001`…`EG24xxx` |
| Admin del hub VPN | en `secrets/credenciales.md` §2 (vpncmd, hub `HUB_GRUPO2`) |
| Servidor VPN | `vpn-ues.vpnazure.net:443` |
| Health check | `https://registro.campus.dpdns.org:8443/api/v1/health` |
| Balanceo | `https://registro.campus.dpdns.org:8443/api/v1/info` (rota app1/2/3) |

## Antes de cualquier procedimiento

```sh
# 1. VPN conectada (SoftEther VPN Client -> g2_david_hernandez)
ipconfig | findstr "10.77"          # debe mostrar 10.77.2.x

# 2. Docker Desktop corriendo
docker compose -f deploy/docker-compose.yml ps   # 6 contenedores

# 3. App respondiendo
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # {"status":"ok"} — oficial
# fallback directo: curl -k https://10.77.2.10:9443/api/v1/health
```
