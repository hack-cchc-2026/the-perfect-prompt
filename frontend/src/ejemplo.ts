// Backend simulado con el caso ficticio de la spec. Solo se usa sin VITE_API_URL.
// Repite las reglas que el caso necesita; las reales viven en domain/reglas.py.
import type { Analisis, Anexo, CambioAnexo, CambioTrabajo, Cita, Decision, Trabajo } from './tipos'

const TOTAL_CONTRATO = 1_880_613_260

interface Partida {
  descripcion: string
  unidad: string
  precio: number
}

const PARTIDAS: Record<string, Partida> = {
  '1.5.1': { descripcion: 'Trazado de Arquitectura y niveles', unidad: 'm2', precio: 2800 },
  '2.1.2': { descripcion: 'Hormigón de Fundaciones G-30', unidad: 'm3', precio: 165_000 },
  '2.1.3': { descripcion: 'Moldaje Fundaciones', unidad: 'm2', precio: 22_000 },
  '2.1.4': { descripcion: 'Enfierraduras de fundaciones', unidad: 'kg', precio: 2100 },
  '3.2.1': { descripcion: 'Pintura Chilcorrofin', unidad: 'm2', precio: 24_000 },
  '3.2.3': { descripcion: 'Franjas antideslizantes', unidad: 'ml', precio: 4500 },
  '3.11.1': { descripcion: 'Baranda Metálica', unidad: 'ml', precio: 140_000 },
  '4.3.1': { descripcion: 'Pavimento patio hormigón G-20', unidad: 'm2', precio: 32_000 },
}

/** Lo que entrega el modelo. En este caso toda cantidad indicada es adicional. */
interface Extraido {
  descripcion: string
  capitulo: string
  partida: string | null
  cantidad: number | null
  unidad: string
  motivo: string
  dudaCalce?: string
  citas: Cita[]
}

interface Registro {
  id: string
  extraido: Extraido
  /** Ausente si la persona no tocó la partida; nula si es precio convenido. */
  partida?: string | null
  cantidad?: number
  /** Unidad que se mostraba al ingresar la cantidad. */
  unidad?: string
  precio?: number
  decision: Decision
}

const peticion = (fragmento: string): Cita => ({ documento: 'peticion', fragmento, pagina: 1 })
const contrato = (codigo: string): Cita => ({
  documento: 'contrato',
  fragmento: PARTIDAS[codigo].descripcion,
  pagina: null,
})

const EXTRAIDOS: Extraido[] = [
  {
    descripcion: 'Trazado y niveles',
    capitulo: 'Trabajos previos',
    partida: '1.5.1',
    cantidad: 142,
    unidad: 'm2',
    motivo: 'El presupuesto del contrato ya tiene precio para trazado y niveles.',
    citas: [peticion('Trazado y niveles del escenario: 142 m2'), contrato('1.5.1')],
  },
  {
    descripcion: 'Demolición de pavimento existente',
    capitulo: 'Trabajos previos',
    partida: null,
    cantidad: 28,
    unidad: 'm2',
    motivo: 'Ningún ítem del presupuesto del contrato incluye la demolición de pavimento.',
    citas: [peticion('Demolición de pavimento existente: 28 m2')],
  },
  {
    descripcion: 'Hormigón de fundaciones G-25',
    capitulo: 'Obra gruesa',
    partida: '2.1.2',
    cantidad: 9.3,
    unidad: 'm3',
    motivo: 'El presupuesto del contrato tiene un ítem parecido.',
    dudaCalce: 'El presupuesto del contrato tiene hormigón G-30 y la solicitud pide G-25.',
    citas: [peticion('Hormigón de fundaciones G-25: 9,3 m3'), contrato('2.1.2')],
  },
  {
    descripcion: 'Enfierradura de fundaciones',
    capitulo: 'Obra gruesa',
    partida: '2.1.4',
    cantidad: 380,
    unidad: 'kg',
    motivo: 'El presupuesto del contrato ya tiene precio para la enfierradura de fundaciones.',
    citas: [peticion('Enfierradura de fundaciones: 380 kg'), contrato('2.1.4')],
  },
  {
    descripcion: 'Cubierta de policarbonato 6 mm',
    capitulo: 'Terminaciones',
    partida: null,
    cantidad: 36,
    unidad: 'm2',
    motivo: 'Ningún ítem del presupuesto del contrato incluye cubierta de policarbonato.',
    citas: [peticion('Cubierta de policarbonato de 6 mm: 36 m2')],
  },
  {
    descripcion: 'Deck WPC del escenario',
    capitulo: 'Terminaciones',
    partida: null,
    cantidad: 26,
    unidad: 'm2',
    motivo: 'Ningún ítem del presupuesto del contrato incluye deck WPC.',
    citas: [peticion('Deck WPC del escenario: 26 m2')],
  },
  {
    descripcion: 'Pintura antideslizante',
    capitulo: 'Terminaciones',
    partida: '3.2.1',
    cantidad: 19,
    unidad: 'm2',
    motivo: 'El presupuesto del contrato la llama solo "Pintura Chilcorrofin"; las especificaciones aclaran que es la antideslizante.',
    citas: [
      peticion('Pintura antideslizante con granos de cuarzo: 19 m2'),
      contrato('3.2.1'),
      { documento: 'especificaciones', fragmento: 'se incorporarán granos de cuarzo fino a la pintura antes de aplicarla', pagina: 3 },
    ],
  },
  {
    descripcion: 'Baranda de doble pasamanos',
    capitulo: 'Terminaciones',
    partida: '3.11.1',
    cantidad: 11.2,
    unidad: 'ml',
    motivo: 'El presupuesto del contrato tiene un ítem parecido.',
    dudaCalce: 'El ítem "Baranda Metálica" no dice si lleva doble pasamanos.',
    citas: [peticion('Baranda de doble pasamanos: 11,2 ml'), contrato('3.11.1')],
  },
  {
    descripcion: 'Reposición de pavimento G-20',
    capitulo: 'Obras exteriores',
    partida: '4.3.1',
    cantidad: 12,
    unidad: 'm2',
    motivo: 'El presupuesto del contrato ya tiene precio para pavimento de hormigón G-20.',
    citas: [peticion('Reposición de pavimento G-20: 12 m2'), contrato('4.3.1')],
  },
  {
    descripcion: 'Proyector LED 150 W',
    capitulo: 'Instalaciones',
    partida: null,
    cantidad: null,
    unidad: 'Unid',
    motivo: 'Ningún ítem del presupuesto del contrato incluye proyectores LED.',
    citas: [peticion('Proyectores LED de 150 W para el escenario')],
  },
]

