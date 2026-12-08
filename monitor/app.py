"""Monitor CRUD — panel de administración/fiscalización FUERA de la app.

Herramienta de soporte del equipo: CRUD genérico sobre las tablas de la BD
(solo las declaradas en tables_config.py), sincronización de cuentas OIDC
desde Keycloak y generación de sesiones de carga para k6 (tokens.json).

Pensado para el escenario "los otros grupos no responden": permite crear y
revisar cuentas, titulares y objetos de prueba sin depender de las APIs de
terceros ni de la app en producción.

IMPORTANTE — superficie de riesgo: este panel habla con la BD como usuario
MIGRADOR (no app_user), hace INSERT/UPDATE/DELETE directos y expone una API
sin autenticación. Es una herramienta de soporte local: NO exponerla en
internet ni en la VPN (ver README.md y proc. de despliegue).

Uso:
    pip install -r monitor/requirements.txt
    MONITOR_DATABASE_URL=postgresql://tpi115:***@localhost:5432/tpi115 \
    REDIS_URL=redis://localhost:6379/0 \
    uvicorn monitor.app:app --port 8090
    # o directamente:  python monitor/app.py

Variables de entorno:
    MONITOR_DATABASE_URL  URL de la BD (default: SEED_DATABASE_URL →
                          ADMIN_DATABASE_URL → DATABASE_URL). Usar el usuario
                          MIGRADOR (tpi115): app_user no tiene todos los
                          privilegios que el monitor necesita.
    REDIS_URL             almacén de sesiones (para utilidades de carga).
    KC_ADMIN_URL          Keycloak admin (default http://localhost:8081).
    KC_ADMIN_USER/PASSWORD Credenciales admin de Keycloak para el sync OIDC.
    KC_REALM              realm del IdP (default tpi115).
    MONITOR_TOKENS_PATH   destino de tokens.json para k6
                          (default ../tests/load/tokens.json).
    MONITOR_PORT          puerto del panel (default 8090).
"""
import json
import os
import sys
import uuid
from pathlib import Path

import psycopg
import redis
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel

# tables_config está en la misma carpeta; se añade al path para importarlo
# aunque el monitor se arranque desde otro cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tables_config import GRUPOS, REFS, TABLAS  # noqa: E402

# Normaliza la declaración de columnas a tuplas de 3: (nombre, tipo, meta).
# En tables_config algunas columnas se declaran con 2 elementos (sin meta)
# y otras con 3; aquí se unifican para que el resto del código asuma siempre
# meta como dict (con .get()).
for _t in TABLAS.values():
    _t["cols"] = [tuple(c) if len(c) == 3 else (*c, {}) for c in _t["cols"]]

BASE = Path(__file__).resolve().parent          # carpeta monitor/
STATIC = BASE / "static"                        # SPA vanilla (index/app.js/style.css)


# ---------------------------------------------------------------------------
# Configuración / conexiones
# ---------------------------------------------------------------------------

def _db_url() -> str:
    """Resuelve la URL de Postgres del monitor.

    Prioridad: MONITOR_DATABASE_URL > SEED_DATABASE_URL > ADMIN_DATABASE_URL
    > DATABASE_URL. Se acepta el usuario migrador (tpi115) porque el monitor
    hace DDL/DML completo; app_user (el de la app) no tiene todos los
    privilegios por diseño (RESTR-02). Lanza 503 si no hay ninguna.
    """
    url = (os.environ.get("MONITOR_DATABASE_URL")
           or os.environ.get("SEED_DATABASE_URL")
           or os.environ.get("ADMIN_DATABASE_URL")
           or os.environ.get("DATABASE_URL"))
    if not url:
        raise HTTPException(503, "Defina MONITOR_DATABASE_URL (o DATABASE_URL)")
    # Normaliza los esquemas de SQLAlchemy (postgresql+psycopg://) al de
    # psycopg3 puro (postgresql://) por si se reutiliza la misma variable.
    return url.replace("postgresql+psycopg://", "postgresql://") \
               .replace("postgres://", "postgresql://")


