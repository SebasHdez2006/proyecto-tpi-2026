"""Configuración del monitor: tablas gestionables, tipos y referencias.

Cada tabla declara sus columnas en orden de pantalla. `ro` = solo lectura.
`fk` = (tabla, columna_pk, expresión de etiqueta) para mostrar/editar FKs.
`search` = columnas donde el buscador general aplica ILIKE.

Este archivo es la lista blanca del CRUD: solo las tablas aquí declaradas
son accesibles vía /api/tables/{nombre}/*. Las append-only
(bitacora_auditoria, cartas_egresado) llevan deletable=False; las de solo
metadatos (fotografia_archivos) llevan custom='foto_archivos'.
"""

# Tipos de columna que entiende el monitor (se mapean a controles HTML y a
# la normalización _valor_sql del backend del monitor).
TIPOS = {"text", "int", "bigint", "decimal", "bool", "date", "time",
         "datetime", "jsonb", "uuid", "select", "fk"}

# Etiquetas legibles para las tablas de referencia de las FK.
# Cada entrada: ref -> (columna_pk, expresión SQL que produce la etiqueta).
# La expresión se usa tanto en _fk_labels (grid) como en /api/refs/{ref}
# (selects del modal). Debe ser texto SQL válido dentro de paréntesis.
REFS = {
    # "7 — María López" / "admin_test (ADMINISTRADOR)" / "2026-02-10 08:00"…
    "titulares": ("id", "identificador || ' — ' || nombre_completo"),
    "cuentas": ("id", "sub || ' (' || rol || ')'"),
    "franjas_atencion": ("id", "to_char(fecha,'YYYY-MM-DD') || ' ' || to_char(hora_inicio,'HH24:MI')"),
    "citas_foto": ("id", "comprobante"),
    "fotografias": ("id", "'foto #' || id || ' (' || estado || ')'"),
    "carnes": ("id", "codigo"),
    "clientes_servicio": ("id", "nombre"),
}

