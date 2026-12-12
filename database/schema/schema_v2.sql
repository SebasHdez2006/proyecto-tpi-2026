-- ============================================================================
-- schema.sql — Sistema de Emisión y Renovación de Carné Universitario
-- TPI115 · Grupo 2 · Etapa 2 · Versión 2.0 (sección 4.3 del documento de diseño)
--
-- Motor: PostgreSQL 16 (RESTR-12). Script IDEMPOTENTE: puede reejecutarse.
--
-- Precondición: el rol de aplicación `app_user` ya existe (lo crea el
-- instalador con su contraseña; ver install.sh / 3.2.5). Este script NO crea
-- roles ni contraseñas: los secretos nunca van en el DDL.
--
-- Ejecución: SIEMPRE con el usuario de MIGRACIONES (dueño del esquema),
-- nunca con app_user (app_user no tiene DDL ni TRUNCATE por diseño).
--
-- Convención: cada restricción lleva el ID de la RN/RF que la origina.
-- ============================================================================

DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_user') THEN
        RAISE EXCEPTION 'El rol app_user no existe: créelo con la contraseña del entorno antes de aplicar el DDL (ver install.sh).';
    END IF;
END $$;

-- ============================================================================
-- 1. TITULARES — estudiantes, docentes y empleados registrados (CU-03, RF-02, RF-03)
-- ============================================================================
CREATE TABLE IF NOT EXISTS titulares (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    identificador       VARCHAR(20)  NOT NULL UNIQUE,          -- identificador institucional único (CU-03/FA-3a)
    tipo                VARCHAR(20)  NOT NULL
                        CHECK (tipo IN ('ESTUDIANTE','DOCENTE','EMPLEADO')),          -- dominio de tipos (RF-02)
    estado              VARCHAR(20)  NOT NULL DEFAULT 'ACTIVO'
                        CHECK (estado IN ('ACTIVO','INACTIVO')),                        -- RN-01: inicia Activo
    nombre_completo     VARCHAR(150) NOT NULL,
    fecha_nacimiento    DATE,
    telefono            VARCHAR(30),                        -- RN-19: contacto editable por el titular
    correo              VARCHAR(150),                       -- RN-19
    direccion           VARCHAR(200),                       -- RN-19
    facultad_codigo     VARCHAR(20)  NOT NULL,              -- catálogo externo INT-07 (RN-24: no se duplica)
    escuela_codigo      VARCHAR(20),                        -- legado/compatibilidad; el catálogo oficial vigente es de 2 niveles
    carrera_codigo      VARCHAR(20),                        -- catálogo externo INT-07 (RN-24), bajo la facultad
    tipo_carta          VARCHAR(20)  NOT NULL
                        CHECK (tipo_carta IN ('NUEVO_INGRESO','CONTRATACION')),         -- RN-03
    carta_referencia    VARCHAR(50)  NOT NULL,              -- número de la carta de respaldo (RN-03/RN-04)
    creado_en           TIMESTAMPTZ NOT NULL DEFAULT now(),
    creado_por          BIGINT,                             -- FK->cuentas añadida al final (circular)
    modificado_en       TIMESTAMPTZ,
    modificado_por      BIGINT,                             -- FK->cuentas añadida al final (circular)
    ip_origen           INET,
    -- INT-07 oficial UES: adscripción de 2 niveles (facultad → carrera).
    -- escuela_codigo se conserva nullable para leer datos históricos, pero las
    -- altas nuevas usan carrera para estudiantes y solo facultad para personal.
    CONSTRAINT ck_titular_adscripcion CHECK (
        facultad_codigo IS NOT NULL AND (
            (tipo = 'ESTUDIANTE' AND escuela_codigo IS NULL AND carrera_codigo IS NOT NULL)
            OR (tipo IN ('DOCENTE','EMPLEADO') AND escuela_codigo IS NULL AND carrera_codigo IS NULL)
        )
    ),
    -- RN-03: estudiante -> carta de nuevo ingreso; docente/empleado -> contratación.
    CONSTRAINT ck_titular_tipo_carta CHECK (
        (tipo = 'ESTUDIANTE') = (tipo_carta = 'NUEVO_INGRESO')
    )
);
-- Índices de apoyo: el listado de titulares del staff filtra por tipo+estado
-- y agrupa por facultad (pantallas de gestión y reportes por unidad).
CREATE INDEX IF NOT EXISTS idx_titulares_tipo_estado ON titulares(tipo, estado);
CREATE INDEX IF NOT EXISTS idx_titulares_facultad   ON titulares(facultad_codigo);

