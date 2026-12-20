const pesos = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 0, useGrouping: 'always' })
const decimales = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 2, useGrouping: 'always' })
const dosDecimales = new Intl.NumberFormat('es-CL', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export const monto = (n: number) => `$${pesos.format(n)}`
export const cantidad = (n: number) => decimales.format(n)
export const porcentaje = (n: number) => `${dosDecimales.format(n)} %`

/** De "2026-12-18" a "18-12-2026". Sin `Date`, que correría el día por la zona horaria. */
export const fecha = (iso: string) => iso.split('-').reverse().join('-')

/** Lee "1.250,5", "14.000" o "120.5". Devuelve null si no es un número positivo. */
export function leerNumero(texto: string): number | null {
  const t = texto.trim().replace(/^\$\s*/, '')
  let normal: string
  if (/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(t)) normal = t.replaceAll('.', '').replace(',', '.')
  else if (/^\d+([.,]\d+)?$/.test(t)) normal = t.replace(',', '.')
  else return null
  const n = Number(normal)
  return n > 0 ? n : null
}
