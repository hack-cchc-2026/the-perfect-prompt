# 03: Porcentajes desde el contrato

Status: ready-for-agent
Prioridad: P0
Responsable propuesto: Ángel
Blocked by: ninguno

## Qué construir

Los porcentajes de gastos generales y utilidad se leen del presupuesto del contrato, en vez de estar fijos, y se usan en los totales en pantalla y en el presupuesto descargado.

Coordinar con el 01: ambos cambian textos de la tabla de totales y del Excel.

## Criterios de aceptación

- [x] Del presupuesto de la demo se leen 10 % y 20 %, y los totales de la spec no cambian.
- [x] Con otros porcentajes en la planilla cambian los montos y los rótulos, en pantalla y en el Excel.
- [x] Acepta porcentajes con decimales.
- [x] Si la planilla no declara un porcentaje, el análisis no lo inventa: termina con un mensaje que dice cuál falta.
- [x] Los análisis guardados antes de este cambio se siguen abriendo, con 10 % y 20 %.
- [x] TDD para la lectura y el cálculo.