-- ============================================================================
-- 2. CUENTAS — enlace entre la identidad externa (OIDC `issuer` + `sub`) y el titular.
--    Rol RBAC de la persona (ETAPA1 §3 / acuerdo de roles).
-- ============================================================================
CREATE TABLE IF NOT EXISTS cuentas (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    issuer              VARCHAR(512) NOT NULL DEFAULT 'LOCAL', -- emisor OIDC; LOCAL solo para datos STUB heredados
    sub                 VARCHAR(255) NOT NULL,              -- 'sub' emitido por el IdP (INT-04)
    titular_id          BIGINT       UNIQUE                 -- NULL solo para personal sin expediente (AJ-09, CU-04/FA-2a)
                        REFERENCES titulares(id) ON DELETE RESTRICT,
    rol                 VARCHAR(20)  NOT NULL
                        CHECK (rol IN ('ESTUDIANTE','DOCENTE','EMPLEADO','ENCARGADO','ADMINISTRADOR')),  -- RF-01, RN-13
    activa              BOOLEAN      NOT NULL DEFAULT TRUE,
    ultimo_acceso_en    TIMESTAMPTZ,
    creado_en           TIMESTAMPTZ  NOT NULL DEFAULT now(),
    modificado_en       TIMESTAMPTZ,
    ip_origen           INET,
    CONSTRAINT uq_cuentas_issuer_sub UNIQUE (issuer, sub),
    CONSTRAINT ck_cuenta_titular CHECK (
        titular_id IS NOT NULL OR rol IN ('ENCARGADO','ADMINISTRADOR')
    )
);

-- RN-21: clientes de servicio autorizados a consumir las APIs ofrecidas
-- (INT-03 cuota mensual -> COLECTURIA, INT-05 datos académicos -> PROCESO_GRADO,
--  INT-08 vigencia de carné -> BIBLIOTECA). La autorización real es la
-- credencial válida + activo=TRUE; el servicio solo valida el hash (Argon2id).
CREATE TABLE IF NOT EXISTS clientes_servicio (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre              VARCHAR(30)  NOT NULL UNIQUE,       -- COLECTURIA | BIBLIOTECA | PROCESO_GRADO (+pruebas)
    credencial_hash     VARCHAR(255) NOT NULL,              -- hash Argon2id/bcrypt, nunca texto plano (RN-21, RNF-04)
    activo              BOOLEAN      NOT NULL DEFAULT TRUE,
    creado_en           TIMESTAMPTZ  NOT NULL DEFAULT now(),
    modificado_en       TIMESTAMPTZ
);

-- FK circular: titulares.creado_por/modificado_por -> cuentas.id
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_constraint WHERE conname = 'fk_titulares_creado_por') THEN
        ALTER TABLE titulares
            ADD CONSTRAINT fk_titulares_creado_por
            FOREIGN KEY (creado_por) REFERENCES cuentas(id) ON DELETE RESTRICT;
    END IF;
    IF NOT EXISTS (SELECT FROM pg_constraint WHERE conname = 'fk_titulares_modificado_por') THEN
        ALTER TABLE titulares
            ADD CONSTRAINT fk_titulares_modificado_por
            FOREIGN KEY (modificado_por) REFERENCES cuentas(id) ON DELETE RESTRICT;
    END IF;
END $$;

-- ============================================================================
-- 3. DATOS ACADÉMICOS — 1:1 solo para titulares ESTUDIANTE (RF-03, RN-02, RN-04,
--    RN-17, RN-18). El trigger impide filas para docentes/empleados.
-- ============================================================================
CREATE TABLE IF NOT EXISTS datos_academicos (
    titular_id          BIGINT PRIMARY KEY
                        REFERENCES titulares(id) ON DELETE RESTRICT,
    calidad             VARCHAR(20)  NOT NULL DEFAULT 'ESTUDIANTE'
                        CHECK (calidad IN ('ESTUDIANTE','EGRESADO','GRADUADO')),  -- RN-02
    cum                 DECIMAL(3,1) CHECK (cum IS NULL OR cum BETWEEN 0.0 AND 10.0),  -- dominio del CUM (AJ-06, aclaración de RF-03); NULL = no registrado (EF-13)
    carrera_finalizada  BOOLEAN,                                                -- RN-18; NULL = no registrado (EF-13, CU-11/FA-3b)
    cuota_mensual       DECIMAL(10,2) NOT NULL CHECK (cuota_mensual >= 0),       -- RN-04: valor de la carta de nuevo ingreso
    creado_en           TIMESTAMPTZ  NOT NULL DEFAULT now(),
    modificado_en       TIMESTAMPTZ,
    modificado_por      BIGINT REFERENCES cuentas(id) ON DELETE RESTRICT,
    ip_origen           INET
);