def _redis():
    """Cliente Redis del almacén de sesiones (solo para utilidades de carga)."""
    return redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
                                decode_responses=True)


def _tokens_path() -> Path:
    """Destino de tokens.json para k6 (tests/load/pnf01_concurrencia.js)."""
    return Path(os.environ.get(
        "MONITOR_TOKENS_PATH",
        BASE.parent / "tests" / "load" / "tokens.json"))


# App FastAPI del monitor. docs_url=/api/docs expone Swagger solo de este
# panel (no el de la app principal, que vive en /api/docs del backend).
app = FastAPI(title="TPI115 Monitor", docs_url="/api/docs")


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _tabla(nombre: str) -> dict:
    """Devuelve la config de una tabla gestionable o 404 si no está declarada.

    El monitor NUNCA toca tablas arbitrarias: solo las de tables_config.py.
    Esto limita el daño de una inyección o de un nombre de tabla mal formado.
    """
    t = TABLAS.get(nombre)
    if not t:
        raise HTTPException(404, f"Tabla '{nombre}' no gestionable por el monitor")
    return t


def _cols_editables(t: dict) -> list[tuple]:
    """Columnas sin flag ro (solo lectura) — las que el CRUD puede escribir."""
    return [(n, ty, meta) for n, ty, meta in t["cols"] if not meta.get("ro")]


def _valor_sql(nombre: str, tipo: str, v):
    """Normaliza el valor recibido del formulario al tipo de la columna.

    El frontend manda strings de inputs; aquí se convierten a bool/int/float/
    dict según el tipo declarado en tables_config. None/'' -> NULL.
    """
    if v is None or v == "":
        return None
    if tipo == "bool":
        return bool(v)
    if tipo in ("int", "bigint"):
        return int(v)
    if tipo == "decimal":
        return float(v)
    if tipo in ("fk",):
        return int(v) if v not in ("", None) else None
    if tipo == "jsonb":
        return v if isinstance(v, (dict, list)) else json.loads(v)
    return str(v)


def _fk_labels(con, tabla: str, col: str, meta: dict, ids: set):
    """Resuelve {id: etiqueta} para una columna FK.

    REFS[ref] = (pk, expresión SQL de etiqueta). Hace un SELECT ... WHERE pk
    = ANY(ids) para resolver en una sola query las etiquetas de todas las
    filas visibles (evita N+1 en el listado).
    """
    ref = meta.get("ref")
    if not ref or not ids:
        return {}
    pk, expr = REFS[ref]
    with con.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT {pk} AS id, ({expr})::text AS label FROM {ref} "
            f"WHERE {pk} = ANY(%s)", (list(ids),))
        return {r["id"]: r["label"] for r in cur.fetchall()}


def _fila_con_labels(con, tabla: str, fila: dict) -> dict:
    """Enriquece una fila: cada FK se convierte a {id, label} para la UI.

    Así el grid muestra 'ST24001 — María López (#7)' en vez de un 7 suelto,
    y el modal puede preseleccionar el <option> correcto del FK.
    """
    out = dict(fila)
    for n, ty, meta in TABLAS[tabla]["cols"]:
        if ty == "fk" and meta.get("ref") and fila.get(n) is not None:
            labels = _fk_labels(con, tabla, n, meta, {fila[n]})
            lab = labels.get(fila[n])
            out[n] = {"id": fila[n], "label": lab} if lab else fila[n]
    return out


