"""Configuración de la aplicación vía variables de entorno.

``Settings`` usa ``pydantic-settings``: cada atributo se lee de la variable
de entorno de su nombre en mayúsculas (p. ej. ``database_url`` ←
``DATABASE_URL``), con ``.env`` como respaldo y ``extra="ignore"`` para
tolerar variables ajenas presentes en el entorno.

Regla del proyecto (AGENTS.md): un solo código para internet e intranet —
toda diferencia entre entornos va en variables de entorno y overrides de
``docker-compose``, nunca en bifurcaciones de código (RESTR-09, RNF-09).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Todas las variables de configuración de la API, agrupadas por dominio.

    Los valores por defecto están pensados para desarrollo local; en
    PRODUCCION/INTERNET el despliegue los sobrescribe por entorno.
    """

    # Lee el archivo .env del directorio de trabajo si existe; las variables
    # de entorno del proceso tienen prioridad sobre el archivo.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Modo y entorno ---
    app_env_mode: str = "INTRANET"          # INTERNET | INTRANET (RNF-09)
    # PRODUCCION bloquea los modos STUB en varios puntos del código; PRUEBAS
    # y DESARROLLO permiten simuladores para la demo y el desarrollo.
    app_entorno: str = "DESARROLLO"         # PRODUCCION | PRUEBAS | DESARROLLO
    app_fqdn: str = "localhost"             # dominio público (nginx, certificados)
    app_node_id: str = "nodo1"              # identificador del nodo app1/app2/app3
    acme_email: str = ""                    # correo para Let's Encrypt (solo INTERNET)

    # --- Topología ---
    # Lista de nodos app que nginx balancea en round-robin, separada por
    # comas ("app1:8443,app2:8443,app3:8443"). Demuestra la escalabilidad
    # horizontal del diseño: cualquier nodo puede atender cualquier petición.
    nodos_app: str = "app1:8443,app2:8443,app3:8443"

    # --- Base de datos ---
    # URL SQLAlchemy a PostgreSQL 16 (driver psycopg 3).
    database_url: str = "postgresql+psycopg://app_user:changeme@localhost:5432/carne_db"
    # sslmode del driver: prefer|require|verify-ca|verify-full según el
    # entorno (INTRANET suele usar prefer; INTERNET exige verify-full).
    db_sslmode: str = "prefer"
    # Ruta al certificado raíz si la CA es propia (autofirmada/mkcert).
    db_sslrootcert: str = ""

    # --- Redis ---
    # Redis centralizado para sesiones y rate-limit compartido entre nodos
    # (prohibidas las sticky sessions: cualquier nodo debe poder atender
    # cualquier petición de la misma sesión).
    redis_url: str = "redis://localhost:6379/0"
    # TLS hacia Redis cuando el almacén está en otro host (típico INTERNET).
    redis_tls: bool = False
    redis_ca_file: str = ""                 # CA para verificar el cert de Redis

    # --- Identidad (INT-04, INT-06, INT-07) ---
    auth_issuer: str = ""                   # issuer OIDC del proveedor configurado
    auth_jwks_url: str = ""                 # URL del JWKS para verificar la firma RS256
    auth_audience: str = "carne-api"        # 'aud' esperado en el ID token
    auth_client_id: str = "carne-pwa"       # client_id OIDC del frontend/PWA
    auth_client_secret: str = ""            # BFF: canje del código (AJ-20)
    auth_client_auth_method: str = "post"    # basic | post (según el IdP)
    auth_redirect_uri: str = ""             # redirect_uri OIDC (Keycloak lo exige en /token)
    auth_logout_endpoint: str = ""           # vacío si el IdP no ofrece RP-Initiated Logout
    auth_access_ttl_min: int = 15           # vida del access token (min)
    auth_refresh_ttl_hours: int = 8         # vida de la sesión/refresh (horas)
    session_ttl_seconds: int = 28800        # TTL de sesion:{sid} en Redis (8 h)
    auth_refresh_enabled: bool = False       # Campus no entrega refresh token; volver a autenticar al expirar
    oidc_transaction_ttl_seconds: int = 300  # state/PKCE/nonce de un solo uso
    campus_ca_file: str = ""                # CA adicional para IdP y Catálogos Campus
    identidad_api_url: str = ""             # INT-04: base del IdP para /authorize y /token
    catalogos_api_url: str = ""             # INT-07: catálogo oficial de adscripciones
    catalogos_api_token: str = ""          # INT-07: credencial de servicio hacia Catálogos
    catalogos_api_key_header: str = "X-API-Key"  # cabecera exigida por el proveedor INT-07
    identidad_cuentas_api_url: str = ""    # INT-06: base REST de cuentas del sistema de identidad
    identidad_api_token: str = ""          # INT-06: credencial de servicio hacia Identidad

    # --- Sistemas externos (INT-01, INT-02) ---
    colecturia_api_url: str = ""            # INT-01: solvencia de matrícula/mensualidades
    colecturia_api_token: str = ""
    colecturia_ca_file: str = ""             # CA interna para TLS de Colecturía
    biblioteca_api_url: str = ""            # INT-02: multas de biblioteca
    biblioteca_api_token: str = ""
    proceso_grado_api_url: str = ""         # INT-05: datos académicos (proceso de grado)
    proceso_grado_api_token: str = ""
    # STUB responde desde stubs_map.json sin llamar a los sistemas reales;
    # está PROHIBIDO en PRODUCCION (se valida en varios puntos del código).
    integracion_modo: str = "STUB"          # REAL | STUB (STUB prohibido en PRODUCCION)
    # Lista separada por comas de servicios forzados a REAL aunque el modo
    # global sea STUB (p.ej. "BIBLIOTECA,COLECTURIA"): permite integrar un
    # sistema externo apenas su grupo lo publica, sin esperar a los demás.
    integracion_modo_real: str = ""
    integracion_timeout_ms: int = 5000      # timeout por llamada saliente (ms)
    integracion_reintentos_get: int = 2     # reintentos solo en GET (las escrituras no reintentan)

    # --- Seguridad y reglas ---
    # Orígenes permitidos por CORS, separados por coma ("https://localhost").
    cors_allowed_origins: str = "https://localhost"
    foto_max_mb: int = 5                    # tope de tamaño de foto subida (MB)
    # Límites de tasa por IP (RNF-07): login mucho más estricto que el resto.
    rate_login_por_min: int = 5
    rate_api_por_seg: int = 30
    # Secreto HMAC para firmar el QR del carné (AJ-18): sin él no se puede
    # emitir ni verificar carnés (se genera en el despliegue).
    carne_qr_hmac_secret: str = ""
    # Aranceles del derecho del carné (RN-06/RN-22): 0.00 primera emisión,
    # renovación distinta para estudiante vs docente/empleado.
    arancel_matricula: float = 10.00
    arancel_renovacion_estudiante: float = 3.00
    arancel_renovacion_docente_empleado: float = 5.00
    arancel_primera_emision: float = 0.00
    carne_vigencia_dias: int = 365           # días de vigencia del carné emitido

    # --- Estáticos ---
    vite_cdn_base_url: str = "/static"      # base pública de los estáticos del PWA

    # compat con el scaffold de Fase 0
    app_name: str = "carne-api"              # nombre de la app (OpenAPI, /info)
    node_id: str = "nodo1"                   # alias corto del nodo (logs, /info)
    environment: str = "local"               # etiqueta de entorno heredada del scaffold
    # Fallback de auth por api_key solo para desarrollo cuando aún no hay
    # filas en clientes_servicio (en producción manda siempre la tabla).
    service_api_key: str = ""               # dev fallback si no hay clientes_servicio
    # Nombre de la cookie HttpOnly que porta el sid de sesión (BFF).
    session_cookie_name: str = "carne_sesion"
    # Observabilidad: registrar cada petición en consumo_api (quién consume
    # la API, endpoint, status, IP). Desactivable por entorno si el volumen
    # de escritura en BD fuera un problema.
    consumo_api_log: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS_ALLOWED_ORIGINS como lista limpia (sin vacíos ni espacios)."""
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def nodos_app_list(self) -> list[str]:
        """NODOS_APP como lista de "host:puerto" para el balanceador."""
        return [n.strip() for n in self.nodos_app.split(",") if n.strip()]


# Singleton de configuración: se instancia al importar el módulo para que
# toda la app comparta la misma lectura del entorno.
settings = Settings()
