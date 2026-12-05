# Política de credenciales y secretos

> Estado: **En revisión**. Reglas para crear, guardar, rotar y revocar
> credenciales y secretos del sistema. El detalle de qué secreto vive
> dónde está en [`../tecnico/seguridad.md`](../tecnico/seguridad.md) §7;
> el catálogo de variables en
> [`../tecnico/variables-entorno.md`](../tecnico/variables-entorno.md).

## 1. Clasificación

| Tipo | Ejemplos | Regla |
|---|---|---|
| **Secreto de integración** | `AUTH_CLIENT_SECRET`, `*_API_TOKEN`, `CARNE_QR_HMAC_SECRET`, `SERVICE_API_KEY` | Solo `.env` local + gestor del equipo; rotar si se expone |
| **Credencial de persona** | claves OIDC de usuarios, passwords de BD, claves VPN del grupo | Gestor del equipo (`secrets/credenciales.md`, gitignored); nunca en chat público ni docs |
| **Clave de servicio API** | `svc_...` de `clientes_servicio` | En claro solo en `database/secrets/service_credentials.local.txt`; en BD solo hash Argon2id |
| **Certificado TLS** | `deploy/certs/*.crt/*.key` | `*.key` gitignored; autofirmado en PoC, real del docente en producción |

## 2. Reglas

1. **Nunca commitear secretos**: `.env`, `.env.*` con valores, `secrets/`,
   `database/secrets/`, `launcher/config.json`, `*.key`, `*.pem` están
   en `.gitignore`. Las **plantillas** (`deploy/env/.env.intranet`,
   `.env.internet`) se versionan **sin valores reales**.
2. **Nunca en documentación pública**: `docs/` solo nombra variables,
   jamás valores. `secrets/credenciales.md` está gitignored por eso.
3. **Mínimo privilegio**: la app usa `app_user` (no el superusuario);
   el monitor usa la credencial de **migrador** solo cuando hace falta;
   los service keys se limitan a su endpoint.
4. **Generación**: claves nuevas con generador criptográfico
   (`secrets.token_urlsafe`, `openssl rand`); nada de claves
   "fáciles" ni reutilizadas entre sistemas.
5. **Rotación**: si un secreto se expone (commit accidental, captura,
   salida de `env`), se rota **de inmediato**: regenerar valor →
   actualizar `.env` → `compose up -d` (las apps lo leen al arrancar).
   Las `svc_*` se revocan desactivando la fila en `clientes_servicio`.
6. **Acceso**: solo integrantes del equipo; compartir por canal
   privado, no por el repo ni por issues.
7. **Auditoría**: los accesos a datos sensibles quedan en
   `bitacora_auditoria` (`actor`, `ip_origen`, `resultado`).

## 3. Qué hacer si un secreto se filtró

```sh
# 1. Confirmar el alcance (¿llegó al repo? ¿a un log? ¿a terceros?)
git log -p --all -S "<fragmento-del-secreto>"   # ¿está en el historial?

# 2. Rotar el valor en deploy/env/.env y secrets/credenciales.md
# 3. Redeploy para que las apps tomen el nuevo valor
cd deploy && docker compose up -d

# 4. Si llegó al historial de git: purgar o asumir compromiso total
#    y rotar TAMBIÉN todo lo que ese secreto protegía.

# 5. Documentar el incidente (proc. 18 post-mortem si hubo impacto).
```

## 4. Relación con otras políticas

- Datos personales → [`privacidad-datos.md`](privacidad-datos.md)
- Respaldos que contienen secretos → [`respaldos.md`](respaldos.md)
- Controles técnicos → [seguridad.md](../tecnico/seguridad.md) §7
