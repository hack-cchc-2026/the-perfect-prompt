import { useState, type FormEvent } from 'react'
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

function CampoArchivo(p: CampoArchivoProps) {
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

const TIPOS: Record<TipoDocumento, string> = {
  contrato: 'presupuesto del contrato',
  especificaciones: 'especificaciones',
  bases: 'bases',
}

interface Props {
  /** Las guardadas; la última va primero. */
  obras: Obra[]
  documentos: Documentos
  analizando: boolean
  error: string | null
  onCambiar: (cambio: Partial<Documentos>) => void
  onAnalizar: () => void
}

export function Carga({ obras, documentos: d, analizando, error, onCambiar, onAnalizar }: Props) {
  const enPdf = d.formaPeticion === 'pdf'
  const hayPeticion = enPdf ? d.peticionArchivo !== null : d.peticionTexto.trim() !== ''
  const hayObra = d.obra !== null || d.contrato !== null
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
            {obras.length > 0 && (
              <div className="obras" role="radiogroup" aria-labelledby="obra-titulo">
                {obras.map((o) => (
                  <label key={o.id} className="obra">
                    <input type="radio" name="obra" checked={d.obra?.id === o.id} onChange={() => onCambiar({ obra: o })} />
                    <span>
                      <b>{o.nombre}</b>
                      <small>
                        Guardada el {fechaLocal(o.creada_en)}: {o.documentos.map((x) => TIPOS[x.tipo]).join(', ')}
                      </small>
                    </span>
                  </label>
                ))}
                <label className="obra">
                  <input type="radio" name="obra" checked={d.obra === null} onChange={() => onCambiar({ obra: null })} />
                  <span><b>Cargar otra obra</b></span>
                </label>
              </div>
            )}
            {d.obra === null && (
              <>
                <div className="campo">
                  <CampoArchivo
                    id="contrato"
                    titulo="Presupuesto del contrato"
                    nombre="Presupuesto del contrato"
                    extension=".xlsx"
                    archivo={d.contrato}
                    ayuda="Excel (.xlsx) con unidad, cantidad y precio unitario."
                    noAdmitido="El presupuesto del contrato debe estar en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla."
                    onElegir={(contrato) => onCambiar({ contrato })}
                  />
                </div>
                <div className="campo">
                  <CampoArchivo
                    id="especificaciones"
                    titulo="Especificaciones técnicas (opcional)"
                    nombre="Especificaciones técnicas (opcional)"
                    extension=".pdf"
                    archivo={d.especificaciones}
                    ayuda="PDF con texto. Ayuda a reconocer ítems que el presupuesto del contrato nombra solo por su marca."
                    noAdmitido="Las especificaciones deben estar en PDF."
                    opcional
                    onElegir={(especificaciones) => onCambiar({ especificaciones })}
                  />
                </div>
                <div className="campo">
                  <CampoArchivo
                    id="bases"
                    titulo="Bases administrativas (opcional)"
                    nombre="Bases administrativas (opcional)"
                    extension=".pdf"
                    archivo={d.bases}
                    ayuda="PDF con texto. De aquí salen las multas y topes; sin las bases no hay recomendación."
                    noAdmitido="Las bases deben estar en PDF."
                    opcional
                    onElegir={(bases) => onCambiar({ bases })}
                  />
                </div>
              </>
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
          <p className="nota" role="status">
            {analizando
              ? 'Comparando cada trabajo pedido con las partidas del presupuesto del contrato.'
              : listo
                ? 'Nada se envía al mandante en este paso.'
                : `Falta ${[!hayObra && 'el presupuesto del contrato', !hayPeticion && 'la solicitud'].filter(Boolean).join(' y ')}.`}
          </p>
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
