# Preguntas frecuentes (FAQ)

> Estado: **En revisión**. Respuestas rápidas a las dudas más comunes,
> consolidadas de los manuales. Para el detalle de cada tema sigue el
> enlace; para operación del servidor ver `procedimientos/`.

## Índice

1. [Acceso y conexión](#1-acceso-y-conexión)
2. [Uso de la app](#2-uso-de-la-app)
3. [Trámites y documentos](#3-trámites-y-documentos)
4. [Operación y técnico](#4-operación-y-técnico)

---

## 1. Acceso y conexión

**¿Cuál es la URL de la app?**
`https://registro.campus.dpdns.org:8443` — la ruta oficial del ecosistema
(proxy reverso con cert válido; **sin advertencias**). Requiere VPN
(cualquier hub de la malla `10.77.0.0/16`). Fallback directo:
`https://10.77.2.10:9443` (cert autofirmado → aceptar una vez). En el
servidor mismo también funciona `https://localhost:9443`. → [conexiones.md](conexiones.md), [12-acceso-app.md](../procedimientos/12-acceso-app.md)

**¿Por qué el navegador dice "certificado no seguro"?**
Solo pasa por la URL **directa** `10.77.2.10:9443` (cert autofirmado del
nginx interno). Por la URL oficial `registro.campus.dpdns.org:8443` el
cert es el wildcard Let's Encrypt del ecosistema — no hay advertencia.
Si aun así aparece por la directa: Avanzado → continuar, una vez por
dispositivo. → [riesgos.md](riesgos.md) §6

**La VPN conecta pero no carga nada.**
Verifica en orden: (1) la IP asignada es `10.77.2.x`, (2) el PC servidor
está encendido y Docker Desktop corre, (3) `docker compose ps` muestra
los contenedores arriba. → [06-emergencias.md](../procedimientos/06-emergencias.md)

**¿Puedo entrar sin VPN?**
No hay ruta a `10.77.2.x` ni al proxy `10.77.0.3` fuera de la VPN del
grupo — el modo `INTERNET` de la app es solo de configuración (cookies
`Secure`, TLS verificado), no exposición a internet público. →
[conexiones.md](conexiones.md) §5

**El teléfono no abre la PWA.**
Revisa: VPN del teléfono conectada al hub correcto, cert aceptado en el
navegador del teléfono, y que la URL use la IP actual del servidor. →
[conexiones.md](conexiones.md) §3

**¿Cómo instalo la app en el celular?**
Abre la URL en Chrome → menú → "Instalar app" / "Agregar a pantalla de
inicio". Requiere HTTPS válido (por eso el cert debe aceptarse primero).
→ [usuario.md](usuario.md) §8

---

## 2. Uso de la app

**¿Con qué usuario entro?**
Con OIDC Campus, usando uno de los cuatro correos institucionales asignados
por el grupo 1/3. La app valida el par `issuer + sub` contra una cuenta local
activa y su rol. Los datos privados están en
`secrets/identidad-campus-grupo1-3/`. En modo STUB (sin IdP) vale un
identificador registrado (`estudiante_test`, `admin_test`, `ST24001`…). →
[usuario.md](usuario.md) §1

**"Sesión expirada" — ¿qué hago?**
La sesión dura 8 h o hasta cerrar sesión. Vuelve a iniciar sesión; si
fue un cierre remoto, el `jti` revocado invalida el token aunque la
cookie exista. → [seguridad.md](../tecnico/seguridad.md) §4

**¿Por qué no veo datos de otros usuarios?**
Es a propósito: cada titular solo ve **su** expediente (RN-25). El
staff (ENCARGADO/ADMIN) usa los módulos de gestión con selector de
titular. → [usuario.md](usuario.md) §3-5

**La app funciona pero muestra datos viejos.**
Modo offline: las lecturas `/api/*` se sirven de caché por hasta 5 min
(NetworkFirst). Conéctate para refrescar. Las escrituras siempre
requieren conexión. → [arquitectura.md](../tecnico/arquitectura.md) §5

**¿La PWA guarda mis trámites si se cae internet?**
Las **lecturas** sí (caché del service worker); las **escrituras**
(citas, fotos, emisión) no — no hay cola offline, es una mejora
pendiente documentada. → [arquitectura.md](../tecnico/arquitectura.md) §5

**"Demasiadas peticiones" / 429.**
Rate limit: 5 logins/min y 30 req/s por IP. Espera 1 minuto (login) o
1 segundo (API) y reintenta. → [seguridad.md](../tecnico/seguridad.md) §5

---

## 3. Trámites y documentos

**No me deja agendar cita — "cupo agotado".**
La franja está llena (`cupos_ocupados = cupo_max`, RN-15). Elige otra
fecha/hora; el cupo se libera al cancelar o vencer la franja. →
[usuario.md](usuario.md) §4

**"Cita duplicada".**
Solo puedes tener **una** cita `CONFIRMADA` a la vez (índice único).
Cancela la vigente primero (`DELETE /citas/{id}`). → [base-de-datos.md](../tecnico/base-de-datos.md)

**Subí la foto pero no puedo emitir el carné.**
La foto debe estar **CONFIRMADA presencialmente** por el encargado
(`POST /fotografias/{id}/confirmacion`). `CARGADA` no basta. →
`docs/diagrams/07-actividad-estados.md` Diagrama 3

**La emisión de carné falla con insolvencia o multas.**
El sistema consulta Colecturía (derecho/matrícula/mensualidades) y
Biblioteca (multas) antes de emitir — cualquier deuda bloquea el
trámite con `ERR_INSOLVENCIA_COLECTURIA` / `ERR_MULTAS_BIBLIOTECA`.
Regulariza en el sistema correspondiente y reintenta. En modo STUB los
escenarios se cambian en `stubs_map.json`. → [integraciones.md](../tecnico/integraciones.md)

**"Carné ya emitido" al renovar.**
Solo puede haber **un** carné `EMITIDO` por titular: la renovación pasa
el anterior a `SUSTITUIDO`. Si el trámite era `EMISION` y ya existe uno,
usa `RENOVACION`. → [base-de-datos.md](../tecnico/base-de-datos.md), [06-secuencias.md](../diagrams/06-secuencias.md) Diagrama 3

**¿Cómo verifico un carné?**
Con el lector QR de la PWA o por API
`GET /api/v1/carnes/{codigo}/verificacion` (requiere sesión de usuario o
service key para Biblioteca). El QR va firmado con HMAC — si fue
adulterado, la verificación lo detecta. → [api.md](../tecnico/api.md) §7

**¿Puedo tener carta de egresado y carné a la vez?**
Sí, son documentos independientes: la carta exige calidad `EGRESADO`,
carrera finalizada, CUM ≥ 7.0 y solvencias; el carné exige foto
confirmada + solvencias. → [usuario.md](usuario.md) §4

---

## 4. Operación y técnico

**El despliegue falla por puerto ocupado.**
`vpnserver_x64` ocupa el 443 del host → nginx publica en `9443`
(`HTTPS_PORT` en `deploy/.env`). Revisa también `HTTP_PORT=8080`. →
[despliegue.md](despliegue.md) §4, [infraestructura-red.md](../tecnico/infraestructura-red.md) §4

**502 Bad Gateway tras `compose up`.**
Las apps no arrancaron: revisa `docker compose logs app1` (falta
`env/.env`, `DATABASE_URL` mal, o Postgres aún no listo). →
[despliegue.md](despliegue.md) §10

**`/api/v1/health` dice `degraded`.**
Redis o Postgres caídos. `docker compose ps` + logs de cada uno;
Postgres/Redis tienen healthchecks y `restart: unless-stopped`. →
[06-emergencias.md](../procedimientos/06-emergencias.md) §5

**La sesión no persiste entre nodos.**
Redis caído o `REDIS_URL` distinta entre apps — la sesión vive solo en
Redis. `redis-cli ping` dentro del contenedor. →
[despliegue.md](despliegue.md) §10

**Login siempre falla con 403.**
El IdP sí pudo validar el token, pero no encontró una cuenta Campus activa que
coincida por `issuer + sub`, o el rol no coincide. Verifica también que la
cuenta tenga titular activo cuando el rol lo exige. No copies `sub` ni
secretos a logs. → [06-emergencias.md](../procedimientos/06-emergencias.md) §4

**Cerré sesión y no puedo entrar con otra cuenta.**
Pulsa **Probar con otra cuenta**. El cierre limpia las cookies locales y el
siguiente inicio envía `prompt=login`; Campus no ofrece logout global. Si la
pantalla no cambia, recarga la URL oficial y verifica la CA Campus en el
navegador. → [usuario.md](usuario.md) §1

**¿Cómo restauro la BD?**
Dump con `pg_dump` → restore con `pg_restore`/`psql`. Los datos de
prueba se regeneran con el seed (destructivo: TRUNCATE). →
[09-respaldo-y-restauracion.md](../procedimientos/09-respaldo-y-restauracion.md)

**¿Cómo veo qué equipos consumen mi API?**
`python scripts/ops.py monitor` → `:8090` → vista **◔ Consumo**: top IPs
(`10.77.x.x` por la VPN), rutas, métodos, nodos y latencia — una fila por
petición en `consumo_api`, escrita por el middleware del backend.
→ [16-monitor-crud.md](../procedimientos/16-monitor-crud.md),
[observabilidad.md](../tecnico/observabilidad.md) §3

**¿Dónde están las credenciales de prueba?**
`secrets/credenciales.md` (gitignored): VPN, BD, cuentas OIDC, service
keys. Nunca se copian a `docs/`. → `AGENTS.md`

**Quiero reportar un bug.**
Plantilla en `docs/pruebas/qa-ejecucion.md` §5 — incluye pasos,
esperado/actual, severidad y `request_id` si aparece en el error.