def _serializar(fila: dict) -> dict:
    """Convierte tipos psycopg (date/datetime/Decimal) a JSON-safe.

    datetime/date -> isoformat; Decimal pasa como float vía str? no: se deja
    tal cual (psycopg devuelve Decimal que json no serializa -> se castea a
    float abajo si hiciera falta; aquí se cubre con str() para el resto).
    """
    out = {}
    for k, v in fila.items():
        if hasattr(v, "isoformat"):
            out[k] = v.isoformat()
        elif isinstance(v, (dict, list)) or v is None or isinstance(v, (str, int, float, bool)):
            out[k] = v
        else:
            out[k] = str(v)
    return out


# ---------------------------------------------------------------------------
# Meta y salud
# ---------------------------------------------------------------------------

@app.get("/api/meta")
def meta():
    """Esquema completo para el frontend: grupos, tablas y columnas.

    La SPA lo usa para construir el menú lateral (por grupo), el grid (cols)
    y el modal de edición (ro/options/ref/null). `insertable` indica si la
    tabla admite POST (no custom, no totalmente ro, con al menos una col
    editable).
    """
    tablas = [{
        "nombre": n, "label": t["label"], "grupo": t["grupo"],
        "pk": t["pk"], "deletable": t["deletable"], "custom": t.get("custom"),
        "insertable": not t.get("custom") and t["deletable"] is not False
                      and any(not m.get("ro") for _, _, m in t["cols"]),
        "cols": [{"name": c[0], "type": c[1], "ro": bool(m.get("ro")),
                  "options": m.get("options"), "ref": m.get("ref"),
                  "null": bool(m.get("null"))}
                 for c in t["cols"] for _, _, m in [c]],
    } for n, t in TABLAS.items()]
    return {"grupos": GRUPOS, "tablas": tablas}


@app.get("/api/health")
def health():
    """Sonda de dependencias del monitor: database y redis (para la cabecera
    de la SPA). Devuelve {database: 'ok'|'fail: ...', redis: ...}."""
    res = {}
    try:
        with psycopg.connect(_db_url(), connect_timeout=3) as c:
            c.execute("SELECT 1")
        res["database"] = "ok"
    except Exception as e:
        res["database"] = f"fail: {e}"
    try:
        _redis().ping()
        res["redis"] = "ok"
    except Exception as e:
        res["redis"] = f"fail: {e}"
    return res


@app.get("/api/stats")
def stats():
    """Conteo de filas por tabla gestionable (para resúmenes/estadísticas).

    fotografia_archivos es 'custom' (no está en TABLAS como tabla real) ->
    se cuenta contra su tabla real hardcodeada.
    """
    out = {}
    with psycopg.connect(_db_url()) as con, con.cursor() as cur:
        for nombre, t in TABLAS.items():
            if t.get("custom"):
                cur.execute("SELECT count(*) FROM fotografia_archivos")
            else:
                cur.execute(f"SELECT count(*) FROM {nombre}")
            out[nombre] = cur.fetchone()[0]
    return out


