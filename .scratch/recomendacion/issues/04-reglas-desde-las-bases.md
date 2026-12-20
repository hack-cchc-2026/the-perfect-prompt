# 04: Reglas desde las bases

Status: closed
Prioridad: P0
Responsable propuesto: Ángel
Blocked by: 02

## Qué construir

El contratista puede cargar las bases en PDF. El modelo extrae las reglas de multa, el tope de aumento y la garantía de fiel cumplimiento, cada una con su cita, y reemplazan a los parámetros fijos.

Reemplaza en parte a "Leer las condiciones del contrato" (`.scratch/adicionales/issues/11-condiciones-del-contrato.md`).

## Criterios de aceptación

- [x] `data/sample/` tiene un extracto ficticio de las bases en PDF, del mismo proyecto y mandante ficticios de la demo: multa de 1 ‰ diario los primeros 5 días y 1 % desde el sexto, tope de multas de 30 %, tope de aumento de 20 % y garantía de 5 %.
- [x] No se sube al repo ningún dato ni documento de las bases reales.
- [x] Cada regla se muestra en el sustento con su valor, su cita y su página.
- [x] El código comprueba que la cita esté en el documento y que el valor aparezca en ella. Si falla, la regla queda como no encontrada.
- [x] Si falta una regla que la recomendación usa, el resultado es "Faltan datos" y dice cuál.
- [x] Cargar las bases es opcional. Sin ellas, la app funciona como antes, pero sin recomendación, y explica por qué.
- [x] El control del Excel usa el tope y la garantía extraídos. Sin bases, mantiene los actuales.
- [x] El contenido de las bases se trata como datos, nunca como instrucciones.
- [x] Tres corridas seguidas con Gemini dan los valores esperados.
- [x] TDD para el armado de la llamada y la validación de su salida.

**Si a las 8:00 no es estable, no entra:** la demo usa los parámetros fijos del 02, dichos como tales.

## Cierre

Integrado en los PR #30 (lectura, recomendación, Excel y pantalla) y #31 (comprobación de citas y valores).

Quedan para después:

- El control del Excel cita siempre los puntos 15.2, 29 y 30, aunque otras bases usen otra numeración.
- El código no distingue entre reglas del mismo tema: una tasa de multa citada como tope pasaría. La cita queda a la vista.
- Falta confirmar la pantalla en un navegador. Se revisa en el ensayo (ticket 07).
