# Secuencias de demostración por rol

> Recorridos paso a paso por cada rol, con los titulares exactos del seed
> para cada escenario. Complementa el guion cronometrado de
> [`01-guion-defensa.md`](01-guion-defensa.md); las cuentas están en
> [`README.md`](README.md).
>
> **Regla de oro de la demo**: cada cuenta OIDC Campus tiene su rol fijo
> (ESTUDIANTE, DOCENTE, ENCARGADO o ADMINISTRADOR) y el staff **elige el
> titular** con "Titulares → Buscar". Los correos y `sub` se consultan en
> `secrets/identidad-campus-grupo1-3/`; el estudiante solo ve su cuenta local
> vinculada. Después de cerrar sesión, **Probar con otra cuenta** fuerza
> `prompt=login`.

## 0. Preparación (hacer antes de mostrar)

1. Verificar que el titular Campus de ESTUDIANTE tiene foto CONFIRMADA (para que el flujo del
   estudiante sea completo). Si no, un encargado puede confirmarle una foto
   desde "Gestionar foto" o subirla el propio estudiante.
2. Tener identificadores a la mano: `ST24001`, `ST24075`–`ST24082`,
   `EM24001`, `EG24069`–`EG24072`.
3. Si se va a emitir un carné/carta en vivo, usar `ST24080` (emisión feliz)
   o `EG24070` (carta, cum 7.0) — sus resultados son predecibles.

Mapa de la demo completa (los tres roles sobre el mismo stack):

```mermaid
flowchart LR
    subgraph Estudiante["1. ESTUDIANTE — cuenta Campus vinculada"]
        E1["Inicio + Mi expediente"] --> E2["Mi foto + Citas<br/>(reservar franja)"]
        E2 --> E3["Mi carné + Carta egresado"]
    end
    subgraph Encargado["2. ENCARGADO — cuenta Campus vinculada"]
        C1["Titulares: buscar + elegibilidad"] --> C2["Gestionar foto:<br/>confirmar cola"]
        C2 --> C3["Generar carné<br/>(vista previa QR)"]
        C3 --> C4["Emitir carta egresado"]
    end
    subgraph Admin["3. ADMINISTRADOR — cuenta Campus vinculada"]
        A1["Entorno: modo STUB/REAL"] --> A2["Bitácora:<br/>auditoría de lo emitido"]
    end
    Estudiante -.->|"la foto/cita del estudiante<br/>la procesa el encargado"| Encargado
    Encargado -.->|"todo queda en bitácora"| Admin
```

---

## 1. Rol ESTUDIANTE — cuenta Campus (titular vinculado)

> Si el titular Campus no tiene datos suficientes, el mismo recorrido aplica a
> `ST24001` entrando en modo STUB (`03-plan-b.md` §2) — tiene foto
> CONFIRMADA, CUM 8.5 y cuota $25.

### 1.1 Inicio

- Muestra: estado del carné (vigente/vencido/por emitir), próxima cita,
  **alertas de solvencia** (deuda Colecturía o multas Biblioteca en línea).
- Señalar que las alertas vienen de las APIs externas (STUB hoy, reales
  mañana) — *"el sistema consulta la solvencia en cada ingreso"*.

### 1.2 Mi expediente

- Datos del titular: tipo, facultad/escuela/carrera, contacto editable.
- Editar teléfono/correo/dirección → guardar → muestra "actualizado hace…".
- **Error intencional (opcional)**: poner un correo mal formado → error
  traducido con `request_id`.

### 1.3 Mi foto

- **Subir foto** (JPG/PNG ≤ 5 MB) → estado `CARGADA`.
- Explicar el ciclo: `CARGADA` → confirmación presencial por encargado →
  `CONFIRMADA` → habilita carné.
- Si ya hay foto CONFIRMADA: mostrar que solo una activa por titular.

### 1.4 Citas

- Selector de día → franjas con "Quedan N" cupos.
- **Reservar** una franja futura → genera `comprobante` (mostrarlo).
- Intentar reservar **dos veces** → `ERR_CITA_DUPLICADA` (una vigente por titular).
- Intentar la franja **llena** (día +2, 08:00, cupo 1 ocupado) →
  `ERR_SIN_CUPO` — demuestra el cupo atómico.
- Cancelar la cita → libera el cupo.

### 1.5 Mi carné

- Si no hay carné: estado "por emitir" + qué falta (foto confirmada,
  solvencia, cita atendida según el flujo).
- Si hay carné (o tras emitirlo en §2.3): mostrar frente/reverso, QR,
  **verificación autenticada** `GET /api/v1/carnes/{codigo}/verificacion`
  (sesión de usuario o Bearer de Biblioteca; para curl usar la credencial
  de servicio entregada por canal privado).
- Renovación: si el carné está vencido (`ST24081`), mostrar estado
  "sin vigencia" → cómo se renueva.

### 1.6 Carta egresado

- Solo visible si el titular es EGRESADO con `carrera_finalizada` y CUM ≥ 7
  y solvente. Con el titular Campus de ESTUDIANTE no aplica — mencionar que la
  vista existe para egresados y mostrarla con `EG24070` desde staff (§2.5).

---

## 2. Rol ENCARGADO — cuenta Campus vinculada

> Sin titular propio: usa **Titulares** para elegir a quién gestionar.
> Todas las acciones quedan en bitácora con su `sub`.

### 2.1 Titulares (buscar + elegibilidad)

- Buscar `ST24080` → ficha del titular.
- **Elegibilidad**: consulta en línea solvencia (Colecturía) + multas
  (Biblioteca) + completitud de datos → veredicto.
