"""Clientes de sistemas externos (INT-01/02/03/05/06/07/08) con modo STUB/REAL.

Cada integración con un sistema universitario externo tiene dos caminos:

- **STUB** (PRUEBAS/DESARROLLO, nunca PRODUCCION): responde desde
  ``stubs_map.json`` — un mapa determinista ``identificador → escenario``
  que permite simular solvente/deudor/timeout sin levantar los sistemas
  reales. El archivo se recarga por mtime para que el seed pueda
  regenerarlo sin reiniciar la app.
- **REAL**: llama por ``httpx`` con timeout configurable; los GET reintentan
  (son idempotentes) y los POST nunca (las escrituras no son idempotentes a
  nivel de transporte). Cada llamada saliente lleva ``X-Request-Id`` del
  request en curso para correlación extremo a extremo (§3.4.1.4).

Las funciones públicas son las que consumen los routers:
``solvencia_colecturia`` (INT-01), ``multas_biblioteca`` (INT-02),
``catalogos``/``validar_adscripcion`` (INT-07), ``crear_cuenta_identidad``
e ``inactivar_cuenta_identidad`` (INT-06).
"""
import json
import os
from pathlib import Path
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.core.errors import raise_err
from app.services import request_ctx

# Ruta al mapa de escenarios STUB: configurable por STUBS_MAP_PATH (en Docker
# se monta como volumen); por defecto se resuelve relativo a este archivo:
# backend/app/services/externals.py → parents[3] = raíz del repo → database/.
_STUBS_PATH = Path(os.environ.get(
    "STUBS_MAP_PATH",
    Path(__file__).resolve().parents[3] / "database" / "stubs" / "stubs_map.json"))

# Caché del mapa parseado + el mtime que lo generó: si el archivo cambió en
# disco (seed regenerado), la próxima llamada lo relee.
_STUBS: dict | None = None
_STUBS_MTIME: float = 0.0

# Catálogo STUB de adscripciones (INT-07, RN-24): la API guarda CÓDIGOS, nunca
# el catálogo. Los pools replican los valores del seed; en STUB solo se exige
# que la facultad exista (el seed no modela jerarquía real escuela/carrera).
_STUB_FACULTADES = ["FING", "FCA", "FCAH", "FCE", "FCCEE", "FCPP", "FCCS", "FIA"]
_STUB_ESCUELAS = ["EISI", "EIM", "EISW", "EI", "EC", "EN", "ARQ", "IND"]
_STUB_CARRERAS = ["ISC", "IM", "ARQ", "IND", "AL", "PSI", "IMI", "IG"]
# Nombres bonitos para las facultades stub (para que el frontend muestre algo
# legible en lugar del código pelado).
_NOMBRES_STUB = {
    "FIA": "Facultad de Ingeniería y Arquitectura",
    "FCA": "Facultad de Ciencias Agrarias",
    "FCAH": "Facultad de Ciencias y Humanidades",
}


def _stubs() -> dict:
    """Carga perezosa con recarga por mtime: el seed puede regenerar el mapa
    sin reiniciar la app (montado como volumen en Docker).

    Devuelve ``{"stubs": {}}`` si el archivo no existe todavía (primer arranque
    sin seed): los consumidores tratan la ausencia de fila como escenario por
    defecto ('solvente'/'sin_multa').
    """
    global _STUBS, _STUBS_MTIME
    try:
        mtime = _STUBS_PATH.stat().st_mtime
    except OSError:
        # Archivo inexistente o inaccesible: se conserva la última versión
        # buena si la hubo; si nunca cargó, se devuelve un mapa vacío.
        return _STUBS if _STUBS is not None else {"stubs": {}}
    if _STUBS is None or mtime != _STUBS_MTIME:
        # Recarga solo cuando el mtime cambió: evita releer y re-parsear el
        # JSON en cada petición (el mapa se consulta por cada validación).
        _STUBS = json.loads(_STUBS_PATH.read_text(encoding="utf-8"))
        _STUBS_MTIME = mtime
    return _STUBS


def _modo_stub(servicio: str = "") -> bool:
    """True solo si las integraciones son simuladas y el entorno NO es producción.

    La doble condición es una regla dura del proyecto: STUB está prohibido en
    PRODUCCION aunque alguien lo configure por error en el .env (defensa en
    profundidad junto a la validación de readiness).

    Excepción por servicio: ``integracion_modo_real`` (env, lista separada por
    comas) fuerza REAL para ese sistema aunque el modo global sea STUB — la
    integración con cada grupo se activa cuando su API está publicada.
    """
    if settings.integracion_modo != "STUB" or settings.app_entorno == "PRODUCCION":
        return False
    if servicio:
        reales = {s.strip().upper() for s in settings.integracion_modo_real.split(",") if s.strip()}
        if servicio.upper() in reales:
            return False
    return True


