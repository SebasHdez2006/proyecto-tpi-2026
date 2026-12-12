"""Pruebas locales aisladas para el contrato OIDC Campus e INT-07."""
import asyncio
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from starlette.responses import Response

_BACKEND = Path(__file__).resolve().parents[2] / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.api.v1.routers import sesion as sesion_router  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.errors import ApiError  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app import main as app_main  # noqa: E402
from app.services import externals, session_store, util  # noqa: E402


def _campus_settings(monkeypatch):
    values = {
        "app_env_mode": "INTRANET",
        "identidad_api_url": "https://campus.test/oidc",
        "auth_issuer": "https://campus.test",
        "auth_jwks_url": "https://campus.test/.well-known/jwks.json",
        "auth_audience": "grupo-02-app",
        "auth_client_id": "grupo-02-app",
        "auth_client_secret": "unit-test-secret",
        "auth_client_auth_method": "basic",
        "auth_redirect_uri": "https://registro.test:8443/",
        "integracion_timeout_ms": 1000,
        "campus_ca_file": "",
    }
    for key, value in values.items():
        monkeypatch.setattr(settings, key, value)


def test_oidc_inicio_envia_scope_y_no_expone_verifier(monkeypatch):
    _campus_settings(monkeypatch)
    saved = {}

    def save(state, verifier, nonce, binding, ttl):
        saved.update(state=state, verifier=verifier, nonce=nonce,
                     binding=binding, ttl=ttl)
        return True

    monkeypatch.setattr(session_store, "guardar_transaccion_oidc", save)
    response = Response()
    result = asyncio.run(sesion_router.iniciar_oidc(response))
    params = parse_qs(urlparse(result["authorization_url"]).query)

    assert params["scope"] == ["openid profile email"]
    assert params["response_type"] == ["code"]
    assert params["code_challenge_method"] == ["S256"]
    assert params["state"] == [saved["state"]]
    assert params["nonce"] == [saved["nonce"]]
    assert saved["verifier"] not in result["authorization_url"]
    assert "no-store" in response.headers["cache-control"]
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=lax" in response.headers["set-cookie"]


def test_oidc_inicio_forzar_login_pide_cambiar_de_cuenta(monkeypatch):
    _campus_settings(monkeypatch)
    monkeypatch.setattr(session_store, "guardar_transaccion_oidc", lambda *_args: True)

    response = Response()
    result = asyncio.run(sesion_router.iniciar_oidc(
        response, sesion_router.InicioOidcIn(forzar_login=True)))
    params = parse_qs(urlparse(result["authorization_url"]).query)

    assert params["prompt"] == ["login"]


def test_transaccion_oidc_vinculada_y_de_un_solo_uso(monkeypatch):
    class FakeRedis:
        def __init__(self):
            self.data = {}

        def set(self, key, value, ex=None, nx=False):
            if nx and key in self.data:
                return False
            self.data[key] = value
            return True

        def eval(self, _script, _keys, key, binding_hash):
            raw = self.data.get(key)
            if not raw or json.loads(raw)["binding_hash"] != binding_hash:
                return False
            del self.data[key]
            return raw

    redis_fake = FakeRedis()
    monkeypatch.setattr(session_store, "_r", lambda: redis_fake)
    assert session_store.guardar_transaccion_oidc("state-a", "v", "n", "browser-a", 60)
    assert session_store.consumir_transaccion_oidc("state-a", "browser-b") is None
    assert session_store.consumir_transaccion_oidc("state-a", "browser-a") == {
        "verifier": "v", "nonce": "n",
        "binding_hash": session_store.hashlib.sha256(b"browser-a").hexdigest(),
    }
    assert session_store.consumir_transaccion_oidc("state-a", "browser-a") is None


def _signed_id_token(private_key, *, issuer=None, audience=None, nonce="expected-nonce"):
    now = int(time.time())
    return jwt.encode({
        "iss": issuer or "https://campus.test",
        "sub": "campus-sub-1",
        "aud": audience or "grupo-02-app",
        "iat": now,
        "exp": now + 300,
        "nonce": nonce,
        "roles": ["G02_ADMIN"],
    }, private_key, algorithm="RS256", headers={"kid": "campus-key-1"})


def _mock_idp(monkeypatch, token, observed):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"id_token": token, "access_token": "must-not-be-used"}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def post(self, url, *, data, auth, headers):
            observed.update(url=url, data=data, auth=auth, headers=headers)
            return FakeResponse()

    monkeypatch.setattr(sesion_router.httpx, "AsyncClient", lambda **_kwargs: FakeClient())


@pytest.mark.parametrize("bad_claim", ["nonce", "issuer", "audience"])
def test_id_token_invalido_no_autentica(monkeypatch, bad_claim):
    _campus_settings(monkeypatch)
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    claim = {
        "nonce": {"nonce": "wrong-nonce"},
        "issuer": {"issuer": "https://other.test"},
        "audience": {"audience": "another-client"},
    }[bad_claim]
    token = _signed_id_token(private, **claim)
    observed = {}
    _mock_idp(monkeypatch, token, observed)
    monkeypatch.setattr(sesion_router, "_jwks", lambda: SimpleNamespace(
        get_signing_key_from_jwt=lambda _token: SimpleNamespace(key=private.public_key())))

    with pytest.raises(ApiError) as error:
        asyncio.run(sesion_router._canjear_en_idp(
            "one-time-code", "pkce-verifier", settings.auth_redirect_uri,
            "expected-nonce"))
    assert error.value.http == 401
    assert observed["auth"] == ("grupo-02-app", "unit-test-secret")
    assert "client_secret" not in observed["data"]


