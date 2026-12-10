# Launcher — Arrancador del servidor TPI115

GUI de escritorio (tkinter, solo stdlib de Python — sin dependencias extra)
que automatiza el encendido del sistema descrito en
`docs/procedimientos/17-arranque-y-apagado.md`.

## Abrir

```sh
python launcher/app.py
```

o doble clic en `launcher/Arrancar-Servidor.bat`.

Los campos se guardan en `launcher/config.json` (gitignored) — la próxima
vez abre con lo último usado.

## Pestañas

| Pestaña | Qué hace |
|---|---|
| **Arranque** | Lo de siempre: modo, campos, **INICIAR TODO**, cert, Keycloak. Antes de levantar comprueba el readiness de integración y se niega a arrancar en `REAL` incompleto. |
| **Operación** | Estado/health, contenedores, logs, reiniciar apps, migrar, re-sembrar (pide confirmación), detener; **Panel monitor** (levanta `monitor/` en `:8090`); **Respaldar ahora** / **Restaurar…** con rotación; cadena de pruebas y regresión UI; **Watchdog** (vigila `/health` cada 60 s y recupera el stack). |
| **Integración** | Readiness del `.env` actual o «como REAL», conformidad de las APIs que ofrecemos y consumimos, ensayo contra el mock de los otros grupos, abrir informes. |

Operación e Integración llaman al mismo núcleo que `python scripts/ops.py`
(`scripts/opslib/`) — ver `docs/procedimientos/20-automatizacion-operativa.md`.

## Arranque desatendido

```sh
python launcher/app.py --auto             # arranca con la config guardada y sale
python launcher/app.py --auto --watchdog  # …y se queda vigilando
```

Sin ventana; registra en `launcher/auto.log`. Espera a Docker hasta 10 min y
reintenta el flujo 3 veces. `scripts\windows\Instalar-Tareas.bat` lo registra
al inicio de sesión junto con el respaldo diario.

## Modos

### INTRANET (VPN) — respaldo (era el modo hasta dic-2026)

Campos: IP VPN, dominio (vacío = `{ip}.nip.io`), puertos HTTP/HTTPS/Keycloak,
cuenta y ruta de `vpncmd.exe`. Config previa guardada en
`deploy/env/.env.intranet-backup`.

> **El modo activo hoy es INTERNET+PRUEBAS** (ver abajo): el stack corre
> con `APP_ENV_MODE=INTERNET` tras el proxy `registro.campus.dpdns.org:8443`.
> El modo INTRANET sigue disponible como fallback si se necesita
> `verify=False` para APIs con cert interno.

**INICIAR TODO** hace, en orden:

1. Verifica que Docker Desktop responde.
2. Conecta la VPN (`vpncmd /CLIENT /CMD AccountConnect <cuenta>`).
3. Detecta la IP real `10.77.x.x` con `ipconfig` (si difiere del campo,
   usa la real y actualiza el campo).
4. Reescribe los `.env` que dependen de la IP/puertos
   (`deploy/.env`: `VITE_IDP_AUTHORIZE_URL`, `DOMAIN`, `KC_HOSTNAME`,
   `HTTP(S)_PORT`; `deploy/env/.env`: `AUTH_ISSUER`, puertos) — con backup
   `.bak` automático y secretos enmascarados en el log.
5. `docker compose -f docker-compose.yml -f docker-compose.intranet.yml
   [--profile idp] [--profile dev si está marcado] up -d --remove-orphans`
   — con `--build` solo si cambiaron los `VITE_*` (la IP nueva exige
   rebuild del frontend que va dentro de la imagen de nginx).
6. Health checks con reintentos (`localhost` + IP VPN + Keycloak) — los
   contenedores tardan ~1 min en bootear tras un recreate.

Botones extra: **Detectar IP**, **Regenerar cert** (mkcert con la IP/domino
actual — necesario cuando la IP cambia, proc. 17 §5), **Actualizar
Keycloak** (añade las redirect URIs del client `carne-pwa` vía Admin API y
sincroniza `keycloak_setup.py`), **Abrir app**.

### INTERNET — activo en PRUEBAS (dic-2026)

El stack corre hoy con `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS`
atrás del proxy `registro.campus.dpdns.org:8443` (cert wildcard Let's
Encrypt válido, verificado e2e con login OIDC del Keycloak local).
`INTEGRACION_MODO_REAL=BIBLIOTECA`; `PRODUCCION` sigue bloqueado hasta
que existan las APIs reales (proc. 05).

Campos: dominio real (`registro.campus.dpdns.org`), URL del IdP campus,
realm, client ID/secret/audience, puertos 80/443.

**INICIAR TODO** hace:

1. Docker check.
2. DNS público del dominio (`check_dns`).
3. Reescribe `deploy/.env` + `deploy/env/.env` con los valores internet
   (`AUTH_ISSUER`/`JWKS`/`IDENTIDAD` del IdP real, `APP_ENTORNO=PRODUCCION`,
   `INTEGRACION_MODO=REAL`, CORS, redirect URI) — mismo motor `env_set`.
4. `compose -f docker-compose.yml -f docker-compose.internet.yml up -d
   --remove-orphans --build` (sin VPN ni Keycloak local).
5. Verifica `https://<dominio>/api/v1/health` y si el cert cubre el dominio.

> **Pendientes manuales del modo internet** (no automatizables): el
> registro DNS A lo crea el docente/Technitium, el cert TLS real va en
> `deploy/certs/` y los secretos (`AUTH_CLIENT_SECRET`,
> `CARNE_QR_HMAC_SECRET`, `POSTGRES_PASSWORD`) se completan en
> `deploy/env/.env` — el launcher avisa cuáles faltan.

## Notas

- `--remove-orphans` limpia contenedores del modo anterior al cambiar de
  modo (ej. Keycloak queda fuera en internet).
- Las sesiones/Redis y los datos de Postgres sobreviven al cambio de modo
  (volúmenes persistentes).
- Si la IP VPN cambia: cert mkcert + redirect URIs de Keycloak + rebuild —
  el launcher lo detecta y te deja los botones a un clic, o guías en
  proc. 17 §5.