TABLAS = {
    # ------------------------------------------------------------------
    # Negocio: titulares y su datos asociados
    # ------------------------------------------------------------------
    "titulares": {
        "label": "Titulares", "grupo": "Negocio",
        "pk": "id", "deletable": True,
        "search": ["identificador", "nombre_completo", "correo"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("identificador", "text", {"search": True}),
            ("tipo", "select", {"options": ["ESTUDIANTE", "DOCENTE", "EMPLEADO"]}),
            ("estado", "select", {"options": ["ACTIVO", "INACTIVO"]}),
            ("nombre_completo", "text", {"search": True}),
            ("fecha_nacimiento", "date"),
            ("telefono", "text"), ("correo", "text", {"search": True}),
            ("direccion", "text"),
            ("facultad_codigo", "text"), ("escuela_codigo", "text"),
            ("carrera_codigo", "text"),
            ("tipo_carta", "select", {"options": ["NUEVO_INGRESO", "CONTRATACION"]}),
            ("carta_referencia", "text"),
            # Auditoría de la fila: quién/ cuándo / desde qué IP la tocó.
            ("creado_en", "datetime", {"ro": True}),
            ("creado_por", "fk", {"ro": True, "ref": "cuentas"}),
            ("modificado_en", "datetime", {"ro": True}),
            ("modificado_por", "fk", {"ro": True, "ref": "cuentas"}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    "cuentas": {
        "label": "Cuentas", "grupo": "Negocio",
        "pk": "id", "deletable": True,
        "search": ["sub"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("sub", "text", {"search": True}),
            ("titular_id", "fk", {"ref": "titulares", "null": True}),
            ("rol", "select", {"options": ["ESTUDIANTE", "DOCENTE", "EMPLEADO",
                                           "ENCARGADO", "ADMINISTRADOR"]}),
            ("activa", "bool"),
            ("ultimo_acceso_en", "datetime", {"ro": True}),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    "datos_academicos": {
        "label": "Datos académicos", "grupo": "Negocio",
        # pk = titular_id: relación 1:1 con titulares (el titular es la clave).
        "pk": "titular_id", "deletable": True,
        "search": [],
        "cols": [
            ("titular_id", "fk", {"ref": "titulares"}),
            ("calidad", "select", {"options": ["ESTUDIANTE", "EGRESADO", "GRADUADO"]}),
            ("cum", "decimal"),
            ("carrera_finalizada", "bool", {"null": True}),
            ("cuota_mensual", "decimal"),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
            ("modificado_por", "fk", {"ro": True, "ref": "cuentas", "null": True}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    "franjas_atencion": {
        "label": "Franjas de atención", "grupo": "Negocio",
        "pk": "id", "deletable": True,
        "search": [],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("fecha", "date"),
            ("hora_inicio", "time"), ("hora_fin", "time"),
            ("cupo_max", "int"), ("cupos_ocupados", "int"),
            ("activo", "bool"),
            ("creado_en", "datetime", {"ro": True}),
        ],
    },
    "citas_foto": {
        "label": "Citas de foto", "grupo": "Negocio",
        "pk": "id", "deletable": True,
        "search": ["comprobante"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("titular_id", "fk", {"ref": "titulares"}),
            ("franja_id", "fk", {"ref": "franjas_atencion"}),
            ("estado", "select", {"options": ["CONFIRMADA", "ATENDIDA", "CANCELADA", "NO_ASISTIO"]}),
            ("comprobante", "text", {"search": True, "ro": True}),
            ("solicitada_en", "datetime", {"ro": True}),
            ("atendida_en", "datetime", {"ro": True}),
            ("creada_por", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    "fotografias": {
        "label": "Fotografías (meta)", "grupo": "Negocio",
        # Solo metadatos: el binario vive en fotografia_archivos (BYTEA).
        "pk": "id", "deletable": True,
        "search": [],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("titular_id", "fk", {"ref": "titulares"}),
            ("formato", "select", {"options": ["JPG", "PNG"]}),
            # NOT NULL sin default: editable para altas de prueba.
            ("tamano_bytes", "bigint"),
            ("origen", "select", {"options": ["CARGA_PREVIA", "TOMA_PRESENCIAL"]}),
            ("estado", "select", {"options": ["CARGADA", "CONFIRMADA"]}),
            ("es_activa", "bool"),
            ("cita_id", "fk", {"ref": "citas_foto", "null": True, "ro": True}),
            ("subida_por", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("confirmada_en", "datetime", {"ro": True}),
            ("confirmada_por", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
            ("modificado_por", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    # ------------------------------------------------------------------
    # Documentos: carnés y cartas de egresado
    # ------------------------------------------------------------------
    "carnes": {
        "label": "Carnés", "grupo": "Documentos",
        "pk": "id", "deletable": True,
        "search": ["codigo"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("codigo", "text", {"search": True}),
            ("titular_id", "fk", {"ref": "titulares"}),
            ("fotografia_id", "fk", {"ref": "fotografias"}),
            ("tipo_tramite", "select", {"options": ["EMISION", "RENOVACION"]}),
            ("estado", "select", {"options": ["EMITIDO", "SUSTITUIDO", "ANULADO"]}),
            ("sustituido_por", "fk", {"ref": "carnes", "null": True, "ro": True}),
            ("idempotency_key", "uuid", {"ro": True, "null": True}),
            ("fecha_emision", "datetime", {"ro": True}),
            ("fecha_vencimiento", "date"),
            ("monto_derecho", "decimal"),
            # NOT NULL sin default: editable para altas de prueba.
            ("datos_qr", "text"),
            ("emitido_por", "fk", {"ref": "cuentas"}),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
            ("modificado_por", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    "cartas_egresado": {
        "label": "Cartas de egresado", "grupo": "Documentos",
        # Append-only por RN: una vez emitida no se edita ni se borra.
        "pk": "id", "deletable": False,
        "search": ["numero"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("numero", "text", {"search": True, "ro": True}),
            ("titular_id", "fk", {"ref": "titulares", "ro": True}),
            ("calidad_al_emitir", "text", {"ro": True}),
            ("cum_al_emitir", "decimal", {"ro": True}),
            ("fecha_emision", "datetime", {"ro": True}),
            ("idempotency_key", "uuid", {"ro": True, "null": True}),
            ("emitida_por", "fk", {"ref": "cuentas", "ro": True}),
            ("ip_origen", "text", {"ro": True}),
            ("creado_en", "datetime", {"ro": True}),
        ],
    },
    # ------------------------------------------------------------------
    # Integración: clientes de servicio externos
    # ------------------------------------------------------------------
    "clientes_servicio": {
        "label": "Clientes de servicio", "grupo": "Integración",
        "pk": "id", "deletable": True,
        "search": ["nombre"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("nombre", "text", {"search": True}),
            # Hash Argon2id de la credencial del servicio (nunca plano);
            # editable para altas de prueba.
            ("credencial_hash", "text"),
            ("activo", "bool"),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
        ],
    },
    # ------------------------------------------------------------------
    # Auditoría: bitácora append-only (RF-13)
    # ------------------------------------------------------------------
    "bitacora_auditoria": {
        "label": "Bitácora de auditoría", "grupo": "Auditoría",
        # Append-only por RF-13: no se edita ni se borra desde el monitor.
        "pk": "id", "deletable": False,
        "search": ["evento", "entidad"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("creado_en", "datetime", {"ro": True}),
            ("actor_cuenta_id", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("actor_servicio_id", "fk", {"ref": "clientes_servicio", "null": True, "ro": True}),
            ("actor_sistema", "text", {"ro": True}),
            ("evento", "text", {"ro": True}),
            ("resultado", "text", {"ro": True}),
            ("entidad", "text", {"ro": True}),
            ("entidad_id", "text", {"ro": True}),
            ("detalle", "jsonb", {"ro": True}),
            ("ip_origen", "text", {"ro": True}),
            ("request_id", "uuid", {"ro": True}),
        ],
    },
    # ------------------------------------------------------------------
    # Consumo: una fila por petición HTTP atendida por la API (la escribe el
    # middleware de la app). Append-only: no se edita ni se borra.
    # ------------------------------------------------------------------
    "consumo_api": {
        "label": "Consumo de la API", "grupo": "Consumo",
        "pk": "id", "deletable": False,
        "search": ["ruta", "ip_origen", "user_agent"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("creado_en", "datetime", {"ro": True}),
            ("node_id", "text", {"ro": True}),
            ("metodo", "text", {"ro": True}),
            ("ruta", "text", {"ro": True}),
            ("status", "int", {"ro": True}),
            ("duracion_ms", "int", {"ro": True}),
            ("ip_origen", "text", {"ro": True}),
            ("user_agent", "text", {"ro": True}),
            ("request_id", "uuid", {"ro": True}),
        ],
    },
    # Meta-tabla: fotografia_archivos tiene BYTEA — solo se muestran tamaño
    # y hash (custom='foto_archivos' -> endpoint dedicado, no CRUD genérico).
    "fotografia_archivos": {
        "label": "Archivos de foto (meta)", "grupo": "Negocio",
        "pk": "fotografia_id", "deletable": False, "custom": "foto_archivos",
        "search": [],
        "cols": [
            ("fotografia_id", "bigint", {"ro": True}),
            ("tamano", "bigint", {"ro": True}),
            ("checksum_sha256", "text", {"ro": True}),
        ],
    },
}

# Orden de los grupos en la UI (menú lateral).
GRUPOS = ["Negocio", "Documentos", "Integración", "Auditoría", "Consumo"]
