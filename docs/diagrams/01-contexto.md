# Diagrama de contexto — C4 nivel 1

> Estado: **En revisión**. Muestra el sistema como caja negra: quién lo usa y
> con qué sistemas institucionales interactúa. No describe componentes
> internos (eso es `02-contenedores.md`).

## Diagrama 1 — Contexto del sistema

```mermaid
flowchart LR
    subgraph PERSONAS["Personas"]
        TIT(("Titular<br/>estudiante / docente / empleado"))
        ENC(("Encargado<br/>staff de atención"))
        ADM(("Administrador"))
    end

    SRP["Sistema de Registro de Personas<br/>(Carné Institucional UES)<br/>PWA + API REST /api/v1"]

    subgraph INSTITUCIONAL["Sistemas institucionales UES"]
        IDP(("Sistema de Identidad<br/>OIDC"))
        CAT(("Catálogos<br/>facultades/escuelas/carreras"))
        COL(("Colecturía"))
        BIB(("Biblioteca"))
        PG(("Proceso de Grado"))
    end

    VER(("Verificador externo<br/>lector QR / consulta API"))

    TIT -->|"HTTPS — usa la PWA"| SRP
    ENC -->|"HTTPS — gestiona trámites"| SRP
    ADM -->|"HTTPS — configuración"| SRP
    SRP <-->|"OIDC: login, altas, roles"| IDP
    SRP <-->|"catálogo oficial"| CAT
    SRP <-->|"solvencia de pagos"| COL
    SRP <-->|"multas de biblioteca"| BIB
    SRP <-->|"datos académicos"| PG
    SRP <-->|"APIs ofrecidas con service key"| COL
    SRP <-->|"APIs ofrecidas con service key"| PG
    SRP <-->|"vigencia de carné"| BIB
    VER -->|"verificación de carné"| SRP
```

## Cómo leer el diagrama

| Elemento | Significado |
|---|---|
| `((Texto))` | Actor/persona o sistema externo al nuestro |
| `[Texto]` | El sistema que construimos |
| `-->` | Uso o consulta principal |
| `<-->` | Integración bidireccional (consumimos y/o exponemos API) |
| `subgraph` | Agrupación lógica (no es frontera de red) |

## Notas

- **Modo STUB**: en `INTEGRACION_MODO=STUB` las integraciones marcadas con
  `<-->` se responden localmente desde `database/stubs/stubs_map.json`
  (ver [`../tecnico/integraciones.md`](../tecnico/integraciones.md)).
- Las "APIs ofrecidas" (`INT-03`, `INT-05`, `INT-08` → endpoints en
  `ofrecidas.py`) exigen `Authorization: Bearer svc_...` validado contra
  `clientes_servicio`.
- La verificación de carné (`CU-14`, `RF-12/RF-20`) puede hacerse desde la
  propia PWA (lector QR) o por API para sistemas como Biblioteca.
