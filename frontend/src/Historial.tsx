import { useEffect, useState } from 'react'
import { listarSolicitudes } from './api'
import { fecha, monto, porcentaje } from './formato'
import type { Obra, ResumenSolicitud } from './tipos'

const ANEXO: Record<NonNullable<ResumenSolicitud['anexo_estado']>, string> = {
  pendiente: 'Pendiente del mandante',
  aprobado: 'Aprobado',
  rechazado: 'Rechazado',
}

const RECOMENDACION: Record<NonNullable<ResumenSolicitud['recomendacion']>, string> = {
  faltan_datos: 'Faltan datos',
  no_conviene: 'No conviene',
  conviene_condiciones: 'Conviene con condiciones',
  conviene: 'Conviene',
}

interface Props {
  obra: Obra | null
  /** Cambia cuando se termina un análisis nuevo, para volver a leer la lista. */
  version: unknown
  onAbrir: (id: string) => void
}

/** Las solicitudes que ya se analizaron para la obra elegida. */
export function Historial({ obra, version, onAbrir }: Props) {
  /** Lo último que se leyó y de qué obra: lo de otra obra no se muestra. */
  const [leido, setLeido] = useState<{ obraId: string; lista: ResumenSolicitud[]; error: boolean } | null>(null)

  useEffect(() => {
    if (!obra) return
    const obraId = obra.id
    let activo = true
    listarSolicitudes(obraId)
      .then((lista) => activo && setLeido({ obraId, lista, error: false }))
      .catch(() => {
        // Si falla al refrescar la misma obra, se conserva la lista que ya tenía.
        if (activo) setLeido((l) => ({ obraId, lista: l?.obraId === obraId ? l.lista : [], error: true }))
      })
    return () => {
      activo = false
    }
  }, [obra, version])

  if (!obra || leido?.obraId !== obra.id) return null
  const { lista, error } = leido
  if (lista.length === 0 && !error) return null

  return (
    <section className="tarjeta historial" aria-labelledby="historial-titulo">
      <div>
        <h2 id="historial-titulo">Solicitudes anteriores de esta obra</h2>
        {lista.length > 0 && <p className="nota">Ábrelas para retomar la revisión, la recomendación o los documentos.</p>}
      </div>
      {error && <p className="error" role="alert">No se pudo leer el historial de la obra.</p>}
      {lista.length > 0 && <ul className="lista-solicitudes">
        {lista.map((s) => (
          <li key={s.id}>
            <button type="button" className="solicitud" onClick={() => onAbrir(s.id)}>
              <span className="solicitud-titulo">{s.titulo ?? 'Solicitud sin título'}</span>
              <span className="nota">{fechaLocal(s.creado_en)} · {s.trabajos === 1 ? '1 trabajo' : `${s.trabajos} trabajos`}</span>
              {s.estado === 'listo' ? (
                <span className="solicitud-datos">
                  <span>{monto(s.total_adicionales ?? 0)} netos{s.porcentaje != null && ` (${porcentaje(s.porcentaje)} del contrato)`}</span>
                  {s.recomendacion && <span className={`etiqueta ${s.recomendacion}`}>{RECOMENDACION[s.recomendacion]}</span>}
                  {s.anexo_estado && <span className={`etiqueta anexo-${s.anexo_estado}`}>{ANEXO[s.anexo_estado]}</span>}
                </span>
              ) : (
                <span className="nota">{s.estado === 'error' ? 'No se pudo analizar' : 'Analizando…'}</span>
              )}
            </button>
          </li>
        ))}
      </ul>}
    </section>
  )
}

/** `creado_en` viene en UTC: se muestra el día de quien mira. */
function fechaLocal(iso: string): string {
  const d = new Date(iso)
  const dos = (n: number) => String(n).padStart(2, '0')
  return fecha(`${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`)
}