const ANEXO_PENDIENTE: Anexo = { estado: 'pendiente', documento_numero: null, documento_fecha: null }

let registros: Registro[] = []
let anexo = ANEXO_PENDIENTE
let listoDesde = 0

// `toFixed` quita el error binario (9,3 × 175.000) antes de redondear a pesos.
const pesos = (n: number) => Math.round(Number(n.toFixed(4)))
const recargo = (n: number, tasa: number) => pesos((n * tasa) / 100)

function calcular(r: Registro): Trabajo {
  const e = r.extraido
  const codigo = r.partida !== undefined ? r.partida : e.partida
  const partida = codigo ? PARTIDAS[codigo] : null
  const cantidad = r.cantidad ?? e.cantidad
  const unidad = r.cantidad === undefined ? e.unidad : (r.unidad ?? e.unidad)

  const revisar: string[] = []
  if (e.dudaCalce && r.partida === undefined) revisar.push(e.dudaCalce)
  if (cantidad === null) revisar.push('La petición no indica una cantidad válida.')
  if (partida && unidad !== partida.unidad) {
    revisar.push(`La cantidad está en ${unidad} y el presupuesto del contrato usa ${partida.unidad}.`)
  }

  const precio = partida ? partida.precio : (r.precio ?? null)
  const faltantes: string[] = []
  if (cantidad === null) faltantes.push('cantidad')
  if (precio === null) faltantes.push('precio_unitario')
  const extra = revisar.length > 0 ? null : cantidad

  return {
    id: r.id,
    descripcion: e.descripcion,
    capitulo: e.capitulo,
    clase:
      extra === null ? 'requiere_revision' : !partida ? 'partida_nueva' : extra > 0 ? 'cantidad_extra' : 'ya_cubierto',
    motivo: [e.motivo, ...revisar].join(' '),
    partida: codigo,
    cantidad_pedida: e.cantidad,
    cantidad_extra: extra,
    unidad: partida?.unidad ?? unidad,
    precio_unitario: precio,
    monto: extra !== null && precio !== null ? pesos(extra * precio) : null,
    citas: e.citas,
    faltantes,
    decision: r.decision,
  }
}

