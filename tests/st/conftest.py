"""Harness de las suites ST-01..ST-10 (API contra el stack real).

Cómo se ejecuta (un solo comando, ver `ops st`):

    python scripts/ops.py st            # todas las suites
    python scripts/ops.py st --suite ST-06

Prerequisitos (los prepara `ops st`, no hace falta hacerlos a mano):

- Stack levantado y sembrado (`ops up` + `ops migrate` + `ops seed --si`).
- Base plantilla ``tpi115_seed`` creada como TEMPLATE de la BD sembrada:
  cada test restaura el estado semilla con DROP/CREATE DATABASE (~1 s),
  más ``FLUSHDB`` de Redis y la restauración de ``stubs_map.json``.

Variables de entorno que inyecta opslib (ver scripts/opslib/st.py):

- ``ST_BASE_URL``        p. ej. http://app1:8000/api/v1 (dentro de la red).
- ``ST_PG_ADMIN_DSN``    DSN al usuario migrador en la BD de mantenimiento
                         ``postgres`` (para DROP/CREATE DATABASE).
- ``ST_PG_DSN``          DSN de lectura/verificación sobre la BD de la app.
- ``ST_REDIS_URL``       p. ej. redis://redis:6379/0.
- ``ST_STUBS_PATH``      ruta montada de stubs_map.json (se reescribe por test).
- ``ST_SVC_FILE``        service_credentials.local.txt generado por el seed.
- ``ST_AUTH_SECRET``     AUTH_CLIENT_SECRET del .env (firma HS256 de los JWT
                         de desarrollo que usa el modo STUB).
- ``ST_AUTH_AUDIENCE``   AUTH_AUDIENCE del .env.

Convenciones de las suites (diseño §3.6.2):

- ``CRED(actor, modo)`` → ``auth(api, sub, modo)``: VAL = cookie de sesión
  real (login STUB), SIN = sin credencial, EXP = JWT HS256 vencido,
  MAN = JWT firmado con clave incorrecta. ROL se resuelve por test.
- Las credenciales de servicio son las claves ``svc_*`` del archivo que
  genera el seed (RN-21); nunca se versionan.
- Los ajustes PREPARAR se hacen por SQL con el usuario migrador (equivale
  al "migrador" del guion) o editando stubs_map.json; la API nunca recibe
  datos inválidos por la puerta trasera.
"""
import json
import os
import time
import uuid
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path

import httpx
import jwt as pyjwt
import psycopg
import pytest
import redis
from PIL import Image

# ------------------------------------------------------------------ config

BASE = os.environ.get("ST_BASE_URL", "http://app1:8000/api/v1").rstrip("/")
PG_ADMIN = os.environ.get("ST_PG_ADMIN_DSN", "")
PG_APP = os.environ.get("ST_PG_DSN", PG_ADMIN)
REDIS_URL = os.environ.get("ST_REDIS_URL", "redis://redis:6379/0")
STUBS_PATH = Path(os.environ.get(
    "ST_STUBS_PATH", "/repo/database/stubs/stubs_map.json"))
SVC_FILE = Path(os.environ.get(
    "ST_SVC_FILE", "/repo/database/secrets/service_credentials.local.txt"))
TPL_DB = os.environ.get("ST_TEMPLATE_DB", "tpi115_seed")
APP_DB = os.environ.get("ST_APP_DB", "tpi115")
AUTH_SECRET = os.environ.get("ST_AUTH_SECRET", "") or "dev-secret"
AUDIENCE = os.environ.get("ST_AUTH_AUDIENCE", "account")
COOKIE = "carne_sesion"

MAX_FOTO = 5 * 1024 * 1024  # FOTO_MAX_MB=5 del .env de pruebas (AJ-14)


# ------------------------------------------------------------- infraestructura

def _db_url(dsn: str, db: str) -> str:
    """Cambia la base de un DSN postgresql://…/origen por ``db``."""
    return dsn.rsplit("/", 1)[0] + "/" + db


def _restore_db() -> None:
    """RESTAURAR() a nivel BD: la base vuelve al estado exacto del seed.

    DROP + CREATE DATABASE … TEMPLATE es una copia física del template:
    segundos o menos, sin depender de pg_dump/pg_restore dentro del
    contenedor. Las conexiones del pool de la app se cortan y se rehacen
    solas en la siguiente petición.
    """
    if not PG_ADMIN:
        pytest.fail("ST_PG_ADMIN_DSN no definida — ejecuta las suites con `ops st`")
    with psycopg.connect(_db_url(PG_ADMIN, "postgres"), autocommit=True) as c:
        c.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = %s AND pid <> pg_backend_pid()", (APP_DB,))
        c.execute(f"DROP DATABASE IF EXISTS {APP_DB}")
        c.execute(f"CREATE DATABASE {APP_DB} TEMPLATE {TPL_DB}")


