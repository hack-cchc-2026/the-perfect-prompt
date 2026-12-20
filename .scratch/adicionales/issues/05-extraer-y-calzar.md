# Extraer y calzar los trabajos con el modelo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 03, decisión "Comprobar Gemini con una extracción real"

Entran las partidas y el texto de la petición; salen los trabajos con partida propuesta, motivo, cantidad y citas.

- [ ] El proveedor queda detrás de una interfaz en `agent/`; los tests usan un modelo falso.
- [ ] La salida se valida: la partida existe y el fragmento citado está en el documento.
- [ ] Si la validación falla, se pide una corrección al modelo; si vuelve a fallar, el trabajo sale marcado con la duda y `domain/` lo clasifica como "requiere revisión".
- [ ] El modelo no devuelve montos ni clases.
- [ ] Marca cada cantidad como total, adicional o ambigua, según la spec. Una obra extraordinaria es siempre adicional: si sale como total, queda en $0 porque cabe en el contrato.
- [ ] Desglosa la petición en partidas, con capítulo, unidad y cantidad. No agrega partidas que la petición no menciona.
- [ ] Si hay un ítem parecido pero no equivalente, lo propone y marca la duda (hormigón G-25 contra G-30).
- [ ] Una petición con instrucciones dirigidas al agente no cambia su comportamiento.
- [ ] Con Gemini, el caso de la demo da el resultado esperado de la spec en tres corridas seguidas.
