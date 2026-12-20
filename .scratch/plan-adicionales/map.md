# Mapa: plan del agente de adicionales

Label: wayfinder:map

## Destination

Un plan de construcción sin decisiones pendientes, ordenado por prioridad y repartido entre dos desarrolladores, que llegue a la demo del domingo 20 de diciembre de 2026 a las 10:00.

## Notes

- Qué se construye: [spec](../adicionales/spec.md). Los tickets de código están en `../adicionales/issues/`; este mapa solo tiene decisiones.
- Sesiones de decisión: usar las skills `grilling` y `domain-modeling`.
- **Todo se construye desde cero en este repo.** No copiar, adaptar ni consultar código anterior al evento: las bases dejan fuera de competencia a quien trabaje sobre un desarrollo previo no declarado.
- Repo público de forma permanente: nada de claves, datos personales ni documentos de empresas sin autorización.
- Prioridad estricta: P1 parte cuando P0 corre completo; P2, cuando corre P1.
- Hoy sábado hay un control de avance obligatorio al cierre de la jornada. La hora no aparece en las bases.

## Decisions so far

<!-- Una línea por ticket resuelto. Lo acordado al trazar el mapa está en la spec. -->

- [Acordar el contrato de la API](issues/01-acordar-el-contrato-de-la-api.md): análisis asíncrono con consulta cada dos segundos; montos netos en pesos enteros y porcentaje solo con trabajos aprobados.
- [Repartir el backend entre dos](issues/04-repartir-el-backend.md): Ángel toma lectura y modelo; uteau, frontend, reglas y solicitud, sin traspasos si hay demora. SQLite en P0 y base en la nube en P1.
- [Elegir los documentos de obra para la demo](issues/03-elegir-documentos-de-obra.md): subcontrato simulado de pintura en Excel, con partidas y cantidades de una licitación pública y precios ficticios.
- [Definir el formato de la solicitud de modificación](issues/05-formato-de-la-solicitud.md): Word con una tabla de presupuesto, citas al final y espacio para la respuesta de la constructora.
- [Decidir si el PDF entra en P0](issues/06-formatos-de-entrada-en-p0.md): entra en P0 para la petición y las especificaciones; el presupuesto del contrato sigue en `.xlsx`.
- [Cambiar la demo al anexo del mandante](issues/09-cambiar-la-demo-al-anexo.md): el contratista responde al mandante con un Excel; reemplaza el caso de pintura y el formato Word.
- [Ajustar la API al anexo](issues/10-ajustar-la-api-al-anexo.md): mismas rutas y clases; se suman recargos, capítulo, página de la cita y carga de PDF. Cada duda lleva un tipo: calce, cantidad o cita.
- [Agregar el plazo y el encabezado a la API](issues/08-plazo-y-encabezado-en-la-api.md): la API no cambia; un solo aumento de plazo, en días corridos, se escribe en el Excel, y el encabezado se copia del contrato.
- [Comprobar Gemini con una extracción real](issues/02-comprobar-gemini.md): `gemini-3.5-flash-lite`, que respondió en 2 a 4 s y cumple el esquema. La cuota de la clave no está confirmada.

## Not yet specified

- **Condiciones del contrato (RF16):** qué cláusulas leer y cómo mostrarlas. Ya hay bases administrativas de referencia: tope de 20 %, valorización y aprobación de aumentos (puntos 29 y 30).
- **Métrica de impacto y guion:** qué cifra se muestra y con qué fuente. Hoy no hay datos de cuánto dinero se pierde.
- **Dónde corre la demo:** un computador del equipo o un servicio publicado, y el plan B si falla la red o se agota la cuota de Gemini, que falta revisar en AI Studio.
- **Entrega:** plataforma, formatos y horario. El Anexo 2 de las bases dice que están por confirmar.

## Out of scope

- Borrador del estado de pago (RF15): no prioritario y no cabe antes de la demo.
- Comparar planos, recibir correos, enviar documentos, conversar con un agente de la constructora y dar asesoría legal.
