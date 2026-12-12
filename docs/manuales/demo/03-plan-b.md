# Plan B — qué hacer si algo falla en vivo

> Orden de prioridad: **la demo debe seguir siendo creíble aunque falle una
> pieza**. Cada sección dice qué cambia y qué se pierde. El manual completo
> de riesgos está en [`../riesgos.md`](../riesgos.md).

## Regla general

1. **No improvisar en silencio**: decir "esto es parte de la demo — les
   muestro cómo lo resolvemos". Un fallo bien manejado demuestra más que
   una demo perfecta.
2. Prioridad de rescate: **stack → login → datos → visual**.
3. Tener **capturas de respaldo** (o `curl` con salida guardada) para lo
   visual si el navegador falla.

Árbol de decisión rápido cuando algo falla en vivo:

```mermaid
flowchart TD
    F{"¿Qué falló?"}
    F -->|"VPN / red / app no carga"| V["§1 VPN o PC cae<br/>→ localhost:9443 tu PC<br/>+ capturas de respaldo"]
    F -->|"Login OIDC / Campus"| O["§2 IdP falla<br/>→ respaldo INTRANET o STUB<br/>o cuentas stub"]
    F -->|"Datos/escenario inesperado"| D["§3 Seed distinto<br/>→ revisar seed_data_v2<br/>o elegir otro titular"]
    F -->|"Una cuenta no entra"| R["§4 Rol/cuenta<br/>→ verificar rol del sub<br/>y titular_id"]
    F -->|"Navegador / PWA"| N["§5 Navegador<br/>→ incógnito / otro navegador<br/>+ capturas"]
    F -->|"Postgres / Redis"| P["§6 Datos caídos<br/>→ docker compose ps<br/>+ restart del servicio"]
    F -->|"Todo el stack"| T["§7 Stack caído<br/>→ compose up -d<br/>+ verificación §5 proc.10"]
```

---

## 1. La VPN o el PC servidor cae

**Síntoma**: nadie entra ni a `https://registro.campus.dpdns.org:8443`
ni a `https://10.77.2.10:9443` (ni tú).

- En tu propio PC: `https://localhost:9443` **sigue funcionando** (misma
  imagen, sin VPN) — demuestra que el sistema es el mismo.
- Explicar: la app vive en la VPN del aula (`HUB_GRUPO2`) sobre el PC del
  coordinador; si la VPN de la UES cae, no hay forma de entrar (red
  privada). Mitigaciones: IP fija del servidor, suspensión off, dumps —
  todo en `riesgos.md` §1–§2.
- Plan B visual: capturas guardadas del flujo + `curl` de `/health` y
  `/info` hechos antes de empezar.

## 2. El login OIDC falla (Campus no alcanza o el callback falla)

Antes de cambiar configuración, comprobar lo siguiente:

- Confirmar que la VPN sigue conectada y que el navegador confía en
  `deploy/certs/campus-ca.crt`. Esta CA es la del IdP Campus; la CA mkcert de
  la app directa no sustituye a la CA Campus.
- Abrir de nuevo la URL oficial y pulsar **Probar con otra cuenta**. El flujo
  envía `prompt=login`; si el callback falla, la app limpia la sesión local y
  permite reintentar.
- Si el backend registra `token_verified` seguido de `403`, revisar que la
  cuenta activa coincida por `issuer + sub` y que el rol del token sea el rol
  local. Los `sub` se consultan solo en la configuración privada.

Si Campus sigue sin responder, usar el respaldo INTRANET o el modo STUB de
PRUEBAS. No modificar la configuración INTERNET del servidor como parte de
una demo sin dejar copia de seguridad.

**Mitigación rápida — modo STUB** (solo funciona con
`INTEGRACION_MODO=STUB` y `APP_ENTORNO` ≠ `PRODUCCION`, que es nuestro caso):

```sh
# 1. En deploy/env/.env:
#    IDENTIDAD_API_URL=          (vacío — comenta o borra la línea)

# 2. Reiniciar los nodos:
cd deploy
docker compose restart app1 app2 app3
```

