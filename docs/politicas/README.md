# Políticas del proyecto

> Estado: **En revisión**. Políticas **ligeras y reales** del proyecto
> académico: recogen las reglas que ya se aplican en la operación, sin
> peso legal corporativo. Para el detalle operativo ver los documentos
> enlazados en cada política.

## Índice

| Política | Qué regula | Detalle operativo |
|---|---|---|
| [`privacidad-datos.md`](privacidad-datos.md) | Tratamiento de datos personales (qué se guarda, quién accede, retención) | [base-de-datos.md](../tecnico/base-de-datos.md), [seguridad.md](../tecnico/seguridad.md) |
| [`credenciales-secretos.md`](credenciales-secretos.md) | Manejo de contraseñas, tokens y secretos del sistema | [seguridad.md](../tecnico/seguridad.md) §7, [variables-entorno.md](../tecnico/variables-entorno.md) |
| [`respaldos.md`](respaldos.md) | Frecuencia, alcance y restauración de respaldos | [09-respaldo-y-restauracion.md](../procedimientos/09-respaldo-y-restauracion.md) |

## Clasificación de la información

| Nivel | Ejemplos en este sistema | Manejo |
|---|---|---|
| **Restringida** | `AUTH_CLIENT_SECRET`, `CARNE_QR_HMAC_SECRET`, `*_API_TOKEN`, passwords de BD/VPN, hashes de `clientes_servicio` | Solo `.env` local y `secrets/` (gitignored) + gestor del equipo; nunca en docs, issues ni commits |
| **Confidencial** | Datos personales de titulares (DUI, dirección, teléfono, correo), fotografías, expedientes académicos | Solo dentro de la VPN del grupo; acceso por rol en la app; bitácora de accesos sensibles |
| **Interna** | Configuración del despliegue, IPs del grupo, nombres de cuenta de prueba, topología | Visible para el equipo; en `docs/` sin secretos |
| **Pública** | Documentación técnica, manuales, código fuente | Repo Git |

## Reglas transversales

- Los datos personales se **minimizan**: solo los campos que el dominio
  requiere (ver `privacidad-datos.md`).
- Todo acceso a datos de un titular queda **atribuible**: `creado_por`,
  `modificado_por`, `ip_origen` y `bitacora_auditoria`.
- Ninguna política aquí sustituye las obligaciones legales de la UES;
  son las reglas internas del equipo de desarrollo.
