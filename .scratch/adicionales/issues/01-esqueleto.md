# Esqueleto con un análisis de ejemplo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Dev A
Blocked by: decisión "Acordar el contrato de la API"

El frontend puede cargar documentos y recibir un análisis fijo con el JSON acordado.

- [x] `.gitignore` cubre `.env`; existe `.env.example`.
- [x] FastAPI con los modelos Pydantic del contrato de la API, con los cambios de [Ajustar la API al anexo](../../plan-adicionales/issues/10-ajustar-la-api-al-anexo.md), y `POST /analisis` y `GET /analisis/{id}`, en su propio archivo de rutas.
- [x] `Partida` y `TrabajoExtraido` están en `domain/modelos.py`; es lo primero que llega a `main`.
- [x] `POST /analisis` devuelve un ID y `GET /analisis/{id}` entrega un ejemplo con trabajos del caso de la spec: precio del contrato, precio convenido y requiere revisión. "Ya cubierto" no aparece en la demo; lo prueban las reglas (04).
- [x] `guardar` y `cargar` dejan cada análisis como JSON en SQLite; un test comprueba que sobrevive a un reinicio.
- [x] `.gitignore` cubre el archivo de SQLite.
- [x] Un test comprueba que el ejemplo cumple el esquema.
- [x] El README explica cómo instalar, correr y probar.

## Revisión del 19-12-2026

Corregido:

- `tests/test_rutas.py` comprueba las rutas, los errores de carga y que el ejemplo cumple el esquema, con una base temporal.
- `GET /analisis/{id}` entrega los totales de `resumir`, solo con trabajos aprobados.
- La baranda (3.11.1) vale $140.000 y `app/adaptador_demo.py` ya no existe.
- El contrato de ejemplo usa las cantidades del presupuesto de la demo.
- Los errores 422 llegan con `detail` como texto en español.

El análisis sigue siendo de ejemplo: no lee los archivos cargados. Conectarlo es parte de [Flujo completo](07-flujo-completo.md).