- Buscar `ST24075` → muestra deuda → **no elegible** (bloquea emisión).
- Buscar `IN24076` → titular INACTIVO → operaciones bloqueadas (RN-11).
- Opcional: registrar un titular nuevo o inactivar uno de prueba.

### 2.2 Gestionar foto (cola de confirmación)

- Lista de fotos `CARGADA` pendientes → `ST24079` debe estar ahí.
- **Revisar** → foto en grande + metadatos + atajos (`A` confirmar,
  `Q` eliminar, flechas navegar, `Esc` cerrar).
- Confirmar la foto de `ST24079` → pasa a `CONFIRMADA` → habilita su carné.
- Mostrar en bitácora el evento `FOTO_CONFIRMADA` (admin lo ve en §3).

### 2.3 Generar carné

- Elegir `ST24080` (foto CONFIRMADA, sin carné, solvente) → **elegible**.
- Elegir tipo de trámite (`EMISION`), arancel según tabla (estudiante $0
  primera emisión / $3 renovación; docente-empleado $5), **vista previa
  del carné** antes de emitir → **emitir** → QR firmado HMAC.
- Verificar: `GET /api/v1/carnes/{codigo}/verificacion` → vigente.
- Renovación: `EM24001` tiene carné EMITIDO vigente `EM26001` → emitir
  `RENOVACION` → el viejo queda `SUSTITUIDO` (AJ-10).

### 2.4 Citas (gestión)

- Ver franjas y citas del día; cancelar una `CONFIRMADA` si hace falta
  (libera cupo) — útil si el seed dejó una franja llena.

### 2.5 Emitir carta egresado

- Elegir `EG24070` (EGRESADO, carrera finalizada, CUM **7.0** — límite
  exacto RN-18) → elegible → **vista previa en vivo** de la hoja → emitir
  → número único `CNE-…`.
- `EG24069` (CUM 6.9) → **no elegible** (muestra por qué).
- `EG24072` (sin CUM) → EF-13: CUM ausente es estado válido — mostrar el
  comportamiento.
- La carta guarda **snapshot** de calidad/CUM al emitir — no cambia si los
  datos académicos cambian después.

---

## 3. Rol ADMINISTRADOR — cuenta Campus vinculada

> Todo lo del encargado **más** Entorno y Bitácora.

### 3.1 Entorno

- Muestra `APP_ENV_MODE=INTERNET`, `APP_ENTORNO` (`PRUEBAS`), `NODE_ID`,
  modo de integración y **salud de cada integración** (Redis, Postgres,
  Colecturía, Biblioteca).
- Frase demo: *"Un solo código para internet e intranet — esta pantalla
  es la prueba: todo lo que cambia entre despliegues está en `.env`."*

### 3.2 Bitácora

- Eventos append-only: `SESION_CREADA`, `FOTO_CONFIRMADA`,
  `CARNE_EMITIDO`, `CARTA_EGRESADO_EMITIDA`, consultas de servicio
  (`CONSULTA_*` con `actor_servicio_id`).
- Filtros por evento/entidad/fecha; `request_id` copiable; detalle
  expandible; **exportar CSV** de lo filtrado.
- Mostrar que las acciones de §1–§2 ya generaron eventos en vivo.

---

## 4. Staff sin titular (solo modo STUB)

`staff_test` = cuenta `ENCARGADO` con `titular_id NULL` (CU-04/FA-2a):

- Entra y **no ve vistas de titular** (no tiene expediente propio).
- Sí ve las vistas de staff (Titulares, Gestionar foto, Generar carné,
  Emitir carta) — demuestra que el rol manda, no el titular.
- Útil para mostrar que una cuenta de personal sin expediente puede operar
  el sistema sin romper nada.

> Solo existe en modo STUB (las cuentas OIDC de staff también son "sin
> titular" — mismo comportamiento, pero por OIDC).

---

## 5. APIs de servicio (otros equipos)

Demuestran que el sistema expone APIs consumibles por otros sistemas
(requisito del proyecto — INT-01/02/03):

```sh
SVC=$(grep '^colecturia_test=' database/secrets/service_credentials.local.txt | cut -d= -f2)

# Cuota mensual de un estudiante (Colecturía consume esto) — URL oficial
curl -s https://registro.campus.dpdns.org:8443/api/v1/estudiantes/ST24001/cuota-mensual \
  -H "Authorization: Bearer $SVC"

# Solvencia / multas / datos académicos / vigencia de carné
curl -s https://registro.campus.dpdns.org:8443/api/v1/estudiantes/ST24075/solvencia -H "Authorization: Bearer $SVC"
curl -s https://registro.campus.dpdns.org:8443/api/v1/estudiantes/ST24077/multas   -H "Authorization: Bearer $SVC"
```

- Credenciales `svc_<nombre>_<sufijo>` en
  `database/secrets/service_credentials.local.txt` (gitignored, las genera
  el seed).
- `servicio_revocado_test` → `401` (credencial inactiva).
- Sin Bearer o con Bearer malo → `401/403`.

---

## 6. Balanceo y resiliencia (comandos)

```sh
# Rotación de nodos (URL oficial — sin -k)
for i in 1 2 3 4 5 6; do curl -s https://registro.campus.dpdns.org:8443/api/v1/info; echo; done

# Tumbar un nodo en vivo
cd deploy && docker compose stop app2
curl -s https://registro.campus.dpdns.org:8443/api/v1/info   # sigue app1/app3
docker compose start app2
```

---

## 7. PWA

- En el teléfono con VPN: abrir la URL → "Agregar a pantalla de inicio" →
  ícono "Carné UES" → abre a pantalla completa.
- Modo avión → la app abre con datos cacheados (lecturas NetworkFirst);
  las escrituras avisan que requieren conexión.
