# 05: Propio o subcontratado

Status: ready-for-agent
Prioridad: P1
Responsable propuesto: uteau
Blocked by: 02

## Qué construir

El contratista marca cada trabajo como propio o subcontratado. Junto a la recomendación ve qué parte del presupuesto depende de terceros.

## Criterios de aceptación

- [ ] Todo trabajo parte como propio y se cambia con un clic.
- [ ] El sustento muestra ambos porcentajes sobre el costo directo de los trabajos aprobados, y suman 100 %.
- [ ] Sin trabajos aprobados no muestra porcentajes.
- [ ] Si hay trabajos subcontratados aprobados, avisa que hay que confirmar precio y plazo antes de comprometerse.
- [ ] Marcar un trabajo no cambia la recomendación, los montos ni la decisión ya tomada sobre él.
- [ ] La marca se guarda y sigue ahí al recargar. Los análisis anteriores abren con todo propio.
- [ ] No se muestra como incertidumbre ni como probabilidad de falla.
- [ ] TDD para el cálculo de los porcentajes.
