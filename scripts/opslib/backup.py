"""Respaldo y restauración (automatiza el proc. 09).

Cada respaldo es una carpeta `backups/AAAA-MM-DD_HHMMSS/` con:
  tpi115.dump      pg_dump -F c (formato custom, restaurable con pg_restore)
  config/          deploy/.env, deploy/env/.env, database/secrets/, deploy/certs/
  MANIFIESTO.json  fecha, commit, tamaños y sha256 del dump
La carpeta contiene SECRETOS: está en .gitignore y no debe salir del equipo
sin cifrar.
"""
import hashlib
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from . import core, stack
from .core import APP_ENV, DEPLOY, ENV_FILE, ROOT, SECRETS_DB

BACKUPS = ROOT / "backups"
PATRON = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
DUMP = "tpi115.dump"
# Qué se copia a config/ dentro del respaldo (rutas relativas al repo).
CONFIG = [(ENV_FILE, "deploy/.env"), (APP_ENV, "deploy/env/.env"),
          (SECRETS_DB, "database/secrets"), (DEPLOY / "certs", "deploy/certs")]


def destino_base(destino=None):
    """Carpeta base de respaldos: argumento > $TPI_BACKUP_DIR > ./backups."""
    return Path(destino or os.environ.get("TPI_BACKUP_DIR") or BACKUPS)


def listar(destino=None):
    """Carpetas de respaldo válidas (patrón de fecha), ordenadas."""
    base = destino_base(destino)
    if not base.is_dir():
        return []
    return sorted(d for d in base.iterdir() if d.is_dir() and PATRON.match(d.name))


