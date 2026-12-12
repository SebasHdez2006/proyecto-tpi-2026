"""Contextos TLS para las integraciones salientes."""
import ssl

from app.core.config import settings


def trusted_ssl_context() -> ssl.SSLContext:
    """Usa las CA públicas del sistema y añade la CA interna de Campus."""
    context = ssl.create_default_context()
    if settings.campus_ca_file:
        context.load_verify_locations(cafile=settings.campus_ca_file)
    return context


def outbound_tls_verify() -> bool | ssl.SSLContext:
    """Conserva el modo histórico intranet, salvo que haya una CA entregada.

    El IdP y Catálogos usan ``trusted_ssl_context`` siempre. Para el resto de
    las integraciones, INTERNET verifica TLS y las CA configuradas se agregan
    sin reemplazar las raíces públicas del sistema.
    """
    if (settings.app_env_mode == "INTERNET" or settings.campus_ca_file
            or settings.colecturia_ca_file):
        context = trusted_ssl_context()
        if settings.colecturia_ca_file:
            context.load_verify_locations(cafile=settings.colecturia_ca_file)
        return context
    return False
