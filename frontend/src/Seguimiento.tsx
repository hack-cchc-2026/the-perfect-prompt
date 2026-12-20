import { useId, useRef, useState, type FormEvent } from 'react'
import { cambiarAnexo } from './api'
import { fecha } from './formato'
import type { Analisis, Anexo, CambioAnexo, EstadoAnexo } from './tipos'

const ESTADOS: Record<EstadoAnexo, string> = {
  pendiente: 'Pendiente',
  aprobado: 'Aprobado',
  rechazado: 'Rechazado',
}

interface Props {
  id: string
  anexo: Anexo
  /** El servidor exige al menos un trabajo aprobado para aprobar el anexo. */
  hayAprobados: boolean
  onActualizar: (analisis: Analisis) => void
}

export function Seguimiento({ id, anexo, hayAprobados, onActualizar }: Props) {
  const campo = useId()
  const refNumero = useRef<HTMLInputElement>(null)
  const refFecha = useRef<HTMLInputElement>(null)
  const [aprobando, setAprobando] = useState(false)
  const [numero, setNumero] = useState('')
  const [fechaDocumento, setFechaDocumento] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function guardar(cambio: CambioAnexo) {
    setError(null)
    setGuardando(true)
    try {
      onActualizar(await cambiarAnexo(id, cambio))
      cerrar()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setGuardando(false)
    }
  }

  function cerrar() {
    setAprobando(false)
    setNumero('')
    setFechaDocumento('')
    setError(null)
  }

  function elegir(estado: EstadoAnexo) {
    if (estado === anexo.estado) return cerrar()
    if (estado !== 'aprobado') return guardar({ estado })
    setError(null)
    setAprobando(true)
  }

  function aprobar(e: FormEvent) {
    e.preventDefault()
    if (!numero.trim()) {
      setError('Escribe el número del documento del mandante.')
      return refNumero.current?.focus()
    }
    if (!fechaDocumento) {
      setError('Escribe la fecha completa del documento del mandante.')
      return refFecha.current?.focus()
    }
    guardar({ estado: 'aprobado', documento_numero: numero.trim(), documento_fecha: fechaDocumento })
  }

  return (
    <section className={`tarjeta seguimiento ${anexo.estado}`} aria-labelledby={`${campo}-titulo`}>
      <div className="seguimiento-estado">
        <h2 id={`${campo}-titulo`}>Respuesta del mandante al presupuesto</h2>
        <div className="estados" role="group" aria-labelledby={`${campo}-titulo`}>
          {(Object.keys(ESTADOS) as EstadoAnexo[]).map((estado) => (
            <button
              key={estado}
              type="button"
              aria-pressed={estado === anexo.estado}
              aria-expanded={estado === 'aprobado' && anexo.estado !== 'aprobado' ? aprobando : undefined}
              disabled={guardando || (estado === 'aprobado' && anexo.estado !== 'aprobado' && !hayAprobados)}
              onClick={() => elegir(estado)}
            >
              {ESTADOS[estado]}
            </button>
          ))}
        </div>
      </div>

      <div className="seguimiento-texto" aria-live="polite">
        {anexo.estado === 'pendiente' && (
          <p className="aviso-pendiente">
            Todavía no tienes una aprobación escrita. Envía el presupuesto y revisa qué dice tu contrato antes de partir.
          </p>
        )}
        {anexo.estado === 'aprobado' && (
          <p>
            Presupuesto aprobado con el documento <b>{anexo.documento_numero}</b>
            {anexo.documento_fecha && <> del <b>{fecha(anexo.documento_fecha)}</b></>}.
            Para cambiar un trabajo, primero vuelve el presupuesto a pendiente.
          </p>
        )}
        {anexo.estado === 'rechazado' && (
          <p>El mandante rechazó el presupuesto. Si cambias un trabajo, vuelve a quedar pendiente.</p>
        )}
        {anexo.estado !== 'aprobado' && !hayAprobados && (
          <p className="nota">Para marcarlo como aprobado, primero aprueba al menos un trabajo.</p>
        )}
      </div>

      {aprobando && (
        <form onSubmit={aprobar} onChange={() => setError(null)} noValidate>
          <fieldset className="formulario" disabled={guardando}>
            <div>
              <label htmlFor={`${campo}-numero`}>Número del documento del mandante</label>
              <input
                ref={refNumero}
                id={`${campo}-numero`}
                autoFocus
                autoComplete="off"
                value={numero}
                onChange={(e) => setNumero(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor={`${campo}-fecha`}>Fecha del documento</label>
              <input
                ref={refFecha}
                id={`${campo}-fecha`}
                type="date"
                value={fechaDocumento}
                onChange={(e) => setFechaDocumento(e.target.value)}
              />
            </div>
            <div className="cierre ancho">
              <button className="principal" type="submit">{guardando ? 'Guardando…' : 'Marcar como aprobado'}</button>
              <button type="button" onClick={cerrar}>Cancelar</button>
            </div>
          </fieldset>
        </form>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}