def _flush_redis() -> None:
    """Sesiones, revocaciones y contadores de rate-limit a cero."""
    redis.Redis.from_url(REDIS_URL).flushdb()


def _restore_stubs() -> None:
    """stubs_map.json vuelve al contenido del seed (los tests lo editan)."""
    global _STUBS_ORIG
    STUBS_PATH.write_text(_STUBS_ORIG, encoding="utf-8")


_STUBS_ORIG = STUBS_PATH.read_text(encoding="utf-8") if STUBS_PATH.exists() else "{}"


def _wait_salud(timeout: float = 30.0) -> None:
    """Espera a que la API responda tras recrear la base (pool reconecta)."""
    fin = time.time() + timeout
    while time.time() < fin:
        try:
            r = httpx.get(f"{BASE}/health", timeout=5, verify=False)
            if r.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    pytest.fail("la API no volvió a responder tras restaurar la base")


@pytest.fixture(scope="session", autouse=True)
def stack() -> None:
    """Verifica una vez que el entorno de pruebas está listo."""
    if not PG_ADMIN:
        pytest.fail("ST_PG_ADMIN_DSN no definida — ejecuta con `ops st`")
    with psycopg.connect(_db_url(PG_ADMIN, "postgres"), autocommit=True) as c:
        ok = c.execute("SELECT 1 FROM pg_database WHERE datname = %s",
                       (TPL_DB,)).fetchone()
    if not ok:
        pytest.fail(f"falta la base plantilla {TPL_DB} — ejecuta `ops st` "
                    "(siembra y la crea como TEMPLATE)")
    _wait_salud()


@pytest.fixture(autouse=True)
def restaurar(stack) -> None:
    """RESTAURAR() antes de CADA dataset: BD semilla + Redis limpio + stubs
    originales. Equivale al RESTAURAR() del guion §3.6.2.1 por fila DS."""
    _restore_db()
    _flush_redis()
    _restore_stubs()
    _wait_salud()


@pytest.fixture()
def api() -> httpx.Client:
    """Cliente HTTP autenticado como 'nadie'; las credenciales van por test
    con ``auth()``/``svc()`` (cada actor tiene su cabecera explícita)."""
    with httpx.Client(base_url=BASE, timeout=30, verify=False) as c:
        yield c


# -------------------------------------------------------------------- helpers

def login(api: httpx.Client, sub: str) -> dict:
    """POST /sesion en modo STUB → cabecera Cookie de la sesión creada.

    El 'code' del canje es el sub de prueba (estudiante_test, etc.): el IdP
    STUB deriva el JWT HS256 de desarrollo y la API abre sesion:{sid}.
    """
    r = api.post("/sesion", json={"code": sub, "code_verifier": "pkce-st"})
    assert r.status_code == 201, f"login {sub}: {r.status_code} {r.text}"
    ck = r.cookies.get(COOKIE)
    assert ck, f"login {sub}: sin cookie {COOKIE}: {r.headers}"
    # El jar del cliente arrastraría esta cookie a TODAS las peticiones
    # siguientes (incluidas las de otros actores con su propio header
    # Cookie) → se vacía y cada llamada pasa su credencial explícita.
    api.cookies.clear()
    return {"Cookie": f"{COOKIE}={ck}"}


def _jwt(sub: str, secret: str, exp_delta: int) -> str:
    now = int(time.time())
    return pyjwt.encode({"sub": sub, "aud": AUDIENCE, "iat": now,
                         "exp": now + exp_delta}, secret, algorithm="HS256")


def jwt_exp(sub: str) -> str:
    """JWT legítimo ya vencido (modo EXP de CRED)."""
    return _jwt(sub, AUTH_SECRET, -3600)


def jwt_man(sub: str) -> str:
    """JWT con firma inválida (modo MAN de CRED)."""
    return _jwt(sub, "clave-incorrecta-de-prueba", 900)


def jwt_valido(sub: str, sid: str) -> str:
    """JWT Bearer válido ligado a una sesión viva (sid de la cookie)."""
    now = int(time.time())
    return pyjwt.encode({"sub": sub, "sid": sid, "aud": AUDIENCE, "iat": now,
                         "exp": now + 900}, AUTH_SECRET, algorithm="HS256")


def sid_de(headers: dict) -> str:
    """sid (UUID) dentro del valor de la cookie carne_sesion ('sid.f')."""
    return headers["Cookie"].split("=", 1)[1].split(".", 1)[0]


