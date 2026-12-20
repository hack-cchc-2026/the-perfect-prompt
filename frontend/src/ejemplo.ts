// Backend simulado con el caso ficticio de la spec. Solo se usa sin VITE_API_URL.
// Repite las reglas que el caso necesita; las reales viven en domain/reglas.py.
import type {
  Bases,
  NombreRegla,
  Analisis,
  Anexo,
  CambioAnexo,
  CambioPlazo,
  SugerenciaPlazo,
  CambioTrabajo,
  Cita,
  Decision,
  Ejecucion,
  Plazo,
  Recomendacion,
  ReglaBases,
  Trabajo,
} from './tipos'

const TOTAL_CONTRATO = 1_880_613_260
const GASTOS_GENERALES_PORCENTAJE = 10
const UTILIDADES_PORCENTAJE = 20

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
  subcontratado: boolean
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
let plazo: Plazo = { dias_agregados: null, holgura: null, ampliacion: null }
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
  if (cantidad === null) revisar.push('La solicitud no indica una cantidad válida.')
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
    subcontratado: r.subcontratado,
  }
}

function regla(
  nombre: NombreRegla, valor: number, unidad: ReglaBases['unidad'], fragmento: string, pagina: number,
): ReglaBases {
  return { nombre, valor, unidad, cita: { documento: 'bases', fragmento, pagina }, detalle: null }
}

const BASES: Bases = {
  error: null,
  reglas: [
    regla('dias_tramo_inicial', 5, 'días', 'por cada día corrido de atraso durante los primeros 5 días', 2),
    regla('tasa_tramo_inicial_por_mil', 1, '‰', 'se aplicará una multa de 1 ‰ del valor neto del contrato', 2),
    regla('tasa_desde_sexto_porcentaje', 1, '%', 'la multa será de 1 % del valor neto del contrato', 2),
    regla('tope_porcentaje', 30, '%', 'El total de las multas no podrá superar el 30 % del valor neto del contrato', 2),
    regla('tope_aumento_porcentaje', 20, '%', 'no podrán superar el 20 % del valor neto del contrato original', 2),
    regla('garantia_porcentaje', 5, '%', 'La garantía de fiel cumplimiento será de 5 % del valor del contrato', 1),
  ],
}

function analisis(): Analisis {
  const trabajos = registros.map(calcular)
  const costoDirecto = trabajos
    .filter((t) => t.decision === 'aprobada')
    .reduce((suma, t) => suma + (t.monto ?? 0), 0)
  const gastosGenerales = recargo(costoDirecto, GASTOS_GENERALES_PORCENTAJE)
  const utilidades = recargo(costoDirecto, UTILIDADES_PORCENTAJE)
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
    gastos_generales_porcentaje: GASTOS_GENERALES_PORCENTAJE,
    utilidades,
    utilidades_porcentaje: UTILIDADES_PORCENTAJE,
    total_adicionales: neto,
    iva,
    total: neto + iva,
    porcentaje: Math.round((neto / TOTAL_CONTRATO) * 10_000) / 100,
    anexo,
    plazo,
    bases: BASES,
    recomendacion: recomendarEjemplo(trabajos, utilidades, neto),
    sugerencia: sugerirEjemplo(trabajos),
    ejecucion: repartirEjecucion(trabajos),
    trabajos,
  }
}

/** Réplica simple de `domain/sugerencia.py` para el modo ejemplo: rendimientos por unidad. */
const RENDIMIENTO_EJEMPLO: Record<string, number> = { m2: 20, m3: 5, ml: 6, kg: 250 }

function sugerirEjemplo(trabajos: Trabajo[]): SugerenciaPlazo {
  const detalle = trabajos
    .filter((t) => t.decision === 'aprobada' && t.cantidad_extra && t.unidad && RENDIMIENTO_EJEMPLO[t.unidad])
    .map((t) => {
      const rendimiento = RENDIMIENTO_EJEMPLO[t.unidad as string]
      return {
        id: t.id,
        descripcion: t.descripcion,
        dias: (t.cantidad_extra as number) / rendimiento,
        calculo: `${t.cantidad_extra} ${t.unidad} ÷ ${rendimiento} ${t.unidad}/día`,
      }
    })
  const holgura = plazo.holgura ?? 0
  const dias = detalle.length ? Math.ceil(detalle.reduce((suma, d) => suma + d.dias, 0) - 1e-6) : null
  return {
    dias_agregados: {
      valor: dias,
      origen: dias === null
        ? 'Falta al menos un trabajo aprobado con cantidad para estimar los días.'
        : `Suma de ${detalle.length} trabajos aprobados con rendimientos referenciales de una cuadrilla, uno tras otro.`,
    },
    holgura: { valor: holgura, origen: 'Sin programa de obra cargado: se asume 0 días, que es lo más conservador.' },
    ampliacion: {
      valor: dias === null ? null : Math.max(0, dias - holgura),
      origen: 'Días agregados menos holgura. Solo vale si el mandante la concede por escrito.',
    },
    detalle,
    no_estimados: [],
  }
}

function repartirEjecucion(trabajos: Trabajo[]): Ejecucion | null {
  const sumar = (lista: Trabajo[]) => lista.reduce((suma, t) => suma + (t.monto ?? 0), 0)
  const aprobados = trabajos.filter((t) => t.decision === 'aprobada')
  const total = sumar(aprobados)
  const subcontratado = sumar(aprobados.filter((t) => t.subcontratado))
  if (total === 0) return null
  let centesimas = Math.round((subcontratado * 10_000) / total)
  if (subcontratado > 0 && subcontratado < total) centesimas = Math.min(Math.max(centesimas, 1), 9_999)
  return {
    propio_porcentaje: (10_000 - centesimas) / 100,
    subcontratado_porcentaje: centesimas / 100,
    aviso: subcontratado
      ? 'Hay trabajos subcontratados aprobados: confirma su precio y plazo con quien los ejecutará antes de comprometerte.'
      : null,
  }
}