@app.get("/api/refs/{ref}")
def refs(ref: str):
    """Opciones {id,label} para los <select> de FK del modal.

    REFS[ref] = (pk, expresión). Devuelve hasta 5000 filas ordenadas por
    etiqueta — suficiente para catálogos de titulares/cuentas/servicios.
    """
    if ref not in REFS:
        raise HTTPException(404, "referencia desconocida")
    pk, expr = REFS[ref]
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT {pk} AS id, ({expr})::text AS label FROM {ref} ORDER BY 2 LIMIT 5000")
        return [{"id": r["id"], "label": r["label"]} for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# CRUD genérico
# ---------------------------------------------------------------------------

@app.get("/api/tables/{nombre}/rows")
def rows(nombre: str, q: str = "", page: int = Query(1, ge=1),
         size: int = Query(50, ge=1, le=200)):
    """Listado paginado de una tabla gestionable.

    - `q`: búsqueda ILIKE sobre las columnas declaradas en t['search'].
    - Paginación: LIMIT/OFFSET con page/size (size máx 200).
    - Orden: por pk DESC solo para bitacora_auditoria (lo último primero);
      el resto por pk ascendente.
    - Devuelve {items (con FKs resueltas a {id,label}), total, page, size,
      pages}.
    """
    t = _tabla(nombre)
    if t.get("custom"):
        raise HTTPException(400, "tabla de solo metadatos")
    pk = t["pk"]
    cols = ", ".join(c[0] for c in t["cols"])
    where, params = "", []
    if q and t["search"]:
        where = " WHERE " + " OR ".join(f"{c}::text ILIKE %s" for c in t["search"])
        params = [f"%{q}%"] * len(t["search"])
    # bitacora_auditoria y consumo_api se consultan "lo último primero".
    order = f"{pk} DESC" if nombre in ("bitacora_auditoria", "consumo_api") else pk
    sql = (f"SELECT {cols} FROM {nombre}{where} ORDER BY {order} "
           f"LIMIT %s OFFSET %s")
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT count(*) AS n FROM {nombre}{where}", params)
        total = cur.fetchone()["n"]
        cur.execute(sql, params + [size, (page - 1) * size])
        items = [_serializar(_fila_con_labels(con, nombre, dict(r))) for r in cur.fetchall()]
    return {"items": items, "total": total, "page": page, "size": size,
            "pages": max(1, -(-total // size))}


@app.get("/api/tables/{nombre}/rows/{pk}")
def row(nombre: str, pk: int):
    """Una fila por pk (para el modal de edición)."""
    t = _tabla(nombre)
    if t.get("custom"):
        raise HTTPException(400, "tabla de solo metadatos")
    cols = ", ".join(c[0] for c in t["cols"])
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT {cols} FROM {nombre} WHERE {t['pk']}=%s", (pk,))
        r = cur.fetchone()
        if not r:
            raise HTTPException(404, "fila no encontrada")
        return _serializar(_fila_con_labels(con, nombre, dict(r)))


@app.post("/api/tables/{nombre}/rows", status_code=201)
def create(nombre: str, body: dict):
    """INSERT genérico: solo columnas editables (no ro), RETURNING pk.

    Errores de constraints/CHECK de PostgreSQL se propagan como 422 con el
    mensaje primario — el monitor no reimplementa las RN; la BD manda.
    """
    t = _tabla(nombre)
    if t.get("custom") or not any(not m.get("ro") for _, _, m in t["cols"]):
        raise HTTPException(400, "tabla de solo lectura")
    editables = {n: ty for n, ty, _ in _cols_editables(t)}
    campos = {k: v for k, v in body.items() if k in editables}
    if not campos:
        raise HTTPException(400, "sin campos editables")
    cols_sql = ", ".join(campos)
    vals = [_valor_sql(k, editables[k], v) for k, v in campos.items()]
    try:
        with psycopg.connect(_db_url()) as con, con.cursor() as cur:
            cur.execute(
                f"INSERT INTO {nombre} ({cols_sql}) VALUES "
                f"({', '.join(['%s'] * len(campos))}) RETURNING {t['pk']}",
                vals)
            nuevo = cur.fetchone()[0]
            con.commit()
        return {"id": nuevo}
    except psycopg.Error as e:
        raise HTTPException(422, f"La base rechazó el INSERT: {e.diag.message_primary or e}")


@app.put("/api/tables/{nombre}/rows/{pk}")
def update(nombre: str, pk: int, body: dict):
    """UPDATE genérico de columnas editables por pk."""
    t = _tabla(nombre)
    if t.get("custom"):
        raise HTTPException(400, "tabla de solo metadatos")
    editables = {n: ty for n, ty, _ in _cols_editables(t)}
    campos = {k: v for k, v in body.items() if k in editables}
    if not campos:
        raise HTTPException(400, "sin campos editables")
    sets = ", ".join(f"{k}=%s" for k in campos)
    vals = [_valor_sql(k, editables[k], v) for k, v in campos.items()]
    try:
        with psycopg.connect(_db_url()) as con, con.cursor() as cur:
            cur.execute(f"UPDATE {nombre} SET {sets} WHERE {t['pk']}=%s",
                        vals + [pk])
            if cur.rowcount == 0:
                raise HTTPException(404, "fila no encontrada")
            con.commit()
        return {"ok": True}
    except psycopg.Error as e:
        raise HTTPException(422, f"La base rechazó el UPDATE: {e.diag.message_primary or e}")


@app.delete("/api/tables/{nombre}/rows/{pk}", status_code=204)
def delete(nombre: str, pk: int):
    """DELETE por pk — solo si la tabla es deletable (append-only -> 403).

    bitacora_auditoria y cartas_egresado tienen deletable=False por RN/RF-13;
    el intento devuelve 403 antes de tocar la BD.
    """
    t = _tabla(nombre)
    if not t["deletable"]:
        raise HTTPException(403, "tabla append-only: no se puede borrar")
    try:
        with psycopg.connect(_db_url()) as con, con.cursor() as cur:
            cur.execute(f"DELETE FROM {nombre} WHERE {t['pk']}=%s", (pk,))
            if cur.rowcount == 0:
                raise HTTPException(404, "fila no encontrada")
            con.commit()
    except psycopg.Error as e:
        raise HTTPException(422, f"La base rechazó el DELETE: {e.diag.message_primary or e}")
    return None


@app.get("/api/tables/{nombre}/custom/foto_archivos")
def foto_archivos():
    """Metadatos de fotografia_archivos SIN exponer el BYTEA.

    La tabla guarda la imagen en `contenido` (BYTEA, potencialmente MBs);
    el monitor solo muestra tamano (octet_length) y checksum_sha256 para
    verificar integridad sin transferir el binario.
    """
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT fotografia_id, octet_length(contenido) AS tamano, "
                    "checksum_sha256 FROM fotografia_archivos ORDER BY fotografia_id")
        return [_serializar(dict(r)) for r in cur.fetchall()]


# ---------------------------------------------------------------------------
# Consumo de la API: agregados sobre consumo_api (la escribe el middleware
# de la app — una fila por petición HTTP atendida).
# ---------------------------------------------------------------------------

@app.get("/api/consumo/resumen")
def consumo_resumen(horas: int = Query(24, ge=1, le=24 * 30)):
    """Resumen de consumo de la API en las últimas `horas` horas.

    Devuelve: total de peticiones, top IPs clientes (quién consume), top
    rutas+ método (qué se consume), distribución por método, por status,
    por nodo app y serie por hora. Todo sobre consumo_api — la tabla
    append-only que llena el middleware de la app.
    """
    ventana = "creado_en >= now() - make_interval(hours => %s)"
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        def q(sql, params=(horas,)):
            cur.execute(sql, params)
            return [_serializar(dict(r)) for r in cur.fetchall()]

        cur.execute(f"SELECT count(*) AS total, count(DISTINCT ip_origen) AS ips, "
                    f"count(DISTINCT ruta) AS rutas FROM consumo_api WHERE {ventana}", (horas,))
        total = _serializar(dict(cur.fetchone()))
        return {
            "horas": horas,
            **total,
            "top_ips": q(
                f"SELECT ip_origen::text AS ip, count(*) AS n, "
                f"max(creado_en) AS ultima, count(DISTINCT ruta) AS rutas "
                f"FROM consumo_api WHERE {ventana} GROUP BY ip_origen "
                f"ORDER BY n DESC LIMIT 10"),
            "top_rutas": q(
                f"SELECT metodo, ruta, count(*) AS n, "
                f"count(*) FILTER (WHERE status >= 400) AS errores, "
                f"round(avg(duracion_ms)) AS duracion_media_ms "
                f"FROM consumo_api WHERE {ventana} GROUP BY metodo, ruta "
                f"ORDER BY n DESC LIMIT 15"),
            "por_metodo": q(
                f"SELECT metodo, count(*) AS n FROM consumo_api "
                f"WHERE {ventana} GROUP BY metodo ORDER BY n DESC"),
            "por_status": q(
                f"SELECT status, count(*) AS n FROM consumo_api "
                f"WHERE {ventana} GROUP BY status ORDER BY n DESC LIMIT 10"),
            "por_nodo": q(
                f"SELECT node_id, count(*) AS n FROM consumo_api "
                f"WHERE {ventana} GROUP BY node_id ORDER BY n DESC"),
            "serie_hora": q(
                f"SELECT date_trunc('hour', creado_en) AS hora, count(*) AS n "
                f"FROM consumo_api WHERE {ventana} GROUP BY hora ORDER BY hora"),
        }


# ---------------------------------------------------------------------------
# Utilidades: cuentas OIDC
# ---------------------------------------------------------------------------

# Convención compartida con el seed (database/seed/seed_data_v2.py): los
# usuarios del IdP se llaman oidc.<ROL> y se mapean a un titular semilla por
# rol (los roles de personal ENCARGADO/ADMINISTRADOR no llevan titular).
_OIDC_TITULAR_POR_ROL = {"ESTUDIANTE": "OIDCEST01", "DOCENTE": "DO24001",
                         "EMPLEADO": "EM24001"}
_ROLES = {"ESTUDIANTE", "DOCENTE", "EMPLEADO", "ENCARGADO", "ADMINISTRADOR"}


def _kc_token() -> str:
    """Access token del admin de Keycloak (password grant, admin-cli)."""
    import httpx
    base = os.environ.get("KC_ADMIN_URL", "http://localhost:8081").rstrip("/")
    r = httpx.post(f"{base}/realms/master/protocol/openid-connect/token",
                   data={"grant_type": "password", "client_id": "admin-cli",
                         "username": os.environ.get("KC_ADMIN_USER", "admin"),
                         "password": os.environ.get("KC_ADMIN_PASSWORD", "admin")},
                   timeout=10)
    r.raise_for_status()
    return r.json()["access_token"]


def _kc_users() -> list[dict]:
    """Usuarios oidc.* habilitados del realm (para el sync de cuentas)."""
    import httpx
    base = os.environ.get("KC_ADMIN_URL", "http://localhost:8081").rstrip("/")
    realm = os.environ.get("KC_REALM", "tpi115")
    token = _kc_token()
    r = httpx.get(f"{base}/admin/realms/{realm}/users?max=500",
                  headers={"Authorization": f"Bearer {token}"}, timeout=10)
    r.raise_for_status()
    return [u for u in r.json()
            if u.get("username", "").startswith("oidc.") and u.get("enabled", True)]


def _rol_titular_oidc(username: str):
    """Mapea username oidc.<ROL> -> (rol, identificador_titular_sugerido).

    oidc.estudiante -> ('ESTUDIANTE', 'OIDCEST01'); oidc.encargado ->
    ('ENCARGADO', None) porque el personal no tiene titular asociado.
    Devuelve None si el username no sigue la convención o el rol es inválido.
    """
    if not username.startswith("oidc."):
        return None
    rol = username[5:].upper()
    if rol not in _ROLES:
        return None
    titular = None if rol in ("ENCARGADO", "ADMINISTRADOR") else _OIDC_TITULAR_POR_ROL.get(rol)
    return rol, titular


class CuentaIn(BaseModel):
    """Body del alta manual de cuenta (POST /api/util/cuentas)."""
    sub: str
    rol: str
    titular_identificador: str | None = None
    activa: bool = True


@app.get("/api/util/oidc/users")
def oidc_users():
    """Usuarios oidc.* del IdP y si ya tienen cuenta en la BD.

    Cruza Keycloak (admin API) con la tabla cuentas por sub (el sub del
    IdP es el UUID del usuario). Devuelve por cada usuario: username, sub,
    rol esperado (del username), titular sugerido y la cuenta existente.
    """
    try:
        usuarios = _kc_users()
    except Exception as e:
        raise HTTPException(503, f"Keycloak no responde: {e}")
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT sub, rol, activa FROM cuentas")
        cuentas = {r["sub"]: r for r in cur.fetchall()}
    out = []
    for u in usuarios:
        m = _rol_titular_oidc(u["username"])
        sub = u["id"]
        c = cuentas.get(sub)
        out.append({
            "username": u["username"], "sub": sub,
            "rol_idp": m[0] if m else None,
            "titular_sugerido": m[1] if m else None,
            "cuenta": c,
        })
    return out


@app.post("/api/util/oidc/sync")
def oidc_sync():
    """Upsert de cuentas para los usuarios oidc.* del IdP.

    Para cada usuario oidc.*: resuelve rol+titular por convención, verifica
    que el titular exista, y hace INSERT o UPDATE (rol, activa=TRUE,
    titular_id) en cuentas por sub. Los que no cumplen la convención o cuyo
    titular no existe se reportan en `omitidas` sin abortar el resto.
    """
    try:
        usuarios = _kc_users()
    except Exception as e:
        raise HTTPException(503, f"Keycloak no responde: {e}")
    creadas, actualizadas, omitidas = [], [], []
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        for u in usuarios:
            m = _rol_titular_oidc(u["username"])
            if not m:
                omitidas.append(u["username"])
                continue
            rol, ident = m
            tid = None
            if ident:
                cur.execute("SELECT id FROM titulares WHERE identificador=%s", (ident,))
                r = cur.fetchone()
                if not r:
                    omitidas.append(f"{u['username']} (titular {ident} no existe)")
                    continue
                tid = r["id"]
            elif rol not in ("ENCARGADO", "ADMINISTRADOR"):
                omitidas.append(f"{u['username']} (rol {rol} requiere titular)")
                continue
            cur.execute("SELECT id, rol, activa FROM cuentas WHERE sub=%s", (u["id"],))
            existe = cur.fetchone()
            if existe:
                cur.execute("UPDATE cuentas SET rol=%s, activa=TRUE, titular_id=%s "
                            "WHERE id=%s", (rol, tid, existe["id"]))
                actualizadas.append(u["username"])
            else:
                cur.execute("INSERT INTO cuentas (sub, titular_id, rol) VALUES (%s,%s,%s)",
                            (u["id"], tid, rol))
                creadas.append(u["username"])
        con.commit()
    return {"creadas": creadas, "actualizadas": actualizadas, "omitidas": omitidas}


@app.post("/api/util/cuentas", status_code=201)
def crear_cuenta(body: CuentaIn):
    """Alta manual de una cuenta (sub + rol + titular opcional).

    Roles de personal (ENCARGADO/ADMINISTRADOR) no requieren titular; el
    resto sí (la cuenta se vincula al expediente del titular). 409 si el
    sub ya existe (UNIQUE en cuentas).
    """
    rol = body.rol.upper()
    if rol not in _ROLES:
        raise HTTPException(422, f"rol inválido: {body.rol}")
    tid = None
    if body.titular_identificador:
        with psycopg.connect(_db_url()) as con, con.cursor() as cur:
            cur.execute("SELECT id FROM titulares WHERE identificador=%s",
                        (body.titular_identificador,))
            r = cur.fetchone()
            if not r:
                raise HTTPException(404, f"titular '{body.titular_identificador}' no existe")
            tid = r[0]
    elif rol not in ("ENCARGADO", "ADMINISTRADOR"):
        raise HTTPException(422, f"el rol {rol} requiere titular_identificador")
    try:
        with psycopg.connect(_db_url()) as con, con.cursor() as cur:
            cur.execute("INSERT INTO cuentas (sub, titular_id, rol, activa) "
                        "VALUES (%s,%s,%s,%s) RETURNING id",
                        (body.sub, tid, rol, body.activa))
            nuevo = cur.fetchone()[0]
            con.commit()
        return {"id": nuevo}
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "ya existe una cuenta con ese sub")


# ---------------------------------------------------------------------------
# Utilidades: sesiones de carga para k6 (PNF-01)
# ---------------------------------------------------------------------------

@app.get("/api/util/load_accounts")
def load_accounts():
    """Cuentas estudiante_load_* (sub + titular) para PNF-01.

    El seed crea 40 cuentas de carga con sub 'estudiante_load_NNN' vinculadas
    a titulares sintéticos; son las identidades que usa k6 para la prueba de
    concurrencia (cada VU actúa como un usuario distinto).
    """
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT c.id AS cuenta_id, c.sub, c.rol, t.identificador "
            "FROM cuentas c JOIN titulares t ON t.id = c.titular_id "
            "WHERE c.sub LIKE 'estudiante\\_load\\_%' ESCAPE '\\' ORDER BY c.sub")
        return [_serializar(dict(r)) for r in cur.fetchall()]


class LoadSessionsIn(BaseModel):
    """Body de POST /api/util/load_sessions: TTL y subconjunto opcional de subs."""
    ttl_horas: int = 8
    solo_subs: list[str] | None = None     # subconjunto de subs; None = todas


@app.post("/api/util/load_sessions")
def load_sessions(body: LoadSessionsIn):
    """Crea sesiones {sid} en Redis para las cuentas de carga y escribe
    tests/load/tokens.json en formato {sub: sid}.

    El script k6 (pnf01_concurrencia.js) envía `Cookie: carne_sesion=<sid>.f`
    — la misma credencial que usa el navegador en producción (BFF). Así la
    prueba de carga ejerce el camino real de autenticación sin necesitar un
    IdP. Devuelve cuántas sesiones se crearon y los primeros sids.
    """
    with psycopg.connect(_db_url()) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT c.sub, c.rol FROM cuentas c WHERE c.sub LIKE 'estudiante\\_load\\_%' "
            "ESCAPE '\\' AND c.activa ORDER BY c.sub")
        cuentas = cur.fetchall()
    if body.solo_subs:
        cuentas = [c for c in cuentas if c["sub"] in set(body.solo_subs)]
    if not cuentas:
        raise HTTPException(404, "no hay cuentas de carga (corre el seed primero)")

    r = _redis()
    ttl = body.ttl_horas * 3600
    tokens, sids = {}, []
    for c in cuentas:
        sid = str(uuid.uuid4())
        # Estructura mínima de sesión que espera session_store del backend:
        # sub, rol, jti (único por sesión para logout/revocación).
        data = {"sub": c["sub"], "rol": c["rol"], "jti": str(uuid.uuid4())}
        r.set(f"sesion:{sid}", json.dumps(data), ex=ttl)
        tokens[c["sub"]] = sid
        sids.append(sid)

    path = _tokens_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(tokens, indent=2) + "\n", encoding="utf-8")
    return {"sesiones": len(tokens), "ttl_horas": body.ttl_horas,
            "archivo": str(path), "sids": sids[:5] + (["..."] if len(sids) > 5 else [])}


@app.get("/api/util/tokens")
def tokens_file():
    """Devuelve el contenido actual de tokens.json (para inspección)."""
    path = _tokens_path()
    if not path.exists():
        raise HTTPException(404, "tokens.json aún no generado")
    return JSONResponse(json.loads(path.read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# Frontend estático
# ---------------------------------------------------------------------------

@app.get("/")
def index():
    """Sirve la SPA del monitor (static/index.html)."""
    return FileResponse(STATIC / "index.html")


# Monta /static/* (app.js, style.css) como archivos estáticos.
app.mount("/static", StaticFiles(directory=STATIC), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("MONITOR_PORT", "8090")),
                reload=False)
