# Evidencia — modo `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS` e2e (dic-2026)

Verificación de punta a punta del sistema corriendo en modo INTERNET tras
la **ruta oficial asignada** `https://registro.campus.dpdns.org:8443`
(proxy reverso del ecosistema `10.77.0.3` / Caddy → `10.77.2.10:9443`,
cert wildcard Let's Encrypt `*.campus.dpdns.org` válido).

## 1. Config aplicada

`deploy/env/.env` (respaldo INTRANET en `deploy/env/.env.intranet-backup`):

```ini
APP_ENV_MODE=INTERNET        # cookies Secure + verify TLS saliente
APP_ENTORNO=PRUEBAS          # STUB permitido (PRODUCCION prohibido aún)
APP_FQDN=registro.campus.dpdns.org
BIBLIOTECA_API_URL=https://biblioteca.campus.dpdns.org:8443/api/v1
CORS_ALLOWED_ORIGINS=…,https://registro.campus.dpdns.org:8443
```

Keycloak local (realm `tpi115`, client `carne-pwa`): redirect URIs
`https://registro.campus.dpdns.org:8443/*` y `https://registro.campus.dpdns.org/*`
registradas vía Admin API.

Fix de datos: `cuentas.sub` de las 3 cuentas OIDC actualizado al `sub`
real del realm `tpi115` recreado (según `secrets/credenciales.md` §4).

## 2. Pruebas ejecutadas (09-dic-2026)

| Prueba | Resultado |
|---|---|
| `GET https://registro.campus.dpdns.org:8443/` | 200 — PWA servida por el proxy |
| `manifest.webmanifest` / `sw.js` | 200 |
| `GET /api/v1/health` | `{"status":"ok"}` a través del proxy |
| `GET /api/v1/info` | `node_id` rota `app1`/`app2`/`app3` vía proxy |
| Cert TLS | Válido: `CN=*.campus.dpdns.org`, Let's Encrypt (YE2), nov-2026→feb-2027, `ssl_verify_result=0` |
| Flujo OIDC completo | authorize → `?code=` → `POST /api/v1/sesion` → **201**, rol `ESTUDIANTE` (usuario `oidc.estudiante`) |
| Cookies de sesión | `Secure; HttpOnly; SameSite=Strict` (efecto `APP_ENV_MODE=INTERNET`) |
| Sesión distribuida | 6 requests rotando app1/2/3 con la misma sesión (Redis compartido) |
| `*.campus.ues` (nameserver sin respaldo) | `registro.campus.ues` → `10.77.0.2` pero TCP `:9443` timeout — no usable |
| BIBLIOTECA (grupo 4) | `biblioteca.campus.dpdns.org:8443` → 502 / `10.77.4.10` inalcanzable en el momento de la prueba |

## 3. Lo que falta para "INTERNET completo"

- Client OIDC propio en el realm `campus` (`idp.campus.dpdns.org:8443`)
  con sus usuarios/`sub` — hoy el login usa el Keycloak local `tpi115`.
- APIs reales de Colecturía / Catálogos / Proceso de grado → recién ahí
  `APP_ENTORNO=PRODUCCION` + `INTEGRACION_MODO=REAL` global.
- IP pública/NAT si se quisiera alcance fuera de la VPN (infraestructura
  del docente — hoy todo sigue en red privada `10.77.0.0/16`).

Referencia: proc. `05` (modos), proc. `01`/`13` (integración docente),
`manuales/riesgos.md` §3 (qué hacer si el proxy cae).
