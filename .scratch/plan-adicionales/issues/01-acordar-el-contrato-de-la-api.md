# Acordar el contrato de la API

Type: grilling
Label: wayfinder:grilling
Status: open

## Question

¿Qué endpoints y qué JSON comparten el backend y el frontend? Participan ambos desarrolladores. Es la primera decisión: permite avanzar en paralelo.

Propuesta para discutir:

- `POST /analisis`: formulario con `contrato` (archivo) y `peticion` (texto). Devuelve el análisis completo.
- `GET /analisis/{id}`: devuelve el mismo análisis.
- `PATCH /analisis/{id}/trabajos/{trabajo_id}`: `{decision, partida, cantidad, precio_unitario}`. Devuelve el análisis recalculado.
- `GET /analisis/{id}/solicitud`: descarga el documento.
- P1: `PATCH /analisis/{id}/trabajos/{trabajo_id}/estado` con `{estado, documento_numero, documento_fecha}`.

Cada trabajo lleva: `id`, `descripcion`, `clase` (`ya_cubierto`, `cantidad_extra`, `partida_nueva`, `requiere_revision`), `motivo`, `partida` o nulo, `cantidad_pedida`, `cantidad_extra`, `unidad`, `precio_unitario`, `monto`, `citas` (`documento`, `fragmento`), `faltantes`, `decision` (`pendiente`, `aprobada`, `descartada`) y `estado`.

Por cerrar:

1. ¿El análisis responde en la misma llamada o se consulta hasta que termine?
2. "Se piden 100 m²" puede ser el total o lo que se agrega. Propuesta: el modelo indica cuál es, con la cita, y si no está claro el trabajo queda en `requiere_revision`.
3. ¿Los montos son netos, sin IVA? Propuesta: sí, en pesos enteros y con la palabra "neto" en pantalla y en la solicitud.
4. ¿El porcentaje se calcula sobre el total del contrato? Propuesta: sí, solo con trabajos aprobados.