CREATE OR REPLACE FUNCTION fn_datos_academicos_solo_estudiante()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    t VARCHAR;
BEGIN
    SELECT tipo INTO t FROM titulares WHERE id = NEW.titular_id;
    IF t IS DISTINCT FROM 'ESTUDIANTE' THEN
        RAISE EXCEPTION 'datos_academicos solo aplica a titulares tipo ESTUDIANTE (RN-02/RF-03)';
    END IF;
    RETURN NEW;
END $$;

DROP TRIGGER IF EXISTS tg_datos_academicos_estudiante ON datos_academicos;
CREATE TRIGGER tg_datos_academicos_estudiante
    BEFORE INSERT OR UPDATE ON datos_academicos
    FOR EACH ROW EXECUTE FUNCTION fn_datos_academicos_solo_estudiante();

-- ============================================================================
-- 4. CITAS FOTOGRÁFICAS — franjas de atención con cupo (RN-15, CU-12, RF-06)
-- ============================================================================
CREATE TABLE IF NOT EXISTS franjas_atencion (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fecha               DATE        NOT NULL,
    hora_inicio         TIME        NOT NULL,
    hora_fin            TIME        NOT NULL,
    cupo_max            INTEGER     NOT NULL CHECK (cupo_max > 0),                 -- RN-15
    cupos_ocupados      INTEGER     NOT NULL DEFAULT 0
                        CHECK (cupos_ocupados >= 0 AND cupos_ocupados <= cupo_max), -- RN-15: invariante de cupo
    activo              BOOLEAN     NOT NULL DEFAULT TRUE,
    creado_en           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_franja UNIQUE (fecha, hora_inicio),
    CONSTRAINT ck_franja_horario CHECK (hora_fin > hora_inicio)
);

-- Secuencia del correlativo de comprobantes de cita (CIT-00000001, CIT-00000002...).
-- nextval es seguro bajo concurrencia: dos reservas simultáneas nunca repiten número.
CREATE SEQUENCE IF NOT EXISTS seq_comprobante_cita;

CREATE TABLE IF NOT EXISTS citas_foto (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    titular_id          BIGINT      NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT,
    franja_id           BIGINT      NOT NULL REFERENCES franjas_atencion(id) ON DELETE RESTRICT,
    estado              VARCHAR(20) NOT NULL DEFAULT 'CONFIRMADA'
                        CHECK (estado IN ('CONFIRMADA','ATENDIDA','CANCELADA','NO_ASISTIO')),
    comprobante         VARCHAR(20) NOT NULL UNIQUE
                        DEFAULT ('CIT-' || lpad(nextval('seq_comprobante_cita')::text, 8, '0')),
    solicitada_en       TIMESTAMPTZ NOT NULL DEFAULT now(),
    atendida_en         TIMESTAMPTZ,
    creada_por          BIGINT      REFERENCES cuentas(id) ON DELETE RESTRICT,
    ip_origen           INET
);
-- RN-15 (aclaración AJ-17): a lo sumo una cita vigente (CONFIRMADA) por titular.
CREATE UNIQUE INDEX IF NOT EXISTS uq_cita_confirmada_titular
    ON citas_foto(titular_id) WHERE estado = 'CONFIRMADA';
CREATE INDEX IF NOT EXISTS idx_citas_franja ON citas_foto(franja_id);
CREATE INDEX IF NOT EXISTS idx_citas_titular ON citas_foto(titular_id);

