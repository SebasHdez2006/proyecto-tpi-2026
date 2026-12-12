# Procedimiento 01 — Integración cuando el docente entregue los recursos

> Caso: el docente respondió la solicitud y entregó **dominio DNS +
> credenciales Technitium + certificado TLS + cliente OIDC + usuarios de
> prueba**. Este manual los activa en orden. **Tiempo estimado: 1–2 horas**
> (la mayoría es configuración, no código).
>
> Lo que pedimos está en el mensaje enviado — los nombres esperados:
> dominio `registro-g2.campus.dpdns.org`, client OIDC `registro-g2`, realm
> `campus` de Keycloak.
>
> **Cambio de lo entregado (dic-2026)**: el docente no creó subdominio
> propio — asignó la ruta compartida `registro.campus.dpdns.org:8443`
> (proxy del ecosistema → nosotros). El client OIDC del realm `campus`
> puede llamarse distinto (p.ej. `registro-web` ya existe para la app de
> referencia del docente — hay que pedir uno propio, sugerido
> `registro-g2` o `carnet-ues`).
>
> **Versión ejecutable**: la lista de tareas marca-una-a-una con comandos y
> verificaciones está en
> [`13-checklist-credenciales-docente.md`](13-checklist-credenciales-docente.md).
>
> **Actualización 11-dic-2026**: Grupo 1/3 entregó el cliente OIDC Campus,
> Catálogos INT-07, la CA y los vínculos privados. El código, los `.env`
> locales y las cuatro vinculaciones activas por `issuer + sub` ya están
> desplegados. La verificación pendiente es repetir el login interactivo desde
> un navegador que confíe en la CA Campus. Ver
> [`14-integracion-oidc-campus-grupo1-3.md`](14-integracion-oidc-campus-grupo1-3.md).
>
> **✅ ACTUALIZACIÓN dic-2026 — dominio/cert YA RESUELTOS (distinto a lo
> pedido)**: el docente asignó la **ruta compartida del ecosistema**
> `https://registro.campus.dpdns.org:8443/` — el proxy reverso
> (`10.77.0.3`, Caddy) termina el TLS `*.campus.dpdns.org` y reenvía a
> `10.77.2.10:9443`. Verificado e2e con `APP_ENV_MODE=INTERNET`+`PRUEBAS`.
> **Este procedimiento queda reducido a**: integración Campus recibida de
> Grupo 1/3, sincronización de cuentas y verificación (§3, §5 parcial, §7–§9).
> Las secciones §1–§2 (DNS propio + cert propio)
> **ya no aplican** — el proxy las cubre. Ojo: `registro.campus.dpdns.org`
> es NUESTRA app (grupo 2 = "registro"/carné), no una referencia.

## 0. Qué vas a recibir (checklist de entrada)

Marca cada pieza conforme llegue:

- [ ] **Dominio** confirmado (ej. `registro-g2.campus.dpdns.org`)
- [ ] **Credenciales Technitium** (usuario/clave del panel `:5380`) **o**
      el registro DNS ya creado
- [ ] **Certificado TLS**: `server.crt` (o `.pem`) + `server.key` para ese
      dominio — emitido por la CA del ecosistema
- [ ] **Cliente OIDC**: `client_id` (esperado `registro-g2`), `client_secret`
- [ ] **Usuarios de prueba**: ≥2 cuentas con su `sub` de Keycloak
- [ ] **Confirmación** de si `10.77.2.10` es estable (si no, hay paso extra)

Si falta alguna pieza, salta al procedimiento parcial correspondiente
(§8).

Destino de cada pieza entregada:

```mermaid
flowchart LR
    subgraph entrega["Lo que entrega el docente"]
        DOM["Dominio DNS<br/>registro-g2.campus.dpdns.org"]
        TEC["Credenciales<br/>Technitium :5380"]
        TLS["Certificado TLS<br/>server.crt + server.key"]
        OIDC["client_id + secret<br/>client 'registro-g2'"]
        USR["Usuarios de prueba<br/>(≥2 cuentas)"]
    end
    DOM --> R1["Registro A → 10.77.2.10"]
    TEC --> R1
    TLS --> R2["deploy/certs/ → nginx"]
    OIDC --> R3["deploy/env/.env AUTH_CLIENT_*<br/>+ rebuild con VITE_IDP_*"]
    USR --> R4["pruebas de login<br/>realm campus"]
    R1 --> APP["App en :9443"]
    R2 --> APP
    R3 --> APP
```

## 1. DNS — crear el registro A — ⛔ NO APLICA (resuelto por el proxy)

