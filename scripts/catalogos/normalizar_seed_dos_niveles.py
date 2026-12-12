"""Normaliza datos sintéticos al catálogo UES de dos niveles.

Por seguridad el script solo inspecciona por defecto. ``--apply`` requiere
además ``--confirmar-reasignacion`` y está limitado a PRUEBAS/DESARROLLO;
convierte los titulares existentes a:

* ESTUDIANTE: facultad seleccionada + carrera válida, sin escuela.
* DOCENTE/EMPLEADO: facultad seleccionada, sin escuela ni carrera.

Esto es únicamente para una BD sintética descartable: asigna una sola pareja
canónica a todos los estudiantes y una sola facultad al personal. No usar
contra PRODUCCION ni como reemplazo de una migración de datos real.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CATALOGO = ROOT / "docs" / "anexos" / "catalogo_ues.json"


def _url_driver(url: str) -> str:
    """psycopg no reconoce el dialecto SQLAlchemy ``+psycopg``."""
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def _catalogo_valido(facultad: str, carrera: str) -> bool:
    data = json.loads(CATALOGO.read_text(encoding="utf-8"))
    facultades = {str(row["codigo"]).upper() for row in data["facultades"]}
    carreras = {
        (str(row["facultad_codigo"]).upper(), str(row["codigo"]).upper())
        for row in data["carreras"]
    }
    return facultad.upper() in facultades and (facultad.upper(), carrera.upper()) in carreras


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--facultad", default="FIA", help="facultad válida del catálogo UES")
    parser.add_argument("--carrera", default="I00515", help="carrera válida bajo la facultad")
    parser.add_argument("--apply", action="store_true", help="aplica la normalización")
    parser.add_argument(
        "--confirmar-reasignacion",
        action="store_true",
        help="confirma que todos los titulares sintéticos pueden reasignarse a una pareja",
    )
    parser.add_argument("--database-url", help="URL; por defecto SEED/ADMIN/DATABASE_URL")
    return parser.parse_args()


def main() -> int:
    args = _argumentos()
    facultad = args.facultad.strip().upper()
    carrera = args.carrera.strip().upper()
    if not _catalogo_valido(facultad, carrera):
        raise SystemExit(f"ABORTADO: no existe la pareja facultad/carrera {facultad}/{carrera} en el catálogo")

    entorno = os.environ.get("APP_ENTORNO", "").upper()
    if args.apply and entorno not in {"PRUEBAS", "DESARROLLO"}:
        raise SystemExit(
            f"ABORTADO: APP_ENTORNO='{entorno}'. --apply solo permite PRUEBAS o DESARROLLO."
        )
    if args.apply and not args.confirmar_reasignacion:
        raise SystemExit(
            "ABORTADO: --apply reasigna todos los titulares; repita con "
            "--confirmar-reasignacion solo para una BD sintética descartable."
        )

    url = args.database_url or os.environ.get("SEED_DATABASE_URL") \
        or os.environ.get("ADMIN_DATABASE_URL") or os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("ABORTADO: defina SEED_DATABASE_URL, ADMIN_DATABASE_URL o DATABASE_URL")

    try:
        import psycopg
    except ImportError as exc:
        raise SystemExit("ABORTADO: psycopg no está instalado en este entorno") from exc

    query = """
        SELECT id, identificador, tipo, facultad_codigo, escuela_codigo, carrera_codigo
        FROM titulares
        ORDER BY id
    """
    with psycopg.connect(_url_driver(url)) as con, con.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        estudiantes = sum(row[2] == "ESTUDIANTE" for row in rows)
        personal = sum(row[2] in {"DOCENTE", "EMPLEADO"} for row in rows)
        con_escuela = sum(row[4] is not None for row in rows)
        con_carrera_personal = sum(row[2] in {"DOCENTE", "EMPLEADO"} and row[5] is not None for row in rows)

        print(f"Titulares inspeccionados: {len(rows)}")
        print(f"  estudiantes: {estudiantes} → {facultad}/{carrera}")
        print(f"  docentes/empleados: {personal} → {facultad}/(sin carrera)")
        print(f"  con escuela histórica: {con_escuela}")
        print(f"  personal con carrera histórica: {con_carrera_personal}")
        if rows:
            muestra = rows[0]
            print(f"  muestra: {muestra[1]} ({muestra[2]})")

        if not args.apply:
            print(
                "DRY-RUN: no se modificó la base de datos. Use --apply "
                "--confirmar-reasignacion solo en una BD sintética descartable."
            )
            return 0

        cur.execute(
            """
            UPDATE titulares
               SET facultad_codigo = %s,
                   escuela_codigo = NULL,
                   carrera_codigo = CASE WHEN tipo = 'ESTUDIANTE' THEN %s ELSE NULL END
            """,
            (facultad, carrera),
        )
        print(f"Filas normalizadas: {cur.rowcount}")
        con.commit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
