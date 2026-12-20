import { useState } from 'react'
import { descargarAnexo, modoEjemplo } from './api'
import { cantidad, monto, porcentaje } from './formato'
import { Icono } from './Icono'
import { Seguimiento } from './Seguimiento'
import { RecomendacionPlazo } from './RecomendacionPlazo'
import { TrabajoFila } from './TrabajoFila'
import type { Analisis, CambioPlazo, CambioTrabajo, Documentos } from './tipos'

interface Props {
  analisis: Analisis
  documentos: Documentos
  onCambiar: (trabajoId: string, cambio: CambioTrabajo) => Promise<void>
  onCambiarPlazo: (cambio: CambioPlazo) => Promise<void>
  onActualizar: (analisis: Analisis) => void
  onVolver: () => void
}

export function Revision({ analisis, documentos: d, onCambiar, onCambiarPlazo, onActualizar, onVolver }: Props) {
  const { trabajos } = analisis
  const hayAprobados = trabajos.some((t) => t.decision === 'aprobada')
  const faltan = trabajos.filter((t) => t.decision === 'pendiente' && t.clase !== 'ya_cubierto').length
  const puedeDescargar = hayAprobados && !modoEjemplo
  const [descargando, setDescargando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const archivos = [
    d.formaPeticion === 'pdf' && d.peticionArchivo && `Solicitud: ${d.peticionArchivo.name}`,
    d.especificaciones && `Especificaciones: ${d.especificaciones.name}`,
    d.bases && `Bases: ${d.bases.name}`,
  ].filter(Boolean)

  async function descargar() {
    setError(null)
    setDescargando(true)
    try {
      await descargarAnexo(analisis.id)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setDescargando(false)
    }
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>Revisa cada trabajo pedido</h1>
          <p>{d.contrato?.name ?? 'Presupuesto del contrato'}, presupuesto del contrato por {monto(analisis.total_contrato ?? 0)} netos</p>
        </div>
        <div className="acciones">
          <button type="button" className="sobre-color" onClick={onVolver}>Cambiar documentos</button>
          <button type="button" className="principal" disabled={!puedeDescargar || descargando} onClick={descargar}>
            <Icono tipo="descargar" /> {descargando ? 'Descargando…' : 'Descargar presupuesto'}
          </button>
          {!puedeDescargar && (
            <p>{hayAprobados ? 'Requiere el servidor conectado.' : 'Aprueba al menos un trabajo.'}</p>
          )}
        </div>
      </header>

      <main>
        {error && <p className="error error-descarga" role="alert">{error}</p>}
        {analisis.anexo && (
          <Seguimiento id={analisis.id} anexo={analisis.anexo} hayAprobados={hayAprobados} onActualizar={onActualizar} />
        )}
        {d.formaPeticion === 'texto' && (
          <details className="peticion">
            <summary>Ver la solicitud completa</summary>
            <pre>{d.peticionTexto}</pre>
          </details>
        )}
        {archivos.length > 0 && <p className="nota archivos">{archivos.join('. ')}</p>}
        <RecomendacionPlazo
          analisis={analisis}
          bloqueado={analisis.anexo?.estado === 'aprobado'}
          onCambiar={onCambiarPlazo}
        />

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
                <TrabajoFila
                  key={t.id}
                  trabajo={t}
                  bloqueado={analisis.anexo?.estado === 'aprobado'}
                  onCambiar={(cambio) => onCambiar(t.id, cambio)}
                />
              ))}
            </tbody>
            <tfoot aria-live="polite">
              <tr>
                <th scope="row" colSpan={4}>
                  Costo directo de lo aprobado
                  <span>
                    {faltan === 0
                      ? 'No quedan trabajos por decidir'
                      : faltan === 1
                        ? 'Falta 1 trabajo por decidir'
                        : `Faltan ${faltan} trabajos por decidir`}
                  </span>
                </th>
                <td className="num">{monto(analisis.costo_directo ?? 0)}</td>
                <td />
              </tr>
              <tr>
                <th scope="row" colSpan={4}>
                  Gastos generales{analisis.gastos_generales_porcentaje !== null &&
                    ` (${cantidad(analisis.gastos_generales_porcentaje)} %)`}
                </th>
                <td className="num">{monto(analisis.gastos_generales ?? 0)}</td>
                <td />
              </tr>
              <tr>
                <th scope="row" colSpan={4}>
                  Utilidades{analisis.utilidades_porcentaje !== null &&
                    ` (${cantidad(analisis.utilidades_porcentaje)} %)`}
                </th>
                <td className="num">{monto(analisis.utilidades ?? 0)}</td>
                <td />
              </tr>
              <tr className="neto">
                <th scope="row" colSpan={4}>Total neto</th>
                <td className="num total">{monto(analisis.total_adicionales ?? 0)}</td>
                <td>{analisis.porcentaje !== null && `${porcentaje(analisis.porcentaje)} del presupuesto del contrato`}</td>
              </tr>
              <tr>
                <th scope="row" colSpan={4}>IVA (19 %)</th>
                <td className="num">{monto(analisis.iva ?? 0)}</td>
                <td />
              </tr>
              <tr>
                <th scope="row" colSpan={4}>Total con IVA</th>
                <td className="num monto">{monto(analisis.total ?? 0)}</td>
                <td />
              </tr>
            </tfoot>
          </table>
        )}
      </main>
    </>
  )
}
