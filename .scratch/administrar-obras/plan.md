Status: ready-for-agent

# Administración de obras (plan, recorte A para la demo)

Prioridad: lo que se ve en la demo del domingo 20 dic 2026, 10:00. La administración de obras es soporte del flujo obra cargada → solicitud → recomendación → respuesta. Gastar pocos tokens: una sola sesión, sin subagentes, leer solo los archivos del paso en curso.

## Decisiones confirmadas
- Panel lateral con selector segmentado `Obras | Solicitudes`. En Obras no hay pasos; en Solicitudes, los 4 de hoy.
- Obras: lista de 2-5 filas. Nombre, 3 indicadores de documento (contrato, especificaciones, bases) y acción Reemplazar.
- Nadie más toca la navegación (`worktrees/vistas` es copia idéntica).
- Aviso en la UI al reemplazar: "Las solicitudes ya analizadas no cambian".
- La deduplicación de `guardar_obra` se deja como está.
- `data/analisis.sqlite3` se respaldó y quitó el 2026-12-20. También tenía obras guardadas. Backup: `/tmp/claude-1000/s/509674076858/scratchpad/analisis.sqlite3.bak`.
- Éxito: corregir un documento en 3 clics o menos.
- Fuera de alcance: rutas nuevas, búsqueda, permisos.

## Contrato (avisar al usuario ANTES del paso 1)
`docs/contracts.md` no existe. El contrato real es `app/esquemas.py` y `frontend/src/tipos.ts`.
- Nuevo: `PUT /obras/{id}/documentos/{tipo}`, multipart `archivo`, tipo en contrato|especificaciones|bases. 200 `Obra` / 400 si el archivo no se puede leer (mismo mensaje que al crear) / 404 si no existe la obra o el tipo. También carga un documento faltante.
- `Obra` no cambia en este recorte.

## Bloque A (se hace ahora)
1. **PUT reemplazar documento** (60 min, TDD, backend). Extraer `validar_documento(tipo, bytes)` de `crear_obra` en `app/rutas_obras.py` (reutiliza `exigir_excel`, `exigir_pdf`, `leer_presupuesto`, `leer_documento`). Tests en `tests/test_obras.py`, solo la regla de negocio:
   - reemplazar cambia el nombre en `documentos` y el contenido que lee `cargar_documentos`;
   - archivo ilegible → 400 y el original queda intacto;
   - un tipo que faltaba se puede cargar;
   - tipo inválido u obra inexistente → 404.
   Reemplazar el contrato NO recalcula el nombre de la obra.
2. **Pantalla Obras + selector en el panel** (1 h, UI sin tests). `Barra.tsx` recibe la vista `obras|solicitudes`, deshabilitada con `bloqueada`; los pasos se muestran solo en Solicitudes. Nuevo `Obras.tsx` con filas: nombre, 3 indicadores (cargado/faltante) y botón Reemplazar con `<input type=file>` oculto, más el aviso de solicitudes ya analizadas. `api.ts` suma `reemplazarDocumento`. `App.tsx` guarda la vista. **Aquí la demo ya corre.**
3. **Desplegable en Solicitudes** (45 min). `Carga.tsx` ~L108: el radiogroup pasa a `<select>` con el enlace "Administrar obras". Sin obras, Solicitudes lleva a Obras con el estado vacío "Carga tu primera obra" y el formulario de alta (se mueve desde Carga). En `modoEjemplo`, ocultar Reemplazar.

Total ≈ 3 h. Antes de integrar: `pytest` en verde y la demo completa corriendo.

## Bloque B (solo si sobra tiempo; pedir confirmación antes)
- **Renombrar**: `PATCH /obras/{id}` `{nombre}`. 200 / 404 / 422 si el nombre está vacío o solo espacios (25 min, TDD).
- **Eliminar con bloqueo**: la tabla `analisis` no guarda `obra_id`, así que primero hay que guardarlo (`obra_id` y `resumen` en el JSON desde `app/rutas.py` ~L92, más `contar_solicitudes` con `json_extract` en `app/persistencia.py`). Luego `DELETE /obras/{id}`: 204 / 404 / 409 `"La obra tiene N solicitudes; no se puede eliminar."`, en una sola transacción. En la UI, diálogo `<dialog>` con Eliminar deshabilitado si N>0. Esto cambia el contrato (`Obra.solicitudes: int`): avisar al usuario (~1,9 h, TDD en backend).

## Cortado (después de la demo)
Detalle de fila con solicitudes previas (`GET /obras/{id}/solicitudes`) y pulido general de estados.

## Cierre
Agregar hallazgos a `docs/insights.md` (una línea, con hora y autor).
