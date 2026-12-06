# Manual de casos de prueba para TESTERS

> Casos de prueba manuales paso a paso. No necesitas saber programar:
> solo entrar a la app, seguir los pasos y comparar con el "Resultado
> esperado". Reporta lo que falle con la plantilla del final.

## 0. Antes de empezar

1. Conecta la **VPN** (`HUB_GRUPO2`) — ver `procedimientos/12-acceso-app.md`.
2. Abre `https://10.77.2.100:9443` y acepta el certificado una vez.
3. Ten a la mano las **cuentas de prueba** (`manuales/usuario.md` §1):
   `estudiante_test`, `encargado_test`, `admin_test`…
4. Para probar en teléfono: misma URL en el navegador móvil (idealmente
   instalar la PWA — casos `PWA-*`).

> Consejo: usa una **ventana de incógnito** para probar login/sesión, y
> recuerda cerrar sesión (botón "Salir") entre cuentas.

Mapa de los grupos de casos por cuenta:

```mermaid
flowchart LR
    subgraph casos["Grupos de casos (este manual)"]
        G1["ACC-* Acceso y navegación<br/>login, nav, tema, salir"]
        G2["EST-* Vistas titular<br/>expediente, foto, carné, citas, carta"]
        G3["STA-* Vistas staff<br/>titulares, foto, generar carné, carta"]
        G4["ADM-* Vistas admin<br/>entorno, bitácora"]
        G5["TRA-* Transversal<br/>PWA, offline, errores"]
    end
    subgraph cuentas["Cuenta de prueba"]
        C1["estudiante_test<br/>/ ST24xxx"]
        C2["encargado_test"]
        C3["admin_test"]
    end
    C1 --> G1
    C1 --> G2
    C2 --> G3
    C3 --> G4
    C1 & C2 & C3 --> G5
```

---

## 1. Acceso y navegación (ACC-*)

| ID | Caso | Pasos | Resultado esperado |
|---|---|---|---|
| ACC-01 | Login estudiante | Entrar con `estudiante_test` → "Continuar" | Llega a **Inicio**; chips "ESTUDIANTE" y del entorno ("Desarrollo"/"Pruebas") visibles |
| ACC-02 | Login encargado | Cerrar sesión → entrar con `encargado_test` | Ve las vistas de staff además de las de titular |
| ACC-03 | Login admin | Ídem con `admin_test` | Ve además **Entorno** y **Bitácora** |
| ACC-04 | Identificador inválido | Escribir `NOEXISTE` → Continuar | Mensaje de error claro (no pantalla en blanco) |
| ACC-05 | Volver | Navegar Inicio → Citas → Mi foto | Botón "Volver" regresa a Citas, luego a Inicio |
| ACC-06 | Nav escritorio | Pantalla ancha (>768px) | Pestañas bajo la barra superior, la activa marcada |
| ACC-07 | Nav móvil | Redimensionar a <768px (o teléfono) | Aparecen **3 iconos + "Más"** abajo; las pestañas se ocultan |
| ACC-08 | Panel "Más" | Tocar "Más" → elegir "Mi expediente" | La hoja se abre con todas las vistas; al elegir navega y cierra; `Esc` también cierra |
| ACC-09 | Tema claro/oscuro | Botón "Claro/Oscuro" arriba | Cambia todo el tema; persiste al recargar |
| ACC-10 | Salir | Botón "Salir" | Vuelve al login; al reintentar sin login no entra |

## 2. Vistas del estudiante/titular (EST-*)

| ID | Caso | Pasos | Resultado esperado |
|---|---|---|---|
| EST-01 | Inicio con carné vigente | `estudiante_test` → Inicio | Carné muestra estado, solvencia (Colecturía/Biblioteca), próxima cita, estado de foto y datos académicos |
| EST-02 | Inicio sin carné | Cuenta titular sin carné emitido (buscar en Titulares como staff) | Mensaje "Tu carné aún no está emitido" + accesos directos |
| EST-03 | Panel de solvencia | Inicio con cuenta que tenga deuda (escenario STUB) | Ítems de solvencia con color (verde/ámbar/rojo) y acción sugerida |
| EST-04 | Expediente | Vista "Mi expediente" | Datos personales y académicos; campos editables (teléfono/correo/dirección) guardan con "Guardar"; muestra "actualizado hace…" |
| EST-05 | Subir foto | "Mi foto" → elegir JPG/PNG <5MB → Subir | Queda en estado "Cargada/Pendiente"; aviso de que falta confirmación presencial |
| EST-06 | Foto grande inválida | Subir archivo >5MB o .gif/.pdf | Error claro de validación, no se sube |
| EST-07 | Reservar cita | "Citas" → elegir día → franja con cupo → Reservar | Franja queda reservada; aparece comprobante (ej. `CIT-XXXXXXXX`) |
| EST-08 | Cita duplicada | Con una cita CONFIRMADA vigente, intentar reservar otra | Error "ya tienes una cita" — debe cancelarse primero |
| EST-09 | Cupo agotado | Elegir franja que muestra "Quedan 0"/agotada | No se puede reservar (botón deshabilitado o error claro) |
| EST-10 | Cancelar cita | En la cita vigente → Cancelar | La cita se cancela y el cupo se libera |
| EST-11 | Carné frente/reverso | "Mi carné" → tocar el carné | Rota 3D al reverso; botón "Ver reverso" igual |
| EST-12 | Carné modo mostrar | "Modo mostrar" | Se abre en pantalla completa; se cierra con Esc/cerrar |
| EST-13 | Carné QR | Escanear el QR con el teléfono | Abre la verificación pública del código |
| EST-14 | Carta egresado elegible | Cuenta EGRESADO solvente → "Carta egresado" | Muestra estado; si no emitida, indica que la emite el encargado |
| EST-15 | Carta emitida | Cuenta con carta emitida | Documento imprimible con número, calidad y CUM del momento de emisión |

