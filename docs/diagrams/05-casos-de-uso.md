# Diagrama de casos de uso

> Estado: **En revisión**. Los identificadores `CU-nn` corresponden a la
> especificación de la Etapa 1 ([etapa1-informe-final.md](../curso/etapas/etapa1-informe-final.md)
> §casos de uso) y a los endpoints de [`../tecnico/api.md`](../tecnico/api.md).

## Diagrama 1 — Casos de uso del sistema

```mermaid
flowchart LR
    subgraph ACTORES_P["Actores personales"]
        USU(("Usuario<br/>titular"))
        ENC(("Encargado"))
        ADM(("Administrador"))
    end

    subgraph SISTEMA["Sistema de Registro de Personas"]
        CU06["CU-06 Iniciar sesión"]
        CU04["CU-04 Consultar expediente"]
        CU13["CU-13 Editar expediente<br/>(extiende CU-04)"]
        CU12["CU-12 Solicitar foto / cita"]
        CU01["CU-01 Gestionar foto (CRUD)"]
        CU03["CU-03 Gestionar datos personales (CRUD)"]
        CU02["CU-02 Generar carné"]
        CU05["CU-05 Emitir carta de egresado"]
        CU14["CU-14 Verificar autenticidad de carné"]
        CU07["CU-07 Configurar parámetros del entorno"]
        CU10N["CU-10 Consultar mensualidad"]
        CU11N["CU-11 Consultar datos académicos"]
        CU08N["CU-08 Consultar solvencia"]
        CU09N["CU-09 Consultar multa"]
    end

    subgraph ACTORES_S["Actores sistemas"]
        IDP(("Sistema de Identidad<br/>OIDC"))
        COL(("Colecturía"))
        BIB(("Biblioteca"))
        PG(("Proceso de Grado"))
        CAT(("Catálogos"))
    end

    USU --> CU06
    USU --> CU04
    USU --> CU13
    USU --> CU12
    USU --> CU01
    USU --> CU14
    COL --> CU10N
    PG --> CU11N
    ENC --> CU06
    ENC --> CU01
    ENC --> CU02
    ENC --> CU03
    ENC --> CU05
    ENC --> CU12
    ADM --> CU07

    CU06 <-.->|"autentica"| IDP
    CU03 <-.->|"catálogo oficial"| CAT
    CU03 -.->|"altas/roles"| IDP
    CU02 -->|"<<include>>"| CU08N
    CU02 -->|"<<include>>"| CU09N
    CU02 -->|"<<include>>"| CU01
    CU05 -->|"<<include>>"| CU08N
    CU05 -->|"<<include>>"| CU09N
    CU01 -.->|"renovación: solvencia"| CU08N
    CU12 -.->|"<<extend>>"| CU01
    CU13 -.->|"<<extend>>"| CU04
    CU14 -->|"consulta"| COL
    BIB -->|"consulta"| CU14
```

## Cómo leer el diagrama

| Elemento | Significado |
|---|---|
| `((Texto))` | Actor (persona o sistema externo) |
| `[Texto]` | Caso de uso dentro del límite del sistema |
| `subgraph` | Frontera del sistema / agrupación de actores |
| `-->` | Asociación actor ↔ caso de uso |
| `-.->` | Dependencia entre casos de uso o integración |
| `<<include>>` | El caso origen **siempre** ejecuta al incluido |
| `<<extend>>` | El caso origen **opcionalmente** extiende al base |

## Notas

- **CU-08 y CU-09** no son casos de uso directos de actores: son
  verificaciones que el sistema ejecuta contra Colecturía y Biblioteca
  dentro de CU-02/CU-05 (trazabilidad `RF-07`, `RF-08`, `RF-17`).
- **CU-10 y CU-11** son APIs **ofrecidas** a otros equipos (Colecturía y
  Proceso de Grado consultan datos; `INT-03`, `INT-05`), no funciones de UI.
- **CU-14** se cumple por dos vías: el usuario con la PWA (lector QR) o el
  Sistema de Biblioteca vía API (`/carnes/{codigo}/vigencia`).
- Detalle de cada caso (precondiciones, flujo principal, FA/EX):
  [etapa1-informe-final.md](../curso/etapas/etapa1-informe-final.md), sección de casos de uso.
