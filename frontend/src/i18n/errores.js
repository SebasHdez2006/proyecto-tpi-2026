/**
 * Catálogo de errores de API → mensajes de interfaz (plan §8.1).
 *
 * La API devuelve {error_code, mensaje, detalle, request_id}; aquí se
 * traduce a texto claro con qué hacer. Nunca se muestra "Error 500" al
 * usuario — siempre un mensaje accionable en español.
 *
 * CATALOGO mapea los error_code del backend (app/core/errors.py) a su texto
 * de usuario; los códigos no listados caen a los genéricos por status HTTP.
 */

/** error_code → mensaje de usuario (español, tono de ventanilla). */
const CATALOGO = {
  // Sesión y autenticación
  ERR_NO_AUTENTICADO: 'Tu sesión terminó. Inicia sesión de nuevo.',
  ERR_TOKEN_EXPIRADO: 'Tu sesión terminó. Inicia sesión de nuevo.',
  ERR_TOKEN_INVALIDO: 'Tu sesión terminó. Inicia sesión de nuevo.',
  ERR_TOKEN_REVOCADO: 'Tu sesión terminó. Inicia sesión de nuevo.',
  ERR_ACCESO_DENEGADO: 'Tu cuenta no tiene acceso a esta acción.',
  ERR_CREDENCIAL_SERVICIO_INVALIDA: 'Error de credenciales del servicio. Avise al administrador.',
  ERR_IDENTIDAD_NO_DISPONIBLE: 'El servicio de identidad no responde. Intenta en unos minutos.',
  ERR_SIN_CONEXION: 'Sin conexión a la red. Revisa tu internet e inténtalo de nuevo.',

  // Titulares
  ERR_RECURSO_NO_ENCONTRADO: 'No se encontró el registro solicitado.',
  ERR_IDENTIFICADOR_DUPLICADO: 'Ya existe un titular con ese identificador.',
  ERR_TITULAR_INACTIVO: 'El titular está inactivo.',
  ERR_ADSCRIPCION_INVALIDA: 'La adscripción académica no es válida.',
  ERR_CAMPO_BLOQUEADO: 'Ese campo no puede modificarse desde aquí.',
  ERR_SOLICITUD_INVALIDA: 'La solicitud no es válida. Revisa los datos.',

  // Fotografías
  ERR_FOTO_FORMATO_INVALIDO: 'La imagen debe ser JPG o PNG de máximo 5 MB.',
  ERR_FOTO_TAMANO_EXCEDIDO: 'La imagen supera el tamaño máximo permitido.',
  ERR_FOTO_SIN_CONFIRMAR: 'La fotografía requiere confirmación presencial.',
  ERR_FOTO_VINCULADA: 'La foto está vinculada a un carné emitido.',
  ERR_FOTOS_NO_DISPONIBLE: 'El almacén de fotografías no está disponible. Intenta en unos minutos.',
  ERR_PRESENCIA_REQUERIDA: 'Esta acción requiere atención presencial en la unidad.',

  // Citas
  ERR_SIN_CUPO: 'Ese horario se acaba de llenar. Elige otro.',
  ERR_CITA_DUPLICADA: 'Ya tienes una cita vigente. Cancélala antes de reservar otra.',
  ERR_FRANJA_NO_DISPONIBLE: 'Esa franja ya no está disponible. Elige otra.',

  // Carnés y cartas
  ERR_CARNE_YA_EMITIDO: 'El titular ya tiene un carné emitido.',
  ERR_DATOS_ACADEMICOS_INCOMPLETOS: 'Faltan datos académicos del titular.',
  ERR_REQUISITOS_CARTA_NO_CUMPLIDOS: 'El titular no cumple los requisitos para la carta.',

  // Solvencias externas (RN-08: no se presume solvencia)
  ERR_COLECTURIA_NO_DISPONIBLE: 'Colecturía no responde. No se presume solvencia; intenta de nuevo.',
  ERR_BIBLIOTECA_NO_DISPONIBLE: 'Biblioteca no responde. No se presume solvencia; intenta de nuevo.',
  ERR_INSOLVENCIA_COLECTURIA: 'El titular tiene adeudo en Colecturía.',
  ERR_MULTAS_BIBLIOTECA: 'El titular tiene multas pendientes en Biblioteca.',

  // Disponibilidad general
  ERR_BD_NO_DISPONIBLE: 'La base de datos no está disponible. Intenta en unos minutos.',
  ERR_SESIONES_NO_DISPONIBLE: 'El servicio de sesiones no está disponible. Intenta en unos minutos.',
  ERR_CATALOGOS_NO_DISPONIBLE: 'Los catálogos no están disponibles. Intenta en unos minutos.',
  ERR_CONFIGURACION_INVALIDA: 'La configuración del servicio no es válida. Avise al administrador.',
  ERR_DEMASIADAS_PETICIONES: 'Demasiados intentos. Espera un momento e inténtalo de nuevo.',
}

/**
 * Códigos que indican sesión vencida: disparan el mismo mensaje de
 * "inicia sesión de nuevo" aunque el backend use variantes del error.
 */
const SESION_CODES = new Set([
  'ERR_NO_AUTENTICADO', 'ERR_TOKEN_EXPIRADO', 'ERR_TOKEN_INVALIDO', 'ERR_TOKEN_REVOCADO',
])

/**
 * Traduce un error de api.js a texto de interfaz.
 *
 * Prioridad: catálogo por error_code → mensaje del backend → genérico por
 * status HTTP → último recurso con requestId para soporte.
 *
 * @param {ApiError|Error|null} e - error capturado de una llamada api.*.
 * @returns {string} mensaje listo para mostrar al usuario.
 */
export function mensajeError(e) {
  if (!e) return 'Ocurrió un error inesperado.'
  // 1. Si el backend mandó un error_code conocido, su texto manda.
  if (e.code && CATALOGO[e.code]) return CATALOGO[e.code]
  // 2. 401 sin código conocido también es sesión vencida (cookie expirada).
  if (e.status === 401 || SESION_CODES.has(e.code)) return CATALOGO.ERR_NO_AUTENTICADO
  if (e.status === 403) return 'No tienes permiso para esta acción.'
  if (e.status === 404) return 'No se encontró lo que buscas.'
  if (e.status === 409) return e.message || 'La operación entra en conflicto con el estado actual.'
  if (e.status === 422) return e.detalle || e.message || 'Revisa los datos e inténtalo de nuevo.'
  if (e.status === 429) return CATALOGO.ERR_DEMASIADAS_PETICIONES
  if (e.status === 503) return 'El servicio no está disponible en este momento. Intenta en unos minutos.'
  if (e.status === 0) return CATALOGO.ERR_SIN_CONEXION
  // 3. Error con código desconocido pero mensaje del backend: usarlo,
  //    añadiendo el requestId (primeros 8 chars) para soporte.
  if (e.message && !/^HTTP \d/.test(e.message)) {
    return e.requestId ? `${e.message} (ref. ${e.requestId.slice(0, 8)})` : e.message
  }
  // 4. Último recurso: mensaje genérico con referencia si hay.
  return e.requestId
    ? `No se pudo completar la acción. Intenta de nuevo. (ref. ${e.requestId.slice(0, 8)})`
    : 'No se pudo completar la acción. Intenta de nuevo.'
}

/**
 * @param {ApiError|Error|null} e - error de api.js.
 * @returns {boolean} true si indica sesión vencida (la vista puede redirigir a login).
 */
export function esErrorSesion(e) {
  return !!e && (e.status === 401 || SESION_CODES.has(e.code))
}
