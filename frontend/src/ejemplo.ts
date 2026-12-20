// Backend simulado con el caso ficticio de la spec. Solo se usa sin VITE_API_URL.
// Las reglas reales viven en el backend (domain/).
import type { Analisis, CambioTrabajo, Trabajo } from './tipos'

const CONTRATO = 'contrato-pintura.xlsx'
const PETICION = 'Petición'
const TOTAL_CONTRATO = 18_001_500

const PRECIOS: Record<string, number> = {
  '2.10.1': 6500,
  '3.12.1.1': 5500,
  '3.12.2.2': 4500,
  '3.12.2.4': 5500,
}

const trabajosIniciales: Trabajo[] = [
  {
    id: 't1',
    descripcion: 'Esmalte sintético en puertas y protecciones metálicas del subterráneo',
    clase: 'cantidad_extra',
    motivo: 'El contrato incluye 120 m² y la petición sube el total a 240 m². Se cobran los 120 m² de diferencia.',
    partida: '3.12.2.4',
    cantidad_pedida: 240,
    cantidad_extra: 120,
    unidad: 'm²',
    precio_unitario: 5500,
    monto: 660_000,
    citas: [
      { documento: PETICION, fragmento: 'el esmalte sintético queda en un total de 240 m²' },
      { documento: CONTRATO, fragmento: 'Esmalte sintético en puertas y protecciones metálicas' },
    ],
    faltantes: [],
    decision: 'pendiente',
  },
  {
    id: 't2',
    descripcion: 'Revestimiento texturado de grano grueso en el muro del frente',
    clase: 'partida_nueva',
    motivo: 'Ninguna partida del contrato incluye revestimiento texturado.',
    partida: null,
    cantidad_pedida: 36,
    cantidad_extra: 36,
    unidad: 'm²',
    precio_unitario: null,
    monto: null,
    citas: [
      {
        documento: PETICION,
        fragmento: 'Ese muro va con revestimiento texturado de grano grueso, no con látex. Son 36 m².',
      },
    ],
    faltantes: ['precio_unitario'],
    decision: 'pendiente',
  },
  {
    id: 't3',
    descripcion: 'Látex exterior en los muros que dan a los vecinos',
    clase: 'ya_cubierto',
    motivo: 'El contrato los llama "muros medianeros" y ya los incluye. Los 140 m² caben en los 801 m² contratados.',
    partida: '3.12.1.1',
    cantidad_pedida: 140,
    cantidad_extra: 0,
    unidad: 'm²',
    precio_unitario: 5500,
    monto: 0,
    citas: [
      { documento: PETICION, fragmento: 'Falta pintar por fuera los muros que dan a los vecinos. Son 140 m²' },
      {
        documento: CONTRATO,
        fragmento: 'Pintura látex exterior en fachadas y muros medianeros existentes, incluye empaste exterior',
      },
    ],
    faltantes: [],
    decision: 'pendiente',
  },
  {
    id: 't4',
    descripcion: 'Repintar el sector del tabique demolido en el segundo piso',
    clase: 'requiere_revision',
    motivo: 'La petición no dice cuántos metros son ni con qué pintura.',
    partida: null,
    cantidad_pedida: null,
    cantidad_extra: null,
    unidad: 'm²',
    precio_unitario: null,
    monto: null,
    citas: [
      {
        documento: PETICION,
        fragmento: 'En el segundo piso se demolió el tabique de la sala de reuniones. Hay que repintar ese sector.',
      },
    ],
    faltantes: ['cantidad', 'precio_unitario'],
    decision: 'pendiente',
  },
]

let trabajos: Trabajo[] = []
let listoDesde = 0

function analisis(): Analisis {
  const total = trabajos
    .filter((t) => t.decision === 'aprobada')
    .reduce((suma, t) => suma + (t.monto ?? 0), 0)
  return {
    id: 'ejemplo',
    estado: 'listo',
    error: null,
    total_contrato: TOTAL_CONTRATO,
    total_adicionales: total,
    porcentaje: (total / TOTAL_CONTRATO) * 100,
    trabajos: structuredClone(trabajos),
  }
}

export async function crear(): Promise<string> {
  trabajos = structuredClone(trabajosIniciales)
  listoDesde = Date.now() + 1500
  return 'ejemplo'
}

export async function consultar(): Promise<Analisis> {
  if (Date.now() >= listoDesde) return analisis()
  return {
    id: 'ejemplo',
    estado: 'procesando',
    error: null,
    total_contrato: null,
    total_adicionales: null,
    porcentaje: null,
    trabajos: [],
  }
}

export async function cambiar(trabajoId: string, cambio: CambioTrabajo): Promise<Analisis> {
  const t = trabajos.find((x) => x.id === trabajoId)
  if (!t) throw new Error('No se encontró el trabajo.')

  if (cambio.partida && !(cambio.partida in PRECIOS)) {
    throw new Error(`El contrato no tiene el ítem ${cambio.partida}.`)
  }

  if (cambio.cantidad !== undefined || cambio.precio_unitario !== undefined || cambio.partida !== undefined) {
    if (cambio.partida !== undefined) t.partida = cambio.partida
    if (cambio.cantidad !== undefined) t.cantidad_extra = cambio.cantidad
    else t.cantidad_extra ??= t.cantidad_pedida
    t.precio_unitario = t.partida ? PRECIOS[t.partida] : (cambio.precio_unitario ?? t.precio_unitario)
    t.faltantes = []
    if (t.cantidad_extra === null) t.faltantes.push('cantidad')
    if (t.precio_unitario === null) t.faltantes.push('precio_unitario')
    t.monto =
      t.cantidad_extra !== null && t.precio_unitario !== null
        ? Math.round(t.cantidad_extra * t.precio_unitario)
        : null
    if (t.monto !== null) {
      t.clase = !t.partida ? 'partida_nueva' : t.cantidad_extra === 0 ? 'ya_cubierto' : 'cantidad_extra'
    }
    const nota = ' Datos completados por ti.'
    if (!t.motivo.endsWith(nota)) t.motivo += nota
  }

  if (cambio.decision) t.decision = cambio.decision
  return analisis()
}
