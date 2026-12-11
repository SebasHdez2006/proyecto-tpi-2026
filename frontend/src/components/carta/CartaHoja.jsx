/**
 * CartaHoja — la carta de egresado como documento formal.
 *
 * Hoja blanca con tipografía serif (distinta del resto de la app: es un
 * documento, no una pantalla). Se usa en dos contextos:
 * - Vista del estudiante: su carta emitida, lista para imprimir/descargar.
 * - Vista del staff (EmitirCarta): vista previa antes de emitir.
 *
 * `mini` reduce la escala para caber en paneles de vista previa.
 * La fecha se formatea en es-SV con mes en letras ("6 de diciembre de 2026").
 */
export default function CartaHoja({ nombre, identificador, calidad, cum, numero, fechaEmision, mini }) {
  return (
    <article className={`carta-hoja ${mini ? 'carta-hoja-mini' : ''}`}>
      {/* Membrete: universidad + unidad emisora. */}
      <header className="carta-hoja-head">
        <img className="carta-hoja-emblem" src="/img/minerva-ues.png" alt="" />
        <div className="carta-hoja-marca">Universidad de El Salvador</div>
        <div className="carta-hoja-unidad">Unidad de Carné Institucional</div>
      </header>
      <h2 className="carta-hoja-titulo">Carta de egresado</h2>
      <p className="carta-hoja-numero">N.º <strong>{numero || '—'}</strong></p>
      <div className="carta-hoja-cuerpo">
        {/* Texto legal de la carta: quién egresó, su calidad académica y CUM. */}
        <p>
          La Unidad de Carné Institucional hace constar que{' '}
          <strong>{nombre || 'el titular'}</strong>
          {identificador ? <> (identificador <code>{identificador}</code>)</> : null}{' '}
          ha completado su carrera con calidad académica{' '}
          <strong>{calidad || '—'}</strong>
          {cum != null ? <> y un índice académico acumulado (CUM) de <strong>{cum}</strong></> : null}.
        </p>
        <p>
          En fe de lo cual se expide la presente carta de egresado, válida como
          respaldo del trámite correspondiente.
        </p>
      </div>
      <footer className="carta-hoja-pie">
        <div className="carta-hoja-fecha">
          Emitida el {fechaEmision ? new Date(fechaEmision).toLocaleDateString('es-SV', { day: 'numeric', month: 'long', year: 'numeric' }) : '—'}
        </div>
        {/* Firma: línea + cargo de la unidad (sin nombre propio). */}
        <div className="carta-hoja-firma">
          <div className="carta-hoja-firma-linea" />
          <div>Dirección de la unidad</div>
        </div>
      </footer>
    </article>
  )
}
