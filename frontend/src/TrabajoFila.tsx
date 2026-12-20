import { useEffect, useRef, useState } from 'react'
import { Correccion } from './Correccion'
import { cantidad, monto } from './formato'
import { Icono } from './Icono'
import type { CambioTrabajo, Clase, Trabajo, CotizacionesTrabajo } from './tipos'

const CLASES: Record<Clase, string> = {
  ya_cubierto: 'Ya cubierto',
  cantidad_extra: 'Precio del presupuesto del contrato',
  partida_nueva: 'Precio convenido',
  requiere_revision: 'Requiere revisión',
}

const DOCUMENTOS: Record<string, string> = {
  peticion: 'Solicitud',
  contrato: 'Presupuesto del contrato',
  especificaciones: 'Especificaciones técnicas',
}

const FALTANTES: Record<string, string> = {
  cantidad: 'la cantidad',
  precio_unitario: 'el precio',
  partida: 'la partida',
  unidad: 'la unidad',
}

interface Props {
  trabajo: Trabajo
  /** Con el anexo aprobado, el trabajo solo se puede leer. */
  cotizacion?: CotizacionesTrabajo
  bloqueado: boolean
  onCambiar: (cambio: CambioTrabajo) => Promise<void>
  onCotizar: (consulta: string) => Promise<void>
}

