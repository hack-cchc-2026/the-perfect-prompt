# Comprobar Gemini con una extracción real

Type: task
Label: wayfinder:task
Status: open

## Question

¿Qué modelo gratuito de Gemini utilizamos y alcanza la cuota disponible para el desarrollo de hoy y la demo?

1. Una persona del equipo confirma que la API key de Google AI Studio está activa, verifica los límites de uso gratuito y guarda la clave en `.env` como `GEMINI_API_KEY`, comprobando previamente que `.gitignore` excluye dicho archivo.

2. Con un script nuevo y utilizando el SDK oficial de Google Gen AI para Python, enviar una petición ficticia de cuatro trabajos y solicitar una salida estructurada mediante un esquema Pydantic.

3. Verificar que el sistema identifica correctamente las cuatro clases de trabajos:
   - Ya cubierto.
   - Cantidad extra.
   - Partida nueva.
   - Requiere revisión.

4. Registrar el nombre exacto del modelo, el tiempo de respuesta, el consumo de tokens, los límites de peticiones por minuto y por día, y si la salida respeta el esquema definido.

5. Estimar cuántos análisis completos permite realizar la cuota gratuita y comprobar que resulta suficiente para las pruebas de desarrollo y la demostración final.

6. Registrar las variables necesarias en `.env.example`, sin incluir credenciales reales.

7. Mantener el proveedor de IA aislado mediante una interfaz en `agent/`, permitiendo sustituirlo sin modificar las reglas de negocio.

## Acceptance criteria

- API de Google Gemini operativa.
- Modelo seleccionado y documentado.
- Respuesta estructurada compatible con Pydantic.
- Extracción correcta de los cuatro trabajos ficticios.
- Consumo y tiempo de respuesta registrados.
- Cuota gratuita suficiente para la demo.
- Credenciales protegidas y excluidas del repositorio.
- Proveedor de IA desacoplado de las reglas de negocio.
## Resultados de la comprobacion - 19/12/2026

- SDK: Google Gen AI para Python.
- Modelo solicitado: gemini-3.5-flash-lite.
- Modelo utilizado: gemini-3.5-flash-lite.
- Tiempo de respuesta: 2.39 segundos.
- Tokens de entrada: 232.
- Tokens de salida: 584.
- Tokens de razonamiento: 0.
- Tokens totales: 816.
- Esquema Pydantic: VALIDO.
- Clasificacion de los cuatro trabajos: CORRECTA.
- API operativa.
- Credenciales protegidas mediante .gitignore.
- Cuota especifica del nuevo modelo: pendiente de verificar.
