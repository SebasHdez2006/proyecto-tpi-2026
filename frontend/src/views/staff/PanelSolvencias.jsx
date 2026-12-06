/**
 * PanelSolvencias — tabla de solvencias externas del titular (RN-08).
 *
 * Muestra el estado de las dos dependencias externas que condicionan la
 * emisión de carnés y cartas:
 * - Colecturía: adeudo de aranceles/cuotas (solvencia).
 * - Biblioteca: multas pendientes.
 *
 * Estados por fila: "No disponible" (sistema externo caído — NUNCA se
 * presume solvencia), "Solvente" o "Con adeudo". El detalle lista los
 * rubros/multas con concepto y monto cuando el backend los provee.
 *
 * Usado dentro de las vistas de emisión del staff (GenerarCarne,
 * EmitirCarta) antes de confirmar la emisión.
 */
export default function PanelSolvencias({ solvencia, multas }) {
  /**
   * Renderiza una fila del panel: sistema + badge de estado + detalle.
   * @param {string} label - nombre del sistema externo.
   * @param {object} s - respuesta del sistema (solvencia o multas).
   * @param {string} detalle - texto de detalle precalculado.
   */
  const fila = (label, s, detalle) => (
    <tr key={label}>
      <td>{label}</td>
      <td>
        {/* disponible===false: el stub/externo no respondió — no se presume
            solvencia (RN-08), se muestra "No disponible". */}
        {!s || s.disponible === false
          ? <span className="badge text-bg-secondary">No disponible</span>
          : s.solvente
            ? <span className="badge text-bg-success">Solvente</span>
            : <span className="badge text-bg-danger">Con adeudo</span>}
      </td>
      <td className="small text-muted">{detalle}</td>
    </tr>
  )

  // Detalle de Colecturía: lista "concepto $monto" de los rubros con adeudo.
  // Acepta rubros como objetos {concepto, monto} o strings (compatibilidad).
  const rubros = solvencia?.rubros?.length
    ? solvencia.rubros.map((r) => `${r.concepto ?? r} $${r.monto ?? ''}`).join(', ')
    : (solvencia?.rubros ?? []).join(', ')
  // Detalle de Biblioteca: lista de multas con concepto y monto.
  const listaMultas = multas?.multas?.length
    ? multas.multas.map((m) => `${m.concepto ?? 'Multa'} $${m.monto ?? ''}`).join(', ')
    : ''
  return (
    <table className="table table-sm small mb-0">
      <thead><tr><th>Sistema</th><th>Estado</th><th>Detalle</th></tr></thead>
      <tbody>
        {fila('Colecturía (solvencia)', solvencia, rubros)}
        {fila('Biblioteca (multas)', multas, listaMultas)}
      </tbody>
    </table>
  )
}
