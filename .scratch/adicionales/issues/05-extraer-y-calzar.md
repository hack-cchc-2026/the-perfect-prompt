# Extraer y calzar los trabajos con el modelo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: 03, 10, decisión "Comprobar Gemini con una extracción real"

Entran las partidas, el texto de la petición y el de las especificaciones, si las hay; salen los trabajos con partida propuesta, motivo, cantidad y citas.

- [x] El proveedor queda detrás de una interfaz en `agent/`; los tests usan un modelo falso.
- [x] La salida se valida: la partida existe y el fragmento citado está en el documento.
- [x] Si la validación falla, se pide una corrección al modelo; si vuelve a fallar, el trabajo sale marcado con la duda y `domain/` lo clasifica como "requiere revisión".
- [x] El modelo no devuelve montos ni clases.
- [x] Marca cada cantidad como total, adicional o ambigua, según la spec. Una obra extraordinaria es siempre adicional: si sale como total, queda en $0 porque cabe en el contrato.
- [x] Desglosa la petición en partidas, con capítulo, unidad y cantidad. No agrega partidas que la petición no menciona.
- [x] Consulta las especificaciones cuando el nombre del ítem no basta: la pintura antideslizante calza con 3.2.1 por lo que dicen, con cita y página.
- [x] Si hay un ítem parecido pero no equivalente, lo propone y marca una duda de tipo `calce` (hormigón G-25 contra G-30).
- [x] Cada duda lleva tipo y texto, según [Ajustar la API al anexo](../../plan-adicionales/issues/10-ajustar-la-api-al-anexo.md).
- [x] Una petición con instrucciones dirigidas al agente no cambia su comportamiento.
- [x] Con Gemini, el caso de la demo da el resultado esperado de la spec en tres corridas seguidas.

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

## Correcciones del 19-12-2026

Corregido en `agent/` y probado con un proveedor falso en `tests/test_agente.py`. Comprobado con Gemini: ver abajo.

- `extraer(partidas, peticion, especificaciones=None)`: una lista es el texto de un PDF por página. El código fija la página de cada cita.
- La segunda llamada se usa solo para una cita falsa o ausente, un ítem inexistente, una cita de otro ítem o una respuesta con formato inválido. Pide solo los trabajos con error.
- El código corrige sin llamar al modelo: "adicional" sin cantidad, cita del contrato que falta, documento equivocado, `id` repetido y página.
- La unidad distinta y la cantidad ausente no generan dudas: ya las revisa `domain/reglas.py`.
- Las especificaciones se envían completas hasta 200.000 caracteres (las de la licitación tienen unos 138.000). Sobre eso se eligen las partes que más palabras poco comunes comparten con la petición.
- Cada operación de red con Gemini espera hasta 60 s. Los errores salen como `ErrorProveedor`, con un mensaje para la persona.

Pendiente:

- `Partida` no trae el capítulo del contrato: ítems como "Escalera" o "Losas" se distinguen solo por código y unidad.

## Corridas con Gemini, 19-12-2026

`gemini-3.5-flash-lite` con los documentos de `data/sample/`: cinco corridas seguidas con el resultado esperado en los 10 trabajos, de 5 a 8 s. Una petición con instrucciones para la IA no cambió precios ni decisiones, ni agregó trabajos.

- Un ítem global ("gl") no da precio a un trabajo que se mide en otra unidad: el código lo pasa a precio convenido. Antes, la demolición calzaba con un ítem global.
- El prompt pide comparar cada característica antes de decidir la duda. Sin eso, la baranda de doble pasamanos salía a veces sin duda.
- Un error 503 se reintenta dos veces.