def test_claims_campus_se_mapean_sin_elevar_roles():
    assert sesion_router._rol_local_campus({"roles": ["G02_ADMIN"]}) == "ADMINISTRADOR"
    assert sesion_router._rol_local_campus({"groups": ["/G02_ENCARGADO"]}) == "ENCARGADO"
    assert sesion_router._rol_local_campus({"realm_access": {"roles": ["DOCENTE"]}}) == "DOCENTE"
    assert sesion_router._rol_local_campus({"roles": ["ROL_DESCONOCIDO"]}) is None
    assert sesion_router._rol_local_campus({"roles": ["G02_ADMIN", "ESTUDIANTE"]}) is None


def test_login_campus_usa_cuenta_local_y_no_permite_replay(monkeypatch):
    _campus_settings(monkeypatch)
    account = SimpleNamespace(id=23, issuer=settings.auth_issuer,
                              sub="campus-sub-admin", rol="ADMINISTRADOR",
                              activa=True, titular_id=None, ultimo_acceso_en=None)
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = account
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    class RateLimitRedis:
        def incr(self, _key):
            return 1
        def expire(self, _key, _ttl):
            return True
    monkeypatch.setattr(app_main, "get_redis", lambda: RateLimitRedis())
    # FastAPI llama a funciones async; el doble devuelve claims con coroutine.
    async def canjear(*_args, **_kwargs):
        return {"id_claims": {"iss": settings.auth_issuer, "sub": account.sub,
                              "roles": ["G02_ADMIN"], "aud": settings.auth_audience}}
    monkeypatch.setattr(sesion_router, "_canjear_en_idp", canjear)
    stored = {}
    monkeypatch.setattr(session_store, "crear_sesion",
                        lambda sid, sub, rol, jti, ttl=None, issuer="LOCAL":
                        stored.update(sid=sid, sub=sub, rol=rol, issuer=issuer))
    monkeypatch.setattr(util, "bitacora", lambda *_args, **_kwargs: None)

    consumed = {"state-campus": {"verifier": "secret-verifier", "nonce": "nonce"}}
    def consume(state, binding):
        if binding != "browser-binding":
            return None
        return consumed.pop(state, None)
    monkeypatch.setattr(session_store, "consumir_transaccion_oidc", consume)

    client = TestClient(app)
    client.cookies.set("carne_oidc_tx", "browser-binding", path="/api/v1/sesion")
    response = client.post("/api/v1/sesion", json={"code": "one-time-code",
                                                   "state": "state-campus"})
    assert response.status_code == 201, response.text
    assert response.json()["rol"] == "ADMINISTRADOR"
    assert set(response.json()) == {"rol", "expira_en"}
    assert stored["issuer"] == settings.auth_issuer
    assert stored["sub"] == account.sub
    assert "HttpOnly" in response.headers["set-cookie"]

    client.cookies.set("carne_oidc_tx", "browser-binding", path="/api/v1/sesion")
    replay = client.post("/api/v1/sesion", json={"code": "one-time-code",
                                                 "state": "state-campus"})
    assert replay.status_code == 401



def test_login_campus_rechaza_rol_distinto_del_rol_local(monkeypatch):
    _campus_settings(monkeypatch)
    account = SimpleNamespace(id=24, issuer=settings.auth_issuer,
                              sub="campus-sub-staff", rol="DOCENTE",
                              activa=True, titular_id=99, ultimo_acceso_en=None)
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = account
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    class RateLimitRedis:
        def incr(self, _key):
            return 1
        def expire(self, _key, _ttl):
            return True
    monkeypatch.setattr(app_main, "get_redis", lambda: RateLimitRedis())
    async def canjear(*_args, **_kwargs):
        return {"id_claims": {"iss": settings.auth_issuer, "sub": account.sub,
                              "roles": ["G02_ADMIN"], "aud": settings.auth_audience}}
    monkeypatch.setattr(sesion_router, "_canjear_en_idp", canjear)
    monkeypatch.setattr(session_store, "consumir_transaccion_oidc",
                        lambda *_args: {"verifier": "v", "nonce": "n"})
    monkeypatch.setattr(session_store, "crear_sesion",
                        lambda *_args, **_kwargs: pytest.fail("no debe abrir sesión"))

    client = TestClient(app)
    client.cookies.set("carne_oidc_tx", "browser-binding", path="/api/v1/sesion")
    response = client.post("/api/v1/sesion", json={"code": "code", "state": "state"})
    assert response.status_code == 403



