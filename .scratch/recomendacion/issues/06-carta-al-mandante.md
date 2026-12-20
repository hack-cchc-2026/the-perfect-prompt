# 06: Carta al mandante en Word

Status: ready-for-agent
Prioridad: P1
Responsable propuesto: uteau
Blocked by: 02

## Qué construir

Desde la recomendación, el contratista descarga una carta en Word que responde la solicitud con sus condiciones. La revisa y la envía por su cuenta.

## Criterios de aceptación

- [x] La arma el código desde una plantilla, sin usar el modelo.
- [x] Incluye, solo si corresponde: ampliación de plazo solicitada en días corridos, trabajos a precio convenido con su precio y datos que el mandante debe aclarar.
- [x] Incluye el total neto y el total con IVA del presupuesto.
- [x] Mandante y proyecto salen del presupuesto del contrato. Lo que no se sabe queda marcado "Por completar".
- [x] No menciona utilidad, multa, holgura, subcontratos ni la recomendación: son datos internos del contratista.
- [x] No afirma que el mandante haya aprobado algo ni que el sistema la haya enviado.
- [x] Si no hay trabajos aprobados con precio, explica por qué no se puede descargar.
- [ ] Se abre en Word sin avisos de error. Falta abrirla en Word; el archivo, su XML y la reapertura con python-docx están comprobados.
- [x] La dependencia nueva tiene licencia abierta y queda en las dependencias del proyecto.
- [x] TDD para el contenido de la carta.
