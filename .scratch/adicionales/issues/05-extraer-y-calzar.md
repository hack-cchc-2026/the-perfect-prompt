# Extraer y calzar los trabajos con el modelo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 03, 10, decisión "Comprobar Gemini con una extracción real"

Entran las partidas, el texto de la petición y el de las especificaciones, si las hay; salen los trabajos con partida propuesta, motivo, cantidad y citas.

- [ ] El proveedor queda detrás de una interfaz en `agent/`; los tests usan un modelo falso.
- [ ] La salida se valida: la partida existe y el fragmento citado está en el documento.
- [ ] Si la validación falla, se pide una corrección al modelo; si vuelve a fallar, el trabajo sale marcado con la duda y `domain/` lo clasifica como "requiere revisión".
- [x] El modelo no devuelve montos ni clases.
- [ ] Marca cada cantidad como total, adicional o ambigua, según la spec. Una obra extraordinaria es siempre adicional: si sale como total, queda en $0 porque cabe en el contrato.
- [ ] Desglosa la petición en partidas, con capítulo, unidad y cantidad. No agrega partidas que la petición no menciona.
- [ ] Consulta las especificaciones cuando el nombre del ítem no basta: la pintura antideslizante calza con 3.2.1 por lo que dicen, con cita y página.
- [ ] Si hay un ítem parecido pero no equivalente, lo propone y marca una duda de tipo `calce` (hormigón G-25 contra G-30).
- [ ] Cada duda lleva tipo y texto, según [Ajustar la API al anexo](../../plan-adicionales/issues/10-ajustar-la-api-al-anexo.md).
- [ ] Una petición con instrucciones dirigidas al agente no cambia su comportamiento.
- [ ] Con Gemini, el caso de la demo da el resultado esperado de la spec en tres corridas seguidas.

## Revisión del 19-12-2026

El agente falla con cualquier petición:

- `agent/validator.py` usa `cantidad_pedida`; el modelo la llama `cantidad`.
- `agent/extractor.py` agrega las dudas como texto, no como `Duda` con tipo.

Además:

- No recibe las especificaciones y rechaza sus citas.
- El prompt exige evidencia explícita para marcar "adicional"; la spec dice que una obra extraordinaria siempre lo es.
- El prompt no pide el capítulo ni explica los tipos de duda.
- La comparación de citas no ignora los espacios ni los saltos de línea, y "m²" no calza con "m2".
- No hay tests de `agent/`.
