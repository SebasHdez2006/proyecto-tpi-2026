# Procedimiento 02 — Plan B si el docente no responde a tiempo

> Caso: llega la fecha de defensa/prueba y el docente **no entregó** dominio,
> certificado ni cliente OIDC. Este manual ordena las opciones de menor a
> mayor esfuerzo y dice qué demuestra cada una.

> **✅ SUPERADO (dic-2026)**: el docente **sí asignó** la ruta
> `https://registro.campus.dpdns.org:8443` (proxy del ecosistema con cert
> válido, verificado e2e) y habilitó el IdP OIDC Campus. Este Plan B quedó como **respaldo histórico**:
> las opciones 1–3 son las que permitieron llegar hasta aquí sin él y
> siguen siendo útiles si el proxy cae (fallback directo
> `https://10.77.2.10:9443`). Lo que sigue pendiente para pasar a
> `PRODUCCION` es completar las APIs reales restantes; las cuatro cuentas
> Campus de prueba ya están vinculadas por `issuer + sub`.
> Estado actual en `05-entornos-intranet-internet.md` y `12-acceso-app.md`.

## 0. Qué ya funciona sin nada del docente

El sistema **ya está desplegado y funcional** en la URL oficial
`https://registro.campus.dpdns.org:8443` y en el fallback directo
`https://10.77.2.10:9443`:

- Balanceo app1/2/3, Redis+Postgres, PWA instalable.
- Login OIDC Campus activo; Keycloak local queda solo como respaldo INTRANET.
- APIs de servicio para otros equipos (Bearer `svc_...`).
- Todas las vistas y trámites.

La instalación del CA Campus en el navegador es necesaria para que el
acceso al IdP por su IP no quede bloqueado por la validación TLS. El CA
mkcert de la aplicación solo aplica al fallback directo `:9443`.

> **✅ ESTADO (ejecutado):** las 3 opciones ya están aplicadas —
> **Opción 1** mkcert (cert en `deploy/certs/`, CA pública en
> `mkcert-rootCA.pem` para instalar en otros equipos), **Opción 2** dominios
> `10.77.2.10.nip.io` y `registro-g2.duckdns.org` (ambos → `10.77.2.10`),
> **Opción 3** Keycloak local con login OIDC real probado (3 roles). Los
> pasos de abajo quedan como referencia de cómo se hizo y cómo repetirlo.
> Detalle en `docs/tecnico/integraciones.md` §5.

## 1. Escalera de opciones (menor → mayor esfuerzo)

```mermaid
flowchart TD
    A[Estado actual:<br/>IP + cert autofirmado] --> B{¿Quieren<br/>mejorar?}
    B -->|mínimo| C[Opción 1: mkcert<br/>CA local de confianza]
    B -->|más| D[Opción 2: dominio externo<br/>nip.io / DuckDNS]
    B -->|mucho más| E[Opción 3: Keycloak local<br/>profile idp]
    C --> F[Defensa con<br/>cert 'válido' local]
    D --> F
    E --> G[Defensa con<br/>OIDC real propio]
```

## Opción 1 — mkcert (certificado de confianza local) ⭐ recomendada

**Qué logra**: certificado **sin advertencia** en los dispositivos del
equipo, sin depender del docente. Es la mejora más barata.

**Qué NO logra**: sigue siendo IP `10.77.2.10:9443`, no es dominio
`campus.dpdns.org`, no es el IdP institucional.

### Pasos

```sh
# 1. Instalar mkcert (una vez, en el equipo coordinador)
#    https://github.com/FiloSottile/mkcert/releases — o: choco install mkcert / scoop install mkcert

# 2. Crear CA local e instalarla en el almacén de confianza de Windows
mkcert -install

# 3. Generar cert para la IP y localhost
cd deploy/certs
mkcert 10.77.2.10 localhost 127.0.0.1
# Genera: 10.77.2.10+2.pem (cert) y 10.77.2.10+2-key.pem (key)

# 4. Renombrar a lo que nginx espera
mv "10.77.2.10+2.pem" server.crt
mv "10.77.2.10+2-key.pem" server.key

# 5. Reiniciar nginx
cd .. && docker compose restart nginx

# 6. Verificar — ya NO debe advertir
curl -v https://10.77.2.10:9443/api/v1/health
```

> **Limitación**: solo los dispositivos donde instalaste la CA mkcert
> confían en el cert. Para que **todo el grupo** lo acepte sin
> advertencia, cada uno debe instalar la misma CA (`mkcert -CAROOT` te da
> el `rootCA.pem` para exportar e instalar en cada equipo/celular).

## Opción 2 — Dominio externo provisional (nip.io / DuckDNS)

**Qué logra**: URL con nombre en vez de IP; si la IP VPN cambia, con
nip.io el nombre **sigue la IP automáticamente**.

**Qué NO logra**: el certificado sigue autofirmado (el DNS no resuelve el
problema del cert). Sirve para tener una URL presentable.

### Opción 2a — nip.io (cero registro, automático)

```sh
# nip.io resuelve <IP>.nip.io -> <IP>. No hay que registrar nada.
# La URL queda: https://10.77.2.10.nip.io:9443
# Si la IP cambia a 10.77.2.105 -> https://10.77.2.105.nip.io:9443
```

Para que nginx genere cert con ese nombre, actualizar `deploy/.env`:
```ini
DOMAIN=10.77.2.10.nip.io
```
y reiniciar nginx (el autofirmado se regenera con ese CN/SAN).

