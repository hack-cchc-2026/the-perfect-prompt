import { Icono } from './Icono'
import { PASOS, type Paso } from './pasos'

export type Vista = 'obras' | 'solicitudes'

interface Props {
  vista: Vista
  onVista: (vista: Vista) => void
  paso: Paso
  /** Los pasos que siguen a Documentos necesitan un análisis listo. */
  hayAnalisis: boolean
  obra: string | null
  bloqueada: boolean
  onIr: (paso: Paso) => void
  onNueva: () => void
}

export function Barra({ vista, onVista, paso, hayAnalisis, obra, bloqueada, onIr, onNueva }: Props) {
  return (
    <aside className="barra">
      <p className="marca">
        <svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">
          <rect width="30" height="30" rx="8" fill="#1b7a82" />
          <path d="M8 21 15 8l7 13z" fill="none" stroke="#fff" strokeWidth="2" strokeLinejoin="round" />
          <path d="M10.5 21h9" stroke="#f08a24" strokeWidth="2.4" strokeLinecap="round" />
        </svg>
        AnexOS
      </p>
      <div className="selector" role="group" aria-label="Vista">
        {(['obras', 'solicitudes'] as const).map((v) => (
          <button
            key={v}
            type="button"
            aria-pressed={vista === v}
            disabled={bloqueada}
            onClick={() => onVista(v)}
          >
            {v === 'obras' ? 'Obras' : 'Solicitudes'}
          </button>
        ))}
      </div>
      {vista === 'solicitudes' && (
        <nav aria-label="Pasos de la solicitud">
          <ol>
            {PASOS.map((p, i) => (
              <li key={p.id}>
                <button
                  type="button"
                  aria-current={p.id === paso ? 'step' : undefined}
                  disabled={bloqueada || (i > 0 && !hayAnalisis)}
                  onClick={() => onIr(p.id)}
                >
                  <i aria-hidden="true">{i + 1}</i>
                  {p.nombre}
                </button>
              </li>
            ))}
          </ol>
        </nav>
      )}
      {vista === 'solicitudes' && (
        <button type="button" className="nueva" disabled={bloqueada} onClick={onNueva}>
          <Icono tipo="mas" /> Nueva solicitud
        </button>
      )}
      {obra && (
        <p className="obra-actual">
          <span>Obra</span>
          {obra}
        </p>
      )}
    </aside>
  )
}
