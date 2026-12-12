# Notas para agentes

- Proyecto universitario TPI115 (guía en la raíz). Reglas duras: APIs REST
  programadas a mano (prohibido json-server/Supabase/Firebase/PostgREST/Hasura),
  sin sticky sessions (Redis central), HTTPS siempre, un solo código para
  internet e intranet (toda diferencia va en `.env`/overrides de compose).
- Backend: FastAPI en `backend/`, prefijo `/api/v1`, config por
  `app/core/config.py` (pydantic-settings, variables de entorno). OpenAPI en
  `/api/docs`.
- Frontend: React+Vite PWA en `frontend/` (`vite-plugin-pwa`). `npm run build`
  genera `dist/` + `sw.js`.
- Estructura de datos: DDL en `database/schema/schema_v2.sql`, seed en
  `database/seed/seed_data_v2.py`, escenarios STUB en
  `database/stubs/stubs_map.json`, credenciales generadas en
  `database/secrets/` (gitignored).
- VPN UES: red plana `10.77.0.0/16` (toda `10.77.x.x` se ve entre grupos).
  Esquema docente: servidores con IP fija `10.77.2.2–99`, clientes DHCP
  `100–253`. Plan del grupo en `docs/vpn/PLAN-IP-FIJAS-GRUPO2.md`
  (servidor `10.77.2.10`; script `scripts/vpn/Fijar-IP-VPN.bat`).
- Despliegue: `deploy/docker-compose.yml` + overrides por entorno. Nginx sirve
  estáticos y balancea a app1/2/3 (round-robin). El TLS público lo termina el
  **proxy reverso del ecosistema** (`*.campus.dpdns.org`, Caddy en `10.77.0.3`)
  que reenvía a nuestro nginx `:9443`; `deploy/certs/` sigue siendo el cert
  interno (autofirmado si faltan; mkcert recomendado) para el acceso directo
  por IP dentro de la VPN.
- Estado actual (12-dic-2026): `APP_ENV_MODE=INTERNET` +
  `APP_ENTORNO=PRUEBAS` activos tras el proxy
  `registro.campus.dpdns.org:8443`. El login usa el IdP OIDC Campus, valida
  `issuer + sub` contra las cuentas locales y tiene vinculadas las cuatro
  cuentas activas del grupo 1/3 (ADMINISTRADOR, DOCENTE, ENCARGADO y
  ESTUDIANTE). Los `sub` y secretos permanecen en `secrets/`/configuración
  privada. El Keycloak local (`:8081`, realm `tpi115`) queda únicamente como
  respaldo INTRANET en `deploy/env/.env.intranet-backup`.
- Flujo de sesión vigente: el cierre revoca la sesión Redis y limpia las
  cookies locales; Campus no ofrece logout global, por lo que el siguiente
  intento con "otra cuenta" usa `prompt=login`. Si el callback OIDC falla,
  la app limpia la sesión y permite reintentar.
- Certificados: la URL oficial usa el certificado público del proxy. La CA
  `deploy/certs/campus-ca.crt` es necesaria para que el navegador confíe en
  el IdP Campus; `scripts/windows/Instalar-Certificado-App.bat` instala solo
  la CA mkcert del certificado directo de la app.
- Verificación rápida: `curl -k https://localhost/api/v1/info` debe rotar
  `node_id` entre app1/app2/app3; `/api/v1/session` mantiene el contador
  aunque responda otro nodo. URL pública del ecosistema (proxy reverso del
  campus → nuestro nginx): `https://registro.campus.dpdns.org:8443/`.
- Acceso (verificado dic-2026): oficial `https://registro.campus.dpdns.org:8443`
  (proxy ecosistema, cert LE); directas `https://10.77.2.10:9443`,
  `https://registro-g2.duckdns.org:9443`, `https://10.77.2.10.nip.io:9443`
  (cert mkcert — para quitar la advertencia en PCs del equipo correr
  `scripts/windows/Instalar-Certificado-App.bat`); `http://10.77.2.10:8080`
  redirige. Puerto 443 del host lo ocupa `vpnserver_x64` (SoftEther) — por
  eso nginx publica en 9443. Internet público real requiere NAT/DNS público
  del docente (lista en `docs/manuales/conexiones.md` §5).
- Migraciones: `alembic` dentro del contenedor app (`alembic upgrade head`).
- Integraciones externas: `INTEGRACION_MODO=STUB` global; para activar una
  sola en REAL usar `INTEGRACION_MODO_REAL=<servicios>` en `deploy/env/.env`
  (nombres: `COLECTURIA`, `BIBLIOTECA`, `CATALOGOS`, `IDENTIDAD`).
  Colecturía está habilitada en REAL por VPN y su prueba bilateral quedó
  cerrada para PRUEBAS. **BIBLIOTECA queda en STUB temporalmente**: el cliente
  y la URL `https://biblioteca.campus.dpdns.org:8443/api/v1` se conservan para
  reactivarlos cuando Grupo 4 confirme disponibilidad e identificadores; con
  `APP_ENV_MODE=INTERNET` la URL por IP `10.77.4.10:9443` falla TLS.
  La última prueba REAL de Colecturía devolvió HTTP 200 solvente para
  `SA24006` (`ESTUDIANTE`) y `RR24028` (`DOCENTE`). La sonda de integración
  detecta el rol desde la BD local (`e1434db`); no confundir ese ajuste de
  diagnóstico con un cambio de la lógica de negocio.
  Ojo: app1/2/3 tienen
  imágenes propias (`deploy-appN`) — un cambio de código exige rebuild de
  los tres (`docker compose build app1 app2 app3`).
- Prueba de carga: `tests/load/nodes.js` (k6) reporta hits por nodo.
- Commits: autor y committer siempre el dueño del repo (el `git config` local
  ya lo define). Prohibido añadir trailers `Co-Authored-By`, `Generated with`
  ni cualquier referencia a bots en los mensajes de commit.
- Credenciales locales (VPN, BD, cuentas stub, secretos de la app) están
  consolidadas en `secrets/credenciales.md` — carpeta **gitignored**, nunca
  commitear ni copiar su contenido a `docs/`.