def _headers(token: str) -> dict:
    """Auth saliente + correlación. Sin token no se envía Authorization
    (un `Bearer ` vacío haría fallar endpoints que no lo esperan)."""
    h = {}
    if token:
        # Solo se manda Authorization cuando hay credencial configurada:
        # un "Bearer " vacío es peor que no mandar nada (algunos servicios
        # lo rechazan con 401 aunque el endpoint fuera público).
        h["Authorization"] = f"Bearer {token}"
    rid = request_ctx.request_id.get()
    if rid:
        # X-Request-Id propagado: permite al sistema externo correlacionar
        # esta llamada con la petición original del usuario (§3.4.1.4).
        h["X-Request-Id"] = rid
    return h


async def _get(url: str, token: str, params: dict, servicio: str, error_code: str) -> dict:
    """GET con timeout + reintentos; en STUB devuelve el escenario mapeado."""
    timeout = settings.integracion_timeout_ms / 1000
    intentos = settings.integracion_reintentos_get + 1
    last_exc = None
    for i in range(intentos):
        try:
            # verify solo en INTERNET: en INTRANET los servicios internos
            # suelen usar certificados autofirmados que no validarían.
            async with httpx.AsyncClient(timeout=timeout, verify=settings.app_env_mode == "INTERNET") as cli:
                r = await cli.get(url, params=params, headers=_headers(token))
            if r.status_code == 200:
                try:
                    return r.json()
                except ValueError:
                    # JSON inválido = igual que sin respuesta (§3.4.1.4):
                    # un 200 con cuerpo corrupto no es una respuesta útil.
                    raise_err(error_code, f"{servicio} devolvió una respuesta inválida", 503)
            # Cualquier status no-200 se traduce al 503 del servicio:
            # para el cliente de la API el sistema externo "no está disponible".
            raise_err(error_code, f"{servicio} respondió HTTP {r.status_code}", 503)
        except httpx.HTTPError as e:
            # Timeout, DNS, conexión rechazada... se reintenta hasta agotar
            # los intentos; el último error queda para el mensaje.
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
        # 204 No Content es éxito sin cuerpo (p. ej. inactivación): se
        # devuelve {} para que el llamador no tenga que distinguir.
        return {}
    if r.status_code == 409:
        try:
            data = r.json()
        except ValueError:
            data = {}
        if data.get("sub"):
            # INT-06 idempotente por identificador: un 409 que devuelve el
            # sub existente significa "la cuenta ya estaba creada" → éxito.
            return data
    raise_err(error_code, f"{servicio} rechazó la operación (HTTP {r.status_code})", 503)


def _stub_para(servicio: str, identificador: str) -> str:
    """Escenario determinista por identificador; default 'solvente'/'sin_multa'.

    Resolución en dos niveles: primero la fila global ``_global`` del mapa
    (las suites ST-XX la usan para simular la caída de un sistema completo,
    p. ej. ``{"_global": {"colecturia": "timeout"}}``) y después la fila del
    identificador concreto. Sin fila en ninguno → el default favorable.
    """
    stubs = _stubs().get("stubs", {})
    # El mapa asocia cada identificador de prueba con un escenario por
    # sistema (colecturia: solvente|deuda_matricula|deuda_mensualidad|timeout|
    # invalido; biblioteca: sin_multa|multa_pendiente|timeout|invalido;
    # identidad/catalogos: timeout|rechazado|invalido). Sin fila → default.
    fila = stubs.get("_global", {})
    if servicio in fila:
        return fila[servicio]
    fila = stubs.get(identificador, {})
    return fila.get(servicio, "solvente" if servicio == "colecturia" else "sin_multa")


def escenario_stubs(servicio: str, identificador: str = "_global") -> str | None:
    """Escenario STUB crudo para servicios que no son solvencia/multas
    (identidad INT-06/INT-04, catálogos INT-07): None si no hay fila aplicable.

    Lo usan ``sesion.py`` (canje OIDC) y las validaciones de catálogo para
    simular timeout/rechazo sin levantar el sistema real (EF-05/EF-12).
    """
    stubs = _stubs().get("stubs", {})
    if servicio in stubs.get("_global", {}):
        return stubs["_global"][servicio]
    return stubs.get(identificador, {}).get(servicio)


def _items_stub(codigos: list[str]) -> dict:
    """Envuelve una lista de códigos en la forma {"items": [...]} del catálogo,
    añadiendo el nombre bonito cuando se conoce (facultades)."""
    return {"items": [{"codigo": c, "nombre": _NOMBRES_STUB.get(c, c)} for c in codigos]}


