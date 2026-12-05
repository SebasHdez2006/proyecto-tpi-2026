# Procedimiento 07 — Guion de la defensa

> Caso: la presentación/defensa del proyecto. Este manual es el **guion de
> demo en vivo** — qué mostrar, en qué orden, con qué comandos, y cómo
> responder las preguntas probables. Todo lo de aquí ya está verificado
> funcionando en `https://10.77.2.100:9443`.

## 0. Antes de empezar (5 min)

```sh
# Checklist previo — todo debe estar verde
ipconfig | findstr "10.77"                                   # VPN conectada, IP 10.77.2.x
cd deploy && docker compose -f docker-compose.yml ps          # 6 contenedores
curl -k https://10.77.2.100:9443/api/v1/health                # {"status":"ok"}
curl -k https://10.77.2.100:9443/api/v1/info                  # node_id app1/2/3
```

Ten a la mano:
- Un navegador con la app abierta y sesión iniciada (`admin_test` o `encargado_test` para lo completo).
- Una terminal lista para los `curl` de balanceo.
- El celular de un compañero con la VPN (para mostrar acceso real desde otro equipo).

## 1. Guion de demo (sugerido, ~15-20 min)

### Acto 1 — La arquitectura (2 min)

Mostrar `docs/arquitectura.md` o el diagrama:
- **3 nodos FastAPI** stateless detrás de **nginx** (TLS + balanceo).
- **PostgreSQL** centralizado + **Redis** para sesiones (sin sticky sessions).
- **Un solo código, dos despliegues** (internet/intranet por `.env`).

> Frase clave: *"Los nodos no guardan sesión en memoria — por eso nginx
> puede mandar cada request a cualquier nodo sin perder la sesión."*

### Acto 2 — Balanceo y resiliencia (3 min)

```sh
# Repetir varias veces — node_id rota app1/app2/app3
for i in 1 2 3 4 5 6; do curl -k https://10.77.2.100:9443/api/v1/info; echo; done
```

Luego (opcional, impacto alto):
```sh
docker compose stop app2        # tumbar un nodo
curl -k https://10.77.2.100:9443/api/v1/info   # sigue respondiendo app1/app3
docker compose start app2       # levantarlo
```

> *"Nginx detecta el nodo caído (proxy_next_upstream) y redistribuye — el
> usuario no nota nada."*

### Acto 3 — Login y sesión centralizada (3 min)

1. En el navegador: cerrar sesión → login con `estudiante_test`.
2. Mostrar que la sesión vive en **Redis**, no en el nodo:
   ```sh
   docker compose exec redis redis-cli keys "sesion:*"
   docker compose exec redis redis-cli get "sesion:<sid>"   # {sub, rol, jti}
   ```
3. Hacer requests que caigan en **nodos distintos** → la sesión sigue válida
   (la cookie `carne_sesion` es el `sid`; los datos están en Redis).

> *"La cookie solo lleva el sid; el sub/rol/jti están en Redis compartido —
> por eso cualquier nodo atiende cualquier sesión."*

### Acto 4 — Flujo funcional completo (5 min)

Recorrer el ciclo del carné en la UI:
1. **Mi expediente** — datos del titular (ST24001).
2. **Mi foto** — mostrar upload + estados (CARGADA→CONFIRMADA).
3. **Citas** — ver franjas con cupo, reservar una (comprobante), cancelar.
4. Cambiar a `encargado_test` → **Gestionar foto** (confirmar presencial),
   **Titulares** (buscar, elegibilidad), **Generar carné**.
5. Volver al estudiante → **Mi carné** → mostrar QR + verificación pública.
6. `admin_test` → **Bitácora** (eventos append-only) + **Entorno** (modo
   STUB/REAL, config).

### Acto 5 — PWA y offline (2 min)

- Mostrar que es **PWA instalable** (manifest + SW).
- Modo avión → la app abre y muestra datos cacheados (NetworkFirst).
- *"Las lecturas se sirven de caché 5 min; las escrituras requieren conexión."*

### Acto 6 — Integraciones y seguridad (3 min)

- **STUB vs REAL**: `INTEGRACION_MODO=STUB` responde Colectoría/Biblioteca
  desde `stubs_map.json` (ST24075 deuda, ST24077 multa, ST24078 timeout).
  Mostrar que cambiar el JSON cambia el comportamiento sin rebuild.
- **APIs para otros equipos**: `GET /estudiantes/{id}/cuota-mensual` con
  `Bearer svc_...` — demuestra consumo de API de otro equipo (requisito).
