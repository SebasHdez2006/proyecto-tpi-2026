"""Clientes de sistemas externos (INT-01/02/03/05/06/07/08) con modo STUB/REAL.

En STUB (PRUEBAS/DESARROLLO) responde desde stubs_map.json / fixtures; en REAL
llama por httpx con timeout y reintentos solo en GET (INT-06 nunca reintenta:
las escrituras no son idempotentes a nivel de transporte). Cada llamada
saliente lleva `X-Request-Id` del request en curso (services/request_ctx.py).
"""
import json
import os
from pathlib import Path
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.core.errors import raise_err
from app.services import request_ctx

_STUBS_PATH = Path(os.environ.get(
    "STUBS_MAP_PATH",
    Path(__file__).resolve().parents[3] / "database" / "stubs" / "stubs_map.json"))
_STUBS: dict | None = None
_STUBS_MTIME: float = 0.0

# Catálogo STUB de adscripciones (INT-07, RN-24): la API guarda CÓDIGOS, nunca
# el catálogo. Los pools replican los valores del seed; en STUB solo se exige
# que la facultad exista (el seed no modela jerarquía real escuela/carrera).
_STUB_FACULTADES = ["FING", "FCA", "FCAH", "FCE", "FCCEE", "FCPP", "FCCS", "FIA"]
_STUB_ESCUELAS = ["EISI", "EIM", "EISW", "EI", "EC", "EN", "ARQ", "IND"]
_STUB_CARRERAS = ["ISC", "IM", "ARQ", "IND", "AL", "PSI", "IMI", "IG"]
_NOMBRES_STUB = {
    "FIA": "Facultad de Ingeniería y Arquitectura",
    "FCA": "Facultad de Ciencias Agrarias",
    "FCAH": "Facultad de Ciencias y Humanidades",
}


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


def _headers(token: str) -> dict:
    """Auth saliente + correlación. Sin token no se envía Authorization
    (un `Bearer ` vacío haría fallar endpoints que no lo esperan)."""
    h = {}
    if token:
        h["Authorization"] = f"Bearer {token}"
    rid = request_ctx.request_id.get()
    if rid:
        h["X-Request-Id"] = rid
    return h


async def _get(url: str, token: str, params: dict, servicio: str, error_code: str) -> dict:
    """GET con timeout + reintentos; en STUB devuelve el escenario mapeado."""
    timeout = settings.integracion_timeout_ms / 1000
    intentos = settings.integracion_reintentos_get + 1
    last_exc = None
    for i in range(intentos):
        try:
            async with httpx.AsyncClient(timeout=timeout, verify=settings.app_env_mode == "INTERNET") as cli:
                r = await cli.get(url, params=params, headers=_headers(token))
            if r.status_code == 200:
                try:
                    return r.json()
                except ValueError:
                    # JSON inválido = igual que sin respuesta (§3.4.1.4)
                    raise_err(error_code, f"{servicio} devolvió una respuesta inválida", 503)
            raise_err(error_code, f"{servicio} respondió HTTP {r.status_code}", 503)
        except httpx.HTTPError as e:
            last_exc = e
    raise_err(error_code, f"{servicio} no disponible: {last_exc}", 503)


async def _post(url: str, token: str, body: dict, servicio: str, error_code: str) -> dict:
    """POST sin reintentos (escrituras no idempotentes a nivel transporte).

    2xx → JSON del cuerpo ({} si 204). 409 con `sub` en el cuerpo se trata
    como «ya existe» y se devuelve (INT-06 es idempotente por clave externa).
    Cualquier otro fallo → error_code con 503.
    """
    timeout = settings.integracion_timeout_ms / 1000
    try:
        async with httpx.AsyncClient(timeout=timeout, verify=settings.app_env_mode == "INTERNET") as cli:
            r = await cli.post(url, json=body, headers=_headers(token))
    except httpx.HTTPError as e:
        raise_err(error_code, f"{servicio} no disponible: {e}", 503)
    if r.status_code in (200, 201):
        try:
            return r.json()
        except ValueError:
            raise_err(error_code, f"{servicio} devolvió una respuesta inválida", 503)
    if r.status_code == 204:
        return {}
    if r.status_code == 409:
        try:
            data = r.json()
        except ValueError:
            data = {}
        if data.get("sub"):
            return data
    raise_err(error_code, f"{servicio} rechazó la operación (HTTP {r.status_code})", 503)


def _stub_para(servicio: str, identificador: str) -> dict:
    """Escenario determinista por identificador; default 'solvente'/'sin_multa'."""
    stubs = _stubs().get("stubs", {})
    fila = stubs.get(identificador, {})
    return fila.get(servicio, "solvente" if servicio == "colecturia" else "sin_multa")


def _items_stub(codigos: list[str]) -> dict:
    return {"items": [{"codigo": c, "nombre": _NOMBRES_STUB.get(c, c)} for c in codigos]}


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
    if not settings.colecturia_api_url:
        raise_err("ERR_COLECTURIA_NO_DISPONIBLE", "COLECTURIA_API_URL no configurada", 503)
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
    if not settings.biblioteca_api_url:
        raise_err("ERR_BIBLIOTECA_NO_DISPONIBLE", "BIBLIOTECA_API_URL no configurada", 503)
    return await _get(f"{settings.biblioteca_api_url}/multas",
                      settings.biblioteca_api_token,
                      {"identificador": identificador},
                      "Biblioteca", "ERR_BIBLIOTECA_NO_DISPONIBLE")


