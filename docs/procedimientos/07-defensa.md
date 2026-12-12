# Procedimiento 07 — Guion de la defensa

> Caso: la presentación/defensa del proyecto. Los **manuales de demo
> completos** viven en [`../manuales/demo/`](../manuales/demo/README.md):
>
> | Manual | Contenido |
> |---|---|
> | [`../manuales/demo/README.md`](../manuales/demo/README.md) | Índice, acceso VPN y **cuentas OIDC** |
> | [`../manuales/demo/01-guion-defensa.md`](../manuales/demo/01-guion-defensa.md) | Guion cronometrado (~15–20 min) por actos |
> | [`../manuales/demo/02-secuencias-por-rol.md`](../manuales/demo/02-secuencias-por-rol.md) | Recorridos detallados por rol + titulares del seed |
> | [`../manuales/demo/03-plan-b.md`](../manuales/demo/03-plan-b.md) | Qué hacer si algo falla en vivo |
>
> Este archivo queda como resumen operativo rápido. Si el IdP (Keycloak)
> no responde en vivo, el plan B está en `manuales/demo/03-plan-b.md` §2
> (modo STUB).

## 0. Antes de empezar (5 min)

```sh
# Checklist previo — todo debe estar verde
ipconfig | findstr "10.77"                                   # VPN conectada, IP 10.77.2.x
cd deploy && docker compose -f docker-compose.yml ps          # 6 contenedores
docker compose ps | findstr keycloak                          # IdP local arriba (perfil idp)
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # {"status":"ok"} — oficial
curl -s https://registro.campus.dpdns.org:8443/api/v1/info     # node_id app1/2/3
```

Ten a la mano:
- Navegador con la app abierta y sesión OIDC iniciada (`oidc.admin` para lo completo; `oidc.estudiante` para el flujo del titular). Claves en `secrets/credenciales.md` §4.
- Terminal lista para los `curl` de balanceo.
- Celular de un compañero con la VPN (acceso real desde otro equipo).
- `manuales/demo/03-plan-b.md` por si algo cae en vivo.

## 1. Guion resumido (~15–20 min)

