import { useState, type FormEvent } from 'react'
import type { Documentos } from './tipos'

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
      <label htmlFor={p.id} className="zona-archivo">
        <span className="boton">{p.archivo ? 'Cambiar archivo' : 'Elegir archivo'}</span>
        <span className="nombre-archivo">{p.archivo?.name ?? 'Ningún archivo elegido'}</span>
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

interface Props {
  documentos: Documentos
  analizando: boolean
  error: string | null
  onCambiar: (cambio: Partial<Documentos>) => void
  onAnalizar: () => void
}

export function Carga({ documentos: d, analizando, error, onCambiar, onAnalizar }: Props) {
  const enPdf = d.formaPeticion === 'pdf'
  const hayPeticion = enPdf ? d.peticionArchivo !== null : d.peticionTexto.trim() !== ''
  const listo = d.contrato !== null && hayPeticion

  function enviar(e: FormEvent) {
    e.preventDefault()
    onAnalizar()
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>¿Lo que te piden ya está en el presupuesto del contrato?</h1>
          <p>
            Carga el presupuesto del contrato y la solicitud del mandante. Verás qué precios ya están en el presupuesto del contrato,
            cuáles debes convenir y cuánto suma el presupuesto.
          </p>
        </div>
      </header>
      <main>
      <form className="carga" onSubmit={enviar}>
        <fieldset disabled={analizando}>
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

          <fieldset className="campo">
            <legend>Solicitud del mandante</legend>
            <div className="opciones">
              <label>
                <input
                  type="radio"
                  name="forma-peticion"
                  checked={enPdf}
                  onChange={() => onCambiar({ formaPeticion: 'pdf' })}
                />
                Cargar un PDF
              </label>
              <label>
                <input
                  type="radio"
                  name="forma-peticion"
                  checked={!enPdf}
                  onChange={() => onCambiar({ formaPeticion: 'texto' })}
                />
                Pegar el texto
              </label>
            </div>
            {enPdf ? (
              <CampoArchivo
                id="peticion-archivo"
                nombre="Solicitud en PDF"
                extension=".pdf"
                archivo={d.peticionArchivo}
                ayuda="PDF con texto, no escaneado."
                noAdmitido="La solicitud debe estar en PDF. Si la tienes en otro formato, pega el texto."
                onElegir={(peticionArchivo) => onCambiar({ peticionArchivo })}
              />
            ) : (
              <textarea
                aria-label="Texto de la solicitud"
                rows={12}
                value={d.peticionTexto}
                placeholder="Pega aquí el correo o documento completo"
                onChange={(e) => onCambiar({ peticionTexto: e.target.value })}
              />
            )}
          </fieldset>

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

          {error && <p className="error" role="alert">{error}</p>}

          <button className="principal" type="submit" disabled={!listo}>
            {analizando ? 'Analizando…' : 'Analizar solicitud'}
          </button>
          <p className="nota" role="status">
            {analizando
              ? 'Comparando cada trabajo pedido con las partidas del presupuesto del contrato.'
              : !listo
                ? `Falta ${[!d.contrato && 'el presupuesto del contrato', !hayPeticion && 'la solicitud'].filter(Boolean).join(' y ')}.`
                : ''}
          </p>
        </fieldset>
      </form>
      </main>
    </>
  )
}
