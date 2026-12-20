import { useRef, useState, type FormEvent } from 'react'
import { guardarObra, modoEjemplo, reemplazarDocumento } from './api'
import { CampoArchivo, EstadoLista, TIPOS, type ListaObras } from './Carga'
import type { Obra, TipoDocumento } from './tipos'

const ORDEN: TipoDocumento[] = ['contrato', 'especificaciones', 'bases']
const ROTULO: Record<TipoDocumento, string> = { contrato: 'Contrato', especificaciones: 'Especificaciones', bases: 'Bases' }
const EXTENSION: Record<TipoDocumento, string> = { contrato: '.xlsx', especificaciones: '.pdf', bases: '.pdf' }

interface Props {
  obras: Obra[]
  lista: ListaObras
  onGuardada: (obra: Obra) => void
  onReemplazada: (obra: Obra) => void
}

export function Obras({ obras, lista, onGuardada, onReemplazada }: Props) {
  const [agregando, setAgregando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [ocupada, setOcupada] = useState<string | null>(null)
  // Sin la lista completa no se sabe si es la primera.
  const primera = obras.length === 0 && !lista.cargando && !lista.error

  async function reemplazar(obra: Obra, tipo: TipoDocumento, archivo: File) {
    setError(null)
    if (!archivo.name.toLowerCase().endsWith(EXTENSION[tipo])) {
      setError(`${ROTULO[tipo]}: el archivo debe ser ${EXTENSION[tipo]}.`)
      return
    }
    setOcupada(obra.id)
    try {
      onReemplazada(await reemplazarDocumento(obra.id, tipo, archivo))
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setOcupada(null)
    }
  }

  return (
    <div className="pila">
      {/* Siempre montada: al reintentar repone el foco cuando ya no queda nada que mostrar. */}
      <section className="tarjeta" aria-label="Estado de la lista de obras" hidden={!lista.cargando && !lista.error}>
        <EstadoLista {...lista} />
      </section>
      {obras.length > 0 && (
        <section className="tarjeta" aria-label="Obras guardadas">
          <p className="nota">Las solicitudes ya analizadas no cambian.</p>
          <ul className="lista-obras">
            {obras.map((o) => (
              <li key={o.id} className="fila-obra">
                <b>{o.nombre}</b>
                <ul className="docs-obra">
                  {ORDEN.map((tipo) => {
                    const doc = o.documentos.find((d) => d.tipo === tipo)
                    return (
                      <li key={tipo} className={doc ? 'cargado' : 'faltante'}>
                        <span>
                          {ROTULO[tipo]}: {doc ? 'cargado' : 'faltante'}
                          {doc && <small>{doc.nombre}</small>}
                        </span>
                        {!modoEjemplo && (
                          <BotonArchivo
                            texto={doc ? 'Reemplazar' : 'Cargar'}
                            etiqueta={`${doc ? 'Reemplazar' : 'Cargar'} ${TIPOS[tipo]} de ${o.nombre}`}
                            extension={EXTENSION[tipo]}
                            deshabilitado={ocupada === o.id}
                            onElegir={(a) => reemplazar(o, tipo, a)}
                          />
                        )}
                      </li>
                    )
                  })}
                </ul>
              </li>
            ))}
          </ul>
          {error && <p className="error" role="alert">{error}</p>}
        </section>
      )}

      {primera || agregando ? (
        <AltaObra
          primera={primera}
          onGuardada={(o) => {
            setAgregando(false)
            onGuardada(o)
          }}
        />
      ) : (
        <div>
          <button type="button" onClick={() => setAgregando(true)}>Agregar obra</button>
        </div>
      )}
    </div>
  )
}

function BotonArchivo(p: {
  texto: string
  etiqueta: string
  extension: string
  deshabilitado: boolean
  onElegir: (archivo: File) => void
}) {
  const entrada = useRef<HTMLInputElement>(null)
  return (
    <>
      <input
        ref={entrada}
        type="file"
        hidden
        accept={p.extension}
        aria-label={p.etiqueta}
        onChange={(e) => {
          const archivo = e.target.files?.[0]
          e.target.value = ''
          if (archivo) p.onElegir(archivo)
        }}
      />
      <button type="button" disabled={p.deshabilitado} aria-label={p.etiqueta} onClick={() => entrada.current?.click()}>
        {p.texto}
      </button>
    </>
  )
}

function AltaObra({ primera, onGuardada }: { primera: boolean; onGuardada: (obra: Obra) => void }) {
  const [contrato, setContrato] = useState<File | null>(null)
  const [especificaciones, setEspecificaciones] = useState<File | null>(null)
  const [bases, setBases] = useState<File | null>(null)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setGuardando(true)
    try {
      onGuardada(await guardarObra({
        obra: null, contrato, especificaciones, bases, formaPeticion: 'pdf', peticionArchivo: null, peticionTexto: '',
      }))
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setGuardando(false)
    }
  }

  return (
    <form className="tarjeta" onSubmit={enviar}>
      <fieldset disabled={guardando}>
        <h2>{primera ? 'Carga tu primera obra' : 'Agregar obra'}</h2>
        <p className="nota">Sus documentos quedan guardados para las próximas solicitudes.</p>
        <div className="campo">
          <CampoArchivo
            id="contrato" titulo="Presupuesto del contrato" nombre="Presupuesto del contrato" extension=".xlsx"
            archivo={contrato} ayuda="Excel (.xlsx) con unidad, cantidad y precio unitario."
            noAdmitido="El presupuesto del contrato debe estar en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla."
            onElegir={setContrato}
          />
        </div>
        <div className="campo">
          <CampoArchivo
            id="especificaciones" titulo="Especificaciones técnicas (opcional)" nombre="Especificaciones técnicas (opcional)"
            extension=".pdf" archivo={especificaciones}
            ayuda="PDF con texto. Ayuda a reconocer ítems que el presupuesto del contrato nombra solo por su marca."
            noAdmitido="Las especificaciones deben estar en PDF." opcional onElegir={setEspecificaciones}
          />
        </div>
        <div className="campo">
          <CampoArchivo
            id="bases" titulo="Bases administrativas (opcional)" nombre="Bases administrativas (opcional)"
            extension=".pdf" archivo={bases}
            ayuda="PDF con texto. De aquí salen las multas y topes; sin las bases no hay recomendación."
            noAdmitido="Las bases deben estar en PDF." opcional onElegir={setBases}
          />
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="pie">
          <p className="nota" role="status">{guardando ? 'Leyendo los documentos…' : contrato ? '' : 'Falta el presupuesto del contrato.'}</p>
          <div>
            <button className="principal" type="submit" disabled={!contrato}>{guardando ? 'Guardando…' : 'Guardar obra'}</button>
          </div>
        </div>
      </fieldset>
    </form>
  )
}
