# Manuales de pruebas por rol

> Índice de las guías de prueba según tu función en el equipo. La referencia
> técnica de las suites (qué cubre cada una y resultados) está en
> [`../tecnico/pruebas.md`](../tecnico/pruebas.md).

| Soy… | Manual | Qué encuentro |
|---|---|---|
| **Dev** | [`devs-pruebas.md`](devs-pruebas.md) | Cómo correr cada suite, patrones para escribir tests nuevos (pytest, E2E, axe, contraste), checklist pre-push |
| **QA** | [`qa-ejecucion.md`](qa-ejecucion.md) | Plan de ejecución por fases, entornos, criterios de aceptación, plantilla de reporte de bugs, matriz vista×rol |
| **Tester** | [`testers-casos.md`](testers-casos.md) | Casos de prueba manuales paso a paso por vista y rol, con resultado esperado y formato de reporte |

## Mapa rápido de las suites

| Suite | Herramienta | Quién la corre típicamente |
|---|---|---|
| `tests/unit/` (ST-11..17) | pytest + Postgres | Dev / CI |
| `tests/e2e/smoke_e2e.sh` | bash + curl | Dev / QA |
| `tests/load/` (k6) | k6 | QA / Dev (rendimiento) |
| `tests/ui/contraste.mjs` | node | Dev (WCAG) |
| `tests/ui/*.func.js` | Playwright (MCP) | Dev / QA (E2E + axe) |
| Casos manuales | humano | Tester / QA |
| Prueba inter-grupos VPN | humano + curl | QA (ventana de defensa) |