export function TrabajoFila({ trabajo: t, cotizacion, bloqueado, onCambiar, onCotizar }: Props) {
  const [abierta, setAbierta] = useState(false)
  const [editando, setEditando] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fila = useRef<HTMLTableRowElement>(null)
  /** Foco por reponer tras el próximo render. Si falló, vuelve a `origen`, el control pulsado. */
  const reponer = useRef<{ origen: Element | null; fallo: boolean; desplazar: boolean } | null>(null)

  // Decidir o cerrar la corrección desmonta o deshabilita el control pulsado.
  useEffect(() => {
    if (!reponer.current || guardando) return
    const { origen, fallo, desplazar } = reponer.current
    reponer.current = null
    const actual = document.activeElement
    // `origen` puede seguir enfocado: React reutiliza el mismo botón con otra acción.
    if (actual && actual !== document.body && actual !== origen) return
    const destino = fallo && origen instanceof HTMLElement && origen.isConnected
      ? origen
      : fila.current?.querySelector<HTMLElement>('.decision button') ?? fila.current?.querySelector<HTMLElement>('.abrir')
    destino?.focus({ preventScroll: !desplazar })
  })

  const estadosCotizacion = {
    precio_propuesto: 'Precio de mercado propuesto',
    requiere_validacion: 'Referencias por validar',
    sin_precio: 'Sin precio acreditado',
    error: 'Búsqueda no disponible',
    modificado_manualmente: 'Precio corregido manualmente',
  }

  const cubierto = t.clase === 'ya_cubierto'
  const pendiente = t.decision === 'pendiente'
  const aprobable = t.monto !== null && t.monto > 0 && t.clase !== 'requiere_revision'
  const faltan = t.faltantes.map((f) => FALTANTES[f] ?? f).join(' y ')

  const ubicacion = [t.capitulo && `Capítulo: ${t.capitulo}`, t.partida && `Ítem del presupuesto del contrato: ${t.partida}`]
    .filter(Boolean)
    .join('. ')

  async function guardar(cambio: CambioTrabajo) {
    setError(null)
    setGuardando(true)
    const origen = document.activeElement
    let seMovio = false
    const marcar = () => {
      seMovio = true
    }
    document.addEventListener('focusin', marcar)
    document.addEventListener('pointerdown', marcar)
    let fallo = false
    try {
      await onCambiar(cambio)
      // Marcar quién ejecuta no cierra una corrección a medio escribir.
      if (cambio.subcontratado === undefined) setEditando(false)
    } catch (e) {
      fallo = true
      setError((e as Error).message)
    } finally {
      document.removeEventListener('focusin', marcar)
      document.removeEventListener('pointerdown', marcar)
      if (cambio.subcontratado === undefined && !seMovio) {
        reponer.current = { origen, fallo, desplazar: editando }
      }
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
      <tr ref={fila} className={`fila ${t.decision} ${abierta ? 'abierta' : ''}`}>
        <td className="nombre">
          <button type="button" className="abrir" aria-expanded={abierta} onClick={alternar}>
            <Icono tipo="abajo" />
            <span>{t.descripcion}</span>
          </button>
          <label className="ejecuta">
            <input
              type="checkbox"
              checked={t.subcontratado}
              disabled={bloqueado}
              aria-label={`Subcontratado: ${t.descripcion}`}
              onChange={(e) => {
                // Sin deshabilitarla al guardar: perdería el foco del teclado.
                if (!guardando) void guardar({ subcontratado: e.currentTarget.checked })
              }}
            />
            Subcontratado
          </label>
        </td>
        <td data-rotulo="Resultado"><span className={`clase ${t.clase}`}>{CLASES[t.clase]}</span></td>
        <td data-rotulo="Cantidad" className="num">
          {t.cantidad_extra !== null ? `${cantidad(t.cantidad_extra)} ${t.unidad ?? ''}`
            : t.faltantes.includes('cantidad') ? 'Falta' : 'Por revisar'}
        </td>
        <td data-rotulo="Precio unitario" className="num">
          {t.precio_unitario !== null ? monto(t.precio_unitario) : 'Falta'}
          {cotizacion && (
            <p className="nota">
              <button type="button" className="texto" onClick={alternar}>
                {estadosCotizacion[cotizacion.estado]}
              </button>
            </p>
          )}
        </td>
        <td data-rotulo="Costo directo" className="num monto">{t.monto !== null ? monto(t.monto) : 'Sin monto'}</td>
        <td className="decision">
          {!pendiente ? (
            <>
              <span className="estado">
                {t.decision === 'aprobada' && <Icono tipo="check" />}
                {t.decision === 'aprobada' ? 'Aprobado' : 'Descartado'}
              </span>
              {!bloqueado && (
                <button type="button" className="texto" disabled={guardando} onClick={() => guardar({ decision: 'pendiente' })}>
                  Deshacer
                </button>
              )}
            </>
          ) : cubierto ? (
            <span className="nota">No se cobra</span>
          ) : bloqueado ? (
            <span className="nota">Sin decidir</span>
          ) : (
            <>
              {aprobable ? (
                <button type="button" className="principal" disabled={guardando} onClick={() => guardar({ decision: 'aprobada' })}>
                  Aprobar
                </button>
              ) : (
                <button type="button" className="principal" disabled={guardando} onClick={editar}>
                  {faltan ? 'Completar' : 'Revisar'}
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

                  {cotizacion && (
                    <section className="referencias-comerciales">
                      <h3>Referencias comerciales</h3>
                      <p className="nota">{estadosCotizacion[cotizacion.estado]}</p>

                      {cotizacion.seleccionada && (
                        <p>
                          <b>Oferta propuesta: </b>
                          {cotizacion.seleccionada.proveedor}
                          {' - '}
                          {monto(cotizacion.seleccionada.precio_neto ?? 0)}
                          {' netos por '}
                          {cotizacion.seleccionada.unidad}
                        </p>
                      )}

                      {cotizacion.alternativas.length === 0 && (
                        <p className="nota">
                          No hay referencias comerciales disponibles.
                        </p>
                      )}

                      {cotizacion.alternativas.map((c, i) => (
                        <div key={i} className="alternativa-comercial">
                          <div className="alternativa-linea">
                            <b>{c.proveedor}</b>
                            <span className="alternativa-precio">
                              {c.precio_neto !== null
                                ? `${monto(c.precio_neto)} neto / ${c.unidad}`
                                : 'Precio neto no acreditado'}
                            </span>
                            <span className="alternativa-acciones">
                            {(
                              c.url.toLowerCase().startsWith('https://') ||
                              c.url.toLowerCase().startsWith('http://')
                            ) && (
                              <a href={c.url} target="_blank" rel="noopener noreferrer">
                                Consultar fuente comercial
                              </a>
                            )}
                            {c.precio_neto !== null && t.partida === null && pendiente && !bloqueado && (
                              <button
                                type="button"
                                className="texto"
                                disabled={guardando}
                                onClick={() => guardar({
                                  decision: 'pendiente',
                                  precio_unitario: c.precio_neto as number,
                                  ...(t.clase === 'requiere_revision' ? { partida: null } : {}),
                                })}
                              >
                                Usar este precio
                              </button>
                            )}
                            </span>
                          </div>
                          <details>
                            <summary>Detalle</summary>
                            <p>{c.producto}</p>
                            <p>
                              Precio publicado: {monto(c.precio_publicado)}
                              {' / '}{c.unidad}
                              {' · '}
                              {c.incluye_iva === true
                                ? 'IVA incluido'
                                : c.incluye_iva === false
                                  ? 'Sin IVA'
                                  : 'IVA desconocido'}
                            </p>
                            {c.conversion && (
                              <div className="conversion-comercial">
                                <strong>Conversión comercial verificable</strong>
                                <p>
                                  Precio neto original: {monto(c.conversion.precio_neto_original)}
                                  {' / '}{c.conversion.unidad_original}
                                </p>
                                <p>
                                  Dimensiones: {c.conversion.ancho_m} × {c.conversion.largo_m} m
                                  {' · '}Superficie: {c.conversion.superficie_m2} m²
                                </p>
                                <p>
                                  Precio equivalente: {monto(c.conversion.precio_neto_convertido)}
                                  {' / '}{c.conversion.unidad_destino}
                                </p>
                                <small>
                                  Equivalencia proporcional. No incluye desperdicios,
                                  transporte ni instalación.
                                </small>
                              </div>
                            )}
                            <p className="cita">{c.fragmento}</p>
                            {c.observaciones.map((o, j) => (
                              <p key={j} className="nota">{o}</p>
                            ))}
                          </details>
                        </div>
                      ))}

                      <p className="nota">
                        Referencias web sujetas a revisión humana.
                      </p>
                    </section>
                  )}
                  {ubicacion && <p className="cita">{ubicacion}</p>}
                  {t.citas.map((c, i) => (
                    <p key={i} className="cita"><b>{DOCUMENTOS[c.documento] ?? c.documento}{c.pagina ? `, página ${c.pagina}` : ''}:</b> “{c.fragmento}”</p>
                  ))}
                </div>
              )}
              <div>
                {editando && pendiente && !bloqueado ? (
                  <Correccion
                    trabajo={t}
                    guardando={guardando}
                    onGuardar={guardar}
                    onCotizar={async (consulta) => {
                      await onCotizar(consulta)
                      setAbierta(true)
                    }}
                    onCancelar={() => {
                      reponer.current = { origen: document.activeElement, fallo: false, desplazar: true }
                      setError(null)
                      setEditando(false)
                    }}
                  />
                ) : (
                  abierta && pendiente && (
                    <div className="lado">
                      {faltan && <p className="falta">Falta {faltan}</p>}
                      {!bloqueado && (
                        <button type="button" onClick={editar}>{faltan ? 'Completar datos' : t.clase === 'requiere_revision' ? 'Revisar datos' : 'Corregir datos'}</button>
                      )}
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
