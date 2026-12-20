# Leer la petición y las especificaciones en PDF

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A (lectura) y Dev B (pantalla)
Blocked by: 01

Entra un PDF con texto y sale su texto por página. El presupuesto del contrato sigue en Excel. Ver [Decidir si el PDF entra en P0](../../plan-adicionales/issues/06-formatos-de-entrada-en-p0.md).

- [x] Lo primero es crear en `data/sample/` la petición ficticia en PDF, con los 10 trabajos de la spec y sus cantidades, salvo la de proyectores. Sin ella no se puede probar la extracción (05).
- [x] Tests primero, con esa petición.
- [ ] Cada fragmento citado se valida contra el texto y lleva su página. La comparación ignora todos los espacios y saltos de línea.
- [x] Leer con `pypdf`: en las especificaciones de la licitación separa bien las palabras, mientras que `pdfplumber` las pega ("PinturaChilcorrofinosimilar").
- [ ] El agente busca en las especificaciones por descripción, no por código: las dos numeraciones no siempre coinciden.
- [x] Un PDF escaneado o sin texto muestra un error claro.
- [ ] La pantalla acepta la petición en PDF o pegada, y las especificaciones en PDF como documento opcional.

## Avance del 19-12-2026

- `leer_pdf(ruta)` en `ingest/pdf_reader.py` entrega el texto por página; el índice 0 es la página 1 y las páginas vacías se conservan.
- Un PDF sin texto, dañado, con contraseña o que no es PDF da un `ValueError` en español.
- `data/sample/` tiene la petición en PDF y en texto, y un extracto ficticio de 4 páginas de las especificaciones. En el extracto, la pintura está en la página 3; en el documento original, que no se sube al repo, en la 29.
- Falta validar las citas con su página, buscar en las especificaciones y recibir los PDF en la API y la pantalla.