> La ruta `registro.campus.dpdns.org:8443` ya está asignada y resuelve al
> proxy `10.77.0.3` → nosotros. Esta sección queda como referencia por si
> algún día se pidiera un subdominio propio. Lo que sigue usa el nombre
> hipotético `registro-g2.campus.dpdns.org`.

**Objetivo**: `registro-g2.campus.dpdns.org` → `10.77.2.10`.

### Opción A — Panel web (si te dieron usuario/clave)

1. Con la VPN conectada, abrir `http://dns.campus.dpdns.org:5380`.
2. Login con el usuario DNS entregado.
3. Ir a la zona `campus.dpdns.org` → **Add Record**:
   - Type: `A`
   - Name: `registro-g2` (o el FQDN completo si lo pide)
   - Value/IP: `10.77.2.10`
   - TTL: default
4. Guardar.

### Opción B — API de Technitium (si te dieron API token)

```sh
# Technitium API: POST /api/user/login o con token en header
# Crear registro A (ajusta zona/nombre según lo entregado):
curl -X POST "http://dns.campus.dpdns.org:5380/api/zones/records/add" \
  -H "Authorization: Bearer <API_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"zone":"campus.dpdns.org","domain":"registro-g2","type":1,"ipAddress":"10.77.2.10","ttl":3600}'
```

> El `type:1` es A en Technitium. Si el panel no te deja crear en la zona
> `campus.dpdns.org` completa, puede que te hayan dado una **zona propia**
> (ej. `g2.campus.dpdns.org`) — entonces el registro va dentro de esa zona.

### Verificar

```sh
nslookup registro-g2.campus.dpdns.org
# Debe responder 10.77.2.10 (el DNS de la VPN lo resuelve)
```

## 2. Certificado TLS — instalar — ⛔ NO APLICA (lo termina el proxy)

> El TLS `*.campus.dpdns.org` lo termina el proxy reverso del ecosistema;
> no necesitamos cert propio para la URL oficial (el interno de
> `deploy/certs/` solo sirve al fallback directo `:9443`). Referencia.

**Objetivo**: nginx usa el cert real en vez del autofirmado.

1. Copiar los archivos entregados a `deploy/certs/`:
   ```
   deploy/certs/server.crt   ← el certificado (o .pem)
   deploy/certs/server.key   ← la llave privada
   ```
   > Si el cert viene como `.pem` único con cert+key, separarlos o pedir
   > los dos archivos. La llave **nunca** se commitea (gitignored).
2. Verificar que el cert cubre el dominio:
   ```sh
   openssl x509 -in deploy/certs/server.crt -noout -subject -ext subjectAltName
   # Debe incluir DNS:registro-g2.campus.dpdns.org (o *.campus.dpdns.org)
   ```
3. Reiniciar solo nginx para que tome el cert:
   ```sh
   cd deploy
   docker compose restart nginx
   ```
4. Verificar:
   ```sh
   curl -v https://registro-g2.campus.dpdns.org:9443/api/v1/health
   # Ya NO debe aparecer "self-signed" — certificado válido
   ```

> **Nota**: nginx lee `/etc/nginx/certs/server.crt|key` (montado desde
> `deploy/certs/`). Si el archivo tiene otro nombre, renombrarlo a
> `server.crt`/`server.key`. El entrypoint **solo genera autofirmado si los
> archivos NO existen** — al existir los reales, los usa tal cual.

## 3. Cliente OIDC — configuración Campus (ya aplicada)

El cliente Campus ya está configurado y el backend usa
`https://10.77.1.10:8444/oidc`. No volver a crear un cliente ni copiar el
secret a este documento. Si el docente entrega una rotación, verificar que el
cliente sea confidencial, que el flujo Authorization Code esté activo y que la
redirect URI exacta sea `https://registro.campus.dpdns.org:8443/`.

## 4. Cambios de código y cuentas (ya implementados)

- El backend crea state, nonce y PKCE, los guarda en Redis con binding de
  cookie temporal y canjea el código con `client_secret_basic` y
  `redirect_uri`.
- El frontend valida el callback y, ante error, limpia la sesión local y
  ofrece **Probar con otra cuenta**. Campus no ofrece logout global; el
  siguiente inicio añade `prompt=login`.
- La cuenta local se resuelve por `issuer + sub`. Las cuatro cuentas activas
  del grupo 1/3 ya están vinculadas con sus roles. Los `sub`, correos y
  secretos se mantienen en `secrets/` y no se pegan en SQL, tickets ni logs.
- Si una vinculación se pierde, usar la reconciliación privada del
  procedimiento 14 o restaurar un respaldo. No ejecutar el seed sobre datos
  que deban conservarse sin respaldo: el seed puede hacer `TRUNCATE`.

