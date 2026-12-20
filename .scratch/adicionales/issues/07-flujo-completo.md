# Conectar el flujo completo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A y Dev B
Blocked by: 02, 05, 06, 10

Reemplaza el ejemplo fijo por el análisis real. Cierra P0.

- [x] Contrato en Excel, petición y especificaciones en PDF → análisis → revisión → descarga, sin pasos manuales fuera de la pantalla.
- [x] Un error del modelo o del documento se muestra y permite reintentar.
- [ ] Tests en verde y PR a `main`.

## Avance del 19-12-2026

`app/analizar.py` lee los documentos, llama al agente y guarda el resultado; los archivos cargados se borran al terminar. Recorrido en el navegador con Gemini real y los documentos de `data/sample/`: análisis en 8 s, $13.336.830 netos, $15.870.828 con IVA, 0,71 % y descarga del anexo.

Falta integrar el PR a `main`.
