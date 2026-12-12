# Guion de la defensa (~15–20 min)

> Demo en vivo del sistema desplegado en
> **`https://registro.campus.dpdns.org:8443`** (URL oficial — proxy del
> ecosistema con cert válido) y `https://10.77.2.10:9443` (directa,
> fallback con advertencia de cert).
> Las cuatro cuentas Campus y sus datos privados están en
> `secrets/identidad-campus-grupo1-3/`; no se copian al repo. Si el IdP falla,
> ver [`03-plan-b.md`](03-plan-b.md).

## 0. Antes de empezar (5 min)

```sh
ipconfig | findstr "10.77"                                   # VPN conectada
cd deploy && docker compose -f docker-compose.yml ps          # 6 contenedores
# El IdP Campus debe ser alcanzable y la CA debe estar confiada en el navegador
curl -s https://registro.campus.dpdns.org:8443/api/v1/health      # {"status":"ok"}
curl -s https://registro.campus.dpdns.org:8443/api/v1/info        # node_id app1/2/3
curl -k https://10.77.2.10:9443/api/v1/health                    # fallback directo
```

Ten a la mano:
- Navegador con la app abierta y **sesión OIDC iniciada** (cuenta Campus
  ADMINISTRADOR para lo completo; cuenta Campus ESTUDIANTE para lo del titular).
- Terminal lista para los `curl` de balanceo.
- Celular de un compañero con la VPN (acceso real desde otro equipo).
- [`../riesgos.md`](../riesgos.md) por si algo cae en vivo.

Mapa de los actos de la defensa:

```mermaid
flowchart LR
    A0["Pre-checks<br/>VPN + compose + health"] --> A1["Acto 1<br/>Login OIDC real"]
    A1 --> A2["Acto 2<br/>Arquitectura"]
    A2 --> A3["Acto 3<br/>Balanceo app1/2/3"]
    A3 --> A4["Acto 4<br/>Sesión centralizada Redis"]
    A4 --> A5["Acto 5<br/>Flujo funcional completo"]
    A5 --> A6["Acto 6<br/>PWA y offline"]
    A6 --> A7["Acto 7<br/>Integraciones y seguridad"]
    A7 --> A8["Acto 8<br/>Despliegue VPN real"]
    A8 --> PB["Plan B exprés<br/>si algo falla"]
```

## Acto 1 — Login OIDC Campus real (2 min)

1. Cerrar sesión → mostrar el botón **"Iniciar sesión con tu cuenta
   institucional"**.
2. Login con la cuenta Campus ESTUDIANTE → el navegador salta al IdP Campus
   (`10.77.1.10:8444/oidc`) → vuelve autenticado.
3. Cerrar sesión y pulsar **Probar con otra cuenta** para mostrar que el
   siguiente inicio envía `prompt=login` y no reutiliza la cuenta anterior.
4. Frase: *"Login OIDC con PKCE + canje BFF en el backend — el
   client_secret nunca toca el navegador. La sesión propia vive en Redis;
   Campus no ofrece logout global, por eso forzamos el formulario al cambiar
   de cuenta."*

> Si el tiempo apremia, este acto se puede comprimir a "mira, salta al IdP
> Campus y vuelve" — el detalle está en `tecnico/seguridad.md`.

## Acto 2 — La arquitectura (2 min)

Mostrar `docs/tecnico/arquitectura.md` o el diagrama:
- **3 nodos FastAPI** stateless detrás de **nginx** (TLS + balanceo round-robin).
- **PostgreSQL** centralizado + **Redis** para sesiones (sin sticky sessions).
- **IdP OIDC Campus** en INTERNET y Keycloak local solo como respaldo INTRANET
  + **un solo código, dos despliegues** (internet/intranet solo por `.env` y
  overrides de compose).

> *"Los nodos no guardan sesión en memoria — nginx puede mandar cada
> request a cualquier nodo sin perder la sesión."*

## Acto 3 — Balanceo y resiliencia (3 min)

```sh
# Repetir varias veces — node_id rota app1/app2/app3 (por la URL oficial)
for i in 1 2 3 4 5 6; do curl -s https://registro.campus.dpdns.org:8443/api/v1/info; echo; done
```

Luego (impacto alto, opcional):
```sh
cd deploy
docker compose stop app2
curl -s https://registro.campus.dpdns.org:8443/api/v1/info   # sigue app1/app3
docker compose start app2
```

