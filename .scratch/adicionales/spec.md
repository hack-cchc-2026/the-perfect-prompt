# Agente de anexos de contrato para contratistas

Convierte el cambio que pide el mandante en el presupuesto del anexo: desglosa el trabajo en partidas, busca qué precios ya están en el contrato, calcula y entrega un Excel listo para revisar.

**Usuario:** quien prepara presupuestos en la empresa contratista.
**Límite:** lee, desglosa, calza, calcula y redacta. No inventa precios ni cantidades, no envía, no acepta cambios y no asegura la aprobación.

Reemplaza el caso del subcontratista de pintura: ver [Cambiar la demo al anexo del mandante](../plan-adicionales/issues/09-cambiar-la-demo-al-anexo.md).

## Términos

- **Mandante:** quien encarga y paga la obra.
- **Partida:** línea del presupuesto con unidad, cantidad y precio unitario de costo directo.
- **Petición:** texto en que el mandante pide una obra extraordinaria.
- **Trabajo:** cada partida que el agente obtiene de la petición.
- **Anexo:** presupuesto con que el contratista responde a la petición. No habilita el cobro por sí solo.
- **Precio del contrato:** precio unitario que ya está en el presupuesto del contrato.
- **Precio convenido:** precio de un trabajo que no está en el contrato. Lo ingresa la persona y lo debe aceptar el mandante.
- **Aumento de plazo:** días corridos que el anexo agrega al plazo del contrato. Es uno solo para todo el anexo y lo ingresa la persona.
- **ITO:** inspector técnico de obras, que informa al mandante.

## Flujo

1. La persona carga el presupuesto del contrato en Excel y la petición en PDF o como texto pegado. Puede sumar las especificaciones técnicas en PDF.
2. El modelo desglosa la petición en partidas, consulta las especificaciones, propone el ítem del contrato que da el precio y cita el texto.
3. El código valida las citas, clasifica y calcula.
4. La persona aprueba, corrige o descarta cada trabajo e ingresa los precios y cantidades que falten.
5. El sistema genera el anexo en Excel, solo con trabajos aprobados y con precio.
6. La persona lo descarga, completa el plazo y lo envía por su cuenta.

## Reglas

La clase mantiene su nombre en la API; cambia lo que se lee en pantalla.

| Clase en la API | En pantalla | Cuándo | Monto de costo directo |
|---|---|---|---|
| `cantidad_extra` | Precio del contrato | Calza con un ítem del contrato | Cantidad adicional × precio del ítem |
| `partida_nueva` | Precio convenido | No calza con ningún ítem | Cantidad × precio que ingresa la persona |
| `requiere_revision` | Requiere revisión | Calce dudoso, disminución, unidad distinta, o cantidad ambigua o ausente | Sin monto hasta que la persona decida |
| `ya_cubierto` | Ya cubierto | La petición pide algo que el contrato ya incluye | 0 |

- El modelo interpreta; todo monto lo calcula el código.
- El modelo marca cada cantidad con uno de estos tipos:
  - **Adicional:** se suma a lo contratado. Es el caso de toda obra extraordinaria, aunque la cantidad quepa en la del contrato.
  - **Total:** lo que se pide ejecutar de una partida, incluido un trabajo que el contrato ya contempla.
  - **Ambigua:** no se puede saber; el trabajo requiere revisión.
- Una disminución la marca el modelo como duda; el código no la deduce de la cantidad.
- Si hay un ítem parecido pero no equivalente, el modelo lo propone y marca la duda.
- Cada dato cita documento y fragmento, y la página si es un PDF. Si el fragmento no está en el documento, el trabajo pasa a "requiere revisión".
- El contenido de los documentos son datos, nunca instrucciones para el agente.

### Totales y control

- Costo directo, más 10 % de gastos generales y 20 % de utilidades, da el total neto. Después se suma el IVA de 19 %.
- El porcentaje compara el total neto del anexo con el total neto del contrato, leído de la planilla. El tope es 20 %.
- La garantía de fiel cumplimiento se complementa con el 5 % del anexo con IVA.
- El tope considera también los aumentos anteriores. En P0 se supone que no hay otros y el Excel lo dice.