def _sha256(path):
    """sha256 de un archivo en bloques de 1 MiB (no carga todo en memoria)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def rotar(conservar, destino=None, log=print):
    """Borra los respaldos más antiguos dejando los `conservar` más recientes.
    Solo toca carpetas con el patrón de fecha generado por este módulo."""
    if conservar < 1:
        return []
    sobrantes = listar(destino)[:-conservar]
    for d in sobrantes:
        shutil.rmtree(d, ignore_errors=True)
        log(f"- rotación: eliminado {d.name}")
    return sobrantes


def backup(log=print, conservar=14, destino=None, solo_bd=False):
    """Crea un respaldo y rota. Devuelve la carpeta creada o None."""
    if not stack.docker_listo(log):
        return None
    user, _, db = stack._pg()
    base = destino_base(destino)
    carpeta = base / datetime.now().strftime("%Y-%m-%d_%H%M%S")
    tmp = base / (carpeta.name + ".parcial")
    tmp.mkdir(parents=True, exist_ok=True)
    os.chmod(tmp, 0o700)              # contiene datos personales y secretos
    dump = tmp / DUMP
    log(f"pg_dump -F c {db} → {carpeta.relative_to(base.parent) if base.parent in carpeta.parents else carpeta}")
    with open(dump, "wb") as f:
        import subprocess
        try:
            r = subprocess.run(core.compose() + ["exec", "-T", "postgres", "pg_dump", "-U", user,
                               "-d", db, "-F", "c"], cwd=DEPLOY, stdout=f,
                               stderr=subprocess.PIPE, timeout=3600,
                               **core.sin_ventana())
            rc, err = r.returncode, r.stderr.decode("utf-8", "replace")
        except (OSError, subprocess.TimeoutExpired) as e:
            rc, err = 1, str(e)
    # Un dump custom válido empieza por la firma PGDMP.
    valido = rc == 0 and dump.stat().st_size > 0 and dump.read_bytes()[:5] == b"PGDMP"
    if not valido:
        log(f"✗ pg_dump falló: {err.strip()[-300:] or 'dump vacío o inválido'}")
        shutil.rmtree(tmp, ignore_errors=True)
        return None
    copiados, omitidos = [], []
    if not solo_bd:
        for origen, rel in CONFIG:
            if not origen.exists():
                continue
            dst = tmp / "config" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                if origen.is_dir():
                    shutil.copytree(origen, dst, dirs_exist_ok=True)
                else:
                    shutil.copy2(origen, dst)
            except (shutil.Error, OSError) as e:
                # P. ej. server.key autofirmada creada por el contenedor (de root en Linux).
                detalle = "; ".join(str(x[0]) for x in e.args[0]) if isinstance(e, shutil.Error) else str(e)
                log(f"  ! {rel}: no se pudo copiar completo ({detalle})")
                omitidos.append(rel)
            copiados.append(rel)
    manifiesto = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "commit": core.git_commit(),
        "base_de_datos": db,
        "dump": DUMP,
        "dump_bytes": dump.stat().st_size,
        "dump_sha256": _sha256(dump),
        "config": copiados,
        "config_incompleta": omitidos,
    }
    tmp.rename(carpeta)          # atómico: nunca queda un respaldo a medias con nombre válido
    log(f"✓ respaldo {carpeta.name}: dump {manifiesto['dump_bytes'] / 1024:.0f} KiB"
        + (f" + {', '.join(copiados)}" if copiados else ""))
    rotar(conservar, destino, log)
    return carpeta


def resolver(ref=None, destino=None):
    """Ruta del dump a partir de: None/'ultimo', nombre de carpeta, carpeta o archivo."""
    if not ref or ref in ("ultimo", "último", "latest"):
        todos = listar(destino)
        return todos[-1] / DUMP if todos else None
    p = Path(ref)
    if not p.exists():
        p = destino_base(destino) / ref
    if p.is_dir():
        p = p / DUMP
    return p if p.is_file() else None


def verificar(dump, log=print):
    """Comprueba firma PGDMP y sha256 contra el manifiesto (si existe)."""
    if dump.read_bytes()[:5] != b"PGDMP":
        log(f"✗ {dump} no es un dump de pg_dump -F c")
        return False
    man = dump.parent / "MANIFIESTO.json"
    if man.exists():
        try:
            esperado = json.loads(man.read_text(encoding="utf-8")).get("dump_sha256")
        except ValueError:
            esperado = None
        if esperado and esperado != _sha256(dump):
            log("✗ el sha256 del dump no coincide con el manifiesto (archivo corrupto)")
            return False
    return True


def restore(ref=None, log=print, destino=None, confirmar=False, config=False):
    """Restaura la BD desde un dump (DESTRUCTIVO: reemplaza los datos actuales).

    Antes de tocar nada crea un respaldo de seguridad. Con `config=True`
    restaura además .env, secretos y certificados del mismo respaldo."""
    dump = resolver(ref, destino)
    if not dump:
        log(f"✗ no se encontró el respaldo {ref or '(último)'} en {destino_base(destino)}")
        return False
    if not verificar(dump, log):
        return False
    if not confirmar:
        log(f"✗ restore reemplaza TODOS los datos por los de {dump.parent.name}; "
            "repite con --si para confirmar")
        return False
    if not stack.docker_listo(log):
        return False
    user, _, db = stack._pg()
    c = core.compose()
    core.run(c + ["stop", *core.APPS], cwd=DEPLOY, log=log)   # sin escrituras desde aquí
    log("Respaldo de seguridad previo a la restauración…")
    if backup(log=log, conservar=0, destino=destino, solo_bd=True) is None:
        log("✗ no se pudo crear el respaldo de seguridad — restauración cancelada")
        core.run(c + ["up", "-d", *core.APPS], cwd=DEPLOY, log=log)
        return False
    try:
        rc, _, err = core.capture(
            c + ["exec", "-T", "postgres", "pg_restore", "-U", user, "-d", db, "--clean",
                 "--if-exists", "--no-owner", "--single-transaction", "--exit-on-error"],
            cwd=DEPLOY, timeout=3600, input_bytes=dump.read_bytes())
        if rc != 0:
            log(f"✗ pg_restore falló (la BD quedó como estaba: transacción única): {err.strip()[-400:]}")
            return False
        if config:
            base = dump.parent / "config"
            for origen, rel in CONFIG:
                src = base / rel
                if not src.exists():
                    continue
                if src.is_dir():
                    shutil.copytree(src, origen, dirs_exist_ok=True)
                else:
                    origen.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, origen)
                log(f"+ restaurado {rel}")
    finally:
        # con --config pueden cambiar puertos/certs: se recrea todo el stack
        core.run(c + ["up", "-d"] + ([] if config else list(core.APPS)), cwd=DEPLOY, log=log)
    log(f"✓ base restaurada desde {dump.parent.name}")
    return stack.health(log, retries=24)