async def catalogos(facultad: str | None = None, escuela: str | None = None,
                    carreras: bool = False) -> dict:
    """INT-07 (consumida): catálogo oficial de adscripciones.

    Sin filtros → GET {base}/facultades; con `facultad` → GET /escuelas?facultad=;
    con `escuela` o `carreras=True` → GET /carreras?escuela=|?facultad= (el
    catálogo oficial UES es de 2 niveles: carreras cuelgan de la facultad).
    Respuesta esperada: {"items": [{"codigo": "...", "nombre": "..."}]}.
    """
    if _modo_stub():
        if escuela or carreras:
            return _items_stub(_STUB_CARRERAS)
        if facultad:
            return _items_stub(_STUB_ESCUELAS)
        return _items_stub(_STUB_FACULTADES)
    if not settings.catalogos_api_url:
        raise_err("ERR_CATALOGOS_NO_DISPONIBLE", "CATALOGOS_API_URL no configurada", 503)
    base = settings.catalogos_api_url.rstrip("/")
    if escuela or carreras:
        params = {"escuela": escuela} if escuela \
            else ({"facultad": facultad} if facultad else {})
        return await _get(f"{base}/carreras", settings.catalogos_api_token,
                          params, "Catálogos", "ERR_CATALOGOS_NO_DISPONIBLE")
    if facultad:
        return await _get(f"{base}/escuelas", settings.catalogos_api_token,
                          {"facultad": facultad}, "Catálogos", "ERR_CATALOGOS_NO_DISPONIBLE")
    return await _get(f"{base}/facultades", settings.catalogos_api_token,
                      {}, "Catálogos", "ERR_CATALOGOS_NO_DISPONIBLE")


async def _codigos_catalogo(nivel: str, facultad: str | None = None,
                           escuela: str | None = None) -> set[str]:
    """Códigos válidos de un nivel del catálogo oficial (INT-07), en mayúsculas.

    Las carreras cuelgan de la escuela si el catálogo es de 3 niveles, o
    directamente de la facultad si es el oficial UES (2 niveles — anexo del
    docente, docs/anexos/catalogo_ues.json). STUB devuelve los pools del seed.
    """
    if _modo_stub():
        pools = {"facultades": _STUB_FACULTADES, "escuelas": _STUB_ESCUELAS,
                 "carreras": _STUB_CARRERAS}
        return {c.upper() for c in pools[nivel]}
    if not settings.catalogos_api_url:
        raise_err("ERR_CATALOGOS_NO_DISPONIBLE", "CATALOGOS_API_URL no configurada", 503)
    base = settings.catalogos_api_url.rstrip("/")
    if nivel == "facultades":
        url, params = f"{base}/facultades", {}
    elif nivel == "escuelas":
        url, params = f"{base}/escuelas", {"facultad": facultad}
    else:
        url = f"{base}/carreras"
        params = {"escuela": escuela} if escuela \
            else ({"facultad": facultad} if facultad else {})
    data = await _get(url, settings.catalogos_api_token, params,
                      "Catálogos", "ERR_CATALOGOS_NO_DISPONIBLE")
    return {str(it.get("codigo", "")).upper() for it in data.get("items", [])}


async def validar_adscripcion(facultad: str, escuela: str | None,
                              carrera: str | None) -> bool:
    """RN-24: la adscripción debe existir en el catálogo oficial (INT-07).

    STUB: acepta los códigos del fixture (solo facultad; el seed no modela
    jerarquía real). REAL: verifica facultad → escuela → carrera contra la API
    de catálogos — la carrera se valida bajo la escuela si la hay, o bajo la
    facultad en el catálogo oficial de 2 niveles. Si la API no responde
    propaga el 503 (EF-12).
    """
    if _modo_stub():
        return facultad.upper() in {c.upper() for c in _STUB_FACULTADES}
    if facultad.upper() not in await _codigos_catalogo("facultades"):
        return False
    if escuela and escuela.upper() not in await _codigos_catalogo(
            "escuelas", facultad=facultad):
        return False
    if carrera and carrera.upper() not in await _codigos_catalogo(
            "carreras", facultad=facultad, escuela=escuela):
        return False
    return True


async def crear_cuenta_identidad(identificador: str, nombre: str,
                                 correo: str | None, rol: str) -> str:
    """INT-06: alta de cuenta en el sistema de identidad. Devuelve el `sub`.

    El contrato exige idempotencia por clave externa = `identificador`: un
    reintento con el mismo identificador debe devolver el sub ya creado (C-06).
    """
    if _modo_stub():
        return "stub_" + "".join(c if c.isalnum() else "_" for c in identificador)
    base = settings.identidad_cuentas_api_url.rstrip("/")
    if not base or not settings.identidad_api_token:
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                  "API de cuentas del sistema de identidad no configurada", 503)
    data = await _post(f"{base}/cuentas", settings.identidad_api_token,
                       {"identificador": identificador, "nombre": nombre,
                        "correo": correo, "rol": rol},
                       "Identidad", "ERR_IDENTIDAD_NO_DISPONIBLE")
    sub = data.get("sub") or data.get("id")
    if not sub:
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                  "El sistema de identidad no devolvió el sub de la cuenta", 503)
    return str(sub)


async def inactivar_cuenta_identidad(sub: str) -> dict:
    """INT-06: baja de cuenta en el sistema de identidad.

    El llamador decide qué hacer si falla: la inactivación local del titular
    es la fuente de verdad y la desincronización queda en bitácora (EF-05).
    """
    if _modo_stub():
        return {"ok": True}
    base = settings.identidad_cuentas_api_url.rstrip("/")
    if not base or not settings.identidad_api_token:
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                  "API de cuentas del sistema de identidad no configurada", 503)
    return await _post(f"{base}/cuentas/{quote(sub, safe='')}/inactivacion",
                       settings.identidad_api_token, {},
                       "Identidad", "ERR_IDENTIDAD_NO_DISPONIBLE")
