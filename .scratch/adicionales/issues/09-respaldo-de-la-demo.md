# Respaldo de la demo sin red

Status: ready-for-agent
Prioridad: P1
Responsable propuesto: Dev A
Blocked by: 07

- [x] Una respuesta grabada de Gemini permite recorrer el caso de la demo sin red.
- [x] Se activa por configuración, nunca en forma automática, y la pantalla indica que es una respuesta grabada.
- [x] Hay un video corto del flujo completo.

## Avance del 19-12-2026

- **Activar:** `RESPUESTA_GRABADA=1` en `.env` y reiniciar el backend. No usa red ni `GEMINI_API_KEY`. Vacía, consulta Gemini.
- **Documentos:** presupuesto, especificaciones y petición de `data/sample/` (petición en PDF o pegada). Con otros, o sin las especificaciones, muestra un error.
- **Volver a grabar:** `.venv/bin/python grabar_respuesta.py`, con red y clave. Hace falta si cambia el prompt o un documento; `tests/test_respaldo.py` falla para avisarlo. Solo guarda si los 10 trabajos dan el resultado de la spec.
- **Video:** `flujo-completo.mp4`, 50 s, con Gemini en vivo. No se sube al repo; lo tiene uteau.
- **Gemini en vivo varía:** en una de tres corridas marcó una duda de más en la enfierradura (calidad del acero). Se resuelve con "Revisar" y "Guardar datos", sin cambiar el ítem.
