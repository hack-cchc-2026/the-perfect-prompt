# Comprobar Gemini con una extracción real

Type: task
Label: wayfinder:task
Status: closed
Assignee: uteau

## Question

¿Qué modelo gratuito de Gemini utilizamos y alcanza la cuota disponible para el desarrollo de hoy y la demo?

<<<<<<< HEAD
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
=======
1. Una persona del equipo confirma que la clave de AI Studio sigue activa y la deja en `.env`, con `.gitignore` ya creado.
2. Con un script nuevo, enviar una petición ficticia de cuatro trabajos y pedir salida estructurada.
3. Registrar el nombre exacto del modelo, el tiempo de respuesta, los límites de la clave y si la salida respeta el esquema.

## Resolución

Lo decidió uteau el 19-12-2026: usamos `gemini-3.5-flash-lite`, escrito con su nombre exacto en `GEMINI_MODEL`.

**Cuota sin confirmar:** nadie revisó los límites de la clave en [AI Studio](https://aistudio.google.com/rate-limit). Las pruebas de hoy no toparon con ninguno. Hay que revisarlos antes de la demo.

**Pendiente para Ángel:** `.env.example` y el valor por defecto de `agent/gemini_provider.py` siguen con `gemini-2.5-flash`.

- **Clave:** activa, en `.env`, cubierta por `.gitignore`.
- **`gemini-2.5-flash` ya no responde:** la [página de retiros](https://ai.google.dev/gemini-api/docs/deprecations) lo da por retirado el 01-12-2026. Al pedirlo, la API contestó con `gemini-3.5-flash-lite`.

Prueba: petición ficticia de cuatro trabajos, seis partidas, sin especificaciones, con el prompt y el esquema de `agent/`. Llamadas de a una y sin reintentos.

| Modelo pedido | Resultado | Tiempo | Esquema |
|---|---|---|---|
| `gemini-2.5-flash` | 1 de 1, respondió `gemini-3.5-flash-lite` | 3,4 s | Cumple |
| `gemini-3.5-flash-lite` | 5 de 5 | 2,2 a 4,0 s | Cumple |
| `gemini-3.5-flash` | 2 de 4, respondió `gemini-3.6-flash`; los otros, 503 y 504 | 31,5 y 34,9 s | Cumple |
| `gemini-3.8-flash` | 0 de 2: 503 por alta demanda y 504 a los 89 s | — | — |
| `gemini-3.7-flash` | 1 de 2, respondió `gemini-3.8-flash`; el otro, 503 | 68,8 s | Cumple |

- **Calidad de `gemini-3.5-flash-lite` (6 respuestas, contando la desviada):** en todas acertó las cuatro partidas y cantidades, marcó la duda de G-25 contra G-30 y no inventó la cantidad de proyectores.
- **Error repetido:** en 4 de las 6 marcó los proyectores como "adicional" sin cantidad. `agent/validator.py` lo detecta y eso gasta una segunda llamada.
- **Consumo:** unos 1.170 tokens de entrada y 920 de salida por llamada; cada análisis usa una o dos llamadas.
- **Flujo del repo:** `probar_agente.py` con `gemini-3.5-flash-lite` devolvió los cuatro trabajos del caso de pintura en 4 de 4 corridas, de 3,1 a 3,7 s. Con `gemini-3.5-flash` no terminó en 110 s.
- **`gemini-3.5-flash` y el hormigón:** en sus 2 respuestas dejó el G-25 sin partida; la spec pide proponer 2.1.2 y marcar la duda.
- **Sin probar:** el contrato completo, los PDF y las citas con página. Tardarán más.
>>>>>>> origin/main
