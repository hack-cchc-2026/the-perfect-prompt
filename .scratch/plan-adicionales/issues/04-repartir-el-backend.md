# Repartir el backend entre dos

Type: grilling
Label: wayfinder:grilling
Status: open
Blocked by: 01

## Question

¿Qué parte del backend toma quien termina el frontend?

Propuesta, con un corte que evita editar los mismos archivos:

- **Dev A:** `ingest/` y `agent/`. Lee los documentos y llama al modelo. Entrega trabajos extraídos y calzados, sin montos.
- **Dev B:** `frontend/` y luego `domain/` y `output/`. Reglas, cálculo, solicitud y registro. No llama al modelo.
- **`app/`:** la arma Dev A en el ticket del esqueleto; después cada uno agrega sus endpoints.

Por cerrar: si el frontend se demora, ¿Dev A toma también el cálculo? Propuesta: sí, porque sin cálculo no hay P0.
