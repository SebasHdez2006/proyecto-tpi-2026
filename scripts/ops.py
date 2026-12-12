#!/usr/bin/env python3
"""ops — un solo comando para operar el sistema TPI115.

    python scripts/ops.py <comando> [opciones]        (solo stdlib, Python 3.10+)

Ciclo de vida   init · up · down · restart · ps · logs · health · watchdog
Datos           migrate · seed · backup · restore · backups
Herramientas    monitor
Pruebas         test · build · vitest · contraste · api · unit · smoke · ui · st
Integración     readiness · integracion {check|ensayo|ofrecidas|consumidas}

Toda la lógica vive en scripts/opslib/ y la comparten este CLI, la GUI
(launcher/app.py) y el CI. Detalle: docs/procedimientos/20-automatizacion-operativa.md
"""
import argparse
import sys
from pathlib import Path

# opslib está en el mismo directorio que este script (no es paquete instalado).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from opslib import backup, core, integracion, monitor, pruebas, readiness, stack, st  # noqa: E402


def log(msg):
    """Imprime un mensaje tolerante a consolas Windows sin UTF-8."""
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:       # consola Windows sin UTF-8
        print(msg.encode("ascii", "replace").decode(), flush=True)


def main(argv=None):
    """Parsea argumentos y despacha al módulo opslib correspondiente."""
    p = argparse.ArgumentParser(prog="ops", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True, metavar="comando")

    # ---------- Ciclo de vida ----------
    a = sub.add_parser("init", help="crea los .env desde plantillas (no pisa los existentes)")
    a.add_argument("--plantilla", choices=["intranet", "internet", "example"], default="intranet")

    a = sub.add_parser("up", help="levanta el stack (recuerda los overrides para los demás comandos)")
    a.add_argument("--modo", choices=["base", "intranet", "internet"])
    a.add_argument("--build", action="store_true", help="reconstruye imágenes")
    a.add_argument("--dev", action=argparse.BooleanOptionalAction, default=None,
                   help="publica postgres/redis/app1 en 127.0.0.1 (smoke, DBeaver)")
    a.add_argument("--idp", action=argparse.BooleanOptionalAction, default=None,
                   help="Keycloak local (solo intranet)")
    a.add_argument("--mock", action=argparse.BooleanOptionalAction, default=None,
                   help="mock de los sistemas de otros grupos")
    a.add_argument("--sin-readiness", action="store_true",
                   help="no bloquear si la configuración REAL está incompleta")

    sub.add_parser("down", help="detiene el stack (conserva los datos)")
    a = sub.add_parser("restart", help="reinicia servicios (por defecto app1 app2 app3)")
    a.add_argument("servicios", nargs="*")
    sub.add_parser("ps", help="estado de los contenedores")
    a = sub.add_parser("logs", help="últimas líneas de log")
    a.add_argument("servicio", nargs="?")
    a.add_argument("-n", "--tail", type=int, default=100)
    a.add_argument("-f", "--follow", action="store_true")
    a = sub.add_parser("health", help="contenedores + /health + rotación de nodos")
    a.add_argument("--espera", type=int, default=1, metavar="N", help="reintentos de /health cada 5 s")
    a = sub.add_parser("watchdog", help="vigila /health y recupera el stack si cae")
    a.add_argument("--intervalo", type=int, default=60)
    a.add_argument("--una-vez", action="store_true", help="una comprobación y salir (tarea programada)")

    # ---------- Datos ----------
    sub.add_parser("migrate", help="crea app_user si falta y aplica alembic upgrade head")
    a = sub.add_parser("seed", help="re-siembra datos de prueba (DESTRUCTIVO)")
    a.add_argument("--si", action="store_true", help="confirmar el borrado de datos")

    a = sub.add_parser("backup", help="pg_dump + config/secretos/certs a backups/<fecha>/, con rotación")
    a.add_argument("--conservar", type=int, default=14, metavar="N", help="respaldos a conservar (0 = no rotar)")
    a.add_argument("--destino", help="carpeta base (por defecto backups/ o $TPI_BACKUP_DIR)")
    a.add_argument("--solo-bd", action="store_true")
    a = sub.add_parser("restore", help="restaura la BD desde un respaldo (DESTRUCTIVO)")
    a.add_argument("dump", nargs="?", help="carpeta, archivo .dump o 'ultimo' (por defecto)")
    a.add_argument("--destino")
    a.add_argument("--config", action="store_true", help="restaurar también .env, secretos y certs")
    a.add_argument("--si", action="store_true", help="confirmar el reemplazo de datos")
    a = sub.add_parser("backups", help="lista los respaldos")
    a.add_argument("--destino")

    # ---------- Herramientas ----------
    a = sub.add_parser("monitor", help="levanta el panel monitor/ en http://localhost:8090")
    a.add_argument("--sin-navegador", action="store_true",
                   help="no abrir el navegador automáticamente")

    # ---------- Pruebas ----------
    a = sub.add_parser("test", help="cadena completa: build, vitest, contraste, api, unit, smoke")
    a.add_argument("--local", action="store_true", help="pytest con el Python del host (CI)")
    a.add_argument("--ui", action="store_true", help="añadir la regresión de UI (Playwright)")
    a.add_argument("--solo", nargs="+", choices=list(pruebas.PASOS), metavar="PASO")
    for nombre, ayuda in [("build", "npm run build"), ("vitest", "tests unitarios del frontend"),
                          ("contraste", "pares WCAG de tokens.css"), ("smoke", "smoke E2E de la API")]:
        sub.add_parser(nombre, help=ayuda)
    for nombre, ayuda in [("api", "pytest tests/api"), ("unit", "pytest tests/unit")]:
        a = sub.add_parser(nombre, help=ayuda)
        a.add_argument("--local", action="store_true")
    a = sub.add_parser("ui", help="regresión de UI con Playwright local")
    a.add_argument("suites", nargs="*")
    a = sub.add_parser("st", help="suites ST-01..ST-10 a nivel API (restauran la semilla por dataset)")
    a.add_argument("--suite", help="una sola suite, p. ej. ST-06 (por defecto todas)")
    a.add_argument("--si", action="store_true",
                   help="re-siembra antes de correr (DESTRUCTIVO: TRUNCURA los datos)")

    # ---------- Integración ----------
    a = sub.add_parser("readiness", help="¿está completa la configuración para INTEGRACION_MODO=REAL?")
    a.add_argument("--real", action="store_true", help="evaluar como REAL aunque el .env esté en STUB")
    a.add_argument("--red", action="store_true", help="probar además conexión TCP a cada URL")
    a.add_argument("--env", help="archivo .env a evaluar (por defecto deploy/env/.env)")
    a = sub.add_parser("integracion", help="conformidad de contrato con los otros grupos")
    a.add_argument("accion", choices=["check", "ensayo", "ofrecidas", "consumidas"], nargs="?", default="check")
    a.add_argument("--escrituras", action="store_true",
                   help="incluir INT-06 (crea e inactiva una cuenta de prueba en Identidad)")
    a.add_argument("--activas", action="store_true",
                   help="comprobar solo las integraciones activas en deploy/env/.env")
    a.add_argument("--identificador", default="ST24001",
                   help="identificador de prueba para INT-01/INT-02 (por defecto: ST24001)")

    o = p.parse_args(argv)
    c = o.cmd
    if c == "init":
        stack.init(o.plantilla, log)
        return 0
    if c == "up":
        # Bloqueos previos: .env generados + configuración REAL completa.
        if not core.APP_ENV.exists() or not core.ENV_FILE.exists():
            log("✗ faltan los .env — ejecuta primero: python scripts/ops.py init")
            return 1
        if not readiness.check(log) and not o.sin_readiness:
            log("✗ no se levanta el stack con la integración REAL incompleta "
                "(--sin-readiness para forzar)")
            return 1
        ok = stack.up(o.modo, o.idp, o.dev, o.mock, o.build, log)
        if ok and stack.bd_nueva():
            log("✓ contenedores arriba. La base está vacía: ejecuta `ops migrate` "
                "(y `ops seed --si` para datos de prueba); después `ops health`")
        elif ok:
            ok = stack.health(log, retries=24)
    elif c == "down":
        ok = stack.down(log)
    elif c == "restart":
        ok = stack.restart(o.servicios, log)
    elif c == "ps":
        ok = stack.ps(log)
    elif c == "logs":
        ok = stack.logs(o.servicio, o.tail, o.follow, log)
    elif c == "health":
        ok = stack.health(log, retries=o.espera)
    elif c == "watchdog":
        ok = stack.watchdog(log, o.intervalo, o.una_vez)
    elif c == "migrate":
        ok = stack.migrate(log)
    elif c == "seed":
        # Guarda destructiva: exige --si explícito (borra todos los datos).
        if not o.si:
            log("✗ el seed BORRA los datos actuales (TRUNCATE); repite con --si para confirmar")
            return 1
        ok = stack.seed(log)
    elif c == "backup":
        ok = backup.backup(log, o.conservar, o.destino, o.solo_bd) is not None
    elif c == "restore":
        ok = backup.restore(o.dump, log, o.destino, o.si, o.config)
    elif c == "backups":
        for d in backup.listar(o.destino):
            dump = d / backup.DUMP
            log(f"  {d.name}  {dump.stat().st_size / 1024:8.0f} KiB" if dump.exists() else f"  {d.name}  (sin dump)")
        ok = True
    elif c == "monitor":
        ok = monitor.monitor(log, abrir=not o.sin_navegador)
    elif c == "test":
        ok = pruebas.todo(log, o.solo, o.local, o.ui)
    elif c in ("api", "unit"):
        ok = pruebas.PASOS[c](log=log, local=o.local)
    elif c == "ui":
        ok = pruebas.ui(log, o.suites)
    elif c == "st":
        ok = st.run(log=log, suite=o.suite, reseed=o.si)
    elif c in pruebas.PASOS:
        ok = pruebas.PASOS[c](log=log)
    elif c == "readiness":
        ok = readiness.check(log, "REAL" if o.real else None, o.red, o.env)
    elif c == "integracion":
        if o.accion == "ensayo":
            ok = integracion.ensayo(log)
        else:
            # Bloques de conformidad: check = todo; ofrecidas/consumidas = subconjunto.
            bloques = {"check": ("ofrecidas", "consumidas", "catalogo"), "ofrecidas": ("ofrecidas",),
                       "consumidas": ("consumidas", "catalogo")}[o.accion]
            ok = integracion.check(log, bloques, o.escrituras,
                                   activas=o.activas, identificador=o.identificador)
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
