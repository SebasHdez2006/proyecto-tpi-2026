# Manual de usuario

> Estado: **Aprobado**. Guía de uso de la aplicación para cada rol.
> URL de acceso: `https://10.77.2.100:9443` (VPN del grupo) — aceptar la
> advertencia del certificado autofirmado una vez por dispositivo.

## 1. Acceso y login

1. Abrir `https://10.77.2.100:9443` con la **VPN conectada** (hub
   `HUB_GRUPO2`).
2. En la pantalla de login, tocar **"Ingresar"** e ingresar el
   **identificador** de la cuenta (modo STUB actual: el identificador hace
   las veces de código OIDC).
3. La sesión dura **8 horas**; se renueva sola mientras la app esté abierta.
   Para salir: menú → **Cerrar sesión**.

### Cuentas de prueba disponibles

| Identificador | Rol | Ve |
|---|---|---|
| `estudiante_test` | ESTUDIANTE | Su expediente, foto, citas, carné, carta |
| `docente_test` | DOCENTE | Lo mismo (titular docente) |
| `empleado_test` | EMPLEADO | Lo mismo (titular empleado) |
| `encargado_test` | ENCARGADO | Todo + gestión de trámites |
| `admin_test` | ADMINISTRADOR | Todo + Entorno y Bitácora |
| `ST24001`…`EG24xxx` | según cuenta | Cualquier titular del seed (~1500) |

> Cuando el IdP institucional esté activo, el login pedirá usuario+clave del
> campus en vez del identificador.

## 2. Qué ve cada rol

```mermaid
flowchart LR
    subgraph Todos["Todos los roles con titular"]
        V1[Inicio]
        V2[Mi expediente]
        V3[Mi foto]
        V4[Mi carné]
        V5[Citas]
        V6[Carta egresado]
    end
    subgraph Staff["ENCARGADO / ADMINISTRADOR"]
        V7[Titulares]
        V8[Gestionar foto]
        V9[Generar carné]
        V10[Emitir carta]
    end
    subgraph Admin["Solo ADMINISTRADOR"]
        V11[Entorno]
        V12[Bitácora]
    end
```

## 3. Vistas del titular

### Inicio
Panel principal: estado del carné (vigente/vencido/por emitir), próxima cita,
alertas (foto pendiente de confirmar, deuda detectada en elegibilidad).

### Mi expediente
Datos del titular: tipo, facultad/escuela/carrera, datos de contacto
(editables por el propio usuario), estado del trámite. Botón para actualizar
teléfono/correo/dirección (`PATCH /mi-expediente/contacto`).

### Mi foto
- **Subir foto**: elegir archivo (JPG/PNG, máx. `FOTO_MAX_MB`=5 MB) → queda
  en estado `CARGADA`.
- La foto debe ser **confirmada presencialmente** por un encargado en su
  cita (`POST /fotografias/{id}/confirmacion`) → pasa a `CONFIRMADA` y queda
  disponible para el carné.
- Solo **una foto activa** por titular; subir otra reemplaza la anterior
  (la vinculada a un carné emitido no se puede borrar — `ERR_FOTO_VINCULADA`).

### Citas
- Ver **franjas de atención** por fecha con cupo restante.
- **Reservar** una franja → genera `comprobante` (preséntalo en la cita).
- Reglas: una sola cita `CONFIRMADA` por titular (`ERR_CITA_DUPLICADA`),
  cupo atómico (`ERR_SIN_CUPO` si se llenó), se puede **cancelar** (libera
  el cupo).
- En la cita presencial el encargado confirma la foto y/o emite el carné.

### Mi carné
- Estado del carné vigente: código, emisión, vencimiento, foto usada.
- **Verificación pública**: cualquier tercero puede validar el código en
  `GET /carnes/{codigo}/verificacion` (el QR del carné apunta ahí) → detecta
  si está vigente, vencido o adulterado (firma HMAC).
- **Renovación**: cuando venza, un encargado emite el nuevo carné
  (`tipo_tramite=RENOVACION`) — el viejo queda `SUSTITUIDO` por el nuevo.

