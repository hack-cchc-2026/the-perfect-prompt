# 08: Trabajos omitidos

Status: ready-for-agent
Prioridad: P2, solo si el 07 termina antes de las 8:00
Responsable propuesto: por definir
Blocked by: 07

## Qué construir

El agente avisa qué trabajos necesarios no menciona la solicitud, para que el contratista los consulte antes de comprometerse. Por ejemplo, se pide una cubierta de policarbonato, pero no la estructura que la sostiene.

## Criterios de aceptación

- [ ] Las sugerencias van aparte de los trabajos pedidos y no suman al presupuesto.
- [ ] Cada una dice qué falta, por qué y cita el trabajo de la solicitud que la origina. Sin cita comprobada, no se muestra.
- [ ] Si el contrato tiene un ítem para ese trabajo, muestra su código y su precio. No propone cantidades ni inventa precios.
- [ ] La persona puede descartar cada sugerencia. Las que quedan se suman a las aclaraciones de la carta al mandante.
- [ ] Con los documentos de la demo, tres corridas seguidas detectan la estructura de la cubierta y ninguna sugiere un trabajo ya pedido.
- [ ] Si esta revisión falla, el resto del análisis se entrega igual.
- [ ] El respaldo se vuelve a grabar y el recorrido del 07 se repite completo.
