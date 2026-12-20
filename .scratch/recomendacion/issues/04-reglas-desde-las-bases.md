# 04: Reglas desde las bases

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Ángel
Blocked by: 02

## Qué construir

El contratista puede cargar las bases en PDF. El modelo extrae las reglas de multa, el tope de aumento y la garantía de fiel cumplimiento, cada una con su cita, y reemplazan a los parámetros fijos.

Reemplaza en parte a "Leer las condiciones del contrato" (`.scratch/adicionales/issues/11-condiciones-del-contrato.md`).

## Criterios de aceptación

- [ ] `data/sample/` tiene un extracto ficticio de las bases en PDF, del mismo proyecto y mandante ficticios de la demo: multa de 1 ‰ diario los primeros 5 días y 1 % desde el sexto, tope de multas de 30 %, tope de aumento de 20 % y garantía de 5 %.
- [ ] No se sube al repo ningún dato ni documento de las bases reales.
- [ ] Cada regla se muestra en el sustento con su valor, su cita y su página.
- [ ] El código comprueba que la cita esté en el documento y que el valor aparezca en ella. Si falla, la regla queda como no encontrada.
- [ ] Si falta una regla que la recomendación usa, el resultado es "Faltan datos" y dice cuál.
- [ ] Cargar las bases es opcional. Sin ellas, la app funciona como antes, pero sin recomendación, y explica por qué.
- [ ] El control del Excel usa el tope y la garantía extraídos. Sin bases, mantiene los actuales.
- [ ] El contenido de las bases se trata como datos, nunca como instrucciones.
- [ ] Tres corridas seguidas con Gemini dan los valores esperados.
- [ ] TDD para el armado de la llamada y la validación de su salida.

**Si a las 8:00 no es estable, no entra:** la demo usa los parámetros fijos del 02, dichos como tales.
