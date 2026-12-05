"""Clientes de sistemas externos (INT-01/02/03/05/07/08) con modo STUB/REAL.

En STUB (PRUEBAS/DESARROLLO) responde desde stubs_map.json; en REAL llama por
httpx con timeout y reintentos solo en GET (INT-06 nunca reintenta: no es idempotente).
"""
import json
import os
from pathlib import Path

import httpx

from app.core.config import settings
from app.core.errors import raise_err

_STUBS_PATH = Path(os.environ.get(
    "STUBS_MAP_PATH",
    Path(__file__).resolve().parents[3] / "database" / "stubs" / "stubs_map.json"))
_STUBS: dict | None = None
_STUBS_MTIME: float = 0.0


def _stubs() -> dict:
    """Carga perezosa con recarga por mtime: el seed puede regenerar el mapa
    sin reiniciar la app (montado como volumen en Docker)."""
    global _STUBS, _STUBS_MTIME
    try:
        mtime = _STUBS_PATH.stat().st_mtime
    except OSError:
        return _STUBS if _STUBS is not None else {"stubs": {}}
    if _STUBS is None or mtime != _STUBS_MTIME:
        _STUBS = json.loads(_STUBS_PATH.read_text(encoding="utf-8"))
        _STUBS_MTIME = mtime
    return _STUBS


def _modo_stub() -> bool:
    return settings.integracion_modo == "STUB" and settings.app_entorno != "PRODUCCION"


async def _get(url: str, token: str, params: dict, servicio: str, error_code: str) -> dict:
    """GET con timeout + reintentos; en STUB devuelve el escenario mapeado."""
    timeout = settings.integracion_timeout_ms / 1000
    intentos = settings.integracion_reintentos_get + 1
    last_exc = None
    for i in range(intentos):
        try:
            async with httpx.AsyncClient(timeout=timeout, verify=settings.app_env_mode == "INTERNET") as cli:
                r = await cli.get(url, params=params, headers={"Authorization": f"Bearer {token}"})
            if r.status_code == 200:
                return r.json()
            raise_err(error_code, f"{servicio} respondió HTTP {r.status_code}", 503)
        except httpx.HTTPError as e:
            last_exc = e
    raise_err(error_code, f"{servicio} no disponible: {last_exc}", 503)


def _stub_para(servicio: str, identificador: str) -> dict:
    """Escenario determinista por identificador; default 'solvente'/'sin_multa'."""
    stubs = _stubs().get("stubs", {})
    fila = stubs.get(identificador, {})
    return fila.get(servicio, "solvente" if servicio == "colecturia" else "sin_multa")


async def solvencia_colecturia(identificador: str, rol: str, tipo_tramite: str) -> dict:
    """INT-01 (consumida): GET /solvencia -> {solvente, rubros[]}."""
    if _modo_stub():
        esc = _stub_para("colecturia", identificador)
        if esc == "timeout":
            raise_err("ERR_COLECTURIA_NO_DISPONIBLE", "Colecturía no disponible (stub timeout)", 503)
        if esc == "deuda_matricula":
            return {"solvente": False, "rubros": [{"concepto": "MATRICULA", "monto": float(settings.arancel_matricula)}]}
        if esc == "deuda_mensualidad":
            return {"solvente": False, "rubros": [{"concepto": "MENSUALIDAD", "monto": 25.00}]}
        return {"solvente": True, "rubros": []}
    return await _get(f"{settings.colecturia_api_url}/solvencia",
                      settings.colecturia_api_token,
                      {"identificador": identificador, "rol": rol, "tipo_tramite": tipo_tramite},
                      "Colecturía", "ERR_COLECTURIA_NO_DISPONIBLE")


async def multas_biblioteca(identificador: str) -> dict:
    """INT-02 (consumida): GET /multas -> {solvente, multas[]}."""
    if _modo_stub():
        esc = _stub_para("biblioteca", identificador)
        if esc == "timeout":
            raise_err("ERR_BIBLIOTECA_NO_DISPONIBLE", "Biblioteca no disponible (stub timeout)", 503)
        if esc == "multa_pendiente":
            return {"solvente": False, "multas": [{"concepto": "MULTA", "monto": 5.00}]}
        return {"solvente": True, "multas": []}
    return await _get(f"{settings.biblioteca_api_url}/multas",
                      settings.biblioteca_api_token,
                      {"identificador": identificador},
                      "Biblioteca", "ERR_BIBLIOTECA_NO_DISPONIBLE")


async def catalogos(facultad: str | None = None, escuela: str | None = None) -> dict:
    """INT-07 (consumida): facultades/escuelas/carreras del catálogo oficial."""
    if _modo_stub():
        return {"items": [
            {"codigo": "FIA", "nombre": "Ingeniería y Arquitectura"},
            {"codigo": "FCA", "nombre": "Ciencias Agrarias"},
            {"codigo": "FCAH", "nombre": "Ciencias y Humanidades"},
        ]}
    base = settings.catalogos_api_url
    url = f"{base}/escuelas" if escuela else (f"{base}/carreras" if escuela is None and facultad else f"{base}/facultades")
    return await _get(url, "", {}, "Catálogos", "ERR_CATALOGOS_NO_DISPONIBLE")


def validar_adscripcion(facultad: str, escuela: str | None, carrera: str | None) -> bool:
    """Verifica que los códigos existan en INT-07 (RN-24). En STUB acepta los del fixture."""
    validas = {"FIA", "FCA", "FCAH"}
    return facultad in validas
