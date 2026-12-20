import { useState } from 'react'
import { Correccion } from './Correccion'
import { cantidad, monto } from './formato'
import { Icono } from './Icono'
import type { CambioTrabajo, Clase, Trabajo } from './tipos'

const CLASES: Record<Clase, string> = {
  ya_cubierto: 'Ya cubierto',
  cantidad_extra: 'Cantidad extra',
  partida_nueva: 'Partida nueva',
  requiere_revision: 'Requiere revisión',
}

const FALTANTES: Record<string, string> = {
  cantidad: 'la cantidad',
  precio_unitario: 'el precio',
  partida: 'la partida',
  unidad: 'la unidad',
}

interface Props {
  trabajo: Trabajo
  onCambiar: (cambio: CambioTrabajo) => Promise<void>
}

export function TrabajoFila({ trabajo: t, onCambiar }: Props) {
  const [abierta, setAbierta] = useState(false)
  const [editando, setEditando] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const cubierto = t.clase === 'ya_cubierto'
  const pendiente = t.decision === 'pendiente'
  const aprobable = t.monto !== null && t.monto > 0 && t.clase !== 'requiere_revision'
  const faltan = t.faltantes.map((f) => FALTANTES[f] ?? f).join(' y ')

  async function guardar(cambio: CambioTrabajo) {
    setError(null)
    setGuardando(true)
    try {
      await onCambiar(cambio)
      setEditando(false)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setGuardando(false)
    }
  }

  function alternar() {
    setEditando(false)
    setError(null)
    setAbierta(!abierta)
  }

  function editar() {
    setAbierta(true)
    setEditando(true)
  }

  return (
    <>
      <tr className={`fila ${t.decision} ${abierta ? 'abierta' : ''}`}>
        <td className="nombre">
          <button type="button" className="abrir" aria-expanded={abierta} onClick={alternar}>
            <Icono tipo="abajo" />
            <span>{t.descripcion}</span>
          </button>
        </td>
        <td data-rotulo="Resultado"><span className={`clase ${t.clase}`}>{CLASES[t.clase]}</span></td>
        <td data-rotulo="Adicional" className="num">
          {t.cantidad_extra !== null ? `${cantidad(t.cantidad_extra)} ${t.unidad ?? ''}` : 'Falta'}
        </td>
        <td data-rotulo="Precio neto" className="num">
          {t.precio_unitario !== null ? monto(t.precio_unitario) : 'Falta'}
        </td>
        <td data-rotulo="Monto neto" className="num monto">{t.monto !== null ? monto(t.monto) : 'Sin monto'}</td>
        <td className="decision">
          {!pendiente ? (
            <>
              <span className="estado">
                {t.decision === 'aprobada' && <Icono tipo="check" />}
                {t.decision === 'aprobada' ? 'Aprobado' : 'Descartado'}
              </span>
              <button type="button" className="texto" disabled={guardando} onClick={() => guardar({ decision: 'pendiente' })}>
                Deshacer
              </button>
            </>
          ) : cubierto ? (
            <span className="nota">No se cobra</span>
          ) : (
            <>
              {aprobable ? (
                <button type="button" className="principal" disabled={guardando} onClick={() => guardar({ decision: 'aprobada' })}>
                  Aprobar
                </button>
              ) : (
                <button type="button" className="principal" disabled={guardando} onClick={editar}>
                  {faltan ? 'Completar' : 'Corregir'}
                </button>
              )}
              <button type="button" className="texto" disabled={guardando} onClick={() => guardar({ decision: 'descartada' })}>
                Descartar
              </button>
            </>
          )}
        </td>
      </tr>

      {(abierta || error) && (
        <tr className="detalle">
          <td colSpan={6}>
            <div>
              {abierta && (
                <div className="razon">
                  <p>{t.motivo}</p>
                  {t.citas.map((c, i) => (
                    <p key={i} className="cita"><b>{c.documento}:</b> “{c.fragmento}”</p>
                  ))}
                </div>
              )}
              <div>
                {editando && pendiente ? (
                  <Correccion
                    trabajo={t}
                    guardando={guardando}
                    onGuardar={guardar}
                    onCancelar={() => {
                      setError(null)
                      setEditando(false)
                    }}
                  />
                ) : (
                  abierta && pendiente && (
                    <div className="lado">
                      {faltan && <p className="falta">Falta {faltan}</p>}
                      <button type="button" onClick={editar}>{faltan ? 'Completar datos' : 'Corregir datos'}</button>
                    </div>
                  )
                )}
                {error && <p className="error" role="alert">{error}</p>}
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  )
}
