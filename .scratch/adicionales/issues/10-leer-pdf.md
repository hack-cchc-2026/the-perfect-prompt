# Leer la petición y las especificaciones en PDF

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A (lectura) y Dev B (pantalla)
Blocked by: 01, decisión "Ajustar la API al anexo"

Entra un PDF con texto y sale su texto por página. El presupuesto del contrato sigue en Excel. Ver [Decidir si el PDF entra en P0](../../plan-adicionales/issues/06-formatos-de-entrada-en-p0.md).

- [ ] Tests primero, con una petición ficticia en PDF, que se crea aquí en `data/sample/`.
- [ ] Cada fragmento citado se valida contra el texto y lleva su página. La comparación ignora saltos de línea y espacios repetidos.
- [ ] El agente busca en las especificaciones por descripción, no por código: las dos numeraciones no siempre coinciden.
- [ ] Un PDF escaneado o sin texto muestra un error claro.
- [ ] La pantalla acepta la petición en PDF o pegada, y las especificaciones en PDF como documento opcional.
