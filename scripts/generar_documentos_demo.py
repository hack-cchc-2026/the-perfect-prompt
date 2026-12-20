"""Genera los documentos ficticios de las obras de la demo en data/demo/.

Uso: uv run --with reportlab --with openpyxl python scripts/generar_documentos_demo.py
Los archivos generados se versionan; solo hay que volver a correr esto si cambia su contenido.
"""

from pathlib import Path

from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

DESTINO = Path(__file__).resolve().parent.parent / "data" / "demo"

OBRAS = {
    "los-aromos": {
        "mandante": "CONSTRUCTORA LOS LITRES LTDA.",
        "proyecto": "Pintura Edificio Los Aromos, Providencia",
        "direccion": "Av. Los Aromos 1280, Providencia",
        "partidas": [
            ("2.10.1", "Empaste de muros interiores", "m²", 1176, 6500),
            ("2.10.2", "Lijado y sellado de cielos", "m²", 640, 2800),
            ("3.12.1.1", "Pintura látex exterior en fachadas y muros medianeros existentes, incluye empaste exterior", "m²", 801, 5500),
            ("3.12.1.2", "Revestimiento texturado de grano fino en fachada principal", "m²", 210, 9800),
            ("3.12.2.2", "Esmalte al agua semibrillo en muros interiores y cielos", "m²", 1176, 4500),
            ("3.12.2.3", "Látex interior en cajas de escalera", "m²", 420, 3900),
            ("3.12.2.4", "Esmalte sintético en puertas y protecciones metálicas", "m²", 120, 5500),
            ("3.12.3.1", "Demarcación de estacionamientos y señalética de piso", "gl", 1, 1450000),
        ],
        "bases": {
            "titulo": "Bases administrativas del subcontrato de pintura",
            "obra": "Pintura Edificio Los Aromos, Providencia",
            "parrafos": [
                ("Mandante", "Constructora Los Litres Ltda. Subcontratista: Pinturas Quillay SpA."),
                ("12. Garantías", "12.1 La garantía de fiel cumplimiento será de 5 % del valor del subcontrato, IVA incluido. Si el subcontrato aumenta, se complementará en la misma proporción."),
                ("18. Multas por atraso", "18.1 Si la obra termina después del plazo vigente se aplicará una multa de 2 ‰ del valor neto del contrato por cada día corrido de atraso durante los primeros 3 días. 18.2 Desde el cuarto día de atraso la multa será de 0,5 % del valor neto del contrato por cada día corrido. 18.3 El total de las multas no podrá superar el 15 % del valor neto del contrato. 18.4 No se cobrará multa por los días que la constructora haya concedido por escrito como ampliación de plazo."),
                ("22. Modificaciones", "22.1 Los trabajos adicionales se pagarán a los precios unitarios del contrato. Si no hay un precio aplicable, las partes convendrán uno nuevo. 22.2 Los aumentos y obras extraordinarias, sumados, no podrán superar el 25 % del valor neto del contrato original."),
            ],
        },
        "eett": {
            "titulo": "Especificaciones técnicas de pintura",
            "obra": "Pintura Edificio Los Aromos, Providencia",
            "parrafos": [
                ("1. Látex exterior", "Se aplicará látex acrílico para exteriores en dos manos, sobre superficie limpia y empastada. Rinde mínimo 10 m² por litro por mano. Se usará en fachadas y muros medianeros."),
                ("2. Revestimiento texturado", "El revestimiento texturado de grano fino se aplica con llana sobre base imprimada. El de grano grueso es una partida distinta y requiere mayor consumo de material."),
                ("3. Esmalte sintético", "Se usará en puertas y protecciones metálicas, previa aplicación de anticorrosivo. Dos manos mínimo."),
                ("4. Esmalte al agua", "Se usará en muros y cielos interiores, dos manos sobre empaste lijado."),
                ("5. Repintado de sectores intervenidos", "Cuando se demuela o modifique un tabique, el sector se repinta completo, de esquina a esquina del paño, con el mismo sistema del recinto."),
            ],
        },
    },
    "bodega-pudahuel": {
        "mandante": "LOGISTICA ANDINA S.A.",
        "proyecto": "Construcción Bodega Logística, Pudahuel",
        "direccion": "Camino Lo Boza 5400, Pudahuel",
        "partidas": [
            ("1.1", "Instalación de faenas y cierros provisorios", "gl", 1, 14500000),
            ("1.2", "Escarpe y movimiento de tierras", "m³", 4200, 6800),
            ("1.3", "Relleno estructural compactado", "m³", 2600, 21500),
            ("2.1", "Hormigón de fundaciones G-25", "m³", 310, 158000),
            ("2.2", "Enfierradura de fundaciones", "kg", 18500, 2050),
            ("2.3", "Radier de hormigón con fibra e=15 cm", "m²", 6400, 31500),
            ("2.4", "Juntas de contracción aserradas", "ml", 3100, 3600),
            ("3.1", "Estructura metálica principal (pórticos)", "kg", 96000, 4300),
            ("3.2", "Costaneras de techumbre", "kg", 21000, 3900),
            ("3.3", "Cubierta de acero prepintado con aislación", "m²", 6600, 17800),
            ("3.4", "Revestimiento lateral panel sandwich", "m²", 3100, 24500),
            ("4.1", "Portón seccional andén de carga", "Unid", 8, 3150000),
            ("4.2", "Nivelador de andén hidráulico", "Unid", 8, 4400000),
            ("5.1", "Red de incendio seca y húmeda", "gl", 1, 68000000),
            ("5.2", "Instalación eléctrica e iluminación LED", "gl", 1, 82000000),
            ("6.1", "Pavimento de patio de maniobras hormigón H-35", "m²", 5200, 34000),
        ],
        "bases": {
            "titulo": "Bases administrativas del contrato",
            "obra": "Construcción Bodega Logística, Pudahuel",
            "parrafos": [
                ("Mandante", "Logística Andina S.A. Contratista: Construcciones del Pacífico S.A."),
                ("10. Garantías", "10.1 La garantía de fiel cumplimiento será de 10 % del valor del contrato, IVA incluido. Si el contrato aumenta, el contratista la complementará en la misma proporción."),
                ("16. Multas por atraso", "16.1 Si la obra termina después del plazo vigente se aplicará una multa de 3 ‰ del valor neto del contrato por cada día corrido de atraso durante los primeros 7 días. 16.2 Desde el octavo día de atraso la multa será de 0,8 % del valor neto del contrato por cada día corrido. 16.3 El total de las multas no podrá superar el 20 % del valor neto del contrato. 16.4 No se cobrará multa por los días concedidos por escrito como ampliación de plazo."),
                ("21. Aumentos de obra", "21.1 Los aumentos y obras extraordinarias, sumados, no podrán superar el 15 % del valor neto del contrato original. 21.2 Las obras extraordinarias se pagarán a los precios unitarios del contrato; si no hay precio aplicable, las partes convendrán uno nuevo."),
            ],
        },
        "eett": {
            "titulo": "Especificaciones técnicas de obra gruesa y estructura",
            "obra": "Construcción Bodega Logística, Pudahuel",
            "parrafos": [
                ("1. Radier", "Radier de hormigón G-25 con fibra de polipropileno de 15 cm de espesor sobre relleno compactado al 95 % del proctor modificado, con juntas aserradas a no más de 6 m."),
                ("2. Estructura", "Pórticos de acero A36 con perfiles soldados, imprimación anticorrosiva y pintura intumescente donde lo exige el informe de seguridad contra incendios."),
                ("3. Cubierta", "Cubierta de acero zincalum prepintado e=0,5 mm con aislación de lana mineral de 80 mm."),
                ("4. Andenes", "Cada andén de carga lleva portón seccional aislado de 3,0 x 3,0 m y nivelador hidráulico de 10 toneladas. Los andenes adicionales mantienen estas características."),
                ("5. Pavimentos exteriores", "El patio de maniobras se construye en hormigón H-35 de 20 cm con malla doble y juntas selladas con poliuretano."),
            ],
        },
    },
}


