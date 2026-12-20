import { useEffect, useRef, useState, type FormEvent } from 'react'
import { fecha } from './formato'
import type { Documentos, Obra, TipoDocumento } from './tipos'

interface CampoArchivoProps {
  id: string
  /** Se omite si un título visible ya nombra el campo. */
  titulo?: string
  nombre: string
  extension: '.xlsx' | '.pdf'
  archivo: File | null
  ayuda: string
  noAdmitido: string
  opcional?: boolean
  onElegir: (archivo: File | null) => void
}

export function CampoArchivo(p: CampoArchivoProps) {
  const [error, setError] = useState(false)
  const [encima, setEncima] = useState(false)

  function elegir(archivo: File | undefined) {
    if (!archivo) return
    const valido = archivo.name.toLowerCase().endsWith(p.extension)
    setError(!valido)
    p.onElegir(valido ? archivo : null)
  }

  return (
    <>
      {p.titulo && <label htmlFor={p.id}>{p.titulo}</label>}
      <input
        id={p.id}
        type="file"
        accept={p.extension}
        aria-label={p.nombre}
        aria-describedby={`${p.id}-ayuda`}
        onChange={(e) => {
          elegir(e.target.files?.[0])
          e.target.value = ''
        }}
      />
      <label
        htmlFor={p.id}
        className={`zona-archivo ${encima ? 'encima' : ''} ${p.archivo ? 'con-archivo' : ''}`}
        onDragOver={(e) => {
          e.preventDefault()
          setEncima(true)
        }}
        onDragLeave={() => setEncima(false)}
        onDrop={(e) => {
          e.preventDefault()
          setEncima(false)
          if (!e.currentTarget.closest('fieldset:disabled')) elegir(e.dataTransfer.files[0])
        }}
      >
        <span className="boton">{p.archivo ? 'Cambiar archivo' : 'Elegir archivo'}</span>
        <span className="nombre-archivo">{p.archivo?.name ?? 'o arrástralo aquí'}</span>
      </label>
      {p.opcional && p.archivo && (
        <button type="button" className="texto" onClick={() => p.onElegir(null)}>Quitar archivo</button>
      )}
      {error ? (
        <p className="error" role="alert" id={`${p.id}-ayuda`}>{p.noAdmitido}</p>
      ) : (
        <p className="nota" id={`${p.id}-ayuda`}>{p.ayuda}</p>
      )}
    </>
  )
}

export const TIPOS: Record<TipoDocumento, string> = {
  contrato: 'presupuesto del contrato',
  especificaciones: 'especificaciones',
  bases: 'bases',
}

/** Cómo va la carga de las obras guardadas. Sin carga ni error, `obras` está completa. */
export interface ListaObras {
  cargando: boolean
  error: string | null
  onReintentar: () => void
}

