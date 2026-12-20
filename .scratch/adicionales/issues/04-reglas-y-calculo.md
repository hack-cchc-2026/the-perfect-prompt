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
- [x] `PATCH /analisis/{id}/trabajos/{trabajo_id}` guarda el cambio y devuelve el análisis recalculado.
- [x] Sin precio no hay monto, y el trabajo no entra en la solicitud.

## Cambio por el anexo

- [x] Costo directo, gastos generales, utilidades, total neto, IVA y total, comprobados con el caso de la spec.
- [x] El total neto del contrato se recibe como dato; ya no se suma desde las partidas.
- [x] Porcentaje contra el tope de 20 % y complemento de garantía.
- [x] Una cantidad adicional que cabe en la del contrato se cobra completa.
- [x] Una duda de calce se resuelve al confirmar o cambiar la partida, sin reingresar la cantidad. Caso: hormigón G-25, sin partida y a $175.000, da $1.627.500.
- [x] Las dudas que no son de calce, como una cita inválida o una cantidad ambigua, no se borran al confirmar la partida. Cada duda lleva un tipo: ver [Ajustar la API al anexo](../../plan-adicionales/issues/10-ajustar-la-api-al-anexo.md).

## Avance

Las reglas están en `domain/reglas.py`. El `PATCH` está en `app/rutas_trabajos.py`. El presupuesto descargable (06) se arma en `output/anexo.py`.

- En el `PATCH`, `cantidad` es la cantidad adicional que se cobra. Ingresarla resuelve las dudas de cantidad y de cita; las de calce se resuelven al enviar `partida`, aunque sea la misma.
- Con partida, el precio es el del contrato; la persona solo pone precio en partidas nuevas.
- No se aprueba un trabajo sin monto, y corregir uno aprobado lo deja pendiente.
- Se guarda un `Registro` por trabajo (lo extraído, la corrección y la decisión); clase y montos se recalculan siempre.
- `resumir` recibe el total neto del contrato y entrega los totales del anexo. `total_adicionales` es el total neto. `supera_tope` y `garantia_complementaria` son campos nuevos, aún no acordados: la API no los entrega.

## Revisión del 19-12-2026

Corregido:

- `PATCH` guarda y devuelve el análisis recalculado. Errores: 400 si el cambio no es válido, 404 si no existe el análisis o el trabajo, 409 si el análisis no está listo.
- Dos `PATCH` a la vez al mismo análisis no pierden cambios: se lee, modifica y guarda en una sola transacción.
- Las reglas usan `domain/modelos.py`; `capitulo` y la página de la cita llegan a la respuesta.
- El caso de la demo se comprueba completo por HTTP: total $15.870.828 y 0,71 %.

Comprobado por HTTP en `tests/test_anexo.py`: un trabajo sin precio no se puede aprobar ni entra en el [presupuesto descargable](06-solicitud-descargable.md); al ingresar el precio y aprobarlo, entra.
