# Diagrama entidad-relación (DER)

> Estado: **En revisión**. Refleja el DDL canónico
> [`database/schema/schema_v2.sql`](../../database/schema/schema_v2.sql).
> La descripción tabular de cada tabla está en
> [`../tecnico/base-de-datos.md`](../tecnico/base-de-datos.md).

## Diagrama 1 — Modelo entidad-relación

```mermaid
erDiagram
    TITULARES ||--o| CUENTAS : "tiene (sub del IdP)"
    TITULARES ||--o| DATOS_ACADEMICOS : "1:1 estudiantes"
    TITULARES ||--o{ CITAS_FOTO : "agenda"
    FRANJAS_ATENCION ||--o{ CITAS_FOTO : "cupo"
    TITULARES ||--o{ FOTOGRAFIAS : "fotos"
    CITAS_FOTO ||--o{ FOTOGRAFIAS : "origen presencial"
    FOTOGRAFIAS ||--|| FOTOGRAFIA_ARCHIVOS : "binario 1:1"
    TITULARES ||--o{ CARNES : "emite"
    FOTOGRAFIAS ||--o{ CARNES : "foto usada"
    CARNES ||--o| CARNES : "sustituye a"
    TITULARES ||--o{ CARTAS_EGRESADO : "emite"
    CUENTAS ||--o{ BITACORA_AUDITORIA : "actor"
    CLIENTES_SERVICIO ||--o{ BITACORA_AUDITORIA : "actor"
    CUENTAS ||--o{ TITULARES : "creado_por/modificado_por"
```

## Cómo leer el diagrama

| Símbolo | Significado |
|---|---|
| `\|\|--o{` | Uno a muchos |
| `\|\|--o\|` | Uno a uno (opcional) |
| `--` | Relación (la FK está del lado de la "muchos") |

## Notas

- **12 tablas**: `titulares`, `cuentas`, `clientes_servicio`,
  `datos_academicos`, `franjas_atencion`, `citas_foto`, `fotografias`,
  `fotografia_archivos`, `carnes`, `cartas_egresado`, `bitacora_auditoria`,
  `consumo_api`.
- **Append-only**: `bitacora_auditoria` (trigger prohíbe UPDATE/DELETE),
  `cartas_egresado` (una por titular, sin edición) y `consumo_api` (la
  escribe el middleware de la app; no tiene FKs — por eso no aparece en el
  diagrama de arriba).
- **Restricciones de negocio en el DDL**: CHECKs de dominio (`tipo`,
  `rol`, `estado`), unicidad parcial "un solo carné EMITIDO por titular",
  invariante de cupo en franjas (`cupos_ocupados <= cupo_max`).
- Los datos semilla (cuentas de prueba, titulares, franjas) se generan con
  `database/seed/seed_data_v2.py` — ver `base-de-datos.md` §3.
