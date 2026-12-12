# ADR-0007 — OIDC con patrón BFF (el backend custodia los tokens)

**Estado**: Aceptado · **Fecha**: etapa de diseño · **Implementado**: sí

## Contexto

La autenticación es delegada a un **proveedor OIDC**. En el despliegue vigente
INTERNET el proveedor es Campus; Keycloak local se conserva como respaldo
INTRANET. La PWA es un SPA en el navegador:
no puede custodiar `client_secret` ni tokens de forma segura.

## Decisión

Patrón **Backend-for-Frontend**:

1. El frontend redirige al IdP con `response_type=code` + **PKCE S256** +
   `state`.
2. El backend (`POST /api/v1/sesion`) canjea el `code` en `/token` con
   `client_secret_basic` + `redirect_uri` — el secreto **nunca** llega al
   navegador.
3. El backend crea la **sesión propia en Redis** (cookie opaca). Los access
   tokens del IdP se validan por JWKS/`iss`/`aud`/`jti`; `carne_rt` solo existe
   cuando el proveedor entrega refresh token.
4. Logout = `POST /sesion/cierre` → borra sesión Redis + revoca `jti` +
   elimina cookies locales. Si el proveedor ofrece RP-Initiated Logout puede
   devolver `idp_logout_url`; Campus no lo ofrece, por lo que el siguiente
   login con otra cuenta usa `prompt=login`.

En modo STUB (sin IdP, solo DESARROLLO/PRUEBAS) el "código" es el
identificador del titular y el backend firma un JWT HS256 de desarrollo.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| SPA con tokens en `localStorage` | Robo por XSS; la guía pide cookies seguras |
| Implicit flow | Deprecado por OIDC Security BCP (tokens en URL) |
| Token del IdP como sesión directa | Sin revocación central ni sesión propia multi-nodo |
| Sesión en el frontend (cookie propia sin backend) | El backend necesita resolver `Actor`+rol por request de todos modos |

## Consecuencias

- **Positivas**: `client_secret` confinado al servidor; sesión revocable
  al instante en cualquier nodo; el frontend no maneja criptografía OIDC.
- **Negativas**: el backend es intermediario del login (más código que un
  SPA puro); depende de que el IdP esté disponible para entrar (mitigado
  por el fallback STUB fuera de producción).
- **Referencias**: [seguridad.md](../seguridad.md) §1, [06-secuencias.md](../../diagrams/06-secuencias.md) Diagrama 1.
