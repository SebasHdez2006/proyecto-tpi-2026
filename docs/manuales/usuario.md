# Manual de usuario

> Guía de uso de la aplicación para cada rol.
> URLs de acceso (VPN del grupo `HUB_GRUPO2` conectada):
> `https://registro-g2.duckdns.org:9443` (recomendada),
> `https://10.77.2.100.nip.io:9443` o `https://10.77.2.100:9443`.
> El certificado es mkcert: en equipos con la CA instalada
> (`deploy/certs/mkcert-rootCA.pem`) no hay advertencia; en los demás se
> acepta una vez por dispositivo.

## 1. Acceso y login

> ¿No sabes cómo conectar la VPN o entrar desde tu equipo/teléfono? Guía
> paso a paso en [`conexiones.md`](conexiones.md).

1. Abrir la URL con la **VPN conectada** (hub `HUB_GRUPO2`).
2. Tocar **"Iniciar sesión con tu cuenta institucional"** → te lleva al
   **Keycloak local** (`10.77.2.100:8081`), donde ingresas usuario y
   contraseña del realm `tpi115`.
3. Al validar, Keycloak te regresa a la app ya autenticado.
4. Arriba a la derecha hay un botón **"Claro/Oscuro"** para cambiar el tema
   visual; la preferencia queda guardada en el dispositivo.
5. La sesión dura **8 horas**; se renueva sola mientras la app esté abierta.
   Para salir: botón **"Salir"** en la barra superior — cierra también la
   sesión del IdP, así el siguiente login pide credenciales de nuevo
   (puedes entrar con otra cuenta de prueba).

![Pantalla de login](../img/01-login.png)

### Cuentas de prueba del IdP local

| Usuario Keycloak | Clave | Rol en la app |
|---|---|---|
| `oidc.estudiante` | en `secrets/credenciales.md` §4 | ESTUDIANTE (titular `OIDCEST01`) |
| `oidc.encargado` | en `secrets/credenciales.md` §4 | ENCARGADO (gestión de trámites) |
| `oidc.admin` | en `secrets/credenciales.md` §4 | ADMINISTRADOR (+ Entorno y Bitácora) |

> Cuando el IdP institucional del campus esté activo, estas cuentas se
> reemplazan por las del realm `campus` sin cambiar la app (misma
> configuración OIDC).

## 2. Navegación

- **En computadora** (pantalla ancha): los destinos aparecen como pestañas
  bajo la barra superior.
- **En teléfono** (pantalla angosta): los 3 destinos principales quedan en
  la **barra inferior** (zona del pulgar) y el resto se abre con el botón
  **"Más"**, que muestra todas las secciones en una hoja inferior.
  También se puede cerrar con la tecla `Esc` o tocando fuera.
- El botón **"Volver"** regresa a la vista anterior.
- Si aparece una franja **"Sin conexión"**, la app avisa y recarga los datos
  al recuperar la red; las lecturas también se sirven de caché un tiempo.

![Inicio en teléfono con barra inferior](../img/05-movil-inicio.png)

![Panel "Más" en teléfono](../img/06-movil-mas.png)

## 3. Qué ve cada rol

