#!/usr/bin/env python3
"""seed_data.py (v2) — Poblado masivo sintético reproducible (sección 4.4 del documento v2.0).

Genera el estado inicial realista y voluminoso de la base de datos para las
pruebas de la Etapa 2. NO ejecuta flujos de negocio ni valida errores de
interfaz (eso corresponde a las suites ST/DS de 3.6).

Requisitos (100 % locales, sin servicios externos):
    pip install -r database/seed/requirements-seed.txt

Uso (usuario de MIGRACIONES, nunca app_user — el seed hace TRUNCATE):
    APP_ENTORNO=PRUEBAS SEED_DATABASE_URL=postgresql://migrador:***@host:5432/db \\
        python database/seed/seed_data_v2.py

Variables aceptadas (en orden de prioridad):
    SEED_DATABASE_URL  →  ADMIN_DATABASE_URL  →  DATABASE_URL
Se acepta el esquema SQLAlchemy `postgresql+psycopg://` y se normaliza.

El script se NIEGA a correr si APP_ENTORNO no es PRUEBAS o DESARROLLO, porque
borra los datos y crea cuentas/credenciales de prueba conocidas.

Seguridad de los datos sembrados:
  * Los hashes de credenciales de clientes de servicio se calculan con
    Argon2id real en cada ejecución (nunca se escriben a mano).
  * Las cuentas de personas NO llevan contraseña: viven en el IdP (ver
    acuerdo Etapa 2, sección "Identidad y sesión"). Los `sub` sembrados son
    los identificadores que el IdP de pruebas emitirá.
  * Se crean cuentas para TODOS los roles: ESTUDIANTE, DOCENTE, EMPLEADO,
    ENCARGADO y ADMINISTRADOR.

Datos deterministas (valores FIJOS, no aleatorios) para las pruebas:
  Los registros listados en la tabla "Registros frontera" del documento de la
  sección 3.3 (docs/curso/etapas/etapa2-3.3-dominio-datos.md) y el mapa de stubs en
  `database/stubs/stubs_map.json` (generado por este script).
"""

import base64
import hashlib
import hmac
import json
import os
import random
import secrets
import sys
import unicodedata
import uuid
from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO
from pathlib import Path

import psycopg
from argon2 import PasswordHasher
from argon2.low_level import Type
from faker import Faker
from PIL import Image
from psycopg.types.json import Jsonb

# ----------------------------------------------------------------------------
# Configuración del poblado
# ----------------------------------------------------------------------------
SEMILLA = 20261128
ANIO_CARNET = "26"  # año de emisión (carnet UES: 2 letras + 2 dígitos año + 3 correlativo)

N_TITULARES = 1500          # 1000 ESTUDIANTE + 300 DOCENTE + 200 EMPLEADO
DIA_INICIAL, DIA_FINAL = -20, 30   # franjas: 51 días × 3 franjas = 153
N_CITAS = 600
N_CARNES = 800              # carnés base generados (correlativos 100..899)
N_RENOVADOS = 80            # de ellos, 80 son renovaciones: +80 carnés SUSTITUIDO (900..979)
QR_FIRMA_SECRET = os.environ.get("QR_FIRMA_SECRET") or secrets.token_urlsafe(24)  # aleatorio si no se define; nunca se versiona
VIGENCIA_DIAS = 365         # AJ-11 [SUPUESTO]: vigencia de un año
N_BITACORA = 15000

# Nombres de clientes de servicio según el acuerdo de la Etapa 2 (stubs INT-01/02/03).
SERVICIOS = ["colecturia_test", "biblioteca_test", "proceso_grado_test"]
CLAVE_SERVICIO = os.environ.get("TPI_SERVICIO_SUFijo") or secrets.token_urlsafe(12)  # sufijo aleatorio por ejecucion (o fijo via TPI_SERVICIO_SUFijo); nunca se versiona

# Catálogo institucional externo (INT-07, RN-24): la API guarda CÓDIGOS,
# nunca duplica el catálogo. El catálogo oficial UES vigente es de dos niveles:
# facultad → carrera; no existe nivel escuela.
FACULTAD_PRUEBA = "FIA"
CARRERA_PRUEBA = "I00515"  # Ingeniería de Sistemas Informáticos
CARRERAS_POR_FACULTAD = {
    "FCA": "I00305", "FCE": "L00804", "FCH": "L00406", "FCNM": "L00904",
    "FIA": "I00515", "FJC": "L00201", "FMO": "A00507", "FMOCC": "A00507",
    "FMPC": "I00305", "FOD": "D10701", "FQF": "L10601", "MED": "D00101",
}
FACULTADES = list(CARRERAS_POR_FACULTAD)
CARRERAS = sorted(set(CARRERAS_POR_FACULTAD.values()))

# Escenarios fijos de los stubs externos (INT-01 solvencias, INT-02 multas) por
# identificador de titular. Todo titular no listado responde "solvente"/"sin_multa".
# Contrato completo en database/stubs/stubs_map.json.
STUBS = {
    "ST24075": {"colecturia": "deuda_matricula",    "biblioteca": "sin_multa"},
    "ST24076": {"colecturia": "deuda_mensualidad", "biblioteca": "sin_multa"},
    "ST24077": {"colecturia": "solvente",           "biblioteca": "multa_pendiente"},
    "ST24078": {"colecturia": "timeout",            "biblioteca": "sin_multa"},
}

N_CUENTAS_CARGA = 40   # cuentas estudiante_load_XX para PNF-01 (una por VU)

# ----------------------------------------------------------------------------
# Cuentas del IdP real (OIDC `sub` = UUID de Keycloak) — ya NO hace falta el
# INSERT manual post-seed (ver docs/manuales/riesgos.md §9.2). Fuentes, en orden:
#   1. OIDC_CUENTAS_JSON='[{"sub":"...","rol":"ESTUDIANTE","titular":"ST24001"}]'
#   2. Sync en vivo contra Keycloak si KC_ADMIN_URL/USER/PASSWORD están definidos
#   3. OIDC_SUBS_DEFAULT: subs del realm `tpi115` vigente al 2026-12-05
# ----------------------------------------------------------------------------
_OIDC_TITULAR_POR_ROL = {"ESTUDIANTE": "OIDCEST01", "DOCENTE": "DO24001",
                         "EMPLEADO": "EM24001"}
_OIDC_SUBS_DEFAULT = [
    # realm tpi115 (Keycloak local) — ver secrets/credenciales.md §4
    ("094be4d4-329b-44e1-9351-09479fabf491", "ESTUDIANTE", "OIDCEST01"),  # oidc.estudiante
    ("ce522814-daf5-4bef-92e7-88045318f96f", "ENCARGADO", None),        # oidc.encargado
    ("f8092842-512d-4f6b-9355-d5455cb7d940", "ADMINISTRADOR", None),    # oidc.admin
]
_ROLES_CUENTA = {"ESTUDIANTE", "DOCENTE", "EMPLEADO", "ENCARGADO", "ADMINISTRADOR"}


