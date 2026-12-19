# Reglas de clasificación y cálculo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: 01

Código puro, sin modelo: recibe partidas y trabajos calzados, y devuelve clase, cantidad extra, monto, total y porcentaje.

- [ ] Tests primero, uno por fila de la tabla de reglas de la spec.
- [ ] Contrato de 50 m² y un total pedido de 100 m²: 50 m² extra. Si se piden 100 m² adicionales: 100 m² extra.
- [ ] Unidades distintas o cantidad ambigua: requiere revisión.
- [ ] Recalcula al cambiar partida, cantidad o precio.
- [ ] Una cita inválida o una duda marcada por `agent/` da "requiere revisión".
- [ ] `PATCH /analisis/{id}/trabajos/{trabajo_id}` guarda el cambio y devuelve el análisis recalculado.
- [ ] Sin precio no hay monto, y el trabajo no entra en la solicitud.
