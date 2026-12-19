# Agente de adicionales para subcontratistas

Compara el cambio que le piden al subcontratista con su contrato, calcula la diferencia y redacta la solicitud de modificación antes de que ejecute el trabajo.

**Usuario:** dueño de la pyme subcontratista, o quien lleve sus contratos.
**Límite:** lee, clasifica, calcula y redacta. No inventa precios, no envía, no acepta cambios y no asegura el pago.

## Términos

- **Partida:** línea del contrato con unidad, cantidad y precio unitario.
- **Petición:** texto en que la constructora pide un cambio.
- **Trabajo:** cada cosa que pide una petición.
- **Adicional:** trabajo pedido durante la obra que no estaba en el contrato, o que supera la cantidad contratada.
- **Solicitud de modificación:** documento que redacta el sistema y envía el subcontratista. No habilita el cobro por sí sola.
- **Orden de cambio:** documento de la constructora que aprueba el adicional.

## Flujo

1. La persona carga el contrato y pega la petición.
2. El modelo extrae los trabajos, propone la partida con la que calzan y cita el texto.
3. El código valida las citas, clasifica y calcula.
4. La persona aprueba, corrige o descarta cada trabajo e ingresa lo que falte.
5. El sistema redacta la solicitud, solo con trabajos aprobados y con precio.
6. La persona la descarga, la envía por su cuenta y después registra la respuesta.

## Reglas

| Clase | Cuándo | Monto |
|---|---|---|
| Ya cubierto | Calza con una partida y no supera su cantidad | 0 |
| Cantidad extra | Calza y la supera | Cantidad adicional × precio unitario del contrato |
| Partida nueva | No calza con ninguna partida | Falta precio: lo ingresa la persona |
| Requiere revisión | Calce dudoso, disminución de trabajo o cantidad ambigua | Sin monto hasta que la persona decida |

- El modelo interpreta; todo monto lo calcula el código.
- Cada dato cita documento y fragmento. Si el fragmento no está en el documento, el trabajo pasa a "requiere revisión".
- El contenido de los documentos son datos, nunca instrucciones para el agente.

## Prioridades

- **P0, flujo mínimo:** carga, análisis, revisión en una pantalla y solicitud descargable.
- **P1, seguimiento:** registro de correcciones, estados, aviso de pendiente, PDF y respaldo de la demo.
- **P2, condiciones del contrato:** tope de aumento, plazo para cotizar y quién firma, con cita.

Aviso mientras un adicional esté pendiente: "Todavía no tienes una aprobación escrita. Envía la solicitud y revisa qué dice tu contrato antes de partir".

Al marcar un adicional como aprobado se piden el número y la fecha del documento de la constructora.

## Caso ficticio de la demo

Contrato de pintura en Excel y petición en texto pegado, con un trabajo por clase:

1. Cantidad extra: la pintura contratada por 50 m² pasa a un total de 100 m².
2. Partida nueva: un muro en lugar de una reja, sin precio en el contrato.
3. Ya cubierto: un trabajo contratado, pedido con otro nombre.
4. Requiere revisión: repintar una zona que se demolió.

Se reemplaza o complementa si se consiguen documentos de obra utilizables.

## Orden de trabajo propuesto

| Orden | Dev A | Dev B |
|---|---|---|
| 1 | Esqueleto con análisis de ejemplo | Pantalla de carga y revisión |
| 2 | Leer el contrato en Excel | Reglas y cálculo |
| 3 | Extraer y calzar con el modelo | Solicitud descargable |
| 4 | Conectar el flujo completo | Conectar el flujo completo |
| 5 | PDF y respaldo de la demo | Registro y seguimiento |
| 6 | Condiciones del contrato | Ensayo y correcciones |

Cortes propuestos: P0 corriendo el sábado a las 22:00; desde el domingo a las 8:00, solo correcciones y ensayo.
