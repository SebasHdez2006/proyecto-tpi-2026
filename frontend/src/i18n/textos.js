/**
 * Microcopy compartido de la interfaz (plan §8.3-8.4).
 *
 * Textos comunes a varias vistas (offline, loading, paginación, acciones);
 * lo específico de cada vista vive en su propio archivo. Centralizar aquí
 * evita que el mismo texto varíe entre pantallas ("Reintentar" vs "Intentar
 * de nuevo").
 */
export const TEXTOS = {
  offline: {
    titulo: 'Sin conexión',
    detalle: 'Algunas secciones pueden mostrar datos guardados. Las acciones que envían datos no estarán disponibles hasta que vuelva la red.',
  },
  cargando: 'Cargando información',
  sinResultados: 'Sin resultados',
  cerrar: 'Cerrar',
  reintentar: 'Reintentar',
  actualizar: 'Actualizar',
  verMas: 'Ver más',
  pagina: 'Página',
  anterior: 'Anterior',
  siguiente: 'Siguiente',
}
