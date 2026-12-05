"""Configuración del monitor: tablas gestionables, tipos y referencias.

Cada tabla declara sus columnas en orden de pantalla. `ro` = solo lectura.
`fk` = (tabla, columna_pk, expresión de etiqueta) para mostrar/editar FKs.
`search` = columnas donde el buscador general aplica ILIKE.
"""

TIPOS = {"text", "int", "bigint", "decimal", "bool", "date", "time",
         "datetime", "jsonb", "uuid", "select", "fk"}

# Etiquetas legibles para las tablas de referencia de las FK.
REFS = {
    "titulares": ("id", "identificador || ' — ' || nombre_completo"),
    "cuentas": ("id", "sub || ' (' || rol || ')'"),
    "franjas_atencion": ("id", "to_char(fecha,'YYYY-MM-DD') || ' ' || to_char(hora_inicio,'HH24:MI')"),
    "citas_foto": ("id", "comprobante"),
    "fotografias": ("id", "'foto #' || id || ' (' || estado || ')'"),
    "carnes": ("id", "codigo"),
    "clientes_servicio": ("id", "nombre"),
}

TABLAS = {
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
        "pk": "id", "deletable": True,
        "search": [],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("titular_id", "fk", {"ref": "titulares"}),
            ("formato", "select", {"options": ["JPG", "PNG"]}),
            ("tamano_bytes", "bigint"),   # NOT NULL sin default: editable para altas de prueba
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
            ("datos_qr", "text"),   # NOT NULL sin default: editable para altas de prueba
            ("emitido_por", "fk", {"ref": "cuentas"}),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
            ("modificado_por", "fk", {"ref": "cuentas", "null": True, "ro": True}),
            ("ip_origen", "text", {"ro": True}),
        ],
    },
    "cartas_egresado": {
        "label": "Cartas de egresado", "grupo": "Documentos",
        "pk": "id", "deletable": False,   # append-only por RN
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
    "clientes_servicio": {
        "label": "Clientes de servicio", "grupo": "Integración",
        "pk": "id", "deletable": True,
        "search": ["nombre"],
        "cols": [
            ("id", "bigint", {"ro": True}),
            ("nombre", "text", {"search": True}),
            ("credencial_hash", "text"),   # hash Argon2id (nunca plano); editable para altas de prueba
            ("activo", "bool"),
            ("creado_en", "datetime", {"ro": True}),
            ("modificado_en", "datetime", {"ro": True}),
        ],
    },
    "bitacora_auditoria": {
        "label": "Bitácora de auditoría", "grupo": "Auditoría",
        "pk": "id", "deletable": False,   # append-only por RF-13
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
    # Meta-tabla: fotografia_archivos tiene BYTEA — solo se muestran tamaño y hash.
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

# Orden de los grupos en la UI.
GRUPOS = ["Negocio", "Documentos", "Integración", "Auditoría"]