function recomendarEjemplo(trabajos: Trabajo[], utilidad: number, neto: number): Recomendacion {
  const faltantes = [
    plazo.dias_agregados === null && 'días que agregan los trabajos',
    plazo.holgura === null && 'holgura',
    plazo.ampliacion === null && 'ampliación de plazo',
  ].filter((valor): valor is string => Boolean(valor))
  const pendientes = trabajos.filter((t) => t.decision === 'pendiente' && t.clase !== 'ya_cubierto').length
  if (pendientes) faltantes.push(`${pendientes} ${pendientes === 1 ? 'trabajo' : 'trabajos'} por decidir`)
  if (!trabajos.some((t) => t.decision === 'aprobada')) faltantes.push('ningún trabajo aprobado')

  const atraso =
    plazo.dias_agregados !== null && plazo.holgura !== null && plazo.ampliacion !== null
      ? Math.max(0, plazo.dias_agregados - plazo.holgura - plazo.ampliacion)
      : null
  const ampliacion = plazo.ampliacion ?? 0
  const reglasOrigen =
    'Contrato neto × las bases: 1 ‰ diario los primeros 5 días, 1 % diario desde el día 6 y tope de 30 % del contrato neto.'
  const comun = {
    utilidad: { valor: utilidad, origen: 'Presupuesto: 20 % del costo directo aprobado.' },
    porcentaje_contrato: {
      valor: Math.round((neto / TOTAL_CONTRATO) * 10_000) / 100,
      origen: 'Total neto del presupuesto aprobado dividido por el total neto del contrato.',
    },
    tope_aumento: { valor: 20, origen: 'Según las bases: máximo 20 % del contrato neto.' },
    dias_atraso: atraso,
    dias_ampliacion_adicional: atraso || null,
  }
  if (faltantes.length || atraso === null) {
    return {
      estado: 'faltan_datos',
      faltantes,
      motivos: [],
      ...comun,
      multa: { valor: null, origen: 'No se puede calcular hasta completar los datos y las reglas de multa.' },
      resultado: { valor: null, origen: 'Utilidad del presupuesto menos multa estimada.' },
    }
  }

  const tramoInicial = Math.min(atraso, 5)
  const desdeElSiguiente = Math.max(0, atraso - 5)
  const bruto = TOTAL_CONTRATO * (tramoInicial / 1000 + desdeElSiguiente / 100)
  const multa = Math.round(Math.min(bruto, TOTAL_CONTRATO * 0.3))
  const resultado = utilidad - multa
  const superaTope = neto * 100 > TOTAL_CONTRATO * 20
  const motivos: string[] = []
  if (resultado <= 0) motivos.push('El resultado estimado es cero o negativo.')
  if (superaTope) motivos.push('El presupuesto supera el tope de aumento de 20 % del contrato.')
  if (resultado <= 0 && atraso > 0) {
    motivos.push(`El atraso estimado es de ${atraso} días; pide ${atraso} días adicionales de ampliación para eliminarlo.`)
  }
  let estado: Recomendacion['estado']
  if (motivos.length) estado = 'no_conviene'
  else if (atraso > 0 || ampliacion > 0) {
    estado = 'conviene_condiciones'
    if (atraso > 0) {
      motivos.push(`Hay ${atraso} días de atraso; pide ${atraso} días adicionales de ampliación para eliminarlo.`)
    }
    if (ampliacion > 0) {
      motivos.push(`La ampliación solicitada de ${ampliacion} días queda sujeta a aceptación del mandante.`)
    }
  } else estado = 'conviene'

  return {
    estado,
    faltantes: [],
    motivos,
    ...comun,
    multa: { valor: multa, origen: reglasOrigen },
    resultado: { valor: resultado, origen: 'Utilidad del presupuesto menos multa estimada.' },
  }
}

export async function crear(): Promise<string> {
  registros = EXTRAIDOS.map((extraido, i) => ({ id: `T${i + 1}`, extraido, decision: 'pendiente', subcontratado: false }))
  anexo = ANEXO_PENDIENTE
  plazo = { dias_agregados: null, holgura: null, ampliacion: null }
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
    gastos_generales_porcentaje: null,
    utilidades: null,
    utilidades_porcentaje: null,
    total_adicionales: null,
    iva: null,
    total: null,
    porcentaje: null,
    anexo: null,
    plazo,
    bases: null,
    recomendacion: null,
    sugerencia: null,
    ejecucion: null,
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

export async function cambiarPlazo(cambio: CambioPlazo): Promise<Analisis> {
  if (anexo.estado === 'aprobado') {
    throw new Error('El presupuesto está aprobado. Para cambiar el plazo, primero vuelve a pendiente.')
  }
  for (const valor of Object.values(cambio)) {
    if (valor !== null && (!Number.isInteger(valor) || valor < 0)) {
      throw new Error('Los días de plazo deben ser enteros iguales o mayores que cero.')
    }
  }
  plazo = { ...plazo, ...cambio }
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

  // Cambiar un presupuesto rechazado lo deja pendiente otra vez, salvo que solo cambie quién ejecuta.
  if (anexo.estado === 'rechazado' && JSON.stringify(nuevo) !== JSON.stringify(actual)) anexo = ANEXO_PENDIENTE
  if (cambio.subcontratado !== undefined) nuevo.subcontratado = cambio.subcontratado
  registros[i] = nuevo
  return analisis()
}