1. **Login OIDC** — `oidc.estudiante` salta a Keycloak (`10.77.2.10:8081`) y vuelve. *"Login real con PKCE + canje BFF; el client_secret nunca toca el navegador."*
2. **Arquitectura** — 3 nodos stateless + nginx + Postgres + Redis; un solo código internet/intranet. `docs/tecnico/arquitectura.md`.
3. **Balanceo** — `for i in 1 2 3 4 5 6; do curl -s https://registro.campus.dpdns.org:8443/api/v1/info; echo; done` → rota app1/2/3 (atraviesa el proxy del ecosistema); opcional `docker compose stop app2` para ver resiliencia.
4. **Sesión en Redis** — `docker compose exec redis redis-cli keys "sesion:*"`; cualquier nodo atiende cualquier sesión.
5. **Flujo funcional** — estudiante (`OIDCEST01`): expediente, foto, citas, carné. Encargado (`oidc.encargado`): Titulares/elegibilidad, Gestionar foto (`ST24079`), Generar carné (`ST24080`), carta (`EG24070`). Admin (`oidc.admin`): Entorno + Bitácora.
6. **PWA** — instalable; modo avión muestra caché.
7. **Integraciones** — STUB (`ST24075`/`76`/`77`/`78`) vs REAL; APIs `Bearer svc_...`; seguridad (rate limit, bitácora, QR HMAC).
8. **Despliegue real** — corre en la VPN del aula **detrás del proxy del ecosistema** (`registro.campus.dpdns.org:8443`, cert Let's Encrypt válido); otro equipo entra; falta migrar al IdP `campus`.

Detalle paso a paso en `manuales/demo/01-guion-defensa.md` y
`manuales/demo/02-secuencias-por-rol.md`.

## 2. Respuestas a preguntas probables

| Pregunta | Respuesta |
|---|---|
| "¿Por qué 3 nodos?" | Requisito de balanceo; stateless → Redis comparte sesiones. |
| "¿Por qué Redis y no sticky sessions?" | Sticky amarra al usuario a un nodo; si cae, se cae su sesión. Redis central = cualquier nodo atiende. |
| "¿Por qué no JWT en cada request?" | Validamos el JWT del IdP, pero además exigimos sesión viva en Redis → revocación inmediata al cerrar sesión. |
| "¿Cómo es un solo código para internet e intranet?" | Mismo compose+código; solo cambian `APP_ENV_MODE`/`APP_ENTORNO`/`INTEGRACION_MODO` y las URLs en `.env` (ver proc.05). |
| "¿Qué pasa si se cae la BD o Redis?" | `/health` lo reporta (degraded); Postgres tiene volumen persistente; Redis solo guarda sesiones (se re-loguea). |
| "¿Cómo evitan sobreventa de cupos?" | `UPDATE … WHERE cupos_ocupados < cupo_max` atómico — el último cupo lo gana uno solo (probado con k6). |
| "¿Cómo se autentican los otros sistemas?" | `Bearer svc_...` validado contra `clientes_servicio` con hash Argon2id; el secreto nunca está en la BD en claro. |
| "¿Y si el IdP no existe?" | Modo STUB: login con el identificador del titular (`ST24001`, `encargado_test`) — todo el flujo posterior es real. Prohibido en PRODUCCION. |
| "¿Por qué autofirmado/mkcert?" | Solo para el acceso **directo** `10.77.2.10:9443` (fallback); la URL oficial ya sale por el proxy del ecosistema con cert Let's Encrypt válido — no hubo que gestionar DNS/cert propios. |
| "¿Escalaron a producción?" | Parcialmente — `APP_ENV_MODE=INTERNET`+`PRUEBAS` ya está activo tras el proxy; `PRODUCCION`+`REAL` queda pendiente de que existan las APIs reales de los otros grupos (sin ellas daría 503 a propósito). Cert propio/IdP institucional/backups/migraciones documentados en `manuales/riesgos.md` y `manuales/despliegue.md`. |
| "¿Qué pasa si se cae la VPN o el PC?" | La app solo vive en la VPN del aula; el PC del coordinador es el servidor. Mitigaciones en `manuales/riesgos.md` §1–§2. |

## 3. Plan B exprés

| Si falla… | Plan B |
|---|---|
| Keycloak / login OIDC | `IDENTIDAD_API_URL=` vacío + `docker compose restart app1 app2 app3` → login STUB con `ST24001`/`encargado_test`/`admin_test` (detalle: `manuales/demo/03-plan-b.md` §2) |
| La VPN se cae | `https://localhost:9443` local (misma imagen) + capturas de respaldo |
| Un nodo cae "a propósito" y no vuelve | `docker compose start app2` o seguir con 2 nodos |
| El navegador no abre la URL | `curl -k` en terminal + capturas previas |
| Se acaban los datos de prueba | Cualquier `ST24xxx`/`EG24xxx`/`EM24xxx` del seed; re-sembrar si hace falta |
| Postgres/Redis caído | `docker compose restart <svc>`; sesiones se re-loguean |
| Todo el stack caído | `docker compose up -d` + `docker compose ps` — `manuales/riesgos.md` §1/§11 |

## 4. Datos de demostración útiles

| Dato | Valor |
|---|---|
| Login OIDC estudiante | `oidc.estudiante` → titular `OIDCEST01` |
| Login OIDC encargado / admin | `oidc.encargado` / `oidc.admin` (sin titular — eligen con Titulares) |
| Claves OIDC | `secrets/credenciales.md` §4 (gitignored) |
| Login STUB (plan B) | `ST24001`, `encargado_test`, `admin_test`, `staff_test` |
| Escenarios STUB | `ST24075` deuda mat., `ST24076` deuda mens., `ST24077` multa, `ST24078` timeout |
| Emisión feliz / foto pendiente | `ST24080` / `ST24079` |
| Carné vencido / anulado | `ST24081` / `ST24082` |
| Carta egresado | `EG24069` no (6.9) · `EG24070` sí (7.0) · `EG24071` sí (7.1) · `EG24072` sin CUM |
| API key servicio | `svc_<nombre>_<sufijo>` — `database/secrets/service_credentials.local.txt` (gitignored) |
| Verificación de carné | `GET /api/v1/carnes/{codigo}/verificacion` con sesión o Bearer de Biblioteca |

## 5. Checklist final post-defensa

- [ ] Guion repasado, comandos probados 10 min antes
- [ ] VPN estable, IP verificada
- [ ] Stack healthy **incluido keycloak**
- [ ] Login OIDC probado con los 3 usuarios
- [ ] Sesión de `oidc.admin` iniciada en el navegador
- [ ] Capturas de respaldo por si falla lo visual
- [ ] `manuales/demo/03-plan-b.md` a la mano
- [ ] Documentos listos para mostrar: `tecnico/arquitectura.md`, `tecnico/tecnologias.md`, `tecnico/api.md`