def _rol_titular_oidc(username: str) -> tuple[str, str | None] | None:
    """Mapea un username `oidc.<rol>` del IdP a (rol, identificador de titular).

    Los usuarios del realm de pruebas se nombran `oidc.estudiante`,
    `oidc.encargado`, etc. ENCARGADO/ADMINISTRADOR no llevan titular
    (ck_cuenta_titular: solo staff puede tener titular_id NULL); el resto
    apunta al titular del IdP de pruebas del mismo rol. Devuelve None si el
    username no sigue la convención o el rol no es válido.
    """
    if not username.startswith("oidc."):
        return None
    rol = username[5:].upper()
    if rol not in _ROLES_CUENTA:
        return None
    return rol, None if rol in ("ENCARGADO", "ADMINISTRADOR") else _OIDC_TITULAR_POR_ROL.get(rol)


def _oidc_desde_keycloak() -> list[tuple[str, str, str | None]] | None:
    """Lista usuarios `oidc.*` del realm vía Admin API (solo stdlib).

    Usa urllib (sin dependencias extra): primero pide un token al
    master-realm con admin-cli, luego lista los usuarios del realm
    configurado. Devuelve None si no hay credenciales admin o si Keycloak
    no responde — el llamador cae al siguiente fallback (defaults).
    """
    import urllib.parse
    import urllib.request

    base = os.environ.get("KC_ADMIN_URL", "http://localhost:8081").rstrip("/")
    user = os.environ.get("KC_ADMIN_USER")
    pwd = os.environ.get("KC_ADMIN_PASSWORD")
    realm = os.environ.get("KC_REALM", "tpi115")
    if not (user and pwd):
        return None
    try:
        data = urllib.parse.urlencode({
            "grant_type": "password", "client_id": "admin-cli",
            "username": user, "password": pwd}).encode()
        req = urllib.request.Request(
            f"{base}/realms/master/protocol/openid-connect/token", data=data)
        with urllib.request.urlopen(req, timeout=10) as r:
            token = json.loads(r.read())["access_token"]
        req = urllib.request.Request(
            f"{base}/admin/realms/{realm}/users?max=200",
            headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=10) as r:
            usuarios = json.loads(r.read())
    except Exception as e:
        print(f"  OIDC: no se pudo consultar Keycloak ({e}); se usan defaults.")
        return None
    out = []
    for u in usuarios:
        m = _rol_titular_oidc(u.get("username", ""))
        if m and u.get("enabled", True):
            out.append((u["id"], m[0], m[1]))
    return out


def _oidc_desde_json() -> list[tuple[str, str, str | None]] | None:
    """Parsea OIDC_CUENTAS_JSON: lista explícita de cuentas del IdP.

    Formato: ' [{"sub":"...","rol":"ESTUDIANTE","titular":"ST24001"}]'.
    Es la fuente preferida porque permite sembrar subs de cualquier IdP
    sin tocar código. Aborta (sys.exit) si el JSON es inválido o un rol no
    pertenece al dominio — mejor fallar que sembrar datos incoherentes.
    """
    crudo = os.environ.get("OIDC_CUENTAS_JSON")
    if not crudo:
        return None
    try:
        filas = json.loads(crudo)
    except json.JSONDecodeError as e:
        sys.exit(f"ABORTADO: OIDC_CUENTAS_JSON no es JSON válido: {e}")
    out = []
    for f in filas:
        rol = str(f.get("rol", "")).upper()
        if rol not in _ROLES_CUENTA:
            sys.exit(f"ABORTADO: rol OIDC inválido '{f.get('rol')}' en OIDC_CUENTAS_JSON")
        out.append((str(f["sub"]), rol, f.get("titular")))
    return out


def cuentas_oidc(cur, id_por_ident: dict) -> list[tuple]:
    """Resuelve las cuentas del IdP y devuelve filas (issuer, sub, titular_id, rol).

    Orden de fuentes: OIDC_CUENTAS_JSON > sync Keycloak > subs por defecto.
    Valida cada fila contra los titulares sembrados: una cuenta cuyo
    `titular` no existe, o cuyo rol exige titular pero no lo tiene, se
    omite con aviso (la constraint ck_cuenta_titular lo rechazaría igual,
    pero así el seed completa en vez de fallar a mitad).
    """
    fuente = "OIDC_CUENTAS_JSON"
    filas = _oidc_desde_json()
    if filas is None:
        filas = _oidc_desde_keycloak()
        fuente = "Keycloak admin API"
    if filas is None:
        filas = _OIDC_SUBS_DEFAULT
        fuente = "defaults (realm tpi115)"

    # El seed puede cargar subs antiguos del realm tpi115; nunca les asigna
    # por accidente el issuer Campus configurado para el runtime.
    issuer = os.environ.get("OIDC_ISSUER", "LOCAL").strip() or "LOCAL"
    out, omitidas = [], []
    for sub, rol, ident in filas:
        tid = id_por_ident.get(ident) if ident else None
        if ident and tid is None:
            omitidas.append(f"{sub} ({rol}→{ident} no existe)")
            continue
        if tid is None and rol not in ("ENCARGADO", "ADMINISTRADOR"):
            omitidas.append(f"{sub} ({rol} sin titular: ck_cuenta_titular)")
            continue
        out.append((issuer, sub, tid, rol))
    for o in omitidas:
        print(f"  OIDC omitida: {o}")
    print(f"  OIDC ({fuente}): {len(out)} cuenta(s) del IdP")
    return out

# Titulares de las cuentas del IdP de pruebas: NO reciben citas aleatorias
# para que sus escenarios (CU-05, emisión, etc.) partan de un estado limpio.
CUENTAS_PRUEBA = {"ST24001", "DO24001", "EM24001", "EN24001", "AD24001",
                  "OIDCEST01"}
# Igual para las cuentas de carga: si ya tuvieran una cita CONFIRMADA, la
# carrera por cupo de PNF-01 quedaría sesgada (uq_cita_confirmada_titular).
CUENTAS_CARGA = {f"LOAD{i:04d}" for i in range(1, N_CUENTAS_CARGA + 1)}
CUENTAS_SIN_CITA = CUENTAS_PRUEBA | CUENTAS_CARGA

# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------
fake = Faker("es_MX")   # Faker no ofrece es_SV; es_MX genera nombres en español
Faker.seed(SEMILLA)
random.seed(SEMILLA)

_ph = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, type=Type.ID)


def hash_credencial(clave: str) -> str:
    """Hash Argon2id real para credenciales de clientes de servicio (RN-21)."""
    return _ph.hash(clave)


def normalizar_url(url: str) -> str:
    """psycopg acepta postgresql://; la config de la app usa postgresql+psycopg://."""
    return url.replace("postgresql+psycopg://", "postgresql://").replace("postgres://", "postgresql://")


def validar_entorno() -> str:
    """Lista blanca: el seed borra datos y crea cuentas conocidas."""
    entorno = os.environ.get("APP_ENTORNO", "").upper()
    if entorno not in ("PRUEBAS", "DESARROLLO"):
        sys.exit(f"ABORTADO: APP_ENTORNO='{entorno}'. El seed solo corre en PRUEBAS o DESARROLLO.")
    url = (os.environ.get("SEED_DATABASE_URL")
           or os.environ.get("ADMIN_DATABASE_URL")
           or os.environ.get("DATABASE_URL"))
    if not url:
        sys.exit("ABORTADO: defina SEED_DATABASE_URL (o ADMIN_DATABASE_URL/DATABASE_URL) "
                 "con el usuario de migraciones, NO app_user.")
    return normalizar_url(url)


