"""tests/api — pruebas de la API FastAPI sin infraestructura externa.

A diferencia de tests/unit (capa de datos contra PostgreSQL real), esta
suite levanta la app con fastapi.testclient.TestClient y aísla las
dependencias: `get_db` se sustituye por una sesión simulada y
`session_store`/`usuario_actual` se sustituyen cuando haría falta Redis.

Cubre: formato uniforme de errores, endpoints públicos, auth requerida,
sesión STUB (canje sin IdP) y salud degradada. NO cubre lógica de negocio
con BD real — eso lo hacen smoke_e2e.sh y las suites ST/DS.

Ejecutar:  python -m pytest tests/api -v
"""
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

# backend/ debe estar en sys.path para `import app...` igual que en el contenedor.
_BACKEND = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from fastapi.testclient import TestClient  # noqa: E402

from app.core.deps import Actor, usuario_actual  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services import session_store  # noqa: E402


@pytest.fixture()
def client():
    """TestClient de la app real (sin levantar uvicorn)."""
    return TestClient(app)


@pytest.fixture()
def db_mock():
    """Sesión SQLAlchemy simulada: cualquier query devuelve lo configurado."""
    db = MagicMock()
    app.dependency_overrides[get_db] = lambda: db
    yield db
    app.dependency_overrides.pop(get_db, None)


def _actor(rol="ESTUDIANTE", sub="sub_test", cuenta_id=1):
    """Actor de sesión simulado para dependency_overrides[usuario_actual]."""
    return Actor(kind="usuario", sub=sub, rol=rol, cuenta_id=cuenta_id,
                 request_id=uuid.uuid4())


@contextmanager
def _auth(rol="ESTUDIANTE"):
    """Contexto que simula un usuario autenticado con el rol dado."""
    app.dependency_overrides[usuario_actual] = lambda: _actor(rol=rol)
    try:
        yield
    finally:
        app.dependency_overrides.pop(usuario_actual, None)


# ---------------------------------------------------------------------------
# Endpoints públicos
# ---------------------------------------------------------------------------

def test_info_publico(client):
    """GET /info es público y expone identidad del nodo (rotación LB)."""
    r = client.get("/api/v1/info")
    assert r.status_code == 200
    body = r.json()
    for campo in ("app", "node_id", "hostname", "environment", "timestamp"):
        assert campo in body


def test_health_forma_y_checks(client):
    """Sin Redis/Postgres responde 503 'degraded'; con ellos, 200 'ok'.
    En ambos casos el contrato es {status, checks:{redis,database}}."""
    r = client.get("/api/v1/health")
    assert r.status_code in (200, 503)
    body = r.json()
    assert body["status"] in ("ok", "degraded")
    assert set(body["checks"]) == {"redis", "database"}


def test_404_formato_error_uniforme(client):
    """Las rutas inexistentes devuelven el sobre de error estándar."""
    r = client.get("/api/v1/esto-no-existe")
    assert r.status_code == 404
    body = r.json()
    assert body["error_code"] == "ERR_RECURSO_NO_ENCONTRADO"
    assert body["request_id"]
    assert "fecha" in body


def test_request_id_se_propaga(client):
    """El X-Request-Id entrante se refleja en la respuesta (trazabilidad)."""
    r = client.get("/api/v1/info", headers={"X-Request-Id": "test-rid-123"})
    assert r.headers["X-Request-ID"] == "test-rid-123"


def test_cabeceras_seguridad(client):
    """Cabeceras de seguridad mínimas en toda respuesta."""
    r = client.get("/api/v1/info")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"


# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------

def test_sin_credenciales_401(client):
    """Endpoint protegido sin sesión -> 401 ERR_NO_AUTENTICADO."""
    r = client.get("/api/v1/mi-expediente")
    assert r.status_code == 401
    assert r.json()["error_code"] == "ERR_NO_AUTENTICADO"


