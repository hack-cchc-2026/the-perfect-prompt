import { useState } from 'react'
import { descargarAnexo, descargarCarta, modoEjemplo } from './api'
import { cantidad, monto } from './formato'
import { Icono } from './Icono'
import { Seguimiento } from './Seguimiento'
import type { Analisis } from './tipos'

interface Props {
  analisis: Analisis
  /** La carta lleva la ampliación de plazo: espera a que se guarde. */
  guardandoPlazo: boolean
  onActualizar: (analisis: Analisis) => void
}

export function Respuesta({ analisis, guardandoPlazo, onActualizar }: Props) {
  const hayAprobados = analisis.trabajos.some((t) => t.decision === 'aprobada')
  const { ampliacion } = analisis.plazo

  let impedimento: string | null = null
  if (!hayAprobados) impedimento = 'Aprueba al menos un trabajo en Revisión para descargarlos.'
  else if (modoEjemplo) impedimento = 'Descargar requiere el servidor conectado.'

  return (
    <div className="columnas">
      <section className="tarjeta" aria-labelledby="documentos-respuesta">
        <h2 id="documentos-respuesta">Documentos para el mandante</h2>
        {impedimento && <p className="aviso-pendiente">{impedimento}</p>}
        <Descarga
          titulo="Presupuesto en Excel"
          detalle={`${monto(analisis.total ?? 0)} con IVA.`}
          bloqueada={impedimento !== null}
          onDescargar={() => descargarAnexo(analisis.id)}
        />
        <Descarga
          titulo="Carta en Word"
          detalle={
            guardandoPlazo
              ? 'Guardando la ampliación de plazo…'
              : ampliacion
                ? `Pide ${ampliacion === 1 ? '1 día' : `${cantidad(ampliacion)} días`} de ampliación de plazo. Complétala antes de enviarla.`
                : 'No pide ampliación de plazo. Complétala antes de enviarla.'
          }
          bloqueada={impedimento !== null || guardandoPlazo}
          onDescargar={() => descargarCarta(analisis.id)}
        />
        <div className="interno">
          <h3>Queda en tu empresa</h3>
          <p className="nota">La recomendación, la multa estimada, la holgura y qué trabajos subcontratas no van en estos documentos.</p>
        </div>
      </section>
      {analisis.anexo && (
        <Seguimiento id={analisis.id} anexo={analisis.anexo} hayAprobados={hayAprobados} onActualizar={onActualizar} />
      )}
    </div>
  )
}

interface DescargaProps {
  titulo: string
  detalle: string
  bloqueada: boolean
  onDescargar: () => Promise<void>
}

function Descarga({ titulo, detalle, bloqueada, onDescargar }: DescargaProps) {
  const [descargando, setDescargando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function descargar() {
    setError(null)
    setDescargando(true)
    try {
      await onDescargar()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setDescargando(false)
    }
  }

  return (
    <div className="descarga">
      <div>
        <h3>{titulo}</h3>
        <p className="nota">{detalle}</p>
        {error && <p className="error" role="alert">{error}</p>}
      </div>
      <button type="button" className="principal" aria-label={`Descargar: ${titulo}`} disabled={bloqueada || descargando} onClick={descargar}>
        <Icono tipo="descargar" /> {descargando ? 'Descargando…' : 'Descargar'}
      </button>
    </div>
  )
}