### Carta egresado
- Solo para quienes cumplen requisitos (calidad `EGRESADO`,
  `carrera_finalizada=true`, sin insolvencia en Colecturía/Biblioteca según
  elegibilidad).
- El encargado la **emite** → número único + documento imprimible.
- La carta guarda **snapshot** de calidad/CUM al momento de emitir — si los
  datos cambian después, la carta emitida no se altera.

## 4. Vistas de staff (ENCARGADO / ADMINISTRADOR)

| Vista | Qué hace |
|---|---|
| **Titulares** | Buscar/listar titulares, registrar nuevo (`POST /titulares`), inactivar, editar datos académicos, consultar **elegibilidad** (solvencia Colecturía + multas Biblioteca + datos completos) |
| **Gestionar foto** | Cola de fotos pendientes de confirmación presencial (`/fotografias/pendientes`) → confirmar con `presente=true`. Si la foto no sirve, el usuario la elimina o sube otra (no hay estado "rechazada") |
| **Generar carné** | Emitir carné a un titular elegible → elige tipo de trámite, cobra el arancel según tabla, genera QR firmado |
| **Emitir carta** | Emitir carta de egresado a quien cumpla requisitos |

## 5. Vistas de administrador (solo ADMINISTRADOR)

| Vista | Qué muestra |
|---|---|
| **Entorno** | `GET /entorno`: modo STUB/REAL, `APP_ENTORNO`, `NODE_ID`, URLs configuradas — útil para la defensa (demuestra "un código, config por entorno") |
| **Bitácora** | `GET /bitacora`: registro inmutable de acciones (logins, emisiones, cambios) con actor, IP y timestamp — append-only por trigger en BD |

## 6. Flujo típico del carné

```mermaid
flowchart LR
    A[Usuario sube foto] --> B[Agenda cita]
    B --> C[Asiste: encargado confirma foto]
    C --> D[Encargado emite carné]
    D --> E[Carné vigente con QR]
    E --> F{Vence?}
    F -->|sí| G[Renovación: nuevo carné sustituye al viejo]
    F -->|no| E
```

1. El titular sube su foto (Mi foto).
2. Agenda una cita en una franja con cupo (Citas).
3. Asiste presencialmente: el encargado confirma la foto y verifica
   elegibilidad (solvencia + multas + datos).
4. El encargado emite el carné (Generar carné) → aparece en "Mi carné".
5. Al vencer, se repite como renovación.

## 7. PWA — instalar y usar offline

- **Instalar**: en el navegador del teléfono → "Agregar a pantalla de inicio"
  / "Instalar app". Ícono "Carné UES".
- **Offline**: el shell carga siempre; las **lecturas** `/api/*` se sirven de
  caché hasta 5 min (NetworkFirst). Las **escrituras** (citas, fotos,
  trámites) requieren conexión.
- La app se actualiza sola (`autoUpdate`) en la próxima visita.

## 8. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| "Certificado no es seguro" | Autofirmado | Avanzado → continuar (una vez por dispositivo) |
| No carga la app | VPN desconectada o IP cambió | Reconectar VPN; verificar `ipconfig` → la URL usa la IP actual |
| "Sesión expirada" | 8 h sin uso o cierre | Volver a entrar con el identificador |
| `ERR_SIN_CUPO` | Franja llena | Elegir otra franja/fecha |
| `ERR_CITA_DUPLICADA` | Ya tiene cita vigente | Cancelarla primero |
| `ERR_FOTO_SIN_CONFIRMAR` | Foto no confirmada presencialmente | Agendar cita / pedir confirmación a encargado |
| `ERR_INSOLVENCIA_COLECTURIA` / `ERR_MULTAS_BIBLIOTECA` | Deuda detectada por el stub | Regularizar en el sistema correspondiente |
| `ERR_DEMASIADAS_PETICIONES` | Rate limit | Esperar 1 min (login) o 1 s (API) |
| Datos viejos offline | Caché NetworkFirst 5 min | Conectar para refrescar |