> *"Nginx detecta el nodo caído y redistribuye — el usuario no nota nada."*

## Acto 4 — Sesión centralizada (2 min)

Con el usuario logueado:
```sh
docker compose -f deploy/docker-compose.yml exec redis redis-cli keys "sesion:*"
docker compose -f deploy/docker-compose.yml exec redis redis-cli get "sesion:<sid>"
```

Hacer requests que caigan en **nodos distintos** → la sesión sigue válida.

> *"La cookie `carne_sesion` solo lleva el sid; sub/rol/jti están en Redis
> compartido — cualquier nodo atiende cualquier sesión, y revocar es
> inmediato."*

## Acto 5 — Flujo funcional completo (5 min)

Recorrer el ciclo del carné (detalle por rol en
[`02-secuencias-por-rol.md`](02-secuencias-por-rol.md)):

1. **Estudiante** (cuenta Campus → titular vinculado): Inicio con alertas de
   solvencia, Mi expediente, Mi foto, Citas (franjas con cupo), Mi carné.
2. **Encargado** (cuenta Campus ENCARGADO): Titulares (buscar +
   elegibilidad), Gestionar foto (confirmar `ST24079`), Generar carné
   (`ST24080` — emisión feliz), Emitir carta (`EG24070` — cum 7.0 límite).
3. **Admin** (cuenta Campus ADMINISTRADOR): Entorno (modo STUB/REAL, salud de
   integraciones) + Bitácora (filtros + exportar CSV — mostrar que la demo
   misma ya generó eventos).

> Frase: *"Un solo código para todos los trámites — el rol decide qué
> vistas ve cada cuenta; el `titular_id` siempre sale de la sesión, nunca
> del body (RN-25)."*

## Acto 6 — PWA y offline (2 min)

- Instalable (manifest + Service Worker Workbox).
- Modo avión → la app abre y muestra datos cacheados (lecturas NetworkFirst
  5 min; escrituras requieren conexión).

## Acto 7 — Integraciones y seguridad (3 min)

- **STUB vs REAL**: `INTEGRACION_MODO=STUB` mantiene Identidad-cuentas y
  Biblioteca en STUB; `INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA` usa los
  contratos REAL disponibles. Con la cuenta institucional `he24006@ues.edu.sv`
  se puede mostrar el login OIDC Campus como ADMINISTRADOR y, desde la vista
  correspondiente, comprobar Colecturía REAL con `SA24006` (ESTUDIANTE) y
  `RR24028` (DOCENTE): `EMISION` y `RENOVACION` responden HTTP 200 y
  `solvente: true`. No mostrar contraseñas ni tokens durante la defensa.
  Mostrar `ST24075`
  (deuda), `ST24078` (timeout) en el expediente/elegibilidad. **Biblioteca
  queda en STUB temporalmente**; su cliente REAL y URL se conservan, pero el
  servicio actual devuelve 502 y los identificadores de la evidencia histórica
  deben reconfirmarse. No presentarla como integración REAL en vivo sin
  confirmación del grupo 4; para la demo usar STUB o un identificador vigente
  que Biblioteca confirme por canal privado.
- **APIs para otros equipos**: `GET /estudiantes/{id}/cuota-mensual` con
  `Bearer svc_...` — demuestra consumo de API por otro equipo (requisito).
  Las credenciales están en `database/secrets/service_credentials.local.txt`.
- **Seguridad**: rate limit, cookies HttpOnly/SameSite=Strict, bitácora
  append-only, QR del carné firmado HMAC, `titular_id` nunca del body.

```sh
# Verificación pública del carné (sin auth) — si hay uno emitido:
curl -s https://registro.campus.dpdns.org:8443/api/v1/carnes/<CODIGO>/verificacion
```

## Acto 8 — Despliegue real en la VPN (2 min)

- Corre en `https://registro.campus.dpdns.org:8443` — el **proxy reverso
  del ecosistema** (`10.77.0.3`, Caddy) termina el TLS con el wildcard
  Let's Encrypt `*.campus.dpdns.org` y reenvía a nuestro nginx
  `10.77.2.10:9443`. Modo `APP_ENV_MODE=INTERNET`+`PRUEBAS`: cookies
  `Secure`, verify TLS saliente.
- Que **otro equipo** (celular del compañero, incluso de otro grupo de la
  malla `10.77.0.0/16`) entre por la misma URL oficial.