## 5. Variables de entorno — `deploy/env/.env`

> **Con la ruta compartida ya asignada** el FQDN es `registro.campus.dpdns.org:8443`
> (el TLS lo termina el proxy — nuestro nginx sigue en `:9443` interno con
> su cert interno, que solo se usa por el fallback directo). El cliente OIDC
> Campus ya está aplicado; las cuatro cuentas activas del grupo 1/3 están
> vinculadas por `issuer + sub`. Los valores sensibles se consultan solo en
> `deploy/env/.env` y `secrets/`:

```ini
APP_FQDN=registro.campus.dpdns.org
CORS_ALLOWED_ORIGINS=https://registro.campus.dpdns.org:8443,https://10.77.2.10:9443

# Identidad OIDC Campus (activo)
IDENTIDAD_API_URL=https://10.77.1.10:8444/oidc
AUTH_ISSUER=https://10.77.1.10:8444
AUTH_JWKS_URL=<JWKS Campus configurado en privado>
AUTH_AUDIENCE=account
AUTH_CLIENT_ID=<client_id Campus en privado>
AUTH_CLIENT_SECRET=<secreto Campus en privado>
AUTH_REDIRECT_URI=https://registro.campus.dpdns.org:8443/
```

> **IMPORTANTE sobre el puerto**: el proxy escucha en **`:8443`** → la
> redirect URI oficial lleva `:8443` (ya registrada en el cliente Campus).
> Las redirect URIs del cliente OIDC deben coincidir
> **exactamente** con la URL final — `:8443` en Keycloak, `AUTH_REDIRECT_URI`
> y el frontend.

## 6. Build args del frontend — `deploy/docker-compose.yml`

En el servicio `nginx`, pasar los ARG del IdP al build (junto a los
`VITE_API_BASE` existentes):

```yaml
nginx:
  build:
    context: ..
    dockerfile: deploy/nginx/Dockerfile
    args:
      VITE_API_BASE: /api/v1
      VITE_IDP_AUTHORIZE_URL: https://10.77.1.10:8444/oidc/authorize
      VITE_IDP_CLIENT_ID: <client_id Campus en privado>
      VITE_IDP_REDIRECT_URI: https://registro.campus.dpdns.org:8443/
```

## 7. Rebuild y verificación

```sh
cd deploy
docker compose build --parallel app1 app2 app3 nginx
docker compose up -d --no-deps app1 app2 app3 nginx
docker compose ps                   # todo healthy
```

Verificación completa:

```sh
# 1. DNS + cert (ya verificado dic-2026)
curl -v https://registro.campus.dpdns.org:8443/api/v1/health   # cert VÁLIDO *.campus.dpdns.org

# 2. Discovery del IdP (la CA Campus puede requerirse en curl)
curl -k https://10.77.1.10:8444/oidc/.well-known/openid-configuration | head

# 3. Login real: abrir https://registro.campus.dpdns.org:8443
#    → "Ingresar con la cuenta institucional" → Campus → ?code=
#    → POST /sesion canjea en Campus → cookies → app adentro

# 4. Las APIs de servicio siguen igual (Colecturía REAL; Biblioteca e INT-06 permanecen en STUB)
```

## 8. Si falta alguna pieza (integración parcial)

| Pieza que falta | Qué puedes hacer |
|---|---|
| ~~DNS/cert~~ ya resueltos (proxy) | ✅ Hecho — `registro.campus.dpdns.org:8443` con cert válido |
| Cliente OIDC Campus + cuentas vinculadas | ✅ Estado actual: login Campus activo con cuatro roles locales |
| CA Campus próxima a vencer | Renovar `deploy/certs/campus-ca.crt` y comprobar el login desde navegador |
| Solo usuarios de prueba | Útil solo junto con el client OIDC |

## 9. Después de integrar — checklist final

- [x] DNS + cert: `registro.campus.dpdns.org:8443` → proxy `10.77.0.3` → `10.77.2.10:9443`, wildcard válido
- [x] Login OIDC Campus está configurado y el backend valida issuer/JWKS/audience/nonce
- [x] `cuentas` tiene cuatro vinculaciones Campus activas por `issuer + sub`
- [x] Redirect URI Campus configurada: `https://registro.campus.dpdns.org:8443/`
- [x] La app sigue accesible por `https://10.77.2.10:9443` (fallback directo)
- [ ] Otros grupos pueden entrar por el dominio oficial (verificar inter-grupos)
- [x] `docs/vpn/DESPLIEGUE-VPN.md` y `manuales/conexiones.md` actualizados con la URL oficial
