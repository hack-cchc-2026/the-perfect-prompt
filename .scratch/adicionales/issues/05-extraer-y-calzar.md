# Extraer y calzar los trabajos con el modelo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 03, decisión "Comprobar Gemini con una extracción real"

Entran las partidas y el texto de la petición; salen los trabajos con partida propuesta, motivo, cantidad y citas.

- [ ] El proveedor queda detrás de una interfaz en `agent/`; los tests usan un modelo falso.
- [ ] La salida se valida: la partida existe y el fragmento citado está en el documento.
- [ ] Si la validación falla, se pide una corrección al modelo; si vuelve a fallar, el trabajo queda en "requiere revisión".
- [ ] El modelo no devuelve montos.
- [ ] Una petición con instrucciones dirigidas al agente no cambia su comportamiento.
- [ ] Con Gemini, el caso ficticio da las cuatro clases esperadas en tres corridas seguidas.