- El ecosistema `campus.dpdns.org` ya está operativo como acceso (proxy +
  DNS + cert) y el cliente OIDC Campus ya está configurado. El navegador de
  prueba debe confiar en `deploy/certs/campus-ca.crt`.

## Respuestas a preguntas probables

| Pregunta | Respuesta |
|---|---|
| "¿Por qué 3 nodos?" | Requisito de balanceo; stateless → Redis comparte sesiones. |
| "¿Por qué Redis y no sticky sessions?" | Sticky amarra al usuario a un nodo; si cae, se cae su sesión. Redis central = cualquier nodo atiende. |
| "¿Por qué no JWT stateless?" | Validamos el JWT del IdP, pero además la sesión viva está en Redis → revocación inmediata al cerrar sesión. |
| "¿Cómo es un solo código para internet e intranet?" | Mismo compose+código; solo cambian `APP_ENV_MODE`/`APP_ENTORNO`/`INTEGRACION_MODO` y las URLs en `.env` (proc. 05). |
| "¿Qué pasa si se cae la BD o Redis?" | `/health` lo reporta (degraded); Postgres tiene volumen persistente; Redis solo guarda sesiones (se re-loguea). |
| "¿Cómo evitan sobreventa de cupos?" | `UPDATE … WHERE cupos_ocupados < cupo_max` atómico — el último cupo lo gana uno solo (probado con k6 PNF-01). |
| "¿Cómo se autentican los otros sistemas?" | `Bearer svc_...` contra `clientes_servicio` con hash Argon2id; el secreto nunca está en la BD en claro. |
| "¿Y si el IdP Campus no responde?" | El plan B activa el perfil INTRANET con Keycloak local o, para la demo funcional, el modo STUB controlado en PRUEBAS. El código de la aplicación es el mismo. |
| "¿Por qué autofirmado/mkcert?" | Solo para el acceso **directo** `10.77.2.10:9443` (fallback); la URL oficial ya sale por el proxy del ecosistema con cert Let's Encrypt válido — no hubo que gestionar DNS/cert propios. |
| "¿Escalaron a producción?" | Parcialmente — `APP_ENV_MODE=INTERNET`+`PRUEBAS` ya está activo tras el proxy; el IdP Campus, Catálogos y Colecturía tienen configuración REAL/activa. Biblioteca permanece en STUB, falta migrar códigos de adscripción y confirmar INT-06 antes de `PRODUCCION`+`REAL`. Certificados, IdP, respaldos y migraciones se detallan en `manuales/riesgos.md` y `manuales/despliegue.md`. |
| "¿Qué pasa si se cae la VPN o el PC?" | La app solo vive en la VPN del aula; el PC del coordinador es el servidor. Mitigaciones documentadas en `manuales/riesgos.md` (IP fija, suspensión off, dumps). |

## Plan B exprés (si algo falla en vivo)

| Si falla… | Plan B |
|---|---|
| IdP Campus / login OIDC | Activar el respaldo INTRANET o el modo STUB: `IDENTIDAD_API_URL=` vacío + `docker compose restart app1 app2 app3` → login con `ST24001`/`encargado_test` (ver `03-plan-b.md` §2) |
| La VPN se cae | Mostrar `https://localhost:9443` local (misma imagen) + capturas de respaldo |
| Un nodo cae "a propósito" y no vuelve | `docker compose start app2` o seguir con 2 nodos |
| El navegador no abre la URL | `curl -k` en terminal + capturas previas |
| Se acaban los datos de prueba | Cualquier `ST24xxx`/`EG24xxx`/`EM24xxx` del seed; más con `seed_data_v2.py` |
| El celular del compañero no tiene VPN | Mostrar acceso desde tu navegador + explicar topología |
| Postgres/Redis caído | `docker compose restart <svc>`; sesiones se re-loguean |
| Todo el stack caído | `docker compose up -d` + `docker compose ps` — ver `riesgos.md` §1 |

## Checklist final post-defensa

- [ ] Guion repasado, comandos probados 10 min antes
- [ ] VPN estable, IP del servidor verificada (`ipconfig`)
- [ ] Stack healthy (nginx + app1/2/3 + postgres + redis)
- [ ] CA Campus instalada y login OIDC probado con las cuentas disponibles
- [ ] Sesión de la cuenta Campus ADMINISTRADOR iniciada en el navegador
- [ ] Capturas de respaldo por si falla lo visual
- [ ] `riesgos.md` y `03-plan-b.md` a la mano
