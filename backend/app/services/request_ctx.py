"""X-Request-Id del request en curso, propagado a las llamadas salientes.

El middleware `request_id_middleware` de ``main.py`` lo fija por petición con
``request_id.set(rid)`` y lo limpia al terminar; los clientes de
``services/externals.py`` y el canje OIDC de ``routers/sesion.py`` lo adjuntan
como cabecera ``X-Request-Id`` para correlación extremo a extremo (§3.4.1.4):
una traza puede seguirse desde el navegador → nginx → este nodo → el IdP o
Colecturía.

Se usa ``contextvars`` (no una variable global ni ``request.state``) porque
sobrevive a los ``await`` dentro de la misma tarea async sin mezclarse entre
peticiones concurrentes del mismo worker.
"""
import contextvars

# ContextVar con default None: fuera de una petición (p. ej. tareas de
# arranque o scripts) simplemente no hay request_id que propagar.
request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "carne_request_id", default=None)