def test_sesion_actual_con_actor(client, db_mock):
    """Con usuario_actual sustituido, /sesion/actual devuelve sub/rol de la cuenta."""
    db_mock.query.return_value.filter.return_value.first.return_value = \
        SimpleNamespace(titular_id=42, activa=True)
    with _auth(rol="ENCARGADO"):
        r = client.get("/api/v1/sesion/actual")
    assert r.status_code == 200
    body = r.json()
    assert body["rol"] == "ENCARGADO"
    assert body["sub"] == "sub_test"
    assert body["titular_id"] == 42
    assert body["cuenta_activa"] is True


def test_salud_con_db_mock(client, db_mock):
    """GET /salud (solo personal) responde OK con la sesión simulada."""
    r = client.get("/api/v1/salud")
    assert r.status_code == 200
    assert r.json()["estado"] == "OK"
    db_mock.execute.assert_called_once()


# ---------------------------------------------------------------------------
# STUB: canje de sesión sin IdP (solo DESARROLLO/PRUEBAS)
# ---------------------------------------------------------------------------

@pytest.fixture()
def sesion_store_fake(monkeypatch):
    """Sustituye el Almacén de Sesiones (Redis) por un dict en memoria."""
    store = {}
    monkeypatch.setattr(session_store, "crear_sesion",
                        lambda sid, sub, rol, jti, ttl=None, issuer="LOCAL":
                        store.__setitem__(sid, {"issuer": issuer, "sub": sub,
                                                "rol": rol, "jti": jti}))
    monkeypatch.setattr(session_store, "_r", lambda: (_ for _ in ()).throw(
        AssertionError("Redis no debe tocarse en esta prueba")))
    return store


def _cuenta_mock(sub="ST24001", rol="ESTUDIANTE", cuenta_id=7):
    """Fila de cuentas simulada para el canje STUB."""
    return SimpleNamespace(id=cuenta_id, sub=sub, rol=rol, activa=True,
                           titular_id=99, ultimo_acceso_en=None)


def test_sesion_stub_crea_sesion_y_cookies(client, db_mock, sesion_store_fake):
    """POST /sesion en modo STUB canjea `code` como 'sub|verifier' y devuelve cookies."""
    cuenta = _cuenta_mock()
    db_mock.query.return_value.filter.return_value.first.return_value = cuenta

    r = client.post("/api/v1/sesion", json={"code": "ST24001|verifier-x",
                                            "code_verifier": "verifier-x"})
    assert r.status_code == 201
    body = r.json()
    assert body["rol"] == "ESTUDIANTE"
    # La sesión quedó registrada en el store falso con el sub de la cuenta.
    assert any(v["sub"] == "ST24001" for v in sesion_store_fake.values())
    # BFF: solo entrega cookie de sesión local; Campus no entrega refresh token.
    cookies = r.headers.get_list("set-cookie")
    assert any("carne_sesion=" in c for c in cookies)
    assert not any("carne_rt=" in c and "Max-Age=0" not in c for c in cookies)


def test_sesion_stub_cuenta_inexistente_403(client, db_mock, sesion_store_fake):
    """Sub que no existe en cuentas -> 403 ERR_ACCESO_DENEGADO."""
    db_mock.query.return_value.filter.return_value.first.return_value = None
    r = client.post("/api/v1/sesion", json={"code": "NOEXISTE99|v",
                                            "code_verifier": "v"})
    assert r.status_code == 403
    assert r.json()["error_code"] == "ERR_ACCESO_DENEGADO"


def test_sesion_cierre_sin_sesion(client, sesion_store_fake):
    """Cerrar sin cookie no toca Redis y responde logout_url null sin IdP."""
    r = client.post("/api/v1/sesion/cierre", json={})
    assert r.status_code == 200
    assert r.json()["idp_logout_url"] is None
    cookies = r.headers.get_list("set-cookie")
    assert any("carne_oidc_tx=" in c and "Max-Age=0" in c for c in cookies)
