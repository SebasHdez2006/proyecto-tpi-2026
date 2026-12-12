# Diagramas de secuencia

> Estado: **En revisión**. Mensajes entre actores según la implementación
> real (`backend/app/`). Las reglas de lectura UML están en
> [`../convenciones.md`](../convenciones.md) §4.

## Diagrama 1 — Inicio de sesión (BFF + OIDC)

```mermaid
sequenceDiagram
    autonumber
    participant N as Navegador (PWA)
    participant I as IdP OIDC<br/>(Campus INTERNET / Keycloak backup INTRANET)
    participant G as Nginx
    participant A as Backend (appN)
    participant R as Redis
    participant P as PostgreSQL

    N->>I: GET /authorize<br/>response_type=code + code_challenge (S256) + state
    I-->>N: 302 → /sesion/callback?code=...&state=...
    N->>A: POST /api/v1/sesion {code, code_verifier}
    A->>I: POST /token<br/>grant=authorization_code + client_secret
    I-->>A: {access_token, refresh_token, id_token}
    A->>A: valida iss/aud/exp del access_token
    A->>P: SELECT cuentas WHERE sub = claims.sub
    alt cuenta inexistente o inactiva
        A-->>N: 403 ERR_CUENTA_NO_AUTORIZADA
    else cuenta válida
        A->>R: SET sesion:<sid> {sub, rol, jti}<br/>EX 28800
        A->>P: UPDATE cuentas.ultimo_acceso_en
        A-->>N: 201 + Set-Cookie carne_sesion=sid.f<br/>+ Set-Cookie carne_rt
    end
```

## Diagrama 2 — Petición autenticida (autorización por rol)

```mermaid
sequenceDiagram
    autonumber
    participant N as Navegador
    participant A as Backend (appN)
    participant R as Redis
    participant P as PostgreSQL

    N->>A: GET /api/v1/mi-expediente<br/>Cookie: carne_sesion=sid.f
    A->>R: INCR rl:api:<ip> (rate limit 30 req/s)
    A->>R: GET sesion:<sid> → {sub, rol, jti}
    alt sesión inexistente / expirada / jti revocado
        A-->>N: 401 ERR_TOKEN_REVOCADO
    else sesión viva
        A->>P: SELECT cuentas JOIN titulares<br/>WHERE sub = ? AND activa
        alt cuenta inactiva
            A-->>N: 403 ERR_CUENTA_NO_AUTORIZADA
        else OK
            A->>A: deps.py → Actor{rol, cuenta_id}<br/>titular_del_actor → titular_id (RN-25)
            A->>P: consultas del expediente (solo titular propio)
            A-->>N: 200 + JSON expediente
        end
    end
```

## Diagrama 3 — Emisión de carné (CU-02, `POST /api/v1/carnes`)

```mermaid
sequenceDiagram
    autonumber
    participant E as Encargado (staff)
    participant A as Backend (appN)
    participant X as Sistemas externos
    participant P as PostgreSQL
    participant R as Redis

    E->>A: POST /carnes {titular_id, fotografia_id,<br/>tipo_tramite, idempotency_key}
    A->>P: buscar carne por idempotency_key
    alt ya procesada (reintento)
        A-->>E: 200 carné existente (idempotente)
    else nueva
        A->>P: titular existe y estado=ACTIVO
        A->>X: solvencia_colecturia(id, tipo, EMISION)
        X-->>A: {solvente, rubros}
        alt insolvente
            A-->>E: 422 ERR_INSOLVENCIA_COLECTURIA
        end
        A->>X: multas_biblioteca(id)
        X-->>A: {solvente, multas}
        alt con multas
            A-->>E: 422 ERR_MULTAS_BIBLIOTECA
        end
        A->>P: foto activa CONFIRMADA del titular
        alt sin foto confirmada
            A-->>E: 422 ERR_FOTO_SIN_CONFIRMAR
        end
        alt EMISION y ya existe EMITIDO
            A-->>E: 409 ERR_CARNE_YA_EMITIDO
        else RENOVACION
            A->>P: carne anterior → ANULADO
        end
        A->>A: genera código [A-Z]{2}\d{5}<br/>QR = HMAC-SHA256(payload)
        A->>P: INSERT carnes EMITIDO<br/>+ viejo → SUSTITUIDO (sustituido_por)
        A->>P: INSERT bitacora_auditoria CARNE_EMITIDO
        A-->>E: 201 carné emitido (QR + imprimible)
    end
```

## Cómo leer los diagramas

| Elemento | Significado |
|---|---|
| `->>` | Llamada síncrona (request/response) |
| `-->>` | Retorno |
| `alt/else/end` | Fragmento condicional |
| `participante` | Actor, servicio o almacén |

## Notas

- En modo `INTEGRACION_MODO=STUB` las llamadas a `X` (sistemas externos)
  se resuelven localmente desde `stubs_map.json` — la secuencia es idéntica
  para el cliente.
- La sesión en Redis es la que hace que cualquier nodo (`app1/2/3`) pueda
  atender cualquier request subsiguiente — no hay afinidad.
- `POST /sesion/cierre` además invoca el *RP-Initiated Logout* del IdP
  (devuelve `idp_logout_url`); ver `seguridad.md` §4.
- Errores: todos los rechazos usan el formato único de `core/errors.py`
  (código `ERR_*` + `request_id`) — catálogo en `api.md` §11.