- **Seguridad**: rate limit (5 login/min), cookies HttpOnly/SameSite,
  bitácora append-only, QR del carné firmado HMAC, `titular_id` nunca del
  body (RN-25).

### Acto 7 — Despliegue real en la VPN (2 min)

- Mostrar que corre en `https://10.77.2.100:9443` dentro de la VPN del
  aula — no es localhost.
- Que **otro equipo** (celular del compañero) entre con su usuario VPN.
- Mencionar el ecosistema `campus.dpdns.org` (Keycloak + DNS + cert)
  identificado para la integración institucional.

## 2. Respuestas a preguntas probables

| Pregunta | Respuesta |
|---|---|
| "¿Por qué 3 nodos?" | Requisito de balanceo de la guía; demuestran distribución y resiliencia. Son stateless → Redis comparte sesiones. |
| "¿Por qué Redis y no sticky sessions?" | Sticky amarra al usuario a un nodo; si cae, se cae su sesión. Redis central = cualquier nodo atiende. |
| "¿Por qué no JWT en cada request?" | Sí validamos JWT, pero además exigimos sesión viva en Redis → revocación inmediata al cerrar sesión. |
| "¿Cómo es un solo código para internet e intranet?" | Mismo compose+código; solo cambian `APP_ENV_MODE`/`APP_ENTORNO`/`INTEGRACION_MODO` y las URLs en `.env` (ver proc.05). |
| "¿Qué pasa si se cae la BD o Redis?" | `/health` lo reporta (degraded); las sesiones fallan pero la BD es la fuente de verdad. Postgres tiene volumen persistente. |
| "¿Cómo evitan sobreventa de cupos?" | `UPDATE … WHERE cupos_ocupados < cupo_max` atómico — el último cupo lo gana uno solo (probado con k6). |
| "¿Cómo se autentican los otros sistemas?" | `Bearer svc_...` validado contra `clientes_servicio` con hash Argon2id; el secreto nunca está en la BD en claro. |
| "¿Y si el IdP no existe?" | Modo STUB: el "código" es el identificador y se firma un JWT HS256 de desarrollo — todo el flujo posterior es real. Prohibido en PRODUCCION. |
| "¿Por qué autofirmado?" | Es la PoC en VPN; el cert real viene del ecosistema campus cuando el docente lo entregue (ya solicitado). mkcert/cert válido es mejora documentada. |
| "¿Escalaron a producción?" | No — es PoC académica. Los puntos de producción (cert válido, IdP real, migraciones Alembic, backups) están documentados como mejoras. |

## 3. Plan B de demo (si algo falla en vivo)

| Si falla… | Plan B |
|---|---|
| La VPN se cae | Mostrar la app en `https://localhost:9443` local + explicar que es la misma imagen |
| Un nodo cae "a propósito" y no vuelve | `docker compose start app2` o seguir con 2 nodos (sigue funcionando) |
| El navegador no abre la URL | `curl -k` en terminal para mostrar que responde + capturas previas |
| Se acaban las cuentas de prueba | Sembrar más con `seed_data_v2.py` o usar cualquier `ST24xxx`/`EG24xxx` del seed |
| El celular del compañero no tiene VPN | Mostrar el acceso desde tu propio navegador + explicar la topología |

## 4. Datos de demostración útiles

| Dato | Valor |
|---|---|
| Titular estudiante | `ST24001` (estudiante_test) |
| Con deuda matrícula (STUB) | `ST24075` |
| Con deuda mensualidad | `ST24076` |
| Con multa biblioteca | `ST24077` |
| Servicio externo caído (timeout) | `ST24078` |
| Cuenta staff | `encargado_test` → EN24001 |
| Cuenta admin | `admin_test` → AD24001 |
| Cuenta sin expediente | `staff_test` (ENCARGADO, titular NULL) |
| API key servicio | `svc_<nombre>_<sufijo>` — valores en `database/secrets/service_credentials.local.txt` (gitignored) |
| Verificación pública carné | `GET /api/v1/carnes/{codigo}/verificacion` (sin auth) |

## 5. Checklist final post-defensa

- [ ] Guion repasado, comandos probados 10 min antes
- [ ] VPN estable, IP verificada
- [ ] Stack healthy, balanceo confirmado
- [ ] Sesión de `admin_test`/`encargado_test` iniciada en el navegador
- [ ] Capturas de respaldo por si falla lo visual
- [ ] Documentos listos para mostrar: `arquitectura.md`, `tecnologias.md`, `api.md`