def auth(api: httpx.Client, sub: str, modo: str = "VAL",
         _cache: dict | None = None) -> dict:
    """CRED(actor, modo) del guion: VAL cookie real; SIN nada; EXP JWT
    vencido; MAN JWT manipulado. ``_cache`` evita re-logins dentro del test
    (cada POST /sesion cuenta para el rate limit de 5/min)."""
    if modo == "SIN":
        return {}
    if modo == "EXP":
        return {"Authorization": f"Bearer {jwt_exp(sub)}"}
    if modo == "MAN":
        return {"Authorization": f"Bearer {jwt_man(sub)}"}
    if _cache is not None and sub in _cache:
        return _cache[sub]
    h = login(api, sub)
    if _cache is not None:
        _cache[sub] = h
    return h


@pytest.fixture()
def sesiones() -> dict:
    """Caché de logins por sub dentro de un mismo test."""
    return {}


@pytest.fixture()
def sessions() -> dict:
    """Alias de ``sesiones`` (algunas suites usan este nombre)."""
    return {}


def svc(nombre: str = "colecturia_test") -> dict:
    """Authorization: Bearer con la api_key del cliente de servicio.

    Lee las claves que el seed dejó en service_credentials.local.txt
    (gitignored); 'servicio_revocado_test' devuelve la clave del cliente
    con activo=false (REV de CRED).
    """
    for line in SVC_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        clave, _, resto = line.partition("=")
        if clave.strip() == nombre:
            # La línea del revocado lleva ' (activo=false)' al final.
            return {"Authorization": f"Bearer {resto.split()[0].strip()}"}
    raise AssertionError(f"servicio {nombre} no encontrado en {SVC_FILE}")


def sql(query: str, params: tuple = ()) -> list:
    """SELECT/INSERT/UPDATE directo sobre la BD de la app (como el 'migrador'
    del guion PREPARAR). Devuelve las filas (lista de tuplas)."""
    with psycopg.connect(PG_APP, autocommit=True) as c:
        with c.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall() if cur.description else []


def scalar(query: str, params: tuple = ()):
    """Primera columna de la primera fila (o None)."""
    rows = sql(query, params)
    return rows[0][0] if rows else None


def tid(identificador: str) -> int:
    """Resuelve el BIGINT id de un titular por su identificador (las rutas
    usan id numérico; los DS hablan en identificadores)."""
    v = scalar("SELECT id FROM titulares WHERE identificador = %s", (identificador,))
    assert v is not None, f"titular {identificador} no existe"
    return int(v)


def cuenta_id(sub: str) -> int | None:
    return scalar("SELECT id FROM cuentas WHERE issuer = 'LOCAL' AND sub = %s", (sub,))


def stubs_set(cambios: dict) -> None:
    """Edita stubs_map.json en caliente (la app lo recarga por mtime):
    ``cambios`` es {identificador: {servicio: escenario}}; una fila
    ``{"_global": {...}}`` aplica a todos los identificadores."""
    data = json.loads(STUBS_PATH.read_text(encoding="utf-8"))
    for ident, fila in cambios.items():
        data.setdefault("stubs", {}).setdefault(ident, {}).update(fila)
    # write_text trunca el mismo inode: el bind-mount del contenedor app lo ve.
    STUBS_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")


def stubs_clear(*identificadores: str) -> None:
    """Quita filas del mapa (vuelven al escenario por defecto)."""
    data = json.loads(STUBS_PATH.read_text(encoding="utf-8"))
    for i in identificadores:
        data.get("stubs", {}).pop(i, None)
    STUBS_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")


def err(r: httpx.Response):
    """Devuelve el cuerpo de error único o falla si no lo es."""
    body = r.json()
    assert "error_code" in body, f"respuesta sin error_code: {body}"
    return body


def assert_err(r: httpx.Response, http: int, code: str) -> dict:
    """Afirmación canónica de los DS: HTTP exacto + error_code exacto."""
    assert r.status_code == http, f"esperaba {http}, llegó {r.status_code}: {r.text[:300]}"
    body = err(r)
    assert body["error_code"] == code, f"esperaba {code}, llegó {body['error_code']}"
    return body


def foto_bytes(fmt: str = "PNG", tamano: int | None = None) -> bytes:
    """Imagen real JPG/PNG decodificable; ``tamano`` la lleva al tamaño exacto
    en bytes rellenando con bytes nulos tras el IEND/EOI (Pillow lo tolera:
    lee solo los chunks declarados — así se prueban los bordes de RN-14)."""
    img = Image.new("RGB", (16, 16), (30, 90, 160))
    buf = BytesIO()
    img.save(buf, "JPEG" if fmt.upper() in ("JPG", "JPEG") else "PNG")
    data = buf.getvalue()
    if tamano is not None and len(data) < tamano:
        data += b"\x00" * (tamano - len(data))
    return data


