"""Sonda que corre DENTRO de un contenedor app: ejerce el cliente real
(`app.services.externals`) contra las URLs configuradas y valida la forma de
las respuestas (manual de integración §3). Imprime una línea JSON por prueba.
No importar desde el host: lo envía `opslib.integracion` por stdin."""
import asyncio
import json
import os
import sys

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.services import externals

# Solo con --escrituras: INT-06 crea/inactiva una cuenta REAL en Identidad.
ESCRITURAS = os.environ.get("SONDA_ESCRITURAS") == "1"
# Identificador de prueba para INT-01/INT-02 (debe existir en el catálogo stub/real).
IDENT = os.environ.get("SONDA_IDENTIFICADOR", "ST24001")
ACTIVAS = {s.strip().upper() for s in os.environ.get("SONDA_ACTIVAS", "").split(",") if s.strip()}
ROLES_COLECTURIA = frozenset({"ESTUDIANTE", "DOCENTE", "EMPLEADO"})


def activa(servicio):
    """Indica si la sonda debe ejercer una integración seleccionada."""
    return settings.integracion_modo.upper() == "REAL" or servicio in ACTIVAS


def emitir(ident, nombre, ok, detalle=""):
    """Imprime una línea JSON de resultado (la lee integracion.check)."""
    print(json.dumps({"id": ident, "nombre": nombre, "ok": ok, "detalle": str(detalle)[:300]}), flush=True)


def _err(e):
    """Resume una excepción a texto corto para el detalle del resultado."""
    if isinstance(e, HTTPException):
        d = e.detail if isinstance(e.detail, dict) else {"detail": e.detail}
        return f"HTTP {e.status_code} {d.get('error', {}).get('code', '') if isinstance(d.get('error'), dict) else ''} {d}"
    return f"{type(e).__name__}: {e}"