def excel(clave: str, datos: dict) -> None:
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Contrato"
    hoja["A1"] = f"PRESUPUESTO OFICIAL  {datos['proyecto'].upper()}"
    hoja["H1"] = "SIMULACIÓN PARA DEMO – precios unitarios ficticios"
    hoja["A2"], hoja["B2"] = "MANDANTE", datos["mandante"]
    hoja["A3"], hoja["B3"] = "PROYECTO", datos["proyecto"]
    hoja["A4"], hoja["B4"] = "DIRECCION", datos["direccion"]
    for columna, titulo in zip("ABCDEF", ("Item", "DESCRIPCION", "Unid", "Cant", "P. unitario", "Total")):
        hoja[f"{columna}5"] = titulo
    fila = 6
    total = 0
    for codigo, descripcion, unidad, cantidad, precio in datos["partidas"]:
        hoja.append([codigo, descripcion, unidad, cantidad, precio, round(cantidad * precio)])
        total += round(cantidad * precio)
        fila += 1
    gg, ut = round(total * 0.10), round(total * 0.20)
    for rotulo, valor in (
        ("TOTAL COSTO DIRECTO", total),
        ("Gastos Generales (10%)", gg),
        ("Utilidades (20%)", ut),
        ("TOTAL NETO", total + gg + ut),
        ("IVA (19%)", round((total + gg + ut) * 0.19)),
        ("TOTAL", round((total + gg + ut) * 1.19)),
    ):
        hoja.append([None, rotulo, None, None, None, valor])
    hoja.column_dimensions["B"].width = 80
    libro.save(DESTINO / f"presupuesto-{clave}.xlsx")


def pdf(nombre: str, documento: dict) -> None:
    estilos = getSampleStyleSheet()
    partes = [
        Paragraph(documento["titulo"], estilos["Title"]),
        Paragraph(f"{documento['obra']} — documento ficticio, redactado para la demostración.", estilos["Italic"]),
        Spacer(1, 12),
    ]
    for encabezado, texto in documento["parrafos"]:
        partes += [Paragraph(encabezado, estilos["Heading3"]), Paragraph(texto, estilos["BodyText"]), Spacer(1, 6)]
    SimpleDocTemplate(str(DESTINO / nombre), pagesize=A4, title=documento["titulo"]).build(partes)


if __name__ == "__main__":
    DESTINO.mkdir(parents=True, exist_ok=True)
    for clave, datos in OBRAS.items():
        excel(clave, datos)
        pdf(f"bases-{clave}.pdf", datos["bases"])
        pdf(f"especificaciones-{clave}.pdf", datos["eett"])
        print("generado", clave)
