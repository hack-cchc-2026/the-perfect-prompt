import type { ReactNode } from 'react'

interface Props {
  titulo: string
  bajada: string
  /** Los pasos siguen montados al salir de ellos: no se pierde lo que quedó a medio escribir. */
  visible: boolean
  children: ReactNode
}

export function Pantalla({ titulo, bajada, visible, children }: Props) {
  return (
    <div className="pantalla" hidden={!visible}>
      <header>
        <h1 tabIndex={-1}>{titulo}</h1>
        <p>{bajada}</p>
      </header>
      {children}
    </div>
  )
}