## 3. Vistas de staff (STA-*) — usar `encargado_test`

| ID | Caso | Pasos | Resultado esperado |
|---|---|---|---|
| STA-01 | Buscar titular | "Titulares" → escribir identificador o nombre | Filtra la lista; chips de tipo/estado también filtran |
| STA-02 | Elegibilidad | Seleccionar un titular → "Elegibilidad" | Panel completo: datos académicos, foto, carné, solvencia, multas, derecho de trámite |
| STA-03 | Inactivar titular | Sobre un titular de prueba → Inactivar | Pide confirmación; queda INACTIVO y no puede operar |
| STA-04 | Cola de fotos | "Gestionar foto" | Lista fotos pendientes con datos (identificador, fecha, formato, origen) |
| STA-05 | Revisar foto | Botón "Revisar" | Foto grande + metadatos + **atajos**: `A` confirmar, `Q`/`Suprimir` eliminar, flechas navegar, `Esc` cerrar |
| STA-06 | Confirmar foto | En revisión → `A` o botón confirmar | Pasa a CONFIRMADA y disponible para carné |
| STA-07 | Generar carné | "Generar carné" → buscar titular → elegir | Muestra elegibilidad + **vista previa del carné** antes de emitir |
| STA-08 | Emitir carné | Completar emisión | Carné EMITIDO con código y QR; el titular ya lo ve en "Mi carné" |
| STA-09 | Renovación | Titular con carné vencido → Generar | Tipo de trámite RENOVACION; el viejo queda SUSTITUIDO |
| STA-10 | Emitir carta | "Emitir carta" → elegir egresado elegible | Requisitos a la izquierda + **preview en vivo** de la hoja a la derecha; emitir genera número único |

## 4. Vistas de administrador (ADM-*) — usar `admin_test`

| ID | Caso | Pasos | Resultado esperado |
|---|---|---|---|
| ADM-01 | Entorno | Vista "Entorno" | Modo STUB/REAL, `APP_ENTORNO`, `NODE_ID`, URLs y **salud de integraciones** (Redis/BD/Colecturía/Biblioteca) con estado ok/fail |
| ADM-02 | Bitácora lista | Vista "Bitácora" | Eventos recientes con fecha, evento, entidad, actor, resultado |
| ADM-03 | Filtros bitácora | Filtrar por evento/entidad/fecha | La tabla se filtra; el contador cuadra |
| ADM-04 | request_id | Expandir una fila / copiar request_id | El detalle muestra datos; el request_id se copia al portapapeles |
| ADM-05 | Exportar CSV | Botón exportar | Descarga CSV con lo cargado (respeta filtros) |
| ADM-06 | Bitácora inmutable | Intentar borrar/editar un evento (si hay opción) | No se puede — es append-only |

## 5. Transversal (TRA-*)

| ID | Caso | Pasos | Resultado esperado |
|---|---|---|---|
| TRA-01 | Tema en login | Pantalla de login → toggle tema | Login también cambia de tema |
| TRA-02 | Offline | DevTools → Network → Offline → navegar | Banner "Sin conexión"; al volver la red se actualizan los datos |
| TRA-03 | Error con request_id | Provocar un error (ej. reserva duplicada ERR_CITA_DUPLICADA) | Mensaje claro + `request_id` visible para reportar |
| TRA-04 | PWA instala | Teléfono → menú navegador → "Agregar a pantalla de inicio" | Icono "Carné UES" abre standalone |
| TRA-05 | PWA offline lectura | Con PWA instalada y sin red → abrir | El shell carga; lecturas desde caché ≤5 min |
| TRA-06 | Catálogo /ui | `https://10.77.2.100:9443/?vista=ui` | Página de componentes (colores, botones, iconos, carné) — herramienta interna |
| TRA-07 | Datos actualizados | Editar contacto en Expediente → volver a Inicio | Los cambios se reflejan sin recargar manual |
| TRA-08 | Sesión expira | Dejar la app >8h o cerrar sesión del todo | Pide login de nuevo limpiamente |

## 6. Reporte de bug (copiar por cada fallo)

```markdown
- Caso: EST-08
- Cuenta: estudiante_test
- Qué hacía: reservar segunda cita con una vigente
- Esperaba: error "ya tienes cita"
- Pasó: [describir] / captura: [adjuntar]
- request_id (si aparece): …
- Severidad: bloqueante / mayor / menor / cosmético
```

> Si el bug es de datos (cupo no cuadra, estados imposibles), anota el
> identificador del titular y la fecha/hora — ayuda a reproducirlo en el
> entorno dev.

## 7. Notas

- Las cuentas `*_test` comparten la misma base — **lo que un tester
  emite/cancela lo ven los demás**. Para casos destructivos usa titulares
  del seed (`ST24001`…) o coordina horarios.
- El seed se puede re-sembrar (TRUNCATE) — si los datos se ven "raros",
  avisar antes de reportar bugs de datos.
