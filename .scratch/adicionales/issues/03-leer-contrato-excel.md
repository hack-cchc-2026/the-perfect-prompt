# Leer el contrato en Excel

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 01

Entra un `.xlsx` y salen partidas con código, descripción, unidad, cantidad, precio unitario y celda de origen.

- [ ] Tests primero, con el contrato ficticio de la spec, que se crea aquí en `data/sample/`.
- [ ] Lee números con formato chileno (`1.250,5`).
- [ ] Si falta una columna obligatoria, muestra un error claro y no inventa valores.
