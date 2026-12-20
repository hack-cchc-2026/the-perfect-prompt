# Leer el contrato en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 01

Entra un `.xlsx` y salen partidas con código, descripción, unidad, cantidad, precio unitario y celda de origen.

- [ ] Tests primero, con el contrato ficticio de la spec, que se crea aquí en `data/sample/`.
- [ ] El contrato de ejemplo es el presupuesto completo del centro cultural, con nombres ficticios y precios rotulados como simulados.
- [ ] Entrega el total neto leído de la fila "TOTAL NETO": no es la suma de las partidas, porque incluye recargos y equipos.
- [ ] Ignora títulos de capítulo y partidas "INCLUIDO EN GASTOS GENERALES".
- [ ] Lee números con formato chileno (`1.250,5`).
- [ ] Un archivo que no es `.xlsx` se rechaza con el mensaje "Por ahora solo leemos contratos en Excel (.xlsx). Si lo tienes en PDF, copia las partidas a una planilla".
- [ ] Si falta una columna obligatoria, muestra un error claro y no inventa valores.