async def solvencia_colecturia(identificador: str, rol: str, tipo_tramite: str) -> dict:
    """INT-01 (consumida): GET /solvencia -> {solvente, rubros[]}.

    Pregunta a Colecturía si el titular debe matrícula/mensualidades según
    su rol y el trámite (EMISION vs RENOVACION vs CARTA cambian el criterio).
    En STUB el escenario viene de stubs_map.json por identificador.
    """
    if _modo_stub("colecturia"):
        esc = _stub_para("colecturia", identificador)
        if esc in ("timeout", "invalido"):
            # 'timeout' simula la caída del sistema externo (EF-12); 'invalido'
            # una respuesta corrupta (200 con cuerpo no-JSON en REAL equivale
            # al mismo 503 — §3.4.1.4). Ambos → 503 controlado.
            raise_err("ERR_COLECTURIA_NO_DISPONIBLE", f"Colecturía no disponible (stub {esc})", 503)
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
    """INT-02 (consumida): GET /multas -> {solvente, multas[]}.

    Consulta a Biblioteca si el titular tiene multas pendientes que bloqueen
    la emisión de carné o carta (RF-17).
    """
    if _modo_stub("biblioteca"):
        esc = _stub_para("biblioteca", identificador)
        if esc in ("timeout", "invalido"):
            raise_err("ERR_BIBLIOTECA_NO_DISPONIBLE", f"Biblioteca no disponible (stub {esc})", 503)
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
    if _modo_stub("catalogos"):
        esc = escenario_stubs("catalogos", facultad or "_global")
        if esc in ("timeout", "invalido"):
            raise_err("ERR_CATALOGOS_NO_DISPONIBLE", f"Catálogos no disponibles (stub {esc})", 503)
        # En STUB el catálogo es de 3 niveles simplificado: facultad → escuela
        # → carrera, con los pools del seed (el catálogo real UES es de 2
        # niveles, pero el stub no modela la jerarquía exacta).
        if escuela or carreras:
            return _items_stub(_STUB_CARRERAS)
        if facultad:
            return _items_stub(_STUB_ESCUELAS)
        return _items_stub(_STUB_FACULTADES)
    if not settings.catalogos_api_url:
        raise_err("ERR_CATALOGOS_NO_DISPONIBLE", "CATALOGOS_API_URL no configurada", 503)
    base = settings.catalogos_api_url.rstrip("/")
    if escuela or carreras:
        # Carreras cuelgan de la escuela si existe ese nivel; si no, de la
        # facultad directamente (catálogo oficial de 2 niveles UES).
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

    Devuelve un set de códigos en mayúsculas para comparación insensible a
    mayúsculas: el usuario puede escribir 'fing' y se valida contra 'FING'.
    """
    if _modo_stub("catalogos"):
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
        # Carreras: con escuela si la hay, con facultad si no, o todas si no
        # hay ninguno de los dos filtros.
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

    Se llama en el alta y en la edición de titulares cuando cambia algún
    código de adscripción: evita guardar referencias a facultades/carreras
    inexistentes.
    """
    if _modo_stub("catalogos"):
        esc = escenario_stubs("catalogos", facultad)
        if esc in ("timeout", "invalido"):
            raise_err("ERR_CATALOGOS_NO_DISPONIBLE", f"Catálogos no disponibles (stub {esc})", 503)
        return facultad.upper() in {c.upper() for c in _STUB_FACULTADES}
    # Validación en cascada: cada nivel solo se consulta si el anterior
    # pasó (no tiene sentido pedir carreras de una escuela inexistente).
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
    Por eso el POST se hace con el identificador en el cuerpo y el IdP debe
    responder 200/201 o 409-con-sub; cualquier otro fallo es 503.
    """
    if _modo_stub("identidad"):
        esc = escenario_stubs("identidad", identificador)
        if esc in ("timeout", "invalido"):
            # EF-05: el IdP no responde al alta → 503 y rollback del titular.
            raise_err("ERR_IDENTIDAD_NO_DISPONIBLE", f"Identidad no disponible (stub {esc})", 503)
        # Sub determinista derivado del identificador: permite que los tests
        # y la demo entren con el mismo sub cada vez sin IdP real.
        return "stub_" + "".join(c if c.isalnum() else "_" for c in identificador)
    base = settings.identidad_cuentas_api_url.rstrip("/")
    if not base or not settings.identidad_api_token:
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                  "API de cuentas del sistema de identidad no configurada", 503)
    data = await _post(f"{base}/cuentas", settings.identidad_api_token,
                       {"identificador": identificador, "nombre": nombre,
                        "correo": correo, "rol": rol},
                       "Identidad", "ERR_IDENTIDAD_NO_DISPONIBLE")
    # El IdP puede llamar al identificador de sujeto 'sub' o 'id'; se acepta
    # cualquiera y se normaliza a str para la columna VARCHAR(255).
    sub = data.get("sub") or data.get("id")
    if not sub:
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                  "El sistema de identidad no devolvió el sub de la cuenta", 503)
    return str(sub)


async def inactivar_cuenta_identidad(sub: str) -> dict:
    """INT-06: baja de cuenta en el sistema de identidad.

    El llamador decide qué hacer si falla: la inactivación local del titular
    es la fuente de verdad y la desincronización queda en bitácora (EF-05).
    El ``sub`` va URL-encoded porque puede contener caracteres reservados.
    """
    if _modo_stub("identidad"):
        return {"ok": True}
    base = settings.identidad_cuentas_api_url.rstrip("/")
    if not base or not settings.identidad_api_token:
        raise_err("ERR_IDENTIDAD_NO_DISPONIBLE",
                  "API de cuentas del sistema de identidad no configurada", 503)
    return await _post(f"{base}/cuentas/{quote(sub, safe='')}/inactivacion",
                       settings.identidad_api_token, {},
                       "Identidad", "ERR_IDENTIDAD_NO_DISPONIBLE")