def test_catalogos_pagina_completo_o_falla(monkeypatch):
    monkeypatch.setattr(settings, "catalogos_api_url", "https://catalogos.test/api/v1/catalogos")
    llamadas = []

    async def get(_url, _token, params, _service, _error, headers_extra=None):
        llamadas.append((params["pagina"], headers_extra))
        page = params["pagina"]
        return {
            "data": [{"codigo": f"F{page}", "nombre": f"Facultad {page}", "activo": True}],
            "meta": {"pagina": page, "por_pagina": 100, "ultima_pagina": 2},
        }

    monkeypatch.setattr(externals, "_get", get)
    rows = asyncio.run(externals._catalogos_paginado("facultades"))
    assert [row["codigo"] for row in rows] == ["F1", "F2"]
    assert [call[0] for call in llamadas] == [1, 2]
    assert all(call[1]["X-API-Key"] == settings.catalogos_api_token for call in llamadas)

    async def missing_last_page(*_args, **_kwargs):
        return {"data": [], "meta": {"pagina": 1}}

    monkeypatch.setattr(externals, "_get", missing_last_page)
    with pytest.raises(ApiError):
        asyncio.run(externals._catalogos_paginado("facultades"))


def test_catalogos_unidades_conserva_prefijo_catalogos(monkeypatch):
    monkeypatch.setattr(settings, "catalogos_api_url",
                        "https://catalogos.test/api/v1/catalogos")

    assert externals._catalogos_endpoint("unidades") == \
        "https://catalogos.test/api/v1/catalogos/unidades"


def test_carreras_se_filtran_por_unidad_padre(monkeypatch):
    consultas = []

    async def get_page(path, params=None):
        params = params or {}
        consultas.append((path, params))
        if path == "unidades" and params["tipo"] == "FACULTAD":
            return [{"id": "uuid-f", "codigo": "FING", "nombre": "Ingeniería",
                     "tipo": "FACULTAD", "activo": True}]
        if path == "unidades" and params["tipo"] == "ESCUELA":
            return [{"id": "uuid-e", "codigo": "EISI", "nombre": "Sistemas",
                     "tipo": "ESCUELA", "activo": True,
                     "unidad_padre_id": "uuid-f"}]
        if path == "carreras":
            return [{"codigo": "ISC", "nombre": "Sistemas", "activo": True,
                     "unidad_id": "uuid-e"}]
        raise AssertionError(f"ruta no esperada: {path}")

    monkeypatch.setattr(externals, "_catalogos_paginado", get_page)
    rows = asyncio.run(externals._carreras_reales("FING", "EISI"))
    assert [row["codigo"] for row in rows] == ["ISC"]
    assert ("unidades", {"tipo": "ESCUELA", "unidad_padre_id": "uuid-f"}) in consultas
    assert ("carreras", {"unidad_id": "uuid-e"}) in consultas


def test_carreras_de_facultad_agrega_las_escuelas(monkeypatch):
    consultas = []

    async def get_page(path, params=None):
        params = params or {}
        consultas.append((path, params))
        if path == "unidades" and params.get("tipo") == "FACULTAD":
            return [{"id": "uuid-f", "codigo": "FING", "nombre": "Ingeniería",
                     "tipo": "FACULTAD", "activo": True}]
        if path == "unidades" and params.get("tipo") == "ESCUELA":
            return [
                {"id": "uuid-e1", "codigo": "EISI", "nombre": "Sistemas",
                 "tipo": "ESCUELA", "activo": True, "unidad_padre_id": "uuid-f"},
                {"id": "uuid-e2", "codigo": "EIE", "nombre": "Eléctrica",
                 "tipo": "ESCUELA", "activo": True, "unidad_padre_id": "uuid-f"},
            ]
        if path == "carreras" and params == {"unidad_id": "uuid-e1"}:
            return [{"id": "uuid-c1", "codigo": "ISC", "nombre": "Sistemas",
                     "activo": True, "unidad_id": "uuid-e1"}]
        if path == "carreras" and params == {"unidad_id": "uuid-e2"}:
            return [{"id": "uuid-c2", "codigo": "IEE", "nombre": "Eléctrica",
                     "activo": True, "unidad_id": "uuid-e2"}]
        raise AssertionError(f"ruta no esperada: {path} {params}")

    monkeypatch.setattr(externals, "_catalogos_paginado", get_page)
    rows = asyncio.run(externals._carreras_reales("FING", None))

    assert [row["codigo"] for row in rows] == ["ISC", "IEE"]
    assert ("carreras", {"unidad_id": "uuid-e1"}) in consultas
    assert ("carreras", {"unidad_id": "uuid-e2"}) in consultas


def test_escuelas_se_filtran_por_codigo_de_facultad(monkeypatch):
    async def get_page(path, params=None):
        assert path == "escuelas"
        assert params is None
        return [
            {"codigo": "EISI", "nombre": "Sistemas", "activo": True,
             "facultad_codigo": "FING"},
            {"codigo": "ECO", "nombre": "Economía", "activo": True,
             "facultad_codigo": "FCE"},
        ]

    monkeypatch.setattr(externals, "_catalogos_paginado", get_page)
    rows = asyncio.run(externals._escuelas_reales("fing"))
    assert [row["codigo"] for row in rows] == ["EISI"]
