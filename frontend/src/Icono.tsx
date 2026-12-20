const TRAZOS = {
  check: 'M3.5 8.5l3 3 6-7',
  abajo: 'M4 6l4 4 4-4',
  mas: 'M8 3v10M3 8h10',
  descargar: 'M8 2.5v7.5M4.8 7L8 10.2 11.2 7M3 13.2h10',
}

export function Icono({ tipo }: { tipo: keyof typeof TRAZOS }) {
  return (
    <svg className="icono" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
      <path
        d={TRAZOS[tipo]}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