function analisis(): Analisis {
  const trabajos = registros.map(calcular)
  const costoDirecto = trabajos
    .filter((t) => t.decision === 'aprobada')
    .reduce((suma, t) => suma + (t.monto ?? 0), 0)
  const gastosGenerales = recargo(costoDirecto, 10)
  const utilidades = recargo(costoDirecto, 20)
  const neto = costoDirecto + gastosGenerales + utilidades
  const iva = recargo(neto, 19)
  return {
    id: 'ejemplo',
    estado: 'listo',
    error: null,
    grabada: false,
    total_contrato: TOTAL_CONTRATO,
    costo_directo: costoDirecto,
    gastos_generales: gastosGenerales,
    utilidades,
    total_adicionales: neto,
    iva,
    total: neto + iva,
    porcentaje: Math.round((neto / TOTAL_CONTRATO) * 10_000) / 100,
    anexo,
    trabajos,
  }
}

export async function crear(): Promise<string> {
  registros = EXTRAIDOS.map((extraido, i) => ({ id: `T${i + 1}`, extraido, decision: 'pendiente' }))
  anexo = ANEXO_PENDIENTE
  listoDesde = Date.now() + 1500
  return 'ejemplo'
}

export async function consultar(): Promise<Analisis> {
  if (Date.now() >= listoDesde) return analisis()
  return {
    id: 'ejemplo',
    estado: 'procesando',
    error: null,
    grabada: false,
    total_contrato: null,
    costo_directo: null,
    gastos_generales: null,
    utilidades: null,
    total_adicionales: null,
    iva: null,
    total: null,
    porcentaje: null,
    anexo: null,
    trabajos: [],
  }
}

export async function cambiarAnexo(cambio: CambioAnexo): Promise<Analisis> {
  if (cambio.estado !== 'aprobado') {
    anexo = { ...ANEXO_PENDIENTE, estado: cambio.estado }
    return analisis()
  }
  const numero = cambio.documento_numero?.trim()
  const faltan = [!numero && 'el número', !cambio.documento_fecha && 'la fecha'].filter(Boolean)
  if (!numero || !cambio.documento_fecha) {
    throw new Error(`Para aprobar el presupuesto falta ${faltan.join(' y ')} del documento del mandante.`)
  }
  if (!registros.some((r) => r.decision === 'aprobada' && calcular(r).monto)) {
    throw new Error('Para aprobar el presupuesto debe haber al menos un trabajo aprobado con monto.')
  }
  anexo = { estado: 'aprobado', documento_numero: numero, documento_fecha: cambio.documento_fecha }
  return analisis()
}

export async function cambiar(trabajoId: string, cambio: CambioTrabajo): Promise<Analisis> {
  if (anexo.estado === 'aprobado') {
    throw new Error('El presupuesto está aprobado. Para cambiar un trabajo, primero vuelve el presupuesto a pendiente.')
  }
  const i = registros.findIndex((r) => r.id === trabajoId)
  if (i < 0) throw new Error('Trabajo no encontrado.')
  const actual = registros[i]
  const nuevo = { ...actual }

  if (cambio.partida !== undefined) {
    if (cambio.partida !== null && !Object.hasOwn(PARTIDAS, cambio.partida)) {
      throw new Error(`El presupuesto del contrato no tiene el ítem ${cambio.partida}.`)
    }
    nuevo.partida = cambio.partida
  }
  const codigo = nuevo.partida !== undefined ? nuevo.partida : nuevo.extraido.partida

  if (cambio.cantidad !== undefined) {
    if (cambio.cantidad < 0 || (cambio.cantidad === 0 && codigo === null)) {
      throw new Error('La cantidad debe ser mayor que cero.')
    }
    nuevo.cantidad = cambio.cantidad
    nuevo.unidad = calcular(actual).unidad ?? undefined
  }

  if (cambio.precio_unitario !== undefined) {
    if (codigo !== null) throw new Error('El precio de un ítem del presupuesto del contrato no se puede cambiar.')
    if (cambio.precio_unitario <= 0) throw new Error('El precio debe ser mayor que cero.')
    nuevo.precio = cambio.precio_unitario
  }

  if (cambio.partida !== undefined || cambio.cantidad !== undefined || cambio.precio_unitario !== undefined) {
    nuevo.decision = 'pendiente'
  }
  if (cambio.decision) {
    nuevo.decision = cambio.decision
    if (cambio.decision === 'aprobada' && !calcular(nuevo).monto) {
      throw new Error('No se puede aprobar un trabajo sin monto. Completa sus datos primero.')
    }
  }

  // Cambiar un anexo rechazado lo deja pendiente otra vez.
  if (anexo.estado === 'rechazado' && JSON.stringify(nuevo) !== JSON.stringify(actual)) anexo = ANEXO_PENDIENTE
  registros[i] = nuevo
  return analisis()
}