3. En la app: el login vuelve a aceptar el **identificador del titular**
   directo (formulario simple, sin Keycloak):

   | Cuenta | Identificador de login | Rol |
   |---|---|---|
   | Estudiante | `ST24001` | ESTUDIANTE (foto OK, sin carné) |
   | Encargado | `encargado_test` | ENCARGADO sin titular |
   | Admin | `admin_test` | ADMINISTRADOR sin titular |
   | Staff sin expediente | `staff_test` | ENCARGADO `titular_id NULL` |
   | Deudor | `ST24075` | escenario insolvencia |

   (Claves de las cuentas STUB en `secrets/credenciales.md`.)

**Qué se pierde**: el salto a Keycloak y el PKCE — pero todo lo demás del
sistema es idéntico (misma app, misma BD, mismo flujo de carné). Frase:
*"El IdP es una pieza intercambiable — el sistema valida cualquier OIDC;
   sin él, el modo STUB cubre el acceso."*

**Si se usa el respaldo INTRANET** (no quieres cambiar el flujo Campus):
```sh
docker compose ps | findstr keycloak
docker compose restart keycloak    # o: docker compose up -d --profile idp
```

---

## 3. Un escenario del seed no está como esperabas

| Problema | Solución rápida |
|---|---|
| La cuenta Campus vinculada no tiene foto/carné | Usar `ST24001`/`ST24080` en modo STUB (§2) — mismo recorrido |
| La franja de citas del día +2 está ocupada por otra demo | Reservar otra franja con cupo; o cancelar la cita previa del seed (encargado → Citas) |
| El carné `ST24080` ya se emitió | `EM24001`/`DO24001` para renovación/emisión, o re-ejecutar el seed (⚠️ borra cuentas OIDC — `riesgos.md` §9.2) |
| Se agotaron los datos "buenos" | Cualquier `ST24xxx`/`EG24xxx`/`EM24xxx`; `LOAD0001`–`LOAD0040` para volumen; o re-sembrar |

---

## 4. La demo es por rol y una cuenta no entra

- La cuenta Campus ENCARGADO/ADMINISTRADOR puede no tener titular propio —
  **es lo correcto**: entra y usa "Titulares → Buscar" para elegir a quién
  gestionar. Si la app le pide expediente, es un bug — reportarlo.
- Si el rol no es el esperado: verificar en Keycloak que el usuario tiene
  el atributo/rol correcto, o mirar `cuentas` en la BD
  (`SELECT * FROM cuentas WHERE sub='<sub>'`).

---

## 5. El navegador / PWA falla

- Probar en **otro navegador** o en incógnito (las cookies `Secure`/`HttpOnly`
  a veces chocan con extensiones).
- Si la URL oficial abre pero el IdP muestra error de certificado, instalar
  `deploy/certs/campus-ca.crt` en el navegador y reabrir la página. Para la
  URL directa de la app, la CA independiente es
  `deploy/certs/mkcert-rootCA.pem`.
- Modo avión para el PWA: recargar → debe abrir con caché; si no, el SW
  no estaba listo — recargar una vez con conexión antes de cortar.

---

## 6. Postgres o Redis caído

```sh
cd deploy
docker compose ps                  # ¿quién está exited/unhealthy?
docker compose restart postgres    # o redis
docker compose ps                  # verificar healthy
```

- Postgres: los datos están en el volumen — un restart no pierde nada.
- Redis: las sesiones mueren → todos re-login (30 segundos). Si Redis no
  vuelve, las apps responden `degraded` en `/health` pero la BD sigue.

---

## 7. Todo el stack Docker caído

```sh
cd deploy
docker compose up -d                # levanta los 6 contenedores
docker compose ps                  # todo running/healthy
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # oficial
curl -k https://10.77.2.10:9443/api/v1/health                # directa
```

Si Docker Desktop ni siquiera abre: ver `riesgos.md` §11 (WSL, disco,
engine). Último recurso: capturas + explicación.

---

## 8. Checklist "estoy en modo sobrevivencia"

- [ ] Stack arriba (`docker compose ps`)
- [ ] `/health` = `ok`
- [ ] Login funcionando (OIDC o STUB)
- [ ] Al menos un titular con recorrido completo verificado
  (`ST24001` o `ST24080`)
- [ ] Capturas/curls de respaldo listos
- [ ] `riesgos.md` abierto por si cae otra cosa
