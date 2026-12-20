import { useState } from 'react'
import { monto, porcentaje } from './formato'
import { TrabajoFila } from './TrabajoFila'
import type { Analisis, CambioTrabajo, Documentos } from './tipos'

interface Props {
  analisis: Analisis
  /** Nulo si el análisis se retomó desde la URL. */
  documentos: Documentos | null
  onCambiar: (trabajoId: string, cambio: CambioTrabajo) => Promise<void>
  onCotizar: (trabajoId: string, consulta: string) => Promise<void>
}

export function Revision({ analisis, documentos: d, onCambiar, onCotizar }: Props) {
  const { trabajos } = analisis
  const bloqueado = analisis.anexo?.estado === 'aprobado'
  const preliminar = analisis.presupuesto_preliminar
  const sinMonto = trabajos.filter(
    (t) => t.decision !== 'descartada'
      && t.clase !== 'ya_cubierto'
      && (t.monto === null || t.monto <= 0 || t.clase === 'requiere_revision'),
  ).length
  const faltan = trabajos.filter(
    (t) => t.decision === 'pendiente' && t.clase !== 'ya_cubierto'
  ).length

  // Mismo criterio que el botón Aprobar de cada fila (TrabajoFila: `aprobable`).
  const calculables = trabajos.filter(
    (t) => t.decision === 'pendiente'
      && t.clase !== 'ya_cubierto'
      && t.monto !== null && t.monto > 0
      && t.clase !== 'requiere_revision',
  )
  const [aprobando, setAprobando] = useState(false)
  const [ultimoLote, setUltimoLote] = useState<string[] | null>(null)
  const [aviso, setAviso] = useState('')

  /** Aplica el cambio uno a uno, igual que la fila. Devuelve los ids que sí cambiaron. */
  async function aplicar(ids: string[], cambio: CambioTrabajo) {
    const hechos: string[] = []
    for (const id of ids) {
      try {
        await onCambiar(id, cambio)
        hechos.push(id)
      } catch {
        // Sigue con el resto; el resumen informa cuántos fallaron.
      }
    }
    return hechos
  }

  async function aprobarCalculables() {
    setAprobando(true)
    const ids = calculables.map((t) => t.id)
    const hechos = await aplicar(ids, { decision: 'aprobada' })
    const fallos = ids.length - hechos.length
    setUltimoLote(hechos)
    setAviso(
      (hechos.length === 1 ? 'Se aprobó 1 trabajo.' : `Se aprobaron ${hechos.length} trabajos.`)
      + (fallos > 0 ? ` No se ${fallos === 1 ? 'pudo' : 'pudieron'} aprobar ${fallos}; inténtalo de nuevo.` : ''),
    )
    setAprobando(false)
  }

  async function deshacerLote() {
    if (!ultimoLote) return
    setAprobando(true)
    const hechos = await aplicar(ultimoLote, { decision: 'pendiente' })
    const fallos = ultimoLote.length - hechos.length
    setUltimoLote(null)
    setAviso(
      (hechos.length === 1 ? '1 trabajo volvió a pendiente.' : `${hechos.length} trabajos volvieron a pendiente.`)
      + (fallos > 0 ? ` ${fallos} no se ${fallos === 1 ? 'pudo' : 'pudieron'} deshacer.` : ''),
    )
    setAprobando(false)
  }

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
          <>
          {!bloqueado && (calculables.length > 0 || ultimoLote) && (
            <div className="aprobacion-masiva">
              {calculables.length > 0 && (
                <button type="button" className="principal" disabled={aprobando} onClick={aprobarCalculables}>
                  {calculables.length === 1 ? 'Aprobar el trabajo calculable' : `Aprobar los ${calculables.length} calculables`}
                </button>
              )}
              {ultimoLote && ultimoLote.length > 0 && (
                <button type="button" className="texto" disabled={aprobando} onClick={deshacerLote}>
                  Deshacer
                </button>
              )}
              <p className="nota">Los que requieren revisión quedan para tu decisión.</p>
            </div>
          )}
          <p className="visualmente-oculto" role="status">{aviso}</p>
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
                <TrabajoFila
                  key={t.id}
                  trabajo={t} bloqueado={bloqueado}
                  cotizacion={analisis.cotizaciones?.[t.id]}
                  onCambiar={(cambio) => onCambiar(t.id, cambio)}
                  onCotizar={(consulta) => onCotizar(t.id, consulta)}
                />
              ))}
            </tbody>
            <tfoot aria-live="polite">
              <tr className="neto">
                <th scope="row" colSpan={4}>
                  Total aprobado con IVA
                  <span>
                    {faltan === 0
                      ? 'No quedan trabajos por decidir'
                      : faltan === 1
                        ? 'Falta 1 trabajo por decidir'
                        : `Faltan ${faltan} trabajos por decidir`}
                  </span>
                </th>
                <td className="num total">{monto(analisis.total ?? 0)}</td>
                <td>{analisis.porcentaje !== null && `${porcentaje(analisis.porcentaje)} del contrato`}</td>
              </tr>
            </tfoot>
          </table>
          <details className="desglose">
            <summary>Ver desglose</summary>
            <table aria-label="Desglose del total">
              <tbody aria-live="polite">
                {preliminar && (
                  <>
                    <tr>
                      <th scope="row">
                        Presupuesto preliminar neto
                        <span>Incluye trabajos pendientes calculables y aprobados. {porcentaje(preliminar.porcentaje)} del contrato</span>
                      </th>
                      <td className="num">{monto(preliminar.total_adicionales)}</td>
                    </tr>
                    <tr>
                      <th scope="row">
                        Presupuesto preliminar con IVA
                        <span>
                          {sinMonto === 0
                            ? 'Estimación sujeta a aprobación humana'
                            : sinMonto === 1
                              ? 'Estimación parcial: 1 trabajo sin monto validado'
                              : `Estimación parcial: ${sinMonto} trabajos sin monto validado`}
                        </span>
                      </th>
                      <td className="num">{monto(preliminar.total)}</td>
                    </tr>
                  </>
                )}
                <tr>
                  <th scope="row">Costo directo de lo aprobado</th>
                  <td className="num">{monto(analisis.costo_directo ?? 0)}</td>
                </tr>
                <tr>
                  <th scope="row">Gastos generales ({analisis.gastos_generales_porcentaje !== null ? porcentaje(analisis.gastos_generales_porcentaje) : 'Sin dato'})</th>
                  <td className="num">{monto(analisis.gastos_generales ?? 0)}</td>
                </tr>
                <tr>
                  <th scope="row">Utilidades ({analisis.utilidades_porcentaje !== null ? porcentaje(analisis.utilidades_porcentaje) : 'Sin dato'})</th>
                  <td className="num">{monto(analisis.utilidades ?? 0)}</td>
                </tr>
                <tr>
                  <th scope="row">Total neto aprobado</th>
                  <td className="num">{monto(analisis.total_adicionales ?? 0)}</td>
                </tr>
                <tr>
                  <th scope="row">IVA (19 %)</th>
                  <td className="num">{monto(analisis.iva ?? 0)}</td>
                </tr>
              </tbody>
            </table>
          </details>
        </>
        )}
    </section>
  )
}