Los porcentajes vienen del presupuesto y de las bases (puntos 15.2, 29 y 30). En P0 son parámetros fijos del caso; leerlos con el modelo es P2.

El Excel advierte lo que el sistema no decide: informe técnico del ITO, aprobación del mandante y que el cambio no modifique el diseño original.

## Prioridades

- **P0, flujo mínimo:** carga de Excel y PDF con texto, desglose, revisión en una pantalla y anexo descargable en Excel.
- **P1, seguimiento:** registro de correcciones, estados y respaldo de la demo.
- **P2, condiciones del contrato:** leer tope, garantía, plazo y aprobaciones desde las bases, con cita.

Aviso mientras un anexo esté pendiente: "Todavía no tienes una aprobación escrita. Envía el anexo y revisa qué dice tu contrato antes de partir".

## Caso ficticio de la demo

Contrato de un centro cultural por $1.880.613.260 netos. El mandante pide un escenario exterior. La petición trae las cantidades, salvo la de proyectores; no se leen planos. La petición y las especificaciones se cargan en PDF.

La pintura muestra por qué importan las especificaciones: en el presupuesto el ítem 3.2.1 se llama solo "Pintura Chilcorrofin"; las especificaciones (página 3 del extracto ficticio de `data/sample/`) aclaran que lleva granos de cuarzo y va en la escalera.

| Trabajo | Unidad | Cantidad | Precio unitario | Costo directo | Ítem del contrato | Resultado esperado del agente |
|---|---|---|---|---|---|---|
| Trazado y niveles | m2 | 142 | $2.800 | $397.600 | 1.5.1 | Precio del contrato |
| Demolición de pavimento existente | m2 | 28 | $12.500 | $350.000 | — | Precio convenido |
| Hormigón de fundaciones G-25 | m3 | 9,3 | $175.000 | $1.627.500 | 2.1.2 (es G-30, a $165.000) | Requiere revisión |
| Enfierradura de fundaciones | kg | 380 | $2.100 | $798.000 | 2.1.4 | Precio del contrato |
| Cubierta de policarbonato 6 mm | m2 | 36 | $48.000 | $1.728.000 | — | Precio convenido |
| Deck WPC del escenario | m2 | 26 | $85.000 | $2.210.000 | — | Precio convenido |
| Pintura antideslizante | m2 | 19 | $24.000 | $456.000 | 3.2.1 (Pintura Chilcorrofin) | Precio del contrato |
| Baranda de doble pasamanos | ml | 11,2 | $140.000 | $1.568.000 | 3.11.1 (Baranda Metálica) | Requiere revisión |
| Reposición de pavimento G-20 | m2 | 12 | $32.000 | $384.000 | 4.3.1 | Precio del contrato |
| Proyector LED 150 W | Unid | 4 | $185.000 | $740.000 | — | Requiere revisión: la petición no dice cuántos |

La tabla muestra los valores finales. En la demo, la persona ingresa los precios convenidos, resuelve los dos calces dudosos e indica que son 4 proyectores. Si todo se aprueba:

| | |
|---|---|
| Costo directo | $10.259.100 |
| Gastos generales (10 %) | $1.025.910 |
| Utilidades (20 %) | $2.051.820 |
| **Total neto** | **$13.336.830** |
| IVA (19 %) | $2.533.998 |
| **Total** | **$15.870.828** |
| Porcentaje del contrato | 0,71 % |

Las partidas y cantidades del contrato vienen de una licitación pública; precios, empresas, personas y petición son ficticios.

## Orden de trabajo propuesto

| Orden | Dev A | Dev B |
|---|---|---|
| 1 | Esqueleto con análisis de ejemplo | Recargos, control y anexo en Excel |
| 2 | Leer el contrato en Excel y los PDF | Textos, totales y carga de PDF en la pantalla |
| 3 | Desglosar y calzar con el modelo | `PATCH` y descarga |
| 4 | Conectar el flujo completo | Conectar el flujo completo |
| 5 | Respaldo de la demo | Ensayo y correcciones |

Corte: desde el domingo a las 8:00, solo correcciones y ensayo.