/** Mientras la lista no llega, avisa; si falló, ofrece reintentar. */
export function EstadoLista({ cargando, error, onReintentar }: ListaObras) {
  const [reintento, setReintento] = useState(false)
  const enEspera = useRef(false)
  const aviso = useRef<HTMLDivElement>(null)

  // Al cargar, el botón pulsado desaparece: el foco pasa al primer control de lo que llegó.
  useEffect(() => {
    if (!enEspera.current || cargando) return
    enEspera.current = false
    if (error || document.activeElement !== document.body) return
    aviso.current?.closest('.pantalla')
      ?.querySelector<HTMLElement>('select, button, input:not([hidden])')
      ?.focus()
  }, [cargando, error])

  return (
    <div ref={aviso} className="pila" hidden={!cargando && !error}>
      {cargando && <p className="nota" role="status">Cargando las obras guardadas…</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {(error || (cargando && reintento)) && (
        <div>
          <button
            type="button"
            aria-disabled={cargando}
            onClick={() => {
              if (cargando) return
              setReintento(true)
              enEspera.current = true
              onReintentar()
            }}
          >
            Reintentar
          </button>
        </div>
      )}
    </div>
  )
}

interface Props {
  /** Las guardadas; la última va primero. */
  obras: Obra[]
  lista: ListaObras
  documentos: Documentos
  analizando: boolean
  error: string | null
  onCambiar: (cambio: Partial<Documentos>) => void
  onAnalizar: () => void
  onAdministrar: () => void
}

export function Carga({ obras, lista, documentos: d, analizando, error, onCambiar, onAnalizar, onAdministrar }: Props) {
  const enPdf = d.formaPeticion === 'pdf'
  const hayPeticion = enPdf ? d.peticionArchivo !== null : d.peticionTexto.trim() !== ''
  const hayObra = d.obra !== null
  const listo = hayObra && hayPeticion

  function enviar(e: FormEvent) {
    e.preventDefault()
    onAnalizar()
  }

  return (
    <form className="carga" onSubmit={enviar}>
      <fieldset disabled={analizando}>
        <div className="columnas">
          <section className="tarjeta" aria-labelledby="obra-titulo">
            <div>
              <h2 id="obra-titulo">Obra</h2>
              <p className="nota">Sus documentos quedan guardados para las próximas solicitudes.</p>
            </div>
            <EstadoLista {...lista} />
            {obras.length > 0 ? (
              <div className="campo">
                <label htmlFor="obra-elegida">Obra de la solicitud</label>
                <select
                  id="obra-elegida"
                  value={d.obra?.id ?? ''}
                  onChange={(e) => onCambiar({ obra: obras.find((o) => o.id === e.target.value) ?? null })}
                >
                  {d.obra === null && <option value="">Elige una obra</option>}
                  {obras.map((o) => (
                    <option key={o.id} value={o.id}>{o.nombre}</option>
                  ))}
                </select>
                {d.obra && (
                  <p className="nota">
                    Guardada el {fechaLocal(d.obra.creada_en)}: {d.obra.documentos.map((x) => TIPOS[x.tipo]).join(', ')}.
                  </p>
                )}
                <button type="button" className="texto" onClick={onAdministrar}>Administrar obras</button>
              </div>
            ) : !lista.cargando && !lista.error && (
              <div className="campo">
                <p className="nota">Todavía no hay obras guardadas.</p>
                <button type="button" onClick={onAdministrar}>Carga tu primera obra</button>
              </div>
            )}
          </section>

          <section className="tarjeta" aria-labelledby="solicitud-titulo">
            <div>
              <h2 id="solicitud-titulo">Solicitud del mandante</h2>
              <p className="nota">El documento o correo en que pide el cambio.</p>
            </div>
            <div className="opciones" role="radiogroup" aria-labelledby="solicitud-titulo">
              <label>
                <input type="radio" name="forma-peticion" checked={enPdf} onChange={() => onCambiar({ formaPeticion: 'pdf' })} />
                Cargar un PDF
              </label>
              <label>
                <input type="radio" name="forma-peticion" checked={!enPdf} onChange={() => onCambiar({ formaPeticion: 'texto' })} />
                Pegar el texto
              </label>
            </div>
            {enPdf ? (
              <div className="campo">
                <CampoArchivo
                  id="peticion-archivo"
                  nombre="Solicitud en PDF"
                  extension=".pdf"
                  archivo={d.peticionArchivo}
                  ayuda="PDF con texto, no escaneado."
                  noAdmitido="La solicitud debe estar en PDF. Si la tienes en otro formato, pega el texto."
                  onElegir={(peticionArchivo) => onCambiar({ peticionArchivo })}
                />
              </div>
            ) : (
              <textarea
                aria-label="Texto de la solicitud"
                rows={12}
                value={d.peticionTexto}
                placeholder="Pega aquí el correo o documento completo"
                onChange={(e) => onCambiar({ peticionTexto: e.target.value })}
              />
            )}
          </section>
        </div>

        {error && <p className="error" role="alert">{error}</p>}

        <div className="pie">
          {analizando ? <Etapas /> : <p className="nota" role="status">
            {listo
                ? 'Nada se envía al mandante en este paso.'
                : `Falta ${[!hayObra && 'la obra', !hayPeticion && 'la solicitud'].filter(Boolean).join(' y ')}.`}
          </p>}
          <div>
            <button className="principal" type="submit" disabled={!listo}>
              {analizando ? 'Analizando…' : 'Analizar solicitud'}
            </button>
          </div>
        </div>
      </fieldset>
    </form>
  )
}

/** `creada_en` viene en UTC: se muestra el día de quien mira. */
function fechaLocal(iso: string): string {
  const d = new Date(iso)
  const dos = (n: number) => String(n).padStart(2, '0')
  return fecha(`${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`)
}

/** Etapas del análisis. El backend no informa avance: se estiman por tiempo y la última espera al resultado. */
const ETAPAS = [
  { texto: 'Leyendo solicitud', desde: 0 },
  { texto: 'Cruzando partidas', desde: 4000 },
  { texto: 'Leyendo bases', desde: 10000 },
]

function Etapas() {
  const [actual, setActual] = useState(0)
  useEffect(() => {
    const timers = ETAPAS.slice(1).map((e, i) => setTimeout(() => setActual(i + 1), e.desde))
    return () => timers.forEach(clearTimeout)
  }, [])
  return (
    <div className="etapas">
      <ol aria-hidden="true">
        {ETAPAS.map((e, i) => (
          <li key={e.texto} className={i < actual ? 'hecha' : i === actual ? 'actual' : ''}>{e.texto}</li>
        ))}
      </ol>
      <p className="visualmente-oculto" role="status">{ETAPAS[actual].texto}…</p>
    </div>
  )
}
