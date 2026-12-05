# ADR-0005 — Nginx como único punto de entrada (TLS + estáticos + balanceo)

**Estado**: Aceptado · **Fecha**: etapa de diseño · **Implementado**: sí

## Contexto

La guía exige HTTPS siempre, estáticos de la PWA, balanceo entre
`app1/app2/app3` y un solo código para dos entornos. El servidor del
grupo tiene el puerto 443 ocupado por `vpnserver_x64` (SoftEther local).

## Decisión

**Un solo contenedor nginx** (`nginx:alpine` + build multi-stage del
frontend) como frontal:

- Termina TLS (`ssl_protocols TLSv1.2/1.3`, certs en `deploy/certs/`).
- `location /` sirve la PWA (`try_files … /index.html`) y `/api/` hace
  `proxy_pass` al upstream `app_cluster` (round-robin,
  `proxy_next_upstream error timeout http_502 http_503`).
- Redirect 80→443 vía plantilla envsubst (`${HTTPS_PORT}` → 9443 en el
  servidor real).
- Health interno `/nginx-health`; cabeceras de seguridad repetidas por
  `location` (nginx no las hereda).

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| Traefik / Caddy / HAProxy | Más features de las necesarias; nginx es el estándar y permite la plantilla envsubst simple |
| LB de nube (ALB) | No aplica: despliegue on-premise/intranet |
| TLS en cada nodo app | Multiplica certificados y expone los nodos directamente; un solo punto de terminación es más simple y auditable |

## Consecuencias

- **Positivas**: un solo lugar para TLS, caché de estáticos y balanceo;
  `GET /api/v1/info` permite verificar la rotación de nodos; un nodo caído
  se salta solo (`max_fails`/`fail_timeout`).
- **Negativas**: nginx es **punto único de fallo** del borde (si cae,
  nada responde — mitigable reiniciándolo, no hay segundo balanceador);
  la configuración es plantilla → exige rebuild/restart del contenedor
  para cambios.
- **Referencias**: `deploy/nginx/nginx.conf`, `deploy/nginx/Dockerfile`,
  [inventario.md](../inventario.md).
