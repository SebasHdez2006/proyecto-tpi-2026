export default function PanelSolvencias({ solvencia, multas }) {
  const fila = (label, s, detalle) => (
    <tr key={label}>
      <td>{label}</td>
      <td>
        {!s || s.disponible === false
          ? <span className="badge text-bg-secondary">No disponible</span>
          : s.solvente
            ? <span className="badge text-bg-success">Solvente</span>
            : <span className="badge text-bg-danger">Con adeudo</span>}
      </td>
      <td className="small text-muted">{detalle}</td>
    </tr>
  )
  const rubros = solvencia?.rubros?.length
    ? solvencia.rubros.map((r) => `${r.concepto ?? r} $${r.monto ?? ''}`).join(', ')
    : (solvencia?.rubros ?? []).join(', ')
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
