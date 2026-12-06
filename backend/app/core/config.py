from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Modo y entorno ---
    app_env_mode: str = "INTRANET"          # INTERNET | INTRANET (RNF-09)
    app_entorno: str = "DESARROLLO"         # PRODUCCION | PRUEBAS | DESARROLLO
    app_fqdn: str = "localhost"
    app_node_id: str = "nodo1"
    acme_email: str = ""

    # --- Topología ---
    nodos_app: str = "app1:8443,app2:8443,app3:8443"

    # --- Base de datos ---
    database_url: str = "postgresql+psycopg://app_user:changeme@localhost:5432/carne_db"
    db_sslmode: str = "prefer"
    db_sslrootcert: str = ""

    # --- Redis ---
    redis_url: str = "redis://localhost:6379/0"
    redis_tls: bool = False
    redis_ca_file: str = ""

    # --- Identidad (INT-04, INT-06, INT-07) ---
    auth_issuer: str = ""
    auth_jwks_url: str = ""
    auth_audience: str = "carne-api"
    auth_client_id: str = "carne-pwa"
    auth_client_secret: str = ""            # BFF: canje del código (AJ-20)
    auth_redirect_uri: str = ""             # redirect_uri OIDC (Keycloak lo exige en /token)
    auth_access_ttl_min: int = 15
    auth_refresh_ttl_hours: int = 8
    session_ttl_seconds: int = 28800
    identidad_api_url: str = ""
    catalogos_api_url: str = ""
    catalogos_api_token: str = ""          # INT-07: credencial de servicio hacia Catálogos
    identidad_cuentas_api_url: str = ""    # INT-06: base REST de cuentas del sistema de identidad
    identidad_api_token: str = ""          # INT-06: credencial de servicio hacia Identidad

    # --- Sistemas externos (INT-01, INT-02) ---
    colecturia_api_url: str = ""
    colecturia_api_token: str = ""
    biblioteca_api_url: str = ""
    biblioteca_api_token: str = ""
    proceso_grado_api_url: str = ""
    proceso_grado_api_token: str = ""
    integracion_modo: str = "STUB"          # REAL | STUB (STUB prohibido en PRODUCCION)
    integracion_timeout_ms: int = 5000
    integracion_reintentos_get: int = 2

    # --- Seguridad y reglas ---
    cors_allowed_origins: str = "https://localhost"
    foto_max_mb: int = 5
    rate_login_por_min: int = 5
    rate_api_por_seg: int = 30
    carne_qr_hmac_secret: str = ""
    arancel_matricula: float = 10.00
    arancel_renovacion_estudiante: float = 3.00
    arancel_renovacion_docente_empleado: float = 5.00
    arancel_primera_emision: float = 0.00
    carne_vigencia_dias: int = 365

    # --- Estáticos ---
    vite_cdn_base_url: str = "/static"

    # compat con el scaffold de Fase 0
    app_name: str = "carne-api"
    node_id: str = "nodo1"
    environment: str = "local"
    service_api_key: str = ""               # dev fallback si no hay clientes_servicio
    session_cookie_name: str = "carne_sesion"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def nodos_app_list(self) -> list[str]:
        return [n.strip() for n in self.nodos_app.split(",") if n.strip()]


settings = Settings()
