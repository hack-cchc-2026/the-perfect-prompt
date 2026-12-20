import { useState, type FormEvent } from 'react'

const FORMATO_NO_ADMITIDO =
  'Por ahora solo leemos contratos en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla'

interface Props {
  contrato: File | null
  peticion: string
  analizando: boolean
  error: string | null
  onContrato: (archivo: File | null) => void
  onPeticion: (texto: string) => void
  onAnalizar: () => void
}

export function Carga({ contrato, peticion, analizando, error, onContrato, onPeticion, onAnalizar }: Props) {
  const [errorArchivo, setErrorArchivo] = useState<string | null>(null)

  function elegir(archivo: File | undefined) {
    if (!archivo) return
    const valido = archivo.name.toLowerCase().endsWith('.xlsx')
    setErrorArchivo(valido ? null : FORMATO_NO_ADMITIDO)
    onContrato(valido ? archivo : null)
  }

  function enviar(e: FormEvent) {
    e.preventDefault()
    onAnalizar()
  }

  return (
    <>
      <header className="cabecera">
        <div>
          <h1>¿Lo que te piden ya está en tu contrato?</h1>
          <p>
            Carga el contrato y pega la petición de la constructora. Verás qué trabajos son adicionales y cuánto suman,
            antes de ejecutarlos.
          </p>
        </div>
      </header>
      <main>
      <form className="carga" onSubmit={enviar}>
        <fieldset disabled={analizando}>
          <div className="campo">
            <label htmlFor="contrato">Contrato con partidas y precios</label>
            <input
              id="contrato"
              type="file"
              accept=".xlsx"
              aria-describedby="ayuda-contrato"
              onChange={(e) => {
                elegir(e.target.files?.[0])
                e.target.value = ''
              }}
            />
            <label htmlFor="contrato" className="zona-archivo">
              <span className="boton">{contrato ? 'Cambiar archivo' : 'Elegir archivo'}</span>
              <span className="nombre-archivo">{contrato?.name ?? 'Ningún archivo elegido'}</span>
            </label>
            {errorArchivo ? (
              <p className="error" role="alert" id="ayuda-contrato">{errorArchivo}.</p>
            ) : (
              <p className="nota" id="ayuda-contrato">Excel (.xlsx) con unidad, cantidad y precio unitario.</p>
            )}
          </div>

          <div className="campo">
            <label htmlFor="peticion">Petición de la constructora</label>
            <textarea
              id="peticion"
              rows={12}
              value={peticion}
              placeholder="Pega aquí el correo o mensaje completo"
              onChange={(e) => onPeticion(e.target.value)}
            />
          </div>

          {error && <p className="error" role="alert">{error}</p>}

          <button className="principal" type="submit" disabled={!contrato || !peticion.trim()}>
            {analizando ? 'Analizando…' : 'Analizar petición'}
          </button>
          <p className="nota" role="status">
            {analizando
              ? 'Comparando cada trabajo pedido con las partidas del contrato.'
              : !contrato || !peticion.trim()
                ? 'Faltan el contrato o la petición.'
                : ''}
          </p>
        </fieldset>
      </form>
      </main>
    </>
  )
}
