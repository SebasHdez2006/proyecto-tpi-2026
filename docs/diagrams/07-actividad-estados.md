# Diagramas de actividad y de estados

> Estado: **En revisión**. El diagrama de actividad resume el trámite
> completo del carné (CU-02); los de estados reflejan los `CHECK` del DDL
> (`database/schema/schema_v2.sql`).

## Diagrama 1 — Actividad: flujo del trámite de carné

```mermaid
flowchart TB
    subgraph TIT["Titular"]
        T1["Solicita cita de foto<br/>(CU-12) o sube foto previa"]
        T2["Acude a la unidad<br/>con documento"]
    end
    subgraph ENC["Encargado"]
        E1["Registra/actualiza<br/>datos del titular (CU-03)"]
        E2["Confirma la fotografía<br/>presencialmente"]
        E3["Genera el carné<br/>(CU-02)"]
    end
    subgraph SIS["Sistema"]
        S1{"¿Titular ACTIVO?<br/>¿datos completos?"}
        S2{"¿Cupo en franja?<br/>(RN-15)"}
        S3{"Solvencia Colecturía<br/>+ multas Biblioteca"}
        S4{"¿Foto CONFIRMADA<br/>y activa?"}
        S5["Emite carné EMITIDO<br/>+ bitácora CARNE_EMITIDO"]
        S6["Rechaza con ERR_*<br/>(insolvencia / multas / foto)"]
    end

    T1 --> S2
    S2 -->|"sí"| T2
    S2 -->|"no"| T1
    T2 --> E1
    E1 --> S1
    S1 -->|"no"| S6
    S1 -->|"sí"| E2
    E2 --> S4
    S4 -->|"no"| T1
    S4 -->|"sí"| E3
    E3 --> S3
    S3 -->|"solvente"| S5
    S3 -->|"deuda"| S6
```

## Diagrama 2 — Estados de `citas_foto`

```mermaid
stateDiagram-v2
    [*] --> CONFIRMADA : POST /citas (cupo disponible)
    CONFIRMADA --> ATENDIDA : asistió y fue atendido
    CONFIRMADA --> CANCELADA : DELETE /citas/{id} (titular/staff)
    CONFIRMADA --> NO_ASISTIO : franja pasada sin atención
    ATENDIDA --> [*]
    CANCELADA --> [*]
    NO_ASISTIO --> [*]
```

## Diagrama 3 — Estados de `fotografias`

```mermaid
stateDiagram-v2
    [*] --> CARGADA : POST foto (carga previa o toma presencial)
    CARGADA --> CONFIRMADA : POST /fotografias/{id}/confirmacion (staff)
    CARGADA --> [*] : DELETE (no vinculada a carné)
```

> `CONFIRMADA` es un estado persistente: la foto queda como historial
> (`es_activa=false` al renovarla), nunca se borra si ya sustenta un
> carné emitido.

## Diagrama 4 — Estados de `carnes`

```mermaid
stateDiagram-v2
    [*] --> EMITIDO : POST /carnes (EMISION o RENOVACION)
    EMITIDO --> SUSTITUIDO : renovación → sustituido_por nuevo id
    EMITIDO --> ANULADO : baja/anulación del carné
    SUSTITUIDO --> [*]
    ANULADO --> [*]
```

## Diagrama 5 — Estados de `titulares` y `cuentas`

```mermaid
stateDiagram-v2
    [*] --> ACTIVO : registro con carta (RN-01)
    ACTIVO --> INACTIVO : POST /titulares/{id}/inactivacion
```

```mermaid
stateDiagram-v2
    [*] --> ACTIVA : alta OIDC sincronizada / primer login
    ACTIVA --> INACTIVA : cuentas.activa=false (baja lógica)
```

> `titulares` (arriba) e `cuenta`↔`titular` (abajo): el alta de titular crea
> o vincula la cuenta con el `sub` del IdP; `cuentas.activa=false` bloquea el
> acceso aunque la sesión en Redis siga viva (`deps.py` consulta la cuenta en
> cada petición). La API de la app no tiene endpoint para reactivar titulares
> o cuentas; el diagrama no modela una transición de reactivación.

## Cómo leer los diagramas

| Elemento | Significado |
|---|---|
| `{Texto}` | Decisión en el flujo de actividad |
| `-->|"etiqueta"|` | Transición con condición/acción |
| `[*]` | Estado inicial / final |
| `stateDiagram-v2` | Notación de máquinas de estado UML |

## Notas

- **Invariantes del DDL**: `carnes` permite **un solo `EMITIDO` por
  titular** (índice único parcial); en renovación el viejo pasa a
  `ANULADO` y luego `SUSTITUIDO` con `sustituido_por` apuntando al nuevo
  (`ck_carne_sustitucion`).
- **`fotografias.es_activa`** (fuera del CHECK de estado) marca la foto
  vigente; las confirmadas anteriores quedan como historial.
- **`citas_foto`**: solo una `CONFIRMADA` por titular a la vez (índice
  único parcial); una `CONFIRMADA` cuya franja ya pasó pasa a `NO_ASISTIO`
  de forma perezosa — se marca al reservar la siguiente cita (libera el
  índice único) — y `confirmar_foto` marca `ATENDIDA` al titular
  atendido.
- **`cartas_egresado`** es append-only (una por titular, sin estados):
  se inserta y nunca se edita — no tiene diagrama de estados.
