"""Endpoints administrativos: /entorno y /bitacora (solo Administrador, INT-15/17)."""
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import Actor, exigir_admin
from app.db.session import get_db
from app.models.domain import BitacoraAuditoria
from app.services import externals

# Router admin: solo ADMINISTRADOR (exigir_admin en cada endpoint).
router = APIRouter(tags=["admin"])


@router.get("/entorno")
async def entorno(
    response: Response,
    actor: Actor = Depends(exigir_admin),
    db: Session = Depends(get_db),
):
    """Configuración efectiva del entorno (sin secretos).

    Devuelve los parámetros no-sensibles que el admin necesita ver en la
    pantalla Entorno (INT-15): modo internet/intranet, entorno, nodo, modo
    de integración y límites de seguridad. NUNCA incluye tokens, secretos
    ni URLs con credenciales (RNF-10).
    """
    # La configuración es específica del proceso/nodo que atiende esta
    # petición. Evitar que navegadores o proxies reutilicen una instantánea.
    response.headers["Cache-Control"] = "no-store"
    # Disponibilidad declarada de cada sistema externo: en STUB se consulta
    # el escenario vigente del stubs_map (un 'timeout' global simula la caída
    # del sistema → disponible=false); en REAL depende de que la URL esté
    # configurada. Nunca expone tokens ni URLs con credenciales (RNF-10).
    def _integ(nombre: str, url: str) -> dict:
        modo = settings.integracion_modo
        if modo == "STUB" and settings.app_entorno != "PRODUCCION":
            esc = externals.escenario_stubs(nombre)
            return {"modo": modo, "disponible": esc not in ("timeout", "invalido")}
        return {"modo": modo, "disponible": bool(url)}

    return {
        "app_env_mode": settings.app_env_mode,
        "app_entorno": settings.app_entorno,
        "app_fqdn": settings.app_fqdn,
        "app_node_id": settings.app_node_id,
        "integracion_modo": settings.integracion_modo,
        "modo": settings.app_env_mode,
        "cdn_url": settings.vite_cdn_base_url,
        "identidad_url": settings.identidad_api_url or settings.auth_issuer or None,
        "integraciones": {
            "colecturia": _integ("colecturia", settings.colecturia_api_url),
            "biblioteca": _integ("biblioteca", settings.biblioteca_api_url),
            "catalogos": _integ("catalogos", settings.catalogos_api_url),
            "identidad": _integ("identidad", settings.identidad_api_url),
        },
        "foto_max_mb": settings.foto_max_mb,
        "auth_access_ttl_min": settings.auth_access_ttl_min,
        "auth_refresh_ttl_hours": settings.auth_refresh_ttl_hours,
        "rate_login_por_min": settings.rate_login_por_min,
        "rate_api_por_seg": settings.rate_api_por_seg,
    }


@router.get("/bitacora")
async def bitacora(
    actor: Actor = Depends(exigir_admin),
    db: Session = Depends(get_db),
    evento: str | None = Query(None),
    entidad: str | None = Query(None),
    desde: datetime | None = Query(None),
    hasta: datetime | None = Query(None),
    pagina: int = Query(1, ge=1),
    tamano: int = Query(50, ge=1, le=200),
):
    """Consulta paginada y filtrable de la bitácora de auditoría (INT-17).

    Filtros opcionales: ``evento`` (nombre exacto), ``entidad`` (tabla),
    ``desde``/``hasta`` (rango de fechas UTC) y paginación ``pagina``/``tamano``.
    Orden: más reciente primero (id desc) — el admin quiere ver lo último.
    """
    # Se construye la query base ordenada por id descendente (append-only:
    # id creciente = cronológico); los filtros se añaden condicionalmente.
    q = db.query(BitacoraAuditoria).order_by(BitacoraAuditoria.id.desc())
    if evento:
        q = q.filter(BitacoraAuditoria.evento == evento)
    if entidad:
        q = q.filter(BitacoraAuditoria.entidad == entidad)
    if desde:
        q = q.filter(BitacoraAuditoria.creado_en >= desde)
    if hasta:
        q = q.filter(BitacoraAuditoria.creado_en <= hasta)
    total = q.count()
    filas = q.offset((pagina - 1) * tamano).limit(tamano).all()
    return {
        "total": total, "pagina": pagina, "tamano": tamano,
        "items": [{
            # Serialización plana de la bitácora: actor puede ser cuenta,
            # servicio o sistema — se exponen los tres ids y el frontend
            # decide cuál mostrar según cuál no sea null.
            "id": f.id, "creado_en": f.creado_en.isoformat() if f.creado_en else None,
            "evento": f.evento, "resultado": f.resultado, "entidad": f.entidad,
            "entidad_id": f.entidad_id, "detalle": f.detalle,
            "actor_cuenta_id": f.actor_cuenta_id, "actor_servicio_id": f.actor_servicio_id,
            "actor_sistema": f.actor_sistema, "ip_origen": str(f.ip_origen) if f.ip_origen else None,
            "request_id": str(f.request_id) if f.request_id else None,
        } for f in filas],
    }
