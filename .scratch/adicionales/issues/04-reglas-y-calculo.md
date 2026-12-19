# Reglas de clasificación y cálculo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev B
Blocked by: 01

Código puro, sin modelo: recibe partidas y trabajos calzados, y devuelve clase, cantidad extra, monto, total y porcentaje.

- [x] Tests primero, uno por fila de la tabla de reglas de la spec.
- [x] Contrato de 50 m² y un total pedido de 100 m²: 50 m² extra. Si se piden 100 m² adicionales: 100 m² extra.
- [x] Unidades distintas o cantidad ambigua: requiere revisión.
- [x] Recalcula al cambiar partida, cantidad o precio.
- [x] Una cita inválida o una duda marcada por `agent/` da "requiere revisión".
- [ ] `PATCH /analisis/{id}/trabajos/{trabajo_id}` guarda el cambio y devuelve el análisis recalculado.
- [ ] Sin precio no hay monto, y el trabajo no entra en la solicitud.

## Avance

Las reglas están en `domain/reglas.py`. Faltan el `PATCH` y la solicitud, que esperan el esqueleto (01). Al llegar `domain/modelos.py`, se borra `domain/modelos_provisorios.py` y se cambia el import.

- En el `PATCH`, `cantidad` es la cantidad adicional que se cobra. Ingresarla resuelve las dudas.
- Con partida, el precio es el del contrato; la persona solo pone precio en partidas nuevas.
- No se aprueba un trabajo sin monto, y corregir uno aprobado lo deja pendiente.
- Se guarda un `Registro` por trabajo (lo extraído, la corrección y la decisión); clase y montos se recalculan siempre.
