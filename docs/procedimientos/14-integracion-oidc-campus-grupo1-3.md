# Procedimiento 14 — Integración OIDC Campus y Catálogos (Grupo 1/3)

> Estado al 12-dic-2026: OIDC Campus está desplegado en modo INTERNET. La
> revisión Alembic `0003_issuer_cuenta` está aplicada y nginx/backend/Postgres/
> Redis pasan health; el balanceador respondió desde app1, app2 y app3. El
> contenedor Keycloak local se retiró del despliegue INTERNET y sus volúmenes
> se conservaron para el respaldo INTRANET. Las cuatro cuentas activas del
> grupo 1/3 están vinculadas en la BD por `issuer + sub`, con los roles
> ADMINISTRADOR, DOCENTE, ENCARGADO y ESTUDIANTE. Los `sub`, correos y secretos
> se mantienen únicamente en la configuración privada.
>
> El corte operativo mantiene `CATALOGOS,COLECTURIA` en REAL; Biblioteca e
> INT-06 permanecen en STUB. Ver [`../ESTADO-ACTUAL.md`](../ESTADO-ACTUAL.md).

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
  local, limpia las cookies (`carne_sesion`, `carne_rt` y `carne_oidc_tx`) y
  el siguiente login inicia un flujo nuevo. Cuando se solicita otra cuenta,
  el backend añade `prompt=login` a la autorización del IdP. `AUTH_REFRESH_ENABLED`
  queda apagado para Campus; no se llama al grant de refresh.
- Si el callback devuelve un error o el intercambio del código no completa,
  el frontend invalida la sesión local, conserva un indicador no sensible de
  reautenticación en `localStorage` y muestra **Probar con otra cuenta**. No
  se guardan tokens ni `code_verifier` en `localStorage`.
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
- La sincronización privada se ejecutó dentro de una transacción atómica y
  vinculó las cuatro cuentas activas de los roles recibidos. Se reutilizaron
  los registros locales existentes para conservar sus titulares y datos de
  prueba; no se auto-crearon titulares ni se cambiaron roles. El script
  privado `database/secrets/sync-campus-subs.sql` conserva el control de
  reconciliación y no debe copiarse a documentación ni logs.
- Desde un contenedor se validaron el JWKS de Campus y Catálogos con la CA de
  Campus; ambos respondieron HTTP 200. El endpoint OIDC de inicio genera una
  autorización hacia `https://10.77.1.10:8444/oidc/authorize`.
- Health respondió HTTP 200 y nginx distribuyó solicitudes entre los tres
  nodos. El endpoint de inicio genera la autorización hacia Campus y, cuando
  se solicita cambiar de cuenta, incluye `prompt=login`. El cierre devuelve
  `Cache-Control: no-store` y elimina también la cookie de transacción OIDC.

## Operación actual y pendientes de mantenimiento

1. Instalar `deploy/certs/campus-ca.crt` en el almacén de confianza del
   navegador que realizará el login. Esta CA es para el IdP Campus; la CA
   `deploy/certs/mkcert-rootCA.pem` y `Instalar-Certificado-App.bat` solo
   corresponden al certificado directo de nuestra app por IP.
2. Probar la URL oficial `https://registro.campus.dpdns.org:8443/`. Tras
   cerrar sesión, usar **Probar con otra cuenta**; la pantalla debe volver al
   formulario Campus y no quedarse reutilizando la cuenta anterior.
3. Si aparece `403` después de `token_verified`, revisar en la BD la cuenta
   activa que coincida por `issuer + sub` y que el rol del token coincida con
   el rol local. No insertar `sub` ni secretos en un documento o un log.
4. Renovar la CA Campus antes de su vencimiento (22-dic-2026) y actualizar
   el archivo montado en los tres nodos. Volver a comprobar JWKS, Catálogos y
   un inicio/cierre OIDC después del cambio.

La configuración del cliente está en `deploy/env/.env`; no usar el perfil
Keycloak local `tpi115` para el despliegue INTERNET. CATALOGOS y COLECTURIA
permanecen en `INTEGRACION_MODO_REAL`; Biblioteca e INT-06 conservan STUB. El
respaldo INTRANET se activa con `deploy/env/.env.intranet-backup` y
el override que levanta el perfil `idp`.
