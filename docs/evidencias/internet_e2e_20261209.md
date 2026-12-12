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
> `INTEGRACION_MODO_REAL=CATALOGOS,COLECTURIA`. Biblioteca queda en STUB
> temporalmente porque el servicio devolvió 502 en la reconfirmación; Catálogos
> permite consultar la jerarquía, Colecturía tiene prueba bilateral cerrada,
> pero la migración de códigos de adscripción sigue pendiente.
> La identidad OIDC Campus ya está activa; Colecturía quedó habilitada en REAL
> y fue revalidada para `SA24006`/`RR24028` el 12-dic-2026. INT-06 continúa
> en STUB por falta de contrato de altas/bajas; consultar
> [`../ESTADO-ACTUAL.md`](../ESTADO-ACTUAL.md) para el corte vigente.

## 1. Config aplicada

`deploy/env/.env` (respaldo INTRANET en `deploy/env/.env.intranet-backup`):

```ini
APP_ENV_MODE=INTERNET        # cookies Secure + verify TLS saliente
APP_ENTORNO=PRUEBAS          # STUB permitido (PRODUCCION prohibido aún)
APP_FQDN=registro.campus.dpdns.org
BIBLIOTECA_API_URL=https://biblioteca.campus.dpdns.org:8443/api/v1
CORS_ALLOWED_ORIGINS=…,https://registro.campus.dpdns.org:8443
```

El cliente activo es Campus (`AUTH_ISSUER=https://10.77.1.10:8444` y
`IDENTIDAD_API_URL=https://10.77.1.10:8444/oidc`). El Keycloak local se
conserva solo en el override INTRANET.

## 2. Pruebas ejecutadas (09-dic-2026)

| Prueba | Resultado |
|---|---|
| `GET https://registro.campus.dpdns.org:8443/` | 200 — PWA servida por el proxy |
| `manifest.webmanifest` / `sw.js` | 200 |
| `GET /api/v1/health` | `{"status":"ok"}` a través del proxy |
| `GET /api/v1/info` | `node_id` rota `app1`/`app2`/`app3` vía proxy |
| Cert TLS | Válido: `CN=*.campus.dpdns.org`, Let's Encrypt (YE2), nov-2026→feb-2027, `ssl_verify_result=0` |
| Flujo OIDC completo (histórico) | authorize → `?code=` → `POST /api/v1/sesion` → **201**, rol `ESTUDIANTE` (usuario local de pruebas; no representa el Campus actual) |
| Cookies de sesión | `Secure; HttpOnly; SameSite=Strict` (efecto `APP_ENV_MODE=INTERNET`) |
| Sesión distribuida | 6 requests rotando app1/2/3 con la misma sesión (Redis compartido) |
| `*.campus.ues` (nameserver sin respaldo) | `registro.campus.ues` → `10.77.0.2` pero TCP `:9443` timeout — no usable |
| BIBLIOTECA (grupo 4) | `biblioteca.campus.dpdns.org:8443` → 502 en esa prueba histórica; ver actualización vigente arriba |

## 3. Verificación adicional del estado actual (11-dic-2026)

| Comprobación | Resultado |
|---|---|
| `POST /api/v1/sesion/oidc/inicio` con `forzar_login=true` | URL Campus incluye `prompt=login` |
| `POST /api/v1/sesion/cierre` | `Cache-Control: no-store` y eliminación de `carne_oidc_tx`, además de las cookies de sesión |
| Cuentas locales Campus | Cuatro cuentas activas vinculadas por `issuer + sub`, una por rol ADMINISTRADOR, DOCENTE, ENCARGADO y ESTUDIANTE |
| Despliegue | `app1`, `app2`, `app3` y `nginx` reconstruidos/recreados; Postgres y Redis compartidos permanecen activos |
| CA del IdP | `deploy/certs/campus-ca.crt` debe estar confiada en el navegador de prueba; no la instala `Instalar-Certificado-App.bat` |

Esta evidencia no registra correos, `sub`, secretos ni contraseñas. La prueba
interactiva con contraseña Campus debe ejecutarse desde un navegador que confíe
en la CA Campus; el backend no considera válido un login hasta completar el
callback y encontrar la cuenta activa correspondiente.

## 4. Lo que falta para "INTERNET completo"

- Contratos, URLs, credenciales de servicio y prueba e2e de Colecturía e
  Identidad antes de habilitarlas en REAL. Catálogos ya está habilitado para
  lectura, pero requiere migrar los códigos de adscripción de la BD. Proceso de
  grado consume nuestras APIs ofrecidas y debe confirmar que puede integrarse.
- Validación operativa y de seguridad antes de `APP_ENTORNO=PRODUCCION`;
  activar `INTEGRACION_MODO=REAL` global solo cuando estén disponibles todas
  las integraciones salientes requeridas.
- IP pública/NAT si se quisiera alcance fuera de la VPN (infraestructura
  del docente — hoy todo sigue en red privada `10.77.0.0/16`).
- Renovación de `deploy/certs/campus-ca.crt` antes del 22-dic-2026.

Referencia: proc. `05` (modos), proc. `01`/`13` (integración docente),
`manuales/riesgos.md` §3 (qué hacer si el proxy cae).
