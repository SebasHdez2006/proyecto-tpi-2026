# Manual de pruebas para QA

> Cómo planificar y ejecutar la verificación del sistema: entornos,
> fases de ejecución, criterios de aceptación, plantilla de reporte de
> bugs y matriz de cobertura por rol.

## 1. Entornos de prueba

| Entorno | URL | Qué es | Cuándo usarlo |
|---|---|---|---|
| **Oficial (proxy ecosistema)** | `https://registro.campus.dpdns.org:8443` | Ruta asignada: proxy → nginx → app1/2/3, cert wildcard válido | Pruebas "de usuario real", defensa — modo `INTERNET`+`PRUEBAS` activo |
| **VPN directo** | `https://10.77.2.10:9443` | Fallback: nginx directo, cert autofirmado | Depuración, si el proxy cae |
| **Dev local** | `https://localhost:9443` (equipo servidor) | Stack Docker completo en la misma PC | Día a día, regresión rápida |
| **API cruda** | `http://localhost:8001` (solo `.dev.yml`) | FastAPI sin nginx | Pruebas de contrato/rendimiento |
| **Internet público** | — | Producción pública real | No existe: todo es red `10.77.0.0/16` (proc. 05) |

> En el entorno oficial el login es **OIDC Campus**. Las cuatro cuentas
> activas del grupo 1/3 se validan por `issuer + sub` y rol local; los correos
> y `sub` están en `secrets/identidad-campus-grupo1-3/`. Si el IdP
> cae, el modo STUB sigue disponible con identificadores
> (`estudiante_test`, `admin_test`, `ST24001`…) — claves en
> `secrets/credenciales.md` §4 y `manuales/usuario.md` §1.

## 2. Cuentas por rol

| Cuenta | Rol | Alcance de sus pruebas |
|---|---|---|
| `estudiante_test` | ESTUDIANTE | Solo vistas de titular |
| `docente_test` / `empleado_test` | DOCENTE / EMPLEADO | Igual (varía el tipo de titular) |
| `encargado_test` | ENCARGADO | Titular + las 4 vistas staff |
| `admin_test` | ADMINISTRADOR | Todo + Entorno y Bitácora |
| `ST24001`…`EG24xxx` | titulares seed | Casos con datos variados (inactivos, sin foto, con deuda) |

> Para casos de borde busca en el seed titulares **INACTIVOS**, **sin
> foto**, **sin solvencia** (`database/seed/seed_data_v2.py` / `stubs_map.json`)
> — cubren estados que las cuentas "felices" no muestran.

## 3. Plan de ejecución por fases

### Fase A — Humo (5 min, tras cada deploy)

```sh
curl -s https://registro.campus.dpdns.org:8443/api/v1/health   # {"status":"ok"} — oficial
curl -s https://registro.campus.dpdns.org:8443/api/v1/info     # rota app1/app2/app3
# fallback directo: curl -k https://10.77.2.10:9443/api/v1/health
```

- [ ] Login con `estudiante_test` → Inicio carga
- [ ] Login con `admin_test` → aparece Bitácora/Entorno
- [ ] `manifest.webmanifest` y `sw.js` responden 200 (PWA instalable)

### Fase B — Funcional por rol

Ejecutar los casos de [`testers-casos.md`](testers-casos.md) — cada caso
tiene ID (`EST-01`, `STA-03`, `ADM-02`…) para trazabilidad en el reporte.

### Fase C — No funcional

| Área | Cómo verificar | Criterio |
|---|---|---|
| Contraste WCAG | `node tests/ui/contraste.mjs` | 44 casos |
| axe-core | `tests/ui/axe-*.func.js` (MCP) | 0 violaciones |
| Responsive | viewport 390px — barra inferior + "Más" | `nav-movil.func.js` |
| Offline | DevTools → Network → Offline | Banner "Sin conexión" + datos en caché |
| PWA | "Agregar a pantalla de inicio" en móvil | Instala y abre standalone |
| Impresión | Vista Carné → "Modo mostrar" / Carta → imprimir | Hoja CR80 / formato carta |