def gif_bytes() -> bytes:
    """GIF real y decodificable (formato válido pero no JPG/PNG → 400)."""
    buf = BytesIO()
    Image.new("RGB", (16, 16), (200, 30, 30)).save(buf, "GIF")
    return buf.getvalue()


def subir_foto(api, headers, tid_: int, data: bytes, nombre="foto.png") -> httpx.Response:
    """POST multipart /titulares/{tid}/fotografias."""
    mime = "image/png" if nombre.endswith("png") else "image/jpeg"
    return api.post(f"/titulares/{tid_}/fotografias",
                    files={"file": (nombre, data, mime)}, headers=headers)


def franja(hora: str = "10:00", dias: int = 2) -> int:
    """franja_id de la franja fija del seed (día D+dias, hora dada).

    Las franjas fijas del seed son fecha=hoy_del_seed+dias con cupos
    conocidos (08:00 cupo 1 lleno; 10:00 cupo 5 con 2 ocupados). Como el
    seed corre el mismo día que las suites, CURRENT_DATE+dias coincide.
    """
    fid = scalar(
        "SELECT id FROM franjas_atencion WHERE fecha = CURRENT_DATE + %s "
        "AND hora_inicio = %s::time ORDER BY id LIMIT 1", (dias, hora))
    assert fid is not None, f"no existe franja {hora} en D+{dias}"
    return int(fid)


def franja_info(fid: int) -> dict:
    fila = sql("SELECT fecha, hora_inicio, hora_fin, cupo_max, cupos_ocupados, activo "
               "FROM franjas_atencion WHERE id = %s", (fid,))[0]
    return {"fecha": fila[0].isoformat(), "hora_inicio": str(fila[1]),
            "hora_fin": str(fila[2]), "cupo_max": fila[3],
            "cupos_ocupados": fila[4], "activo": fila[5]}


def foto_activa_confirmada(tid_: int) -> int:
    """Id de la foto activa CONFIRMADA del titular (lo que /carnes exige)."""
    fid = scalar("SELECT id FROM fotografias WHERE titular_id = %s AND es_activa "
                 "AND estado = 'CONFIRMADA' ORDER BY id DESC LIMIT 1", (tid_,))
    assert fid is not None, f"titular {tid_} sin foto activa CONFIRMADA"
    return int(fid)


def foto_activa_id(tid_: int) -> int:
    """Id de la foto activa del titular, en CUALQUIER estado (para los DS que
    esperan rechazo por foto no confirmada: el body lleva el id real y la API
    decide)."""
    fid = scalar("SELECT id FROM fotografias WHERE titular_id = %s AND es_activa "
                 "ORDER BY id DESC LIMIT 1", (tid_,))
    assert fid is not None, f"titular {tid_} sin foto activa"
    return int(fid)


def quitar_carnes(tid_: int) -> None:
    """Borra TODOS los carnés del titular (fixture 'sin carné previo').

    Orden en dos pasos: los SUSTITUIDO referencian al EMITIDO vía
    sustituido_por (FK RESTRICT) — se borran primero los que no son EMITIDO.
    """
    sql("DELETE FROM carnes WHERE titular_id = %s AND estado <> 'EMITIDO'", (tid_,))
    sql("DELETE FROM carnes WHERE titular_id = %s", (tid_,))


def emitir(api, headers, tid_: int, tipo="EMISION", foto_id=None,
           presente=True, key=None) -> httpx.Response:
    """POST /carnes con el cuerpo canónico de los DS."""
    body = {"titular_id": tid_, "fotografia_id": foto_id or foto_activa_id(tid_),
            "tipo_tramite": tipo, "presente": presente}
    if key:
        body["idempotency_key"] = key
    return api.post("/carnes", json=body, headers=headers)


def emitir_carta(api, headers, tid_: int, key=None) -> httpx.Response:
    body = {"titular_id": tid_}
    if key:
        body["idempotency_key"] = key
    return api.post("/cartas-egresado", json=body, headers=headers)


def borrar_carta_previa(tid_: int) -> None:
    """La semilla ya emite cartas a todo EGRESADO elegible; los DS de emisión
    necesitan el cupo libre → se borra la carta previa del titular."""
    sql("DELETE FROM cartas_egresado WHERE titular_id = %s", (tid_,))


def hoy_mas(dias: int) -> date:
    return date.today() + timedelta(days=dias)
