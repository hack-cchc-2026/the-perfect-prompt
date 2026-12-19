# Elegir los documentos de obra para la demo

Type: task
Label: wayfinder:task
Status: closed
Assignee: uteau

## Question

¿Qué documentos reales se consiguieron y cuáles se pueden usar? Lo responde la persona del equipo que los busca.

Por cada documento, anotar origen, formato (Excel, PDF con texto o escaneado), si trae partidas con unidad, cantidad y precio, y quién autorizó su uso.

Antes de subirlo: las bases prohíben datos personales reales sin autorización del titular y de la Organización, y la información no pública de empresas es confidencial. Subir solo documentos públicos, o versiones anonimizadas cuyo uso esté autorizado.

Hasta que se resuelva, se usa el caso ficticio de la spec.

## Resolución

La demo usa partidas y cantidades de una licitación pública, con precios, subcontrato y petición simulados. Los archivos originales quedan fuera del repo.

Origen: licitación "Construcción Centro Cultural, comuna de Romeral". Según sus bases, se publicó el 16-12-2026 y cierra el 01-02-2027. Falta anotar el ID de Mercado Público.

| Documento | Formato | Partidas con precio | Uso |
|---|---|---|---|
| Presupuesto detallado (Anexo 7) | Excel | Unidad y cantidad; el original venía sin precios | Base del subcontrato |
| Presupuesto simulado, hecho por el equipo | Excel | Sí, precios ficticios | Precios del subcontrato |
| Especificaciones técnicas | PDF con texto, 51 páginas | No | Alcance de las partidas de pintura (p. 34-35) |
| Bases administrativas | PDF con texto, 28 páginas | No | Referencia para las condiciones del contrato |

Subcontrato simulado de pintura, en Excel:

| Ítem | Partida | Unidad | Cantidad | Precio unitario neto | Total neto |
|---|---|---|---|---|---|
| 2.10.1 | Empaste de muros | m² | 1.176 | $6.500 | $7.644.000 |
| 3.12.1.1 | Pintura látex exterior | m² | 801 | $5.500 | $4.405.500 |
| 3.12.2.2 | Esmalte al agua semibrillo | m² | 1.176 | $4.500 | $5.292.000 |
| 3.12.2.4 | Esmalte sintético u óleo | m² | 120 | $5.500 | $660.000 |
| | **Total neto** | | | | **$18.001.500** |

Condiciones para armarlo:

- Obra, empresas y personas ficticias. La licitación sigue abierta: los precios se rotulan como simulados para que nadie los tome por una oferta.
- Los precios del subcontrato se declaran netos, con gastos generales y utilidades incluidos. En el presupuesto simulado son costo directo y esos cargos se suman al final.
- La petición pide más superficie; no corrige una medición. En un contrato a suma alzada, el error de medición lo asume el contratista (bases, punto 10.3).
- Caso para "ya cubierto": pintar los muros medianeros, que el látex exterior ya incluye (especificaciones, 3.12.1.1). El subcontrato debe copiar ese alcance.
- Se calza por descripción, no por código: la numeración del Excel y la de las especificaciones no siempre coinciden.