def dui_unico(usados: set) -> str:
    """DUI salvadoreño con formato 00000000-0; reintenta si choca."""
    while True:
        d = f"{random.randint(10000000, 99999999)}-{random.randint(0, 9)}"
        if d not in usados:
            usados.add(d)
            return d


def png_foto(seed: int, tam: int = 96) -> bytes:
    """PNG real y decodable (Pillow), color determinista según `seed`."""
    img = Image.new("RGB", (tam, tam), (seed % 256, (seed * 7) % 256, (seed * 13) % 256))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def jpg_foto(seed: int) -> bytes:
    """JPEG real y decodable (Pillow)."""
    img = Image.new("RGB", (96, 96), ((seed * 17) % 256, 90, (seed * 29) % 256))
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def iniciales(nombre: str) -> str:
    """2 letras ASCII mayúsculas (el CHECK de carnes.codigo exige [A-Z])."""
    letras = ""
    for p in nombre.replace(",", " ").split():
        if not p[:1].isalpha():
            continue
        c = unicodedata.normalize("NFKD", p[0]).encode("ascii", "ignore").decode()[:1].upper()
        if c.isalpha() and c.isascii():
            letras += c
        if len(letras) == 2:
            break
    return (letras + "XX")[:2]


def codigo_carnet(nombre: str, seq: int) -> str:
    """Formato carné UES: 2 letras + año(2) + correlativo(3) — cumple el CHECK."""
    return f"{iniciales(nombre)}{ANIO_CARNET}{seq:03d}"


def qr_payload(codigo: str, nombre: str, tipo: str, venc: date) -> str:
    """Contenido QR v1 (AJ-18): datos mínimos + firma HMAC-SHA256 truncada a 16 bytes."""
    base = f"1|{codigo}|{venc.isoformat()}"
    firma = base64.urlsafe_b64encode(
        hmac.new(QR_FIRMA_SECRET.encode(), base.encode(), hashlib.sha256).digest()[:16]
    ).decode().rstrip("=")
    return json.dumps({
        "v": 1, "carne": codigo, "nombre": nombre, "tipo": tipo,
        "vigente_hasta": venc.isoformat(), "emisor": "UES-CARNE", "firma": firma,
    }, ensure_ascii=False, separators=(",", ":"))


