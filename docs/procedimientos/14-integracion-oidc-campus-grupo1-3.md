# Procedimiento 14 — Integración OIDC Campus y Catálogos (Grupo 1/3)

> Estado al 11-dic-2026: OIDC Campus está desplegado en modo INTERNET. La
> revisión Alembic `0003_issuer_cuenta` está aplicada y nginx/backend/Postgres/
> Redis pasan health; el balanceador respondió desde app1, app2 y app3. El
> contenedor Keycloak local se retiró del stack y sus volúmenes se conservaron.
> Se vinculó la cuenta administrativa activa. Las otras tres identidades del
> mapeo no tienen cuenta local activa asociada al identificador y rol recibidos;
> no se crearon titulares ni se cambiaron roles.

## Ubicación de los archivos

- CA pública Campus: `deploy/certs/campus-ca.crt` (vence el 22-dic-2026; pedir
  renovación antes de esa fecha).
- Configuración privada activa del backend: `deploy/env/.env`.
- Configuración privada para el build del frontend: `deploy/.env`.
- Archivos recibidos, credenciales y vínculos de cuenta: carpeta local
  gitignored `secrets/identidad-campus-grupo1-3/`.
- Contraseñas y tokens no se copian a documentación versionada ni se añaden
  a logs. El secret del cliente OIDC y la key de Catálogos son diferentes.

## Integración aplicada al código

- FastAPI crea state, nonce y PKCE; guarda la transacción de un solo uso en
  Redis y la liga a una cookie HttpOnly de corta duración.
- El canje usa `client_secret_basic`, el redirect URI fijo del servidor y la
  CA de Campus. Se valida firma RS256, issuer, audience, expiración y nonce
  del ID token antes de abrir la sesión local. La cuenta se busca por el par
  `issuer + sub`; los roles Campus admitidos se mapean y deben coincidir con
  el rol local. El expediente asociado también debe estar activo.
- La sesión de la app es local, compartida por Redis y de 8 horas. El IdP no
  anuncia refresh token ni logout global, así que el cierre revoca la sesión
  local y el siguiente login inicia un flujo nuevo. `AUTH_REFRESH_ENABLED`
  queda apagado para Campus; no se llama al grant de refresh.
- Catálogos usa `X-API-Key`, recorre todas las páginas y convierte la
  respuesta del proveedor al contrato estable `{items: [{codigo, nombre}]}`.
  Exige páginas y metadatos completos, filtra `/escuelas` por
  `facultad_codigo`, resuelve unidades por UUID y consulta carreras por
  `unidad_id`. La validación comprueba la relación facultad → escuela →
  carrera. Si Campus falla responde indisponibilidad y no usa el catálogo
  STUB.
- Los tres nodos cargan la CA desde `/run/certs/campus-ca.crt`. Nginx omite
  query strings en el access log para no registrar `code` ni `state` del
  callback.
- El navegador que realiza el login debe confiar en la CA de Campus y en el
  certificado HTTPS del dominio de Registro.

## Despliegue y comprobaciones

- Respaldo previo a la migración: `backups/2026-12-11_120224`.
- La base tenía marcadores Alembic legados (`0001` y `0002_consumo_api`) aunque
  el esquema base y `consumo_api` ya existían. Se reconciliaron los marcadores
  a `0002_consumo_api` y luego se aplicó `0003_issuer_cuenta`.
- La sincronización privada completa abortó y revirtió al no encontrar cuentas
  locales activas para DOCENTE, ESTUDIANTE y ENCARGADO. La cuenta
  ADMINISTRADOR sí tuvo una coincidencia local única y se vinculó por separado.
  `database/secrets/sync-campus-subs.sql` conserva el control atómico para
  cuando existan los tres registros locales correctos.
- Desde un contenedor se validaron el JWKS de Campus y Catálogos con la CA de
  Campus; ambos respondieron HTTP 200. El endpoint OIDC de inicio genera una
  autorización hacia `https://10.77.1.10:8444/oidc/authorize`.
- Health respondió HTTP 200 y nginx distribuyó solicitudes entre los tres
  nodos. El login interactivo con la cuenta del usuario aún debe confirmarse
  desde un navegador.

## Pendiente para completar el acceso de otras cuentas

1. Instalar la CA de Campus en el navegador del equipo de prueba y abrir el
   sitio oficial de Registro: `https://registro.campus.dpdns.org:8443/`.
2. Probar la cuenta administrativa habilitada por Campus. El flujo nuevo ya no
   debe abrir el realm local `tpi115`; debe dirigirse al endpoint OIDC Campus.
3. Para DOCENTE, ESTUDIANTE y ENCARGADO, confirmar con el grupo 1/3 el
   identificador local y el `sub` correspondiente, y asegurar que cada persona
   exista como titular con una cuenta local activa del rol esperado. Después
   ejecutar el script privado completo; no se auto-crean titulares ni se
   cambian roles.
4. Si la cuenta administrativa falla en Campus o vuelve a fallar en el
   callback, registrar el mensaje de error sin compartir contraseñas ni tokens.

La configuración del cliente está en `deploy/env/.env`; no usar el perfil
Keycloak local `tpi115` para el despliegue Campus. BIBLIOTECA permanece REAL y
CATALOGOS se añade a `INTEGRACION_MODO_REAL`; Colecturía e INT-06 conservan su
modo actual.