```mermaid
flowchart LR
    subgraph Todos["Todos los roles con titular"]
        V1[Inicio]
        V2[Mi carné]
        V3[Citas]
        V4[Mi expediente]
        V5[Mi foto]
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

## 4. Vistas del titular

### Inicio

Panel principal con el estado del carné (vigente/vencido/por emitir), la
próxima cita y las **alertas de solvencia** (deuda en Colecturía o multas
de Biblioteca detectadas en línea). El botón **"Ver mi carné"** lleva
directo al documento.

![Vista Inicio](../img/02-inicio.png)

### Mi expediente

Datos del titular: tipo, facultad/escuela/carrera, datos de contacto
(editables por el propio usuario), estado del trámite. Botón para actualizar
teléfono/correo/dirección. Muestra cuándo se cargaron los datos
("actualizado hace…").

### Mi foto

- **Subir foto**: elegir archivo (JPG/PNG, máx. 5 MB) → queda en estado
  `CARGADA`.
- La foto debe ser **confirmada presencialmente** por un encargado en su
  cita → pasa a `CONFIRMADA` y queda disponible para el carné.
- Solo **una foto activa** por titular; subir otra reemplaza la anterior
  (la vinculada a un carné emitido no se puede borrar).

### Citas

- Selector de **día** con franjas de atención y cupo restante ("Quedan N").
- **Reservar** una franja → genera `comprobante` (preséntalo en la cita).
- Reglas: una sola cita `CONFIRMADA` por titular, cupo atómico
  (`ERR_SIN_CUPO` si se llenó), se puede **cancelar** (libera el cupo).
- En la cita presencial el encargado confirma la foto y/o emite el carné.

![Vista Citas](../img/04-citas.png)

### Mi carné

- El carné se muestra como **documento** (frente y reverso): toca el carné
  o el botón **"Ver reverso"** para voltearlo; **"Modo mostrar"** lo abre
  en pantalla completa para exhibirlo.
- Estado del carné vigente: código, emisión, vencimiento, foto usada.
- **Verificación pública**: cualquier tercero puede validar el código con el
  QR del carné → detecta si está vigente, vencido o adulterado (firma HMAC).
- **Renovación**: cuando venza, un encargado emite el nuevo carné
  (`tipo_tramite=RENOVACION`) — el viejo queda `SUSTITUIDO`.

![Vista Mi carné](../img/03-carnet.png)

### Carta egresado

- Solo para quienes cumplen requisitos (calidad `EGRESADO`,
  `carrera_finalizada=true`, sin insolvencia en Colecturía/Biblioteca).
- El encargado la **emite** → número único + documento imprimible
  (vista previa en vivo antes de emitir).
- La carta guarda **snapshot** de calidad/CUM al momento de emitir — si los
  datos cambian después, la carta emitida no se altera.

## 5. Vistas de staff (ENCARGADO / ADMINISTRADOR)

| Vista | Qué hace |
|---|---|
| **Titulares** | Buscar/listar titulares con filtros por tipo y estado, registrar nuevo, inactivar, editar datos académicos, consultar **elegibilidad** (solvencia Colecturía + multas Biblioteca + datos completos) |
| **Gestionar foto** | Cola de fotos pendientes de confirmación presencial. Botón **"Revisar"** abre la foto en grande con metadatos y atajos de teclado: `A` confirmar, `Q`/`Suprimir` eliminar, flechas navegar, `Esc` cerrar |
| **Generar carné** | Emitir carné a un titular elegible → elige tipo de trámite, cobra el arancel según tabla, **vista previa del carné** antes de emitir, genera QR firmado |
| **Emitir carta** | Emitir carta de egresado con **vista previa en vivo** de la hoja a la izquierda y el formulario a la derecha |

![Generar carné con vista previa](../img/07-generar-carne.png)

## 6. Vistas de administrador (solo ADMINISTRADOR)

| Vista | Qué muestra |
|---|---|
| **Entorno** | Modo STUB/REAL, `APP_ENTORNO`, `NODE_ID`, URLs configuradas y **salud de las integraciones** (Redis, base de datos, Colecturía, Biblioteca) — útil para la defensa (demuestra "un código, config por entorno") |
| **Bitácora** | Registro inmutable de acciones con **filtros** por tipo de evento, entidad y fecha; `request_id` copiable para soporte; detalle expandible por fila; **exportación CSV** de lo cargado |

## 7. Flujo típico del carné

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

## 8. PWA — instalar y usar offline

- **Instalar**: en el navegador del teléfono → "Agregar a pantalla de inicio"
  / "Instalar app". Ícono "Carné UES".
- **Offline**: el shell carga siempre; las **lecturas** `/api/*` se sirven de
  caché hasta 5 min (NetworkFirst). Las **escrituras** (citas, fotos,
  trámites) requieren conexión. Un aviso "Sin conexión" aparece en pantalla
  cuando se pierde la red.
- La app se actualiza sola (`autoUpdate`) en la próxima visita.

## 9. Problemas frecuentes

Los errores llegan traducidos a lenguaje claro con la acción sugerida; si el
aviso incluye un `request_id`, anótalo para soporte.

| Síntoma | Causa probable | Solución |
|---|---|---|
| "Certificado no es seguro" | Autofirmado | Avanzado → continuar (una vez por dispositivo) |
| No carga la app | VPN desconectada o IP cambió | Reconectar VPN; verificar `ipconfig` → la URL usa la IP actual |
| "Sesión expirada" | 8 h sin uso o cierre | Volver a entrar con el identificador |
| Cupo agotado | Franja llena | Elegir otra franja/fecha |
| Cita duplicada | Ya tiene cita vigente | Cancelarla primero |
| Foto sin confirmar | Falta confirmación presencial | Agendar cita / pedir confirmación a encargado |
| Insolvencia / multas | Deuda detectada por el stub | Regularizar en el sistema correspondiente |
| Demasiadas peticiones | Rate limit | Esperar 1 min (login) o 1 s (API) |
| Datos viejos offline | Caché NetworkFirst 5 min | Conectar para refrescar |