# ----------------------------------------------------------------------------
# Titulares
# ----------------------------------------------------------------------------
def titulares_deterministas() -> list[dict]:
    """Registros FIJOS de frontera y soporte a las suites de prueba (3.3.4)."""
    base = dict(telefono="7000-0000", correo=None, direccion=None,
                fecha_nacimiento=date(2000, 1, 1))
    rows = []

    def add(ident, tipo, nombre, fac, esc, car, carta, tcarta,
            estado="ACTIVO", **kw):
        # Mantener deterministas legados del script alineados al catálogo
        # oficial aunque un escenario antiguo todavía pase códigos de tres
        # niveles.
        fac = fac if fac in FACULTADES else FACULTAD_PRUEBA
        esc = None
        car = CARRERAS_POR_FACULTAD[fac] if tipo == "ESTUDIANTE" else None
        rows.append(dict(identificador=ident, tipo=tipo, estado=estado,
                         nombre_completo=nombre, facultad_codigo=fac,
                         escuela_codigo=esc, carrera_codigo=car,
                         tipo_carta=tcarta, carta_referencia=carta,
                         **{**base, **kw}))

    # --- cuentas del IdP de pruebas: una por rol (ST/DO/EM/EN/AD) ---
    add("ST24001", "ESTUDIANTE", "Estudiante Prueba", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00001", "NUEVO_INGRESO")
    # Titular del login OIDC real (oidc.estudiante -> sub del realm tpi115);
    # antes se insertaba a mano tras cada seed (ver riesgos.md §9.2).
    add("OIDCEST01", "ESTUDIANTE", "Estudiante OIDC", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-OIDC1", "NUEVO_INGRESO")
    add("DO24001", "DOCENTE",     "Docente Prueba",    FACULTAD_PRUEBA, None, None,
        "CC-2026-00001", "CONTRATACION")
    add("EM24001", "EMPLEADO",    "Empleado Prueba",   FACULTAD_PRUEBA, None, None,
        "CC-2026-00002", "CONTRATACION")
    add("EN24001", "EMPLEADO",    "Encargado Prueba",  FACULTAD_PRUEBA, None, None,
        "CC-2026-00003", "CONTRATACION")
    add("AD24001", "EMPLEADO",    "Administrador Prueba", FACULTAD_PRUEBA, None, None,
        "CC-2026-00004", "CONTRATACION")

    # --- frontera RN-18 / EF-13 (carta de egresado y calidad académica) ---
    nac = date(1998, 5, 4)
    for ident, cum_nom in [("EG24069", "6.9"), ("EG24070", "7.0"),
                           ("EG24071", "7.1"), ("EG24072", "Sin Cum")]:
        add(ident, "ESTUDIANTE", f"Egresado {cum_nom}", FACULTAD_PRUEBA,
            None, CARRERA_PRUEBA, f"CNI-2024-{ident[2:]}", "NUEVO_INGRESO",
            fecha_nacimiento=nac)
    add("ST24074", "ESTUDIANTE", "Estudiante Cum 9", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00074", "NUEVO_INGRESO")

    # --- RN-11: titular inactivo ---
    add("IN24076", "ESTUDIANTE", "Titular Inactivo", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2024-00076", "NUEVO_INGRESO", estado="INACTIVO")

    # --- escenarios de stub externo (INT-01/INT-02) ---
    for ident, nom in [("ST24075", "Deuda Matricula"), ("ST24076", "Deuda Mensualidad"),
                       ("ST24077", "Multa Biblioteca"), ("ST24078", "Timeout Colecturia")]:
        add(ident, "ESTUDIANTE", f"Estudiante {nom}", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
            f"CNI-2026-{ident[-3:]}", "NUEVO_INGRESO")

    # --- caminos felices de emisión/renovación y casos de carné ---
    add("ST24079", "ESTUDIANTE", "Estudiante Foto Cargada", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00079", "NUEVO_INGRESO")    # foto CARGADA sin confirmar (CU-06/FA-2a)
    add("ST24080", "ESTUDIANTE", "Estudiante Emision Feliz", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00080", "NUEVO_INGRESO")   # foto CONFIRMADA, sin carné
    add("ST24081", "ESTUDIANTE", "Carnet Vencido Por Fecha", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2025-00081", "NUEVO_INGRESO")   # carné EMITIDO con fecha_vencimiento pasada (RN-16)
    add("ST24082", "ESTUDIANTE", "Carnet Anulado", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2025-00082", "NUEVO_INGRESO")   # carné ANULADO

    # --- frontera de dominio académico y cuota (RN-04, RN-17/18) ---
    add("SC00001", "ESTUDIANTE", "Cum Minimo Cero", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00001", "NUEVO_INGRESO")   # cum = 0.0
    add("SC00002", "ESTUDIANTE", "Cum Maximo Diez", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00002", "NUEVO_INGRESO")   # cum = 10.0
    add("ST00003", "ESTUDIANTE", "Cuota Cero", FACULTAD_PRUEBA, None, CARRERA_PRUEBA,
        "CNI-2026-00003", "NUEVO_INGRESO")   # cuota_mensual = 0.00
    return rows


def titulares_carga() -> list[dict]:
    """Cuentas de carga para PNF-01: un estudiante ACTIVO por VU, sin citas
    previas, con sub determinista `estudiante_load_XX` (IdP de pruebas)."""
    return [dict(
        identificador=f"LOAD{i:04d}", tipo="ESTUDIANTE", estado="ACTIVO",
        nombre_completo=f"Estudiante Carga {i:02d}",
        fecha_nacimiento=date(2000, 1, 1), telefono=None, correo=None,
        direccion=None, facultad_codigo=FACULTAD_PRUEBA, escuela_codigo=None,
        carrera_codigo=CARRERA_PRUEBA, tipo_carta="NUEVO_INGRESO",
        carta_referencia=f"CNI-2026-{90000 + i}")
        for i in range(1, N_CUENTAS_CARGA + 1)]


# (calidad, cum, carrera_finalizada) fijos por estudiante; el resto sale de la regla
ACADEMICOS_DET = {
    "ST24001": ("ESTUDIANTE", 8.5, False),
    "OIDCEST01": ("ESTUDIANTE", 8.5, False),
    "EG24069": ("EGRESADO", 6.9, True),
    "EG24070": ("EGRESADO", 7.0, True),
    "EG24071": ("EGRESADO", 7.1, True),
    "EG24072": ("EGRESADO", None, True),     # EF-13: CUM ausente es estado válido
    "ST24074": ("ESTUDIANTE", 9.0, False),
    "IN24076": ("ESTUDIANTE", 8.5, False),
    "SC00001": ("ESTUDIANTE", 0.0, False),
    "SC00002": ("ESTUDIANTE", 10.0, False),
    "ST00003": ("ESTUDIANTE", 7.7, False),
}
CUOTA_DET = {"ST24001": 25.00, "ST00003": 0.00}

# Titulares "listos para emisión" (RN-11): foto CONFIRMADA vigente.
# ST24079 queda con foto CARGADA a propósito (CU-06/FA-2a).
FOTO_FORZADA = {
    "ST24001": ("CONFIRMADA", "TOMA_PRESENCIAL"),
    "OIDCEST01": ("CONFIRMADA", "TOMA_PRESENCIAL"),
    "DO24001": ("CONFIRMADA", "TOMA_PRESENCIAL"),
    "EM24001": ("CONFIRMADA", "TOMA_PRESENCIAL"),
    "ST24079": ("CARGADA", "CARGA_PREVIA"),
    "ST24080": ("CONFIRMADA", "TOMA_PRESENCIAL"),
    "ST24081": ("CONFIRMADA", "TOMA_PRESENCIAL"),
    "ST24082": ("CONFIRMADA", "TOMA_PRESENCIAL"),
}


def datos_academicos_para(titular: dict) -> tuple:
    """Devuelve (calidad, cum, carrera_finalizada, cuota_mensual); solo estudiantes.

    Primero busca una entrada fija en ACADEMICOS_DET (los titulares frontera
    de las pruebas necesitan valores exactos: CUM 6.9 vs 7.0 para el borde
    de la carta, CUM NULL para EF-13). Si no hay fija, sortea valores
    realistas: ~90% ESTUDIANTE, ~7% EGRESADO, ~3% GRADUADO, con rangos de
    CUM acordes a cada calidad. La cuota mensual cae en $15–$120 salvo los
    casos fijos de CUOTA_DET (ST00003 con cuota 0 para el borde RN-04).
    """
    det = ACADEMICOS_DET.get(titular["identificador"])
    if det:
        calidad, cum, finalizada = det
    else:
        r = random.random()
        calidad = "ESTUDIANTE" if r < 0.90 else ("EGRESADO" if r < 0.97 else "GRADUADO")
        if calidad == "ESTUDIANTE":
            cum, finalizada = round(random.uniform(0.0, 10.0), 1), random.random() < 0.05
        elif calidad == "EGRESADO":
            cum, finalizada = round(random.uniform(5.0, 10.0), 1), True
        else:
            cum, finalizada = round(random.uniform(7.0, 10.0), 1), True
    cuota = CUOTA_DET.get(titular["identificador"], round(random.uniform(15.0, 120.0), 2))
    return (calidad, cum, finalizada, cuota)


def generar_titulares() -> list[dict]:
    """Genera la población completa de titulares: deterministas + aleatorios.

    Primero incluye todos los registros fijos (cuentas de prueba por rol,
    titulares frontera RN-18/EF-13, escenarios de stub, caminos felices de
    emisión, cuentas de carga PNF-01) y luego completa hasta los objetivos
    por tipo: 1000 ESTUDIANTE + 300 DOCENTE + 200 EMPLEADO = 1500 titulares.

    Los aleatorios usan Faker es_MX (nombres en español) con datos coherentes
    por tipo: ESTUDIANTE lleva carrera; DOCENTE y EMPLEADO solo facultad
    (catálogo UES de dos niveles). ~3% quedan INACTIVO (RN-11).
    Todo es determinista: Faker.seed(SEMILLA) + random.seed(SEMILLA).
    """
    det = titulares_deterministas() + titulares_carga()
    usados = {t["identificador"] for t in det}
    n_det = {"ESTUDIANTE": 0, "DOCENTE": 0, "EMPLEADO": 0}
    for t in det:
        n_det[t["tipo"]] += 1
    objetivos = {"ESTUDIANTE": 1000, "DOCENTE": 300, "EMPLEADO": 200}

    def aleatorio(tipo):
        """Un titular sintético coherente con las reglas RN-03/RN-04:
        estudiante → carrera + carta de nuevo ingreso;
        docente/empleado → facultad + carta de contratación."""
        nombre = fake.name()
        fac = random.choice(FACULTADES)
        if tipo == "ESTUDIANTE":
            escuela = None
            carrera = CARRERAS_POR_FACULTAD[fac]
            carta, tcarta = f"CNI-2026-{random.randint(10000, 99999)}", "NUEVO_INGRESO"
        else:
            escuela, carrera = None, None
            carta, tcarta = f"CC-2026-{random.randint(10000, 99999)}", "CONTRATACION"
        return dict(
            identificador=dui_unico(usados), tipo=tipo,
            estado="INACTIVO" if random.random() < 0.03 else "ACTIVO",
            nombre_completo=nombre[:150],
            fecha_nacimiento=fake.date_of_birth(minimum_age=17, maximum_age=70),
            telefono=fake.numerify("####-####"), correo=fake.email()[:150],
            direccion=fake.address()[:200], facultad_codigo=fac,
            escuela_codigo=escuela, carrera_codigo=carrera,
            tipo_carta=tcarta, carta_referencia=carta)

    rows = list(det)
    for tipo, objetivo in objetivos.items():
        rows += [aleatorio(tipo) for _ in range(objetivo - n_det[tipo])]
    return rows


_ROL_FIJO = {"ST24001": "ESTUDIANTE", "DO24001": "DOCENTE", "EM24001": "EMPLEADO",
             "EN24001": "ENCARGADO", "AD24001": "ADMINISTRADOR"}
_SUB_FIJO = {"ST24001": "estudiante_test", "DO24001": "docente_test",
             "EM24001": "empleado_test", "EN24001": "encargado_test",
             "AD24001": "admin_test"}


def rol_para(titular: dict) -> str:
    """Rol RBAC de la cuenta del titular (RF-01, RN-13).

    Los titulares de prueba tienen rol fijo (_ROL_FIJO: p. ej. EN24001 es
    ENCARGADO aunque su tipo sea EMPLEADO — así una misma persona puede
    probar los tres roles de ventanilla). Del resto, ~2% de los EMPLEADO
    reciben rol ENCARGADO para tener staff adicional; el resto hereda su
    tipo (ESTUDIANTE/DOCENTE/EMPLEADO).
    """
    ident = titular["identificador"]
    if ident in _ROL_FIJO:
        return _ROL_FIJO[ident]
    if titular["tipo"] == "EMPLEADO" and random.random() < 0.02:
        return "ENCARGADO"
    return titular["tipo"]


def sub_para(titular: dict) -> str:
    """`sub` OIDC sintético para la cuenta del titular.

    Los de prueba usan sub legibles (_SUB_FIJO: 'estudiante_test', etc.) para
    que los tests y la demo puedan predecirlos; las cuentas de carga usan
    'estudiante_load_XX'; el resto deriva del identificador
    ('sub_st24001', 'sub_dui_...' — determinista porque el identificador
    DUI ya es único).
    """
    ident = titular["identificador"]
    if ident in _SUB_FIJO:
        return _SUB_FIJO[ident]
    if ident.startswith("LOAD"):
        return f"estudiante_load_{ident[4:]}"
    return "sub_" + "".join(c if c.isalnum() else "_" for c in ident.lower())


# ----------------------------------------------------------------------------
# Franjas y citas (RN-15: cupo; la carrera por el último cupo es el caso PNF-01)
# ----------------------------------------------------------------------------
HORARIOS = [(time(8, 0), time(10, 0)), (time(10, 0), time(12, 0)), (time(14, 0), time(16, 0))]


def idx_fija(dia: int, hi: time) -> int:
    """Posición de la franja (día relativo a hoy, hora) dentro de la lista `franjas`."""
    return (dia - DIA_INICIAL) * len(HORARIOS) + [h for h, _ in HORARIOS].index(hi)


def generar_franjas(hoy: date) -> list[tuple]:
    """(fecha, hora_inicio, hora_fin, cupo_max, cupos_ocupados, activo).

    Dos franjas FUTURAS quedan fijas para las pruebas de cupo (día +2):
      idx_fija(2, 08:00) -> cupo 1 (se llena con 1 cita: ERR_SIN_CUPO al siguiente)
      idx_fija(2, 10:00) -> cupo 5 con 2 ocupados (quedan 3 libres)
    """
    franjas = []
    for d in range(DIA_INICIAL, DIA_FINAL + 1):
        for hi, hf in HORARIOS:
            if d == 2 and hi == time(8, 0):
                fila = (hoy + timedelta(days=d), hi, hf, 1, 0, True)    # LLENA
            elif d == 2 and hi == time(10, 0):
                fila = (hoy + timedelta(days=d), hi, hf, 5, 0, True)    # CON_CUPO
            else:
                cupo = random.randint(3, 8)
                ocup = cupo if random.random() < 0.10 else random.randint(0, cupo // 2)
                fila = (hoy + timedelta(days=d), hi, hf, cupo, ocup, True)
            franjas.append(fila)
    return franjas


def generar_citas(titulares_activos: list[int], franjas: list[tuple],
                  cuenta_por_tid: dict, hoy: date) -> tuple[list[tuple], list[int]]:
    """Devuelve (filas de citas, cupos_ocupados final por franja).

    Solo estados CONFIRMADA/ATENDIDA consumen cupo (RN-15). Las dos franjas
    fijas quedan 'reservadas': no reciben citas aleatorias extra.
    """
    n = len(franjas)
    cupo = [f[3] for f in franjas]
    ocupado = [f[4] for f in franjas]
    reservadas = {idx_fija(2, time(8, 0)), idx_fija(2, time(10, 0))}

    citas = []
    confirmadas = set()

    def agregar(tid, i, estado):
        """Intenta insertar una cita respetando las reglas RN-15:
        una sola CONFIRMADA por titular y cupo disponible en la franja.
        Devuelve False si la regla la rechaza (el caller reintenta con otra)."""
        if estado == "CONFIRMADA" and tid in confirmadas:
            return False
        if estado in ("CONFIRMADA", "ATENDIDA") and ocupado[i] >= cupo[i]:
            return False
        f = franjas[i]
        sol = datetime.combine(f[0] - timedelta(days=random.randint(1, 5)),
                               time(random.randint(7, 17)), tzinfo=timezone.utc)
        if estado == "ATENDIDA":
            base = datetime.combine(f[0], f[1], tzinfo=timezone.utc)
            limite = datetime.combine(f[0], f[2], tzinfo=timezone.utc)
            aten = min(base + timedelta(minutes=random.randint(0, 110)), limite)
        else:
            aten = None
        citas.append((tid, i, estado, sol, aten, cuenta_por_tid.get(tid)))
        if estado == "CONFIRMADA":
            confirmadas.add(tid)
        if estado in ("CONFIRMADA", "ATENDIDA"):
            ocupado[i] += 1
        return True

    # Citas deterministas sobre las franjas fijas (día +2), con titulares
    # aleatorios del final de la lista (nunca las cuentas de prueba).
    reserva = titulares_activos[-3:]
    agregar(reserva[0], idx_fija(2, time(8, 0)), "CONFIRMADA")    # LLENA: 1/1
    agregar(reserva[1], idx_fija(2, time(10, 0)), "CONFIRMADA")   # CON_CUPO: 2/5
    agregar(reserva[2], idx_fija(2, time(10, 0)), "CONFIRMADA")

    fut_libres = [i for i in range(n)
                  if franjas[i][0] > hoy and i not in reservadas and ocupado[i] < cupo[i]]
    pasadas = [i for i in range(n) if franjas[i][0] <= hoy]

    intentos = 0
    while len(citas) < N_CITAS and intentos < N_CITAS * 60:
        intentos += 1
        tid = random.choice(titulares_activos)
        if random.random() < 0.65 and fut_libres:
            # franja futura: solo CONFIRMADA (nadie "asistió" a una cita futura)
            i = random.choice(fut_libres)
            if not agregar(tid, i, "CONFIRMADA"):
                continue
            if ocupado[i] >= cupo[i] and i in fut_libres:
                fut_libres.remove(i)
        else:
            i = random.choice(pasadas)
            estado = random.choices(["ATENDIDA", "CONFIRMADA", "CANCELADA", "NO_ASISTIO"],
                                    [40, 15, 25, 20])[0]
            agregar(tid, i, estado)
    return citas, ocupado


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main() -> None:
    """Punto de entrada del seed: valida entorno, genera datos y los inserta.

    Flujo: valida APP_ENTORNO + DATABASE_URL → genera titulares/franjas/citas
    en memoria → TRUNCATE idempotente → inserta en orden de dependencias FK
    (titulares → cuentas → servicios → académicos → franjas → citas → fotos →
    carnés → cartas → bitácora) → escribe stubs_map.json + credenciales →
    commit → reporte de volumetría.

    Todo dentro de UNA transacción (con.commit() al final): si algo falla a
    mitad, la BD queda como estaba — el seed es reejecutable sin estados
    intermedios rotos.
    """
    url = validar_entorno()
    hoy = date.today()

    titulares = generar_titulares()
    franjas = generar_franjas(hoy)

    with psycopg.connect(url, autocommit=False) as con, con.cursor() as cur:
        # ---------- limpieza idempotente (solo migrador tiene TRUNCATE) ----------
        cur.execute(
            "TRUNCATE titulares, cuentas, clientes_servicio, datos_academicos, "
            "franjas_atencion, citas_foto, fotografias, fotografia_archivos, "
            "carnes, cartas_egresado, bitacora_auditoria, consumo_api "
            "RESTART IDENTITY CASCADE")
        cur.execute("ALTER SEQUENCE seq_comprobante_cita RESTART")
        cur.execute("ALTER SEQUENCE seq_carta_egresado RESTART")

        # ---------- 1. titulares ----------
        tit_cols = ["identificador", "tipo", "estado", "nombre_completo",
                    "fecha_nacimiento", "telefono", "correo", "direccion",
                    "facultad_codigo", "escuela_codigo", "carrera_codigo",
                    "tipo_carta", "carta_referencia"]
        cur.executemany(
            f"INSERT INTO titulares ({', '.join(tit_cols)}) VALUES "
            f"({', '.join(['%s'] * len(tit_cols))})",
            [[t[c] for c in tit_cols] for t in titulares])
        cur.execute("SELECT id, identificador, tipo, nombre_completo, estado FROM titulares ORDER BY id")
        tit_rows = cur.fetchall()
        id_por_ident = {r[1]: r[0] for r in tit_rows}
        tipo_por_id = {r[0]: r[2] for r in tit_rows}
        nombre_por_id = {r[0]: r[3] for r in tit_rows}

        # ---------- 2. cuentas ----------
        # Las cuentas del IdP real se resuelven antes: cuentas.titular_id es
        # UNIQUE, así que su titular no recibe además la cuenta genérica.
        filas_oidc = cuentas_oidc(cur, id_por_ident)
        tids_oidc = {f[2] for f in filas_oidc if f[2] is not None}
        cur.executemany(
            "INSERT INTO cuentas (sub, titular_id, rol) VALUES (%s, %s, %s)",
            [(sub_para(t), id_por_ident[t["identificador"]], rol_para(t))
             for t in titulares if id_por_ident[t["identificador"]] not in tids_oidc])
        # AJ-09: cuenta de personal sin expediente (CU-04/FA-2a)
        cur.execute("INSERT INTO cuentas (sub, titular_id, rol) VALUES ('staff_test', NULL, 'ENCARGADO')")
        # Cuentas del IdP real (sub UUID de Keycloak) — ver cuentas_oidc()
        cur.executemany(
            "INSERT INTO cuentas (issuer, sub, titular_id, rol) VALUES (%s,%s,%s,%s) "
            "ON CONFLICT (issuer, sub) DO NOTHING",
            filas_oidc)
        cur.execute("SELECT c.id, c.titular_id, c.rol FROM cuentas c WHERE c.titular_id IS NOT NULL")
        cuenta_id_por_tid = {r[1]: r[0] for r in cur.fetchall()}
        cur.execute("SELECT id FROM cuentas WHERE rol IN ('ENCARGADO','ADMINISTRADOR')")
        ids_emisores = [r[0] for r in cur.fetchall()]

        # ---------- 3. clientes de servicio (hashes Argon2id reales) ----------
        # credencial = "svc_<nombre>_<sufijo>"; el hash se calcula en cada ejecución.
        cur.executemany(
            "INSERT INTO clientes_servicio (nombre, credencial_hash, activo) VALUES (%s,%s,%s)",
            [(s, hash_credencial(f"svc_{s}_{CLAVE_SERVICIO}"), True) for s in SERVICIOS]
            + [("servicio_revocado_test",
                hash_credencial(f"svc_servicio_revocado_test_{CLAVE_SERVICIO}"), False)])
        cur.execute("SELECT id, nombre FROM clientes_servicio")
        servicio_por_nombre = {r[1].upper(): r[0] for r in cur.fetchall()}

        # ---------- 4. datos académicos (solo estudiantes; el trigger lo exige) ----------
        acad_rows = []
        for t in titulares:
            if t["tipo"] == "ESTUDIANTE":
                calidad, cum, finalizada, cuota = datos_academicos_para(t)
                acad_rows.append((id_por_ident[t["identificador"]], calidad, cum,
                                  finalizada, cuota))
        cur.executemany(
            "INSERT INTO datos_academicos (titular_id, calidad, cum, carrera_finalizada, cuota_mensual) "
            "VALUES (%s,%s,%s,%s,%s)", acad_rows)

        # ---------- 5. franjas de atención ----------
        cur.executemany(
            "INSERT INTO franjas_atencion (fecha, hora_inicio, hora_fin, cupo_max, cupos_ocupados, activo) "
            "VALUES (%s,%s,%s,%s,%s,%s)", franjas)
        cur.execute("SELECT id FROM franjas_atencion ORDER BY id")
        franja_ids = [r[0] for r in cur.fetchall()]   # mismo orden que `franjas`

        # ---------- 6. citas ----------
        ids_sin_cita = {id_por_ident[i] for i in CUENTAS_SIN_CITA}
        tit_activos = [r[0] for r in tit_rows
                       if r[4] == "ACTIVO" and r[0] not in ids_sin_cita]
        citas, ocupado_final = generar_citas(tit_activos, franjas, cuenta_id_por_tid, hoy)
        cur.executemany(
            "INSERT INTO citas_foto (titular_id, franja_id, estado, solicitada_en, atendida_en, creada_por) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            [(tid, franja_ids[fidx], est, sol, aten, creada_por)
             for tid, fidx, est, sol, aten, creada_por in citas])
        # materializar cupos_ocupados = inicial + citas vigentes (CONFIRMADA/ATENDIDA)
        cur.executemany(
            "UPDATE franjas_atencion SET cupos_ocupados=%s WHERE id=%s",
            [(ocupado_final[i], franja_ids[i]) for i in range(len(franjas))])

        # ---------- 7. fotografías + archivos (Pillow: imágenes reales) ----------
        titulares_con_foto = [t for t in titulares
                              if t["identificador"] in FOTO_FORZADA or random.random() < 0.78]
        random.shuffle(titulares_con_foto)
        presentes = {t["identificador"] for t in titulares_con_foto}
        for t in titulares:                                   # garantizar los forzados
            if t["identificador"] in FOTO_FORZADA and t["identificador"] not in presentes:
                titulares_con_foto.append(t)

        idx_f = 0
        for t in titulares_con_foto:
            n_fotos = 1 if random.random() < 0.82 else (2 if random.random() < 0.85 else 3)
            tid = id_por_ident[t["identificador"]]
            ident = t["identificador"]
            for j in range(n_fotos):
                idx_f += 1
                es_ultima = j == n_fotos - 1                # la vigente; el resto es historial
                formato = "PNG" if random.random() < 0.8 else "JPG"
                blob = png_foto(idx_f * 37 + 11) if formato == "PNG" else jpg_foto(idx_f * 53 + 7)
                if ident in FOTO_FORZADA and j == 0:
                    estado, origen = FOTO_FORZADA[ident]
                else:
                    origen = "TOMA_PRESENCIAL" if random.random() < 0.35 else "CARGA_PREVIA"
                    estado = ("CONFIRMADA" if origen == "TOMA_PRESENCIAL"
                              or random.random() < 0.7 else "CARGADA")
                cur.execute(
                    "INSERT INTO fotografias (titular_id, formato, tamano_bytes, origen, estado, "
                    "es_activa, subida_por, confirmada_en, confirmada_por, ip_origen) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    (tid, formato, len(blob), origen, estado, es_ultima,
                     cuenta_id_por_tid.get(tid),
                     datetime.now(timezone.utc) if estado == "CONFIRMADA" else None,
                     cuenta_id_por_tid.get(tid) if estado == "CONFIRMADA" else None, None))
                fid = cur.fetchone()[0]
                cur.execute(
                    "INSERT INTO fotografia_archivos (fotografia_id, contenido, checksum_sha256) "
                    "VALUES (%s,%s,%s)", (fid, blob, hashlib.sha256(blob).hexdigest()))

        # ---------- 8. carnés ----------
        # foto CONFIRMADA más reciente por titular (la que usa el carné, RN-12)
        cur.execute(
            "SELECT DISTINCT ON (titular_id) titular_id, id FROM fotografias "
            "WHERE estado='CONFIRMADA' ORDER BY titular_id, id DESC")
        foto_por_titular = {r[0]: r[1] for r in cur.fetchall()}

        sin_carne = {id_por_ident[x] for x in
                     ("DO24001", "ST24001", "ST24079", "ST24080", "ST24082")}
        ya_con_carne = {id_por_ident[x] for x in ("EM24001", "ST24081")}
        pool = [r[0] for r in tit_rows
                if r[0] in foto_por_titular and r[0] not in sin_carne
                and r[0] not in ya_con_carne]
        random.shuffle(pool)

        # seq desde 100: los códigos fijos EM26001/ST26081/ST26082 quedan fuera
        # del rango generado y no hay colisión de PK.
        seq_carne = 100

        def carne_fila(tid, tram, estado, emision, venc, monto, codigo=None):
            nonlocal seq_carne
            if codigo is None:
                codigo = codigo_carnet(nombre_por_id[tid], seq_carne)
                seq_carne += 1
            return [codigo, tid, foto_por_titular[tid], tram, estado, emision, venc,
                    monto, qr_payload(codigo, nombre_por_id[tid], tipo_por_id[tid], venc),
                    random.choice(ids_emisores), None]

        carnes_rows = []
        hoy_dt = datetime.now(timezone.utc)
        # EM24001: EMITIDO vigente -> habilita renovación (RN-22: $5.00 docente/empleado)
        tid = id_por_ident["EM24001"]
        carnes_rows.append(carne_fila(tid, "EMISION", "EMITIDO",
                                      hoy_dt - timedelta(days=65), hoy + timedelta(days=300),
                                      0.00, codigo="EM26001"))
        # ST24081: EMITIDO pero con fecha_vencimiento pasada -> RN-16 "sin vigencia"
        tid = id_por_ident["ST24081"]
        carnes_rows.append(carne_fila(tid, "EMISION", "EMITIDO",
                                      hoy_dt - timedelta(days=400), hoy - timedelta(days=35),
                                      0.00, codigo="ST26081"))
        # ST24082: ANULADO (documento anulado, no eliminado)
        tid = id_por_ident["ST24082"]
        carnes_rows.append(carne_fila(tid, "EMISION", "ANULADO",
                                      hoy_dt - timedelta(days=200), hoy + timedelta(days=100),
                                      0.00, codigo="ST26082"))

        # Carnés base: EMITIDO (~90 %) o ANULADO (~10 %); vigencia = emisión + 365 días,
        # por lo que los emitidos hace más de un año quedan vencidos por fecha (RN-16).
        base = pool[:N_CARNES]
        renovados = set(base[:N_RENOVADOS])
        for tid in base:
            tram = "EMISION" if random.random() < 0.6 else "RENOVACION"
            estado = "ANULADO" if (tid not in renovados and random.random() < 0.10) else "EMITIDO"
            emision = hoy_dt - timedelta(days=random.randint(10, 540),
                                         minutes=random.randint(0, 1439))
            venc = emision.date() + timedelta(days=VIGENCIA_DIAS)
            monto = 0.00 if tram == "EMISION" else \
                (3.00 if tipo_por_id[tid] == "ESTUDIANTE" else 5.00)   # RN-22
            carnes_rows.append(carne_fila(tid, tram, estado, emision, venc, monto))
        # Renovaciones: el carné anterior queda SUSTITUIDO y apunta al nuevo (AJ-10).
        seq_carne = 900
        sustituidos = []
        for fila in [f for f in carnes_rows if f[1] in renovados]:
            tid = fila[1]
            em_ant = fila[5] - timedelta(days=VIGENCIA_DIAS)
            ant = carne_fila(tid, "EMISION", "SUSTITUIDO", em_ant,
                             em_ant.date() + timedelta(days=VIGENCIA_DIAS), 0.00)
            fila[3] = "RENOVACION"
            fila[7] = 3.00 if tipo_por_id[tid] == "ESTUDIANTE" else 5.00
            sustituidos.append((ant, fila[0]))
        cur.executemany(
            "INSERT INTO carnes (codigo, titular_id, fotografia_id, tipo_tramite, estado, "
            "fecha_emision, fecha_vencimiento, monto_derecho, datos_qr, emitido_por, ip_origen) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", carnes_rows)
        cur.execute("SELECT codigo, id FROM carnes")
        id_carne = dict(cur.fetchall())
        cur.executemany(
            "INSERT INTO carnes (codigo, titular_id, fotografia_id, tipo_tramite, estado, "
            "fecha_emision, fecha_vencimiento, monto_derecho, datos_qr, emitido_por, ip_origen, "
            "sustituido_por) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [ant + [id_carne[nuevo]] for ant, nuevo in sustituidos])

        # ---------- 9. cartas de egresado (solo EGRESADO + cum>=7 + finalizada) ----------
        cur.execute(
            "SELECT da.titular_id, da.cum FROM datos_academicos da "
            "WHERE da.calidad='EGRESADO' AND da.carrera_finalizada AND da.cum >= 7.0")
        cur.executemany(
            "INSERT INTO cartas_egresado (titular_id, calidad_al_emitir, cum_al_emitir, "
            "fecha_emision, emitida_por) VALUES (%s,'EGRESADO',%s,%s,%s)",
            [(tid, float(cum), datetime.now(timezone.utc) - timedelta(days=random.randint(1, 300)),
              random.choice(ids_emisores))
             for tid, cum in cur.fetchall()])

        # ---------- 10. bitácora de auditoría ----------
        cur.execute("SELECT codigo FROM carnes")
        codigos_carnes = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT id FROM fotografias")
        ids_fotos = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT id FROM citas_foto")
        ids_citas = [r[0] for r in cur.fetchall()]
        ids_titulares = list(id_por_ident.values())
        ids_cuentas = list(cuenta_id_por_tid.values())

        svc_colecturia = servicio_por_nombre["COLECTURIA_TEST"]
        svc_biblioteca = servicio_por_nombre["BIBLIOTECA_TEST"]
        svc_proceso = servicio_por_nombre["PROCESO_GRADO_TEST"]

        # (evento, actor): id de servicio = consulta entrante INT-01/02/03;
        # "cuenta" = acción de un usuario autenticado.
        eventos = (
            [("CONSULTA_CUOTA_MENSUAL", svc_colecturia)] * 3000 +
            [("CONSULTA_SOLVENCIA", "cuenta")] * 1500 +        # INT-01 saliente: actor = Encargado
            [("CONSULTA_MULTAS", "cuenta")] * 1500 +           # INT-02 saliente
            [("CONSULTA_DATOS_ACADEMICOS", svc_proceso)] * 1500 +
            [("CONSULTA_VIGENCIA_CARNE", svc_biblioteca)] * 1500 +
            [("CARNE_EMITIDO", "cuenta")] * 1200 +
            [("FOTO_CONFIRMADA", "cuenta")] * 1000 +
            [("CITA_CONFIRMADA", "cuenta")] * 800 +
            [("CARTA_EGRESADO_EMITIDA", "cuenta")] * 500 +
            [("SESION_INICIADA", "cuenta")] * 1500)
        random.shuffle(eventos)

        bit_rows = []
        for i in range(N_BITACORA):
            evento, actor = eventos[i % len(eventos)]
            if actor == "cuenta":
                actor_c, actor_s = random.choice(ids_cuentas), None
            else:
                actor_c, actor_s = None, actor
            entidad = random.choice(["titulares"] * 4 + ["carnes"] * 3
                                    + ["fotografias"] * 2 + ["citas_foto"])
            eid = {"titulares": random.choice(ids_titulares),
                   "carnes": random.choice(codigos_carnes),
                   "fotografias": random.choice(ids_fotos),
                   "citas_foto": random.choice(ids_citas)}[entidad]
            resultado = "RECHAZO" if random.random() < 0.05 else "EXITO"
            bit_rows.append((actor_c, actor_s, evento, resultado, entidad, str(eid),
                             Jsonb({"origen": "seed", "seq": i}), None,
                             str(uuid.uuid4())))
        cur.executemany(
            "INSERT INTO bitacora_auditoria (actor_cuenta_id, actor_servicio_id, evento, resultado, "
            "entidad, entidad_id, detalle, ip_origen, request_id) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", bit_rows)

        # ---------- stubs_map.json (contrato con los stubs externos INT-01/02) ----------
        salida = Path(__file__).resolve().parents[1] / "stubs" / "stubs_map.json"
        salida.write_text(json.dumps({
            "descripcion": "Mapa determinista de resultados de los stubs INT-01/INT-02 "
                           "(Colecturía: solvencias; Biblioteca: multas) por identificador "
                           "de titular. Todo titular no listado responde 'solvente' y "
                           "'sin_multa'. Generado por seed_data.py — no editar a mano.",
            "escenarios": {
                "solvente": "pago al día en todos los conceptos del trámite",
                "deuda_matricula": "adeuda la matrícula del ciclo ($10.00, RN-07)",
                "deuda_mensualidad": "adeuda mensualidad(es) registrada(s)",
                "multa_pendiente": "multa de biblioteca sin pagar (INT-02)",
                "timeout": "el stub no responde (simula EF-04)",
            },
            "stubs": STUBS,
            "credenciales_servicio":
                "NO incluidas: el seed genera svc_<nombre>_<sufijo_aleatorio> por "
                "ejecucion, guarda solo el hash Argon2id en clientes_servicio y "
                "escribe las credenciales en claro unicamente en "
                "database/secrets/service_credentials.local.txt (gitignored).",
            "procedimiento_credenciales":
                "Generadas por seed_data en cada ejecucion con sufijo aleatorio "
                "(o TPI_SERVICIO_SUFijo para fijarlo); rotar = reejecutar el seed "
                "o regenerar el hash con hash_credencial().",
            "cuentas_idp_pruebas": {
                "estudiante_test": "ST24001", "docente_test": "DO24001",
                "empleado_test": "EM24001", "encargado_test": "EN24001",
                "admin_test": "AD24001",
                "staff_test": "ENCARGADO sin expediente (titular_id NULL, CU-04/FA-2a)",
                "estudiante_load_XX": "LOAD0001..LOAD0040 — 40 estudiantes ACTIVO "
                                      "sin citas previas, una cuenta por VU de PNF-01",
                "oidc.*": "cuentas del IdP real (sub UUID de Keycloak): las "
                          "siembra cuentas_oidc() desde OIDC_CUENTAS_JSON, "
                          "sync KC_ADMIN_* o los subs por defecto del realm",
            },
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        # Credenciales de servicio en claro SOLO en archivo local gitignored (RN-21).
        sec_dir = Path(__file__).resolve().parents[1] / "secrets"
        sec_dir.mkdir(exist_ok=True)
        sec_file = sec_dir / "service_credentials.local.txt"
        sec_file.write_text(
            "# Generado por seed_data — NO comitear ni anexar al documento.\n"
            "# Formato: svc_<nombre>_<sufijo>; el hash Argon2id vive en clientes_servicio.\n"
            + "\n".join([f"{s}=svc_{s}_{CLAVE_SERVICIO}" for s in SERVICIOS]
                        + [f"servicio_revocado_test=svc_servicio_revocado_test_{CLAVE_SERVICIO} (activo=false)"])
            + "\n", encoding="utf-8")
        try:
            os.chmod(sec_file, 0o600)
        except OSError:
            pass

        con.commit()

    # ---------- reporte de volumetría ----------
    print(f"Seed completado (semilla {SEMILLA}, fecha base {hoy})")
    with psycopg.connect(url) as con, con.cursor() as cur:
        for tabla in ("titulares", "cuentas", "clientes_servicio", "datos_academicos",
                      "franjas_atencion", "citas_foto", "fotografias",
                      "fotografia_archivos", "carnes", "cartas_egresado",
                      "bitacora_auditoria"):
            cur.execute(f"SELECT count(*) FROM {tabla}")
            print(f"  {tabla:22s} {cur.fetchone()[0]:>7,d}")
        cur.execute("SELECT estado, count(*) FROM carnes GROUP BY estado ORDER BY 1")
        print("  carnes por estado:", dict(cur.fetchall()))
        cur.execute("SELECT calidad, count(*) FROM datos_academicos GROUP BY calidad ORDER BY 1")
        print("  calidad académica:", dict(cur.fetchall()))
    print(f"  franjas fijas -> LLENA id={franja_ids[idx_fija(2, time(8, 0))]} "
          f"CON_CUPO id={franja_ids[idx_fija(2, time(10, 0))]}")
    print(f"  stubs_map.json -> {salida}")


if __name__ == "__main__":
    main()
