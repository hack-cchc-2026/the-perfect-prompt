import { monto } from './formato'
import { TrabajoFila } from './TrabajoFila'
import type { Analisis, CambioTrabajo, Documentos } from './tipos'

interface Props {
  analisis: Analisis
  /** Nulo si el análisis se retomó desde la URL. */
  documentos: Documentos | null
  onCambiar: (trabajoId: string, cambio: CambioTrabajo) => Promise<void>
}

export function Revision({ analisis, documentos: d, onCambiar }: Props) {
  const { trabajos } = analisis
  const bloqueado = analisis.anexo?.estado === 'aprobado'

  return (
    <section className="tarjeta" aria-labelledby="trabajos-titulo">
      <div className="tarjeta-cabeza">
        <div>
          <h2 id="trabajos-titulo">Trabajos de la solicitud</h2>
          <p className="nota">
            {d?.formaPeticion === 'pdf' && d.peticionArchivo ? `${d.peticionArchivo.name}. ` : ''}
            Abre un trabajo para ver de qué documento y página salió.
          </p>
        </div>
        <p className="actores">
          <span className="actor agente">Propone el agente</span>
          <span className="actor persona">Decides tú</span>
        </p>
      </div>
      {bloqueado && (
        <p className="nota">El presupuesto está aprobado. Para cambiar un trabajo, vuélvelo a pendiente en Respuesta.</p>
      )}
      {d?.formaPeticion === 'texto' && (
        <details className="peticion">
          <summary>Ver la solicitud completa</summary>
          <pre>{d.peticionTexto}</pre>
        </details>
      )}

      {trabajos.length === 0 ? (
        <p>No encontramos trabajos en la solicitud. Revisa que esté completa.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th scope="col">Trabajo pedido</th>
              <th scope="col">Resultado</th>
              <th scope="col" className="num">Cantidad</th>
              <th scope="col" className="num">Precio unitario</th>
              <th scope="col" className="num">Costo directo</th>
              <th scope="col">Decisión</th>
            </tr>
          </thead>
          <tbody>
            {trabajos.map((t) => (
              <TrabajoFila key={t.id} trabajo={t} bloqueado={bloqueado} onCambiar={(cambio) => onCambiar(t.id, cambio)} />
            ))}
          </tbody>
          <tfoot aria-live="polite">
            <tr>
              <th scope="row" colSpan={4}>Costo directo de lo aprobado</th>
              <td className="num total">{monto(analisis.costo_directo ?? 0)}</td>
              <td />
            </tr>
          </tfoot>
        </table>
      )}
    </section>
  )
}