-- ============================================================================
-- 5. FOTOGRAFÍAS — metadatos + archivo en BYTEA (decisión del equipo: sin MinIO;
--    EF-10 se simula con falla controlada del almacén de archivos).
--    RN-05 (atención presencial), RN-10 (borrado condicionado), RN-14 (formato/tamaño).
-- ============================================================================
CREATE TABLE IF NOT EXISTS fotografias (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    titular_id          BIGINT      NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT,
    formato             VARCHAR(10) NOT NULL CHECK (formato IN ('JPG','PNG')),       -- RN-14
    tamano_bytes        BIGINT      NOT NULL
                        CHECK (tamano_bytes > 0 AND tamano_bytes <= 20971520),      -- RN-14: tope físico; el límite efectivo es config (FOTO_MAX_MB)
    origen              VARCHAR(20) NOT NULL
                        CHECK (origen IN ('CARGA_PREVIA','TOMA_PRESENCIAL')),       -- RN-05
    estado              VARCHAR(20) NOT NULL DEFAULT 'CARGADA'
                        CHECK (estado IN ('CARGADA','CONFIRMADA')),                  -- RN-05/RN-11
    es_activa           BOOLEAN     NOT NULL DEFAULT TRUE,                           -- foto vigente; las demás son historial (CU-01, operación Leer)
    cita_id             BIGINT      REFERENCES citas_foto(id) ON DELETE RESTRICT,    -- toma presencial asociada (RN-05)
    subida_por          BIGINT      REFERENCES cuentas(id) ON DELETE RESTRICT,
    confirmada_en       TIMESTAMPTZ,
    confirmada_por      BIGINT      REFERENCES cuentas(id) ON DELETE RESTRICT,
    ip_origen           INET,
    creado_en           TIMESTAMPTZ NOT NULL DEFAULT now(),
    modificado_en       TIMESTAMPTZ,
    modificado_por      BIGINT      REFERENCES cuentas(id) ON DELETE RESTRICT,
    -- RN-05/RF-04: una foto CONFIRMADA registra cuándo se confirmó.
    CONSTRAINT ck_foto_confirmada CHECK (estado <> 'CONFIRMADA' OR confirmada_en IS NOT NULL)
);
-- A lo sumo una fotografía activa por titular.
CREATE UNIQUE INDEX IF NOT EXISTS uq_foto_activa_titular
    ON fotografias(titular_id) WHERE es_activa;
CREATE INDEX IF NOT EXISTS idx_fotos_titular ON fotografias(titular_id);

CREATE TABLE IF NOT EXISTS fotografia_archivos (
    fotografia_id       BIGINT PRIMARY KEY
                        REFERENCES fotografias(id) ON DELETE CASCADE,   -- el archivo muere con su metadata
    contenido           BYTEA       NOT NULL,
    checksum_sha256     CHAR(64)    NOT NULL                            -- integridad del blob
);

-- ============================================================================
-- 6. CARNÉS — emisión y renovación (CU-02, RF-09, RN-05..RN-12, RN-22; vigencia RN-16/RN-23)
-- ============================================================================
-- Secuencia del correlativo de número de carta de egresado (CE-00000001, CE-00000002...).
CREATE SEQUENCE IF NOT EXISTS seq_carta_egresado;

CREATE TABLE IF NOT EXISTS carnes (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo              VARCHAR(10)  NOT NULL UNIQUE
                        CHECK (codigo ~ '^[A-Z]{2}[0-9]{5}$'),           -- formato carné UES: 2 letras + año(2) + correlativo(3)
    titular_id          BIGINT       NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT,
    fotografia_id       BIGINT       NOT NULL REFERENCES fotografias(id) ON DELETE RESTRICT, -- RN-10/RN-12: la foto queda vinculada
    tipo_tramite        VARCHAR(20)  NOT NULL
                        CHECK (tipo_tramite IN ('EMISION','RENOVACION')), -- RN-06
    estado              VARCHAR(20)  NOT NULL DEFAULT 'EMITIDO'
                        CHECK (estado IN ('EMITIDO','SUSTITUIDO','ANULADO')),   -- AJ-10: el vencimiento se deriva de la fecha
    sustituido_por      BIGINT       REFERENCES carnes(id) ON DELETE RESTRICT,  -- carné que lo reemplazó en una renovación
    idempotency_key     UUID         UNIQUE,                                    -- AJ-19: reintentos de POST /carnes
    fecha_emision       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    fecha_vencimiento   DATE         NOT NULL,                           -- vigencia; RN-16/RN-23, INT-08
    monto_derecho       DECIMAL(10,2) NOT NULL DEFAULT 0.00
                        CHECK (monto_derecho >= 0),                      -- RN-06/RN-22: 0.00 1ra emisión; 3.00/5.00 renovación
    datos_qr            TEXT         NOT NULL,                           -- contenido QR v1 firmado (RN-12, AJ-18)
    emitido_por         BIGINT       NOT NULL REFERENCES cuentas(id) ON DELETE RESTRICT,
    ip_origen           INET,
    creado_en           TIMESTAMPTZ  NOT NULL DEFAULT now(),
    modificado_en       TIMESTAMPTZ,
    modificado_por      BIGINT       REFERENCES cuentas(id) ON DELETE RESTRICT,
    CONSTRAINT ck_carne_sustitucion CHECK ((estado = 'SUSTITUIDO') = (sustituido_por IS NOT NULL)),
    CONSTRAINT ck_carne_vigencia CHECK (fecha_vencimiento > fecha_emision::date)
);
-- A lo sumo un carné EMITIDO por titular (la renovación marca el anterior SUSTITUIDO en la misma transacción).
CREATE UNIQUE INDEX IF NOT EXISTS uq_carne_emitido_titular
    ON carnes(titular_id) WHERE estado = 'EMITIDO';