### Fase D — Regresión y carga (ventana de pruebas)

- `bash tests/e2e/smoke_e2e.sh` contra `:8001`
- `k6 run tests/load/nodes.js` — balanceo round-robin
- `pnf01_concurrencia.js` — cupo atómico (30 VUs, 0 sobreventas)
- Prueba inter-grupos por VPN (proc. `tecnico/pruebas.md` §5)

Las cuatro fases del plan de ejecución:

```mermaid
flowchart LR
    A["Fase A — Humo (5 min)<br/>tras cada deploy"] --> B["Fase B — Funcional por rol<br/>casos ACC/EST/STA/ADM/TRA"]
    B --> C["Fase C — No funcional<br/>seguridad, PWA, balanceo"]
    C --> D["Fase D — Regresión y carga<br/>k6 + ventana VPN inter-grupos"]
    D -.->|"merge a main"| A
```

## 4. Criterios de aceptación (Definition of Done)

Un cambio se acepta cuando:

- [ ] `npm run build` limpio (frontend) / `pytest tests/unit -v` verde (backend)
- [ ] `contraste.mjs` 44/44 y axe 0 violaciones en las vistas tocadas
- [ ] `e2e-vistas.func.js` recorre las vistas del rol afectado sin errores de página
- [ ] El flujo manual del caso de prueba pasa en `localhost:9443`
- [ ] Si toca API: `smoke_e2e.sh` PASS
- [ ] Sin errores en consola del navegador (`F12` → Console)

## 5. Plantilla de reporte de bug

```markdown
### BUG-XX — <título corto>

- **Severidad**: 🔴 bloqueante / 🟠 mayor / 🟡 menor / ⚪ cosmético
- **Rol/cuenta**: ej. `estudiante_test` (USUARIO)
- **Vista/sección**: ej. Citas → reserva de franja
- **Entorno**: localhost:9443 / 10.77.2.10:9443 / dev :5173
- **Pasos**: 1. … 2. … 3. …
- **Esperado**: …
- **Obtenido**: …
- **request_id** (si el error lo muestra): req_…   ← clave para soporte
- **Evidencia**: captura / consola / `curl` de la respuesta
- **Reproducible**: siempre / a veces / una vez
```

> El `request_id` del aviso de error es **el dato más útil** — permite al
> dev encontrar la petición exacta en logs y bitácora.

## 6. Matriz de cobertura vista × rol

| Vista | USUARIO | DOCENTE/EMPLEADO | ENCARGADO | ADMINISTRADOR |
|---|---|---|---|---|
| Inicio (+solvencia) | ✔ | ✔ | ✔ | ✔ |
| Mi expediente | ✔ | ✔ | ✔ | ✔ |
| Mi foto | ✔ | ✔ | ✔ | ✔ |
| Mi carné | ✔ | ✔ | ✔ | ✔ |
| Citas | ✔ | ✔ | ✔ | ✔ |
| Carta egresado | ✔ (si elegible) | ✔ | ✔ | ✔ |
| Titulares + elegibilidad | — | — | ✔ | ✔ |
| Gestionar foto (+atajos) | — | — | ✔ | ✔ |
| Generar carné (preview) | — | — | ✔ | ✔ |
| Emitir carta (preview) | — | — | ✔ | ✔ |
| Entorno (salud) | — | — | — | ✔ |
| Bitácora (filtros/CSV) | — | — | — | ✔ |
| `/ui` catálogo | ✔ (oculta, `?vista=ui`) | — | — | — |

## 7. Cadencia sugerida

| Cuándo | Alcance |
|---|---|
| Tras cada merge a `main` | Fase A (humo) + casos de la vista tocada |
| Semanal / antes de defensa | Fases A+B completas + C |
| Ventana de pruebas VPN | Fase D (carga + inter-grupos) |
| Pre-release | Todo + regresión completa de `testers-casos.md` |
