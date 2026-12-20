# 02: Recomendación según el plazo

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: uteau
Blocked by: 01

## Qué construir

Sobre la tabla de trabajos, el contratista ingresa tres datos de plazo y ve si le conviene aceptar la solicitud, con el sustento. Al cambiar un dato, la recomendación cambia sin recargar ni apretar otro botón.

Datos, en días corridos enteros desde 0: días que agregan los trabajos, holgura y ampliación de plazo que se pedirá.

- Atraso = máximo entre 0 y (días agregados − holgura − ampliación).
- Multa = 1 ‰ diario del total neto del contrato por los primeros 5 días de atraso y 1 % diario desde el sexto, con tope de 30 % del contrato.
- Resultado = utilidad del presupuesto − multa.

Se aplica la primera regla que se cumpla:

| Situación | Recomendación |
|---|---|
| Falta un dato de plazo o una regla de multa, queda un trabajo por decidir o no hay ninguno aprobado | Faltan datos, y dice cuáles |
| Resultado cero o negativo, o se supera el tope de aumento de 20 % | No conviene, y dice por qué |
| Resultado positivo, con atraso o con ampliación por conceder | Conviene con condiciones, y dice cuáles |
| Resultado positivo, sin atraso ni ampliación | Conviene |

Un trabajo "ya cubierto" no cuenta como pendiente de decidir. Pedir una ampliación siempre es una condición, porque el sistema no sabe si el mandante la concedió.

## Criterios de aceptación

- [x] Las reglas viven en el código del dominio, con TDD. El modelo no participa y la pantalla no repite el cálculo.
- [x] Con los 10 trabajos de la demo aprobados, utilidad de $2.051.820, 12 días agregados y 2 de holgura:
  - sin ampliación: multa de $103.433.729 y "No conviene";
  - con 10 días de ampliación: multa de $0 y "Conviene con condiciones".
- [x] Con 1 día de atraso, el resultado es de $171.207 y la recomendación es "Conviene con condiciones". Con 2, es de −$1.709.407 y "No conviene".
- [x] Si no conviene por el atraso, indica cuántos días de ampliación pedir para eliminarlo.
- [x] El sustento muestra utilidad, multa, resultado, porcentaje sobre el contrato y tope, cada uno con su origen.
- [x] La pantalla dice que la multa se calcula sobre el contrato neto, que las reglas son parámetros del caso y que la decisión es de la persona.
- [x] Los datos de plazo se guardan y siguen ahí al recargar. Los análisis anteriores abren con "Faltan datos".
- [x] Con el presupuesto aprobado por el mandante, los datos de plazo no se cambian, igual que los trabajos.