def _es_num(v):
    """True si v es número (excluye bool, que es subclase de int en Python)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _lista_montos(data, clave):
    """Valida la forma {solvente: bool, <clave>: [{concepto: str, monto: num}]}"""
    filas = data.get(clave)
    if not isinstance(data.get("solvente"), bool):
        return "falta `solvente` (bool)"
    if not isinstance(filas, list):
        return f"falta `{clave}` (lista)"
    for f in filas:
        if not isinstance(f, dict) or not isinstance(f.get("concepto"), str) or not _es_num(f.get("monto")):
            return f"`{clave}[]` debe ser {{concepto: str, monto: número}}: {f}"
    return ""


def _items(data):
    """Valida la forma {"items": [{codigo, ...}]} de los catálogos."""
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return 'la respuesta debe ser {"items": [...]}'
    for it in items:
        if not isinstance(it, dict) or not it.get("codigo"):
            return f"cada item necesita `codigo`: {it}"
    return ""


def rol_para_sonda(identificador):
    """Resuelve el rol real del identificador antes de consultar Colecturía.

    La sonda corre dentro de ``app1``, por lo que puede consultar la tabla
    local de titulares sin modificarla. Esto evita enviar siempre
    ``ESTUDIANTE`` cuando el identificador corresponde a un docente o
    empleado. ``SONDA_ROL`` queda como escape explícito para probar un
    identificador que exista únicamente en el sistema externo.
    """
    forzado = os.environ.get("SONDA_ROL", "").strip().upper()
    if forzado in ROLES_COLECTURIA:
        return forzado
    try:
        from app.db.session import SessionLocal
        from app.models.domain import Titular

        with SessionLocal() as db:
            fila = (db.query(Titular.tipo)
                    .filter(Titular.identificador == identificador)
                    .first())
        if fila and fila[0] in ROLES_COLECTURIA:
            return fila[0]
    except Exception:  # noqa: BLE001 — la sonda conserva compatibilidad sin BD
        pass
    # Compatibilidad histórica: los IDs sintéticos de la sonda son estudiantes
    # salvo que se indique SONDA_ROL o exista el titular en la BD local.
    return "ESTUDIANTE"


async def probar(ident, nombre, coro, validar):
    """Ejecuta una llamada del cliente externals y valida la forma de la
    respuesta. Imprime el resultado; devuelve los datos o None."""
    try:
        data = await coro
    except Exception as e:  # noqa: BLE001
        emitir(ident, nombre, False, _err(e))
        return None
    problema = validar(data)
    emitir(ident, nombre, not problema, problema or json.dumps(data, ensure_ascii=False)[:160])
    return data


async def token_invalido(ident, nombre, url, params=None):
    """Con un token inválido la API del grupo debe rechazar (401/403)."""
    try:
        async with httpx.AsyncClient(timeout=settings.integracion_timeout_ms / 1000, verify=False) as cli:
            r = await cli.get(url, params=params or {}, headers={"Authorization": "Bearer token-invalido-tpi115"})
        emitir(ident, nombre, r.status_code in (401, 403),
               f"HTTP {r.status_code} (esperado 401/403: la API no debe ser pública)")
    except httpx.HTTPError as e:
        emitir(ident, nombre, False, f"sin respuesta: {e}")


async def main():
    """Ejecuta la batería de pruebas de conformidad contra los sistemas
    externos configurados (solo tiene sentido con INTEGRACION_MODO=REAL)."""
    if settings.integracion_modo != "REAL" and not ACTIVAS:
        emitir("MODO", "sin integraciones activas en la sonda", None, settings.integracion_modo)
        return
    # INT-07 catálogos
    fac = None
    codigos = {"facultades": [], "carreras": {}}
    if activa("CATALOGOS"):
        fac = await probar("INT-07", "GET /facultades", externals.catalogos(), _items)
        if fac and fac.get("items"):
            codigos["facultades"] = [str(i["codigo"]).upper() for i in fac["items"]]
            primera = fac["items"][0]["codigo"]
            await probar("INT-07", f"GET /escuelas?facultad={primera}", externals.catalogos(facultad=primera), _items)
            for f in codigos["facultades"]:
                try:
                    d = await externals.catalogos(facultad=f, carreras=True)
                    codigos["carreras"][f] = [str(i.get("codigo", "")).upper() for i in d.get("items", [])]
                except Exception as e:  # noqa: BLE001
                    emitir("INT-07", f"GET /carreras?facultad={f}", False, _err(e))
            total = sum(len(v) for v in codigos["carreras"].values())
            emitir("INT-07", "GET /carreras?facultad=… (todas las facultades)", total > 0,
                   f"{total} carreras en {len(codigos['facultades'])} facultades")
        if settings.catalogos_api_url:
            await token_invalido("INT-07", "token inválido → 401/403",
                                 settings.catalogos_api_url.rstrip("/") + "/facultades")
    else:
        emitir("INT-07", "integración no activa", None, "CATALOGOS está en STUB")
    print(json.dumps({"catalogo": codigos}), flush=True)

    # INT-01 / INT-02
    if activa("COLECTURIA"):
        rol = rol_para_sonda(IDENT)
        await probar("INT-01", f"GET /solvencia ({IDENT}, {rol}, EMISION)",
                     externals.solvencia_colecturia(IDENT, rol, "EMISION"),
                     lambda d: _lista_montos(d, "rubros"))
        await probar("INT-01", f"GET /solvencia ({IDENT}, {rol}, RENOVACION)",
                     externals.solvencia_colecturia(IDENT, rol, "RENOVACION"),
                     lambda d: _lista_montos(d, "rubros"))
        if settings.colecturia_api_url:
            await token_invalido("INT-01", "token inválido → 401/403",
                                 settings.colecturia_api_url + "/solvencia",
                                 {"identificador": IDENT, "rol": rol, "tipo_tramite": "EMISION"})
    else:
        emitir("INT-01", "integración no activa", None, "COLECTURIA está en STUB")
    if activa("BIBLIOTECA"):
        await probar("INT-02", f"GET /multas ({IDENT})", externals.multas_biblioteca(IDENT),
                     lambda d: _lista_montos(d, "multas"))
        if settings.biblioteca_api_url:
            await token_invalido("INT-02", "token inválido → 401/403",
                                 settings.biblioteca_api_url + "/multas", {"identificador": IDENT})
    else:
        emitir("INT-02", "integración no activa", None, "BIBLIOTECA está en STUB")

    # INT-06 (escribe en el sistema de identidad: solo con --escrituras)
    if not activa("IDENTIDAD"):
        emitir("INT-06", "alta/baja de cuenta", None, "IDENTIDAD está en STUB")
        return
    if not ESCRITURAS:
        emitir("INT-06", "alta/baja de cuenta", None, "omitida: crea una cuenta real; usar --escrituras")
        return
    ident = os.environ.get("SONDA_CUENTA", "TPI115CHK01")
    args = (ident, "Prueba Integración TPI115", "prueba.integracion@ues.edu.sv", "ESTUDIANTE")
    try:
        sub = await externals.crear_cuenta_identidad(*args)
        emitir("INT-06", f"POST /cuentas ({ident})", bool(sub), f"sub={sub}")
    except Exception as e:  # noqa: BLE001
        emitir("INT-06", f"POST /cuentas ({ident})", False, _err(e))
        return
    try:
        sub2 = await externals.crear_cuenta_identidad(*args)
        emitir("INT-06", "alta repetida es idempotente (mismo sub)", sub2 == sub, f"{sub} vs {sub2}")
    except Exception as e:  # noqa: BLE001
        emitir("INT-06", "alta repetida es idempotente (mismo sub)", False, _err(e))
    try:
        await externals.inactivar_cuenta_identidad(sub)
        emitir("INT-06", "POST /cuentas/{sub}/inactivacion", True, "")
    except Exception as e:  # noqa: BLE001
        emitir("INT-06", "POST /cuentas/{sub}/inactivacion", False, _err(e))


asyncio.run(main())
sys.exit(0)
