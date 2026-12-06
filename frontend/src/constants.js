/**
 * Constantes globales del frontend.
 *
 * ROL_LABEL mapea los roles RBAC del backend (cuentas.rol) a sus etiquetas
 * en español para mostrar en la UI. Mantener sincronizado con el CHECK de
 * la tabla cuentas del esquema (ESTUDIANTE|DOCENTE|EMPLEADO|ENCARGADO|
 * ADMINISTRADOR).
 */
export const ROL_LABEL = {
  ESTUDIANTE: 'Estudiante', DOCENTE: 'Docente', EMPLEADO: 'Empleado',
  ENCARGADO: 'Encargado', ADMINISTRADOR: 'Administrador',
}
