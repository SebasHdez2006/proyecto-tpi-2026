"""X-Request-Id del request en curso, propagado a las llamadas salientes.

El middleware `request_id_middleware` lo fija por petición; los clientes de
`services/externals.py` y el canje OIDC de `sesion.py` lo adjuntan como
cabecera `X-Request-Id` para correlación extremo a extremo (§3.4.1.4).
"""
import contextvars

request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "carne_request_id", default=None)