> El DNS de la VPN **sí resuelve** dominios externos (verificado:
> `10.77.2.10.nip.io` → `10.77.2.10`).

### Opción 2b — DuckDNS (nombre presentable)

1. Crear cuenta gratis en `https://www.duckdns.org` (login con Google/GitHub).
2. Crear subdominio `registro-g2` → IP `10.77.2.10`.
3. Si la IP cambia, actualizarla en el panel o vía su API:
   `https://www.duckdns.org/update?domains=registro-g2&token=<TOKEN>&ip=10.77.2.x`
4. `DOMAIN=registro-g2.duckdns.org` en `deploy/.env` + restart nginx.

## Opción 3 — Keycloak local (OIDC real propio) ⭐ la más completa

**Qué logra**: login OIDC **real** (no STUB) con un IdP propio en Docker,
sin esperar al del campus. Demuestra el flujo institucional completo.

**Qué NO logra**: no es el IdP `campus.dpdns.org` del docente (es uno local
de pruebas) ni el dominio/cert del ecosistema.

### Pasos

```sh
# 1. Levantar el perfil idp (Keycloak) — ya mapea 8081:8080 (sin conflicto)
docker compose -f deploy/docker-compose.yml -f deploy/docker-compose.intranet.yml --profile idp up -d

# 2. Keycloak admin: http://10.77.2.10:8081/admin
#    (credenciales admin en secrets/credenciales.md §4 — no van en el repo)
#    Aprovisionar realm 'tpi115' + cliente 'carne-pwa' + usuarios:
python scripts/oidc/keycloak_setup.py

# 3. Apuntar el backend al Keycloak local en deploy/env/.env:
IDENTIDAD_API_URL=http://keycloak:8080/realms/tpi115/protocol/openid-connect
AUTH_ISSUER=http://10.77.2.10:8081/realms/tpi115   # = KC_HOSTNAME (iss real)
AUTH_JWKS_URL=http://keycloak:8080/realms/tpi115/protocol/openid-connect/certs
AUTH_CLIENT_ID=carne-pwa
AUTH_CLIENT_SECRET=<el generado por scripts/oidc/keycloak_setup.py — guardar en secrets/credenciales.md>
AUTH_AUDIENCE=account

# 4. Frontend (build args en deploy/.env → Dockerfile nginx):
VITE_IDP_AUTHORIZE_URL=http://10.77.2.10:8081/realms/tpi115/protocol/openid-connect/auth
VITE_IDP_CLIENT_ID=carne-pwa
VITE_IDP_REDIRECT_URI=            # vacío = location.origin (IP/nip.io/duckdns)

# 5. Insertar los sub de los usuarios Keycloak en cuentas (ver 01 §4.3)

# 6. Rebuild + verificar: python scripts/oidc/test_oidc_e2e.py
```

> **Complejidad**: requiere los mismos cambios de código del procedimiento
> 01 (PKCE frontend + `redirect_uri` backend) — no hay atajo. Hacerlo solo
> si hay tiempo; si el docente entrega después, se migra al IdP del campus
> cambiando solo `.env` (el código ya soporta ambos).

## 2. Qué demostrar en la defensa con cada opción

| Opción | Cert sin advertencia | Dominio bonito | Login OIDC real | Esfuerzo |
|---|---|---|---|---|
| Actual (IP + autofirmado) | ❌ | ❌ | ❌ (STUB) | 0 |
| 1. mkcert | ✅ (equipo del grupo) | ❌ | ❌ (STUB) | ~30 min |
| 2. nip.io/DuckDNS | ❌ | ✅ | ❌ (STUB) | ~15 min |
| 3. Keycloak local | ✅ (mkcert) | ❌ | ✅ propio | ~2 h |
| Docente (real) | ✅ | ✅ campus | ✅ institucional | — |

**Recomendación práctica**: **Opción 1 (mkcert) + Opción 2 (nip.io) juntas**
son baratas y cubren "cert válido + URL con nombre". Si sobra tiempo,
Opción 3 para el OIDC real. Todo es **configuración + cambios menores de
código ya documentados en el proc. 01** — nada se pierde cuando el docente
responda: se cambian valores, no arquitectura.

## 3. Lo que NO conviene hacer sin el docente

- ❌ Pedir el wildcard `*.campus.dpdns.org` private key — no es compartible
  por diseño; hay que emitir uno para el subdominio.
- ❌ Usar `INTEGRACION_MODO=REAL` apuntando a APIs inventadas — no existen;
  STUB es lo correcto para Colecturía/Biblioteca.
- ❌ Poner `APP_ENTORNO=PRODUCCION` sin IdP real — apaga el STUB y el login
  deja de funcionar (503 `ERR_IDENTIDAD_NO_DISPONIBLE`).
- ❌ Exponer el puerto a internet público — la app está pensada para la VPN
  del aula; no abrir puertos en el router.

## 4. Checklist plan B

- [ ] Decidir combinación de opciones (sugerido: mkcert + nip.io)
- [ ] Si mkcert: `mkcert -install` + cert para `10.77.2.10` + reiniciar nginx
- [ ] Si nip.io: `DOMAIN=10.77.2.10.nip.io` en `deploy/.env` + restart
- [ ] Documentar la URL final elegida en `docs/vpn/DESPLIEGUE-VPN.md`
- [ ] Compartir con el grupo: URL + "aceptar cert" (o CA mkcert si aplica)
- [ ] Tener listo el guion de defensa (`07-defensa.md`) con la URL real
