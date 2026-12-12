# Evidencia — modo `APP_ENV_MODE=INTERNET` + `APP_ENTORNO=PRUEBAS` e2e (dic-2026)

Verificación de punta a punta del sistema corriendo en modo INTERNET tras
la **ruta oficial asignada** `https://registro.campus.dpdns.org:8443`
(proxy reverso del ecosistema `10.77.0.3` / Caddy → `10.77.2.10:9443`,
cert wildcard Let's Encrypt `*.campus.dpdns.org` válido).

> **Actualización documental (11-dic-2026):** esta evidencia conserva los
> resultados observados el 09-dic. La configuración de Biblioteca usa la URL
> oficial `https://biblioteca.campus.dpdns.org:8443/api/v1`; la prueba e2e con
> `EST-001`/`EST-002` quedó como evidencia histórica porque una validación
> posterior recibió 404 para ambos IDs. El 502 que aparece abajo describe solo
> aquella prueba histórica. El modo actual es `INTEGRACION_MODO=STUB` más
> `INTEGRACION_MODO_REAL=BIBLIOTECA,CATALOGOS`. Biblioteca tiene el transporte
> REAL activo y Catálogos permite consultar la jerarquía, pero los IDs actuales
> de prueba de INT-02 y la migración de códigos de adscripción siguen pendientes.
> Colecturía e Identidad continúan pendientes de contrato, URL y credencial.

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
| BIBLIOTECA (grupo 4) | `biblioteca.campus.dpdns.org:8443` → 502 en esa prueba histórica; ver actualización vigente arriba |

## 3. Lo que falta para "INTERNET completo"

- Client OIDC propio en el realm `campus` (`idp.campus.dpdns.org:8443`)
  con sus usuarios/`sub` — hoy el login usa el Keycloak local `tpi115`.
- Contratos, URLs, credenciales de servicio y prueba e2e de Colecturía e
  Identidad antes de habilitarlas en REAL. Catálogos ya está habilitado para
  lectura, pero requiere migrar los códigos de adscripción de la BD. Proceso de
  grado consume nuestras APIs ofrecidas y debe confirmar que puede integrarse.
- Validación operativa y de seguridad antes de `APP_ENTORNO=PRODUCCION`;
  activar `INTEGRACION_MODO=REAL` global solo cuando estén disponibles todas
  las integraciones salientes requeridas.
- IP pública/NAT si se quisiera alcance fuera de la VPN (infraestructura
  del docente — hoy todo sigue en red privada `10.77.0.0/16`).

Referencia: proc. `05` (modos), proc. `01`/`13` (integración docente),
`manuales/riesgos.md` §3 (qué hacer si el proxy cae).