CREATE INDEX IF NOT EXISTS idx_carnes_titular ON carnes(titular_id);
CREATE INDEX IF NOT EXISTS idx_carnes_vencimiento ON carnes(fecha_vencimiento) WHERE estado = 'EMITIDO';

-- ============================================================================
-- 7. CARTAS DE EGRESADO — documento emitido (CU-05, RF-17, RN-18)
--    Solo se inserta; nunca se edita ni se elimina.
-- ============================================================================
CREATE TABLE IF NOT EXISTS cartas_egresado (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero              VARCHAR(30) NOT NULL UNIQUE
                        DEFAULT ('CE-' || lpad(nextval('seq_carta_egresado')::text, 8, '0')),
    titular_id          BIGINT       NOT NULL REFERENCES titulares(id) ON DELETE RESTRICT,
    calidad_al_emitir   VARCHAR(20)  NOT NULL
                        CHECK (calidad_al_emitir = 'EGRESADO'),          -- RN-18: solo egresados
    cum_al_emitir       DECIMAL(3,1) NOT NULL CHECK (cum_al_emitir BETWEEN 7.0 AND 10.0), -- RN-18: CUM mínimo 7.0 (copia al emitir)
    fecha_emision       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    idempotency_key     UUID         UNIQUE,                                -- AJ-19: reintentos de POST /cartas-egresado
    emitida_por         BIGINT       NOT NULL REFERENCES cuentas(id) ON DELETE RESTRICT,
    ip_origen           INET,
    creado_en           TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_cartas_titular ON cartas_egresado(titular_id);
-- Una sola carta por titular (vigente; las cartas son append-only y no expiran).
CREATE UNIQUE INDEX IF NOT EXISTS uq_carta_titular ON cartas_egresado(titular_id);

-- ============================================================================
-- 8. BITÁCORA DE AUDITORÍA — RF-13, solo adición (append-only)
-- ============================================================================
CREATE TABLE IF NOT EXISTS bitacora_auditoria (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    creado_en           TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_cuenta_id     BIGINT      REFERENCES cuentas(id) ON DELETE RESTRICT,
    actor_servicio_id   BIGINT      REFERENCES clientes_servicio(id) ON DELETE RESTRICT,
    actor_sistema       VARCHAR(60),            -- usuario del SO para eventos del instalador (CONFIG_APLICADA, RF-13)
    evento              VARCHAR(50) NOT NULL,
    resultado           VARCHAR(10) NOT NULL DEFAULT 'EXITO'
                        CHECK (resultado IN ('EXITO','RECHAZO','ERROR')),   -- CA-13.1: fecha, actor y resultado   -- CARNÉ_EMITIDO, SOLVENCIA_CONSULTADA, CONSULTA_CUOTA, CONSULTA_DATOS_ACADEMICOS, CONSULTA_VIGENCIA, CONFIG_CONSULTADA, ...
    entidad             VARCHAR(40),            -- p.ej. 'carnes', 'titulares', 'cuentas'
    entidad_id          VARCHAR(40),
    detalle             JSONB,                  -- resumen del evento (sin datos sensibles)
    ip_origen           INET,
    request_id          UUID,
    CONSTRAINT ck_bitacora_actor CHECK (
        num_nonnulls(actor_cuenta_id, actor_servicio_id, actor_sistema) <= 1   -- un solo actor por evento
    )
);
CREATE INDEX IF NOT EXISTS idx_bitacora_creado_en ON bitacora_auditoria(creado_en);
CREATE INDEX IF NOT EXISTS idx_bitacora_evento    ON bitacora_auditoria(evento);
CREATE INDEX IF NOT EXISTS idx_bitacora_entidad   ON bitacora_auditoria(entidad, entidad_id);

-- ============================================================================
-- 9. CONSUMO DE LA API — una fila por petición HTTP atendida por la app
--    (observabilidad: quién consume el servicio, qué endpoint y con qué
--    resultado). La escribe el middleware de consumo de la app; los
--    healthchecks (/api/v1/health, /api/v1/salud) no se registran para no
--    inundar la tabla de ruido operativo. Append-only como la bitácora.
-- ============================================================================
CREATE TABLE IF NOT EXISTS consumo_api (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    creado_en       TIMESTAMPTZ NOT NULL DEFAULT now(),
    node_id         VARCHAR(30)  NOT NULL,             -- app1/app2/app3 que atendió (settings.node_id)
    metodo          VARCHAR(10)  NOT NULL,             -- GET|POST|PUT|DELETE|...
    ruta            VARCHAR(200) NOT NULL,             -- plantilla de la ruta (/api/v1/titulares/{titular_id})
    status          INTEGER      NOT NULL,             -- código HTTP devuelto al cliente
    duracion_ms     INTEGER,                           -- latencia total de la petición
    ip_origen       INET,                              -- IP real del cliente (X-Forwarded-For vía nginx)
    user_agent      VARCHAR(300),                      -- UA del cliente (navegador/sistema consumidor)
    request_id      UUID                               -- correlación con X-Request-Id y logs del nodo
);
CREATE INDEX IF NOT EXISTS idx_consumo_creado_en ON consumo_api(creado_en);
CREATE INDEX IF NOT EXISTS idx_consumo_ip        ON consumo_api(ip_origen);
CREATE INDEX IF NOT EXISTS idx_consumo_ruta      ON consumo_api(ruta);

-- ============================================================================
-- 10. ÍNDICES de apoyo a las consultas críticas de los RNF (RNF-03/RNF-11)
--    (issuer+sub, titular e identificador ya tienen índice por su restricción UNIQUE)
-- ============================================================================
-- Índice para la verificación pública del QR: GET /carnes/{codigo}/verificacion
-- busca por código+estado en cada escaneo del validador (RNF-03).
CREATE INDEX IF NOT EXISTS idx_carnes_codigo_estado ON carnes(codigo, estado);
-- Índice parcial: el listado de franjas siempre filtra fecha>=hoy y activo=true.
CREATE INDEX IF NOT EXISTS idx_franjas_fecha ON franjas_atencion(fecha) WHERE activo;

-- ============================================================================
-- 11. MÍNIMO PRIVILEGIO — app_user solo ejecuta DML; sin DDL, TRUNCATE ni
--     SUPERUSER (RESTR-02, 3.3.3). DELETE únicamente donde una RN lo permite.
-- ============================================================================
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
DO $$ BEGIN EXECUTE format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database());
            EXECUTE format('GRANT CONNECT ON DATABASE %I TO app_user', current_database()); END $$;

