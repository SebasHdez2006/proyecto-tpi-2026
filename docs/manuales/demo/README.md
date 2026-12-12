# Manuales de demostración

> Secuencias listas para mostrar el sistema en la defensa o una demo.
> Todo lo de aquí está verificado contra el despliegue real en
> **`https://registro.campus.dpdns.org:8443`** (proxy del ecosistema,
> cert válido — VPN requerida) con fallback directo
> `https://10.77.2.10:9443`.

## Archivos

| Manual | Cuándo usarlo |
|---|---|
| [`01-guion-defensa.md`](01-guion-defensa.md) | **El guion cronometrado** (~15–20 min) para la defensa: actos, comandos, frases clave y respuestas a preguntas |
| [`02-secuencias-por-rol.md`](02-secuencias-por-rol.md) | Recorridos detallados por rol (estudiante, encargado, admin, staff sin titular) con los titulares exactos del seed para cada escenario |
| [`03-plan-b.md`](03-plan-b.md) | Qué hacer si algo falla en vivo: modo STUB, localhost, qué saltarse y en qué orden |

> Complemento: el runbook [`../../procedimientos/07-defensa.md`](../../procedimientos/07-defensa.md)
> es la versión operativa del guion; los riesgos y sus mitigaciones están en
> [`../riesgos.md`](../riesgos.md).

## Acceso

1. Conectar la **VPN SoftEther**: servidor `vpn-ues.vpnazure.net:443`,
   hub `HUB_GRUPO2`, usuario `g2_*` del grupo (cualquier hub de la malla
   sirve para llegar al proxy).
2. Abrir **`https://registro.campus.dpdns.org:8443`** — cert válido del
   ecosistema, **sin advertencias**. Fallback directo:
   `https://10.77.2.10:9443` (aceptar el cert autofirmado una vez, o
   instalar la CA `deploy/certs/mkcert-rootCA.pem`).
   `https://10.77.2.10.nip.io:9443` sigue resolviendo como provisional
   (el viejo `registro-g2.duckdns.org` ya no es la URL oficial).
3. Tocar **"Iniciar sesión con tu cuenta institucional"** → IdP OIDC Campus
   (`10.77.1.10:8444/oidc`) → correo institucional → vuelve autenticado. El
   navegador debe confiar en `deploy/certs/campus-ca.crt`.

## Cuentas Campus disponibles para la demo

| Cuenta Campus | Rol en la app | Titular / alcance |
|---|---|---|---|
| Correo asignado por el grupo 1/3 | ESTUDIANTE | Cuenta local Campus activa, expediente propio |
| Correo asignado por el grupo 1/3 | DOCENTE | Cuenta local Campus activa, expediente propio |
| Correo asignado por el grupo 1/3 | ENCARGADO | Cuenta local Campus activa, gestiona titulares |
| Correo asignado por el grupo 1/3 | ADMINISTRADOR | Cuenta local Campus activa, todo + Entorno/Bitácora |

> Los correos, `sub` y cualquier secreto se consultan únicamente en la
> carpeta privada `secrets/identidad-campus-grupo1-3/`; no se copian al repo.
> La autorización local usa el par `issuer + sub` y la cuenta debe estar
> activa. Después de cerrar sesión, **Probar con otra cuenta** fuerza el
> formulario Campus mediante `prompt=login`.

## Si el IdP cae → modo STUB

Con `IDENTIDAD_API_URL` vacío en `deploy/env/.env` + `INTEGRACION_MODO=STUB`
+ `APP_ENTORNO` ≠ `PRODUCCION`, el login acepta el **identificador del
titular** directo (`ST24001`, `encargado_test`, `admin_test`…). Pasos en
[`03-plan-b.md`](03-plan-b.md) §2.

## Datos de demostración (seed)

| Escenario | Titular | Qué muestra |
|---|---|---|
| Todo en uno (foto OK, sin carné) | `ST24001` | Expediente, foto CONFIRMADA, citas, emisión de carné |
| Deuda matrícula (Colecturía) | `ST24075` | Alerta de insolvencia en Inicio |
| Deuda mensualidad | `ST24076` | Ídem, otro rubro |
| Multa de biblioteca | `ST24077` | Alerta de multas |
| Servicio externo caído | `ST24078` | Timeout del stub → manejo de error |
| Foto CARGADA sin confirmar | `ST24079` | Cola de "Gestionar foto" para encargado |
| Emisión feliz (foto OK, sin carné) | `ST24080` | Elegibilidad completa → carné emitible |
| Carné EMITIDO vencido por fecha | `ST24081` | Estado "sin vigencia" → renovación |
| Carné ANULADO | `ST24082` | Documento anulado (no eliminado) |
| Carné EMITIDO vigente (docente/empleado) | `EM24001` / `DO24001`* | Renovación con arancel $5 / emisión |
| Carta egresado: cum 6.9 (NO) | `EG24069` | Requisito no cumplido |
| Carta egresado: cum 7.0 (SÍ) | `EG24070` | Límite exacto → emitible |
| Carta egresado: cum 7.1 (SÍ) | `EG24071` | Emitible |
| Carta egresado: sin CUM | `EG24072` | EF-13: estado válido, evaluar |
| Franjas de cupo | día **+2** desde hoy | Una franja LLENA (1/1) y una CON_CUPO (2/5 → quedan 3) |
| Staff sin expediente | `staff_test` (solo STUB) | Rol ENCARGADO con `titular_id NULL` (CU-04) |
| Cuentas de carga | `LOAD0001`–`LOAD0040` | Prueba de carga PNF-01 (k6) |

\* `DO24001`/`EM24001` tienen foto CONFIRMADA pero **sin carné** en el seed
(`sin_carne`); `EM24001` recibe un carné EMITIDO fijo `EM26001` para el
ejemplo de renovación.

## Antes de cualquier demo — checklist

```sh
ipconfig | findstr "10.77"                                    # VPN conectada
cd deploy && docker compose -f docker-compose.yml ps           # todo healthy
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # {"status":"ok"} (oficial)
curl -s https://registro.campus.dpdns.org:8443/api/v1/info     # rota app1/2/3
# IdP Campus alcanzable y CA instalada en el navegador:
curl -k https://10.77.1.10:8444/oidc/.well-known/openid-configuration
```

Ver también el checklist de riesgos en [`../riesgos.md`](../riesgos.md) §final.

Mapa de activos para la demo:

```mermaid
flowchart LR
    subgraph acceso["Acceso"]
        VPN["VPN (cualquier hub)<br/>red plana 10.77.0.0/16"] --> PROXY["Proxy ecosistema<br/>registro.campus.dpdns.org:8443"]
        PROXY --> URL["https://10.77.2.10:9443<br/>(backend nginx)"]
    end
    subgraph oidc["Cuentas OIDC Campus"]
        OE["Cuenta Campus estudiante"] --> RO1["ESTUDIANTE → expediente propio"]
        OD["Cuenta Campus docente"] --> RO2["DOCENTE → expediente propio"]
        OC["Cuenta Campus encargado"] --> RO3["ENCARGADO → gestiona titulares"]
        OA["Cuenta Campus admin"] --> RO4["ADMIN → todo + Entorno/Bitácora"]
    end
    subgraph fallback["Si el IdP cae"]
        STUB["modo STUB:<br/>ST24001 · encargado_test · admin_test"]
    end
    subgraph datos["Datos semilla (seed)"]
        SEED["ST24080 emisión feliz<br/>EG24070 carta cum 7.0<br/>ST24075-79 alertas"]
    end
    URL --> oidc
    URL -.-> fallback
    RO1 & RO2 & RO3 --> SEED
```