REVOKE ALL ON ALL TABLES    IN SCHEMA public FROM app_user;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM app_user;

GRANT USAGE ON SCHEMA public TO app_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_user;

-- Tablas de negocio: SELECT + INSERT + UPDATE según los CU.
GRANT SELECT, INSERT, UPDATE ON titulares          TO app_user;
GRANT SELECT, INSERT, UPDATE ON cuentas            TO app_user;
GRANT SELECT, INSERT, UPDATE ON datos_academicos   TO app_user;
GRANT SELECT, INSERT, UPDATE ON franjas_atencion   TO app_user;
GRANT SELECT, INSERT, UPDATE ON citas_foto         TO app_user;
GRANT SELECT, INSERT, UPDATE ON carnes             TO app_user;

-- RN-10: la única tabla con DELETE es fotografias (borrado de foto no vinculada).
-- El archivo BYTEA cae por ON DELETE CASCADE; no se concede DELETE directo.
GRANT SELECT, INSERT, UPDATE, DELETE ON fotografias        TO app_user;
GRANT SELECT, INSERT                ON fotografia_archivos TO app_user;

-- Documentos emitidos, bitácora y consumo: de solo adición (no se editan ni borran).
GRANT SELECT, INSERT ON cartas_egresado   TO app_user;
GRANT SELECT, INSERT ON bitacora_auditoria TO app_user;
GRANT SELECT, INSERT ON consumo_api        TO app_user;

-- Los clientes de servicio solo leen su credencial para validarla (RN-21);
-- el alta/baja/rotación de credenciales es una tarea de migración/admin.
GRANT SELECT ON clientes_servicio TO app_user;
