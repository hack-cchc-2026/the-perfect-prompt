"""Carta al mandante en Word. Función pura: sin modelo, sin red y sin guardado.

Sale de la empresa, así que no lleva datos internos del contratista: utilidad, multa, holgura,
subcontratos ni la recomendación. Tampoco dice que el mandante haya aceptado algo.
"""

from collections.abc import Iterable
from decimal import Decimal
from io import BytesIO

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from domain.modelos import ContratoLeido, Partida
from domain.recomendacion import DatosPlazo
from domain.reglas import IVA, Registro, Trabajo, calcular, resumir
from output.anexo import NO_IMPRIMIBLES, POR_COMPLETAR, SinTrabajosAprobados

DERECHA = WD_ALIGN_PARAGRAPH.RIGHT


def generar_carta(contrato: ContratoLeido, registros: Iterable[Registro], plazo: DatosPlazo) -> bytes:
    """Devuelve el .docx que responde la solicitud, para que la persona lo revise y lo envíe."""
    registros = list(registros)
    trabajos = [calcular(r, contrato.partidas) for r in registros if r.decision == "aprobada"]
    trabajos = [t for t in trabajos if t.monto]
    if not trabajos:
        raise SinTrabajosAprobados(
            "No hay trabajos aprobados con precio. Aprueba al menos un trabajo, con su cantidad y su precio, "
            "para descargar la carta."
        )
    resumen = resumir(
        registros,
        contrato.partidas,
        contrato.total_neto,
        contrato.gastos_generales_porcentaje,
        contrato.utilidades_porcentaje,
    )

    doc = _documento()
    _encabezado(doc, contrato)

    _parrafo(
        doc,
        "En respuesta a su solicitud, presentamos nuestro presupuesto por los trabajos pedidos. "
        "Los montos consideran solo los trabajos detallados en el presupuesto adjunto:",
    )
    _tabla(
        doc,
        [("Total neto", _pesos(resumen.total_adicionales)), (f"Total con IVA ({IVA} %)", _pesos(resumen.total))],
        anchos=[8, 4.5],
        a_la_derecha={1},
    )

    if plazo.ampliacion:
        dias = "1 día corrido" if plazo.ampliacion == 1 else f"{_numero(plazo.ampliacion)} días corridos"
        _titulo(doc, "Ampliación de plazo")
        _parrafo(doc, f"Para ejecutar estos trabajos solicitamos una ampliación del plazo del contrato de {dias}.")

    convenidos = [t for t in trabajos if t.clase == "partida_nueva"]
    if convenidos:
        _titulo(doc, "Trabajos a precio convenido")
        _parrafo(
            doc,
            "Estos trabajos no tienen un precio en el presupuesto del contrato, por lo que proponemos los "
            "siguientes, sujetos a su conformidad. Son precios unitarios de costo directo, sin IVA:",
        )
        _tabla(
            doc,
            [("Trabajo", "Unidad", "Cantidad", "Precio unitario"), *map(_fila_convenido, convenidos)],
            anchos=[8.5, 2, 2.5, 3.5],
            a_la_derecha={2, 3},
            con_titulos=True,
        )

    aclaraciones = pedir_aclaraciones(registros, contrato.partidas)
    if aclaraciones:
        _titulo(doc, "Datos por aclarar")
        _parrafo(
            doc,
            "Para completar el presupuesto necesitamos que nos aclaren lo siguiente. "
            "Los montos de esta carta no incluyen estos trabajos:",
        )
        for aclaracion in aclaraciones:
            _parrafo(doc, aclaracion, estilo="List Bullet").paragraph_format.space_after = Pt(3)

    _cierre(doc)
    salida = BytesIO()
    doc.save(salida)
    return salida.getvalue()


def pedir_aclaraciones(registros: Iterable[Registro], partidas: Iterable[Partida]) -> list[str]:
    """Una frase por trabajo pendiente al que le falta un dato de la solicitud.

    El calce con un ítem y el precio los resuelve el contratista, así que no se piden.
    """
    partidas = list(partidas)
    frases = []
    for registro in registros:
        resuelto = registro.decision != "pendiente" or registro.correccion.cantidad is not None
        if resuelto or not _respaldado(registro):
            continue
        trabajo = calcular(registro, partidas)
        falta = _falta_en_la_solicitud(registro, tiene_item=trabajo.partida is not None)
        if falta:
            frases.append(f"{_limpiar(trabajo.descripcion)}: {falta}.")
    return frases


def _respaldado(registro: Registro) -> bool:
    """Sin una cita comprobada de la solicitud, el mandante podría no haber pedido el trabajo."""
    e = registro.extraido
    if any(d.tipo == "cita" for d in e.dudas):
        return any(c.documento == "peticion" for c in e.citas)
    return bool(e.citas)


def _falta_en_la_solicitud(registro: Registro, tiene_item: bool) -> str | None:
    e = registro.extraido
    if not e.cantidad:
        return "indicar la cantidad requerida"
    unidad = _limpiar(e.unidad)
    if e.tipo_cantidad == "ambigua":
        cantidad = f"{_numero(e.cantidad)} {unidad}".strip()
        if not tiene_item:
            return f"confirmar si {cantidad} es la cantidad total requerida"
        return f"confirmar si la cantidad de {cantidad} es el total requerido o se suma a lo ya contratado"
    if any(d.tipo == "cantidad" for d in e.dudas):
        # La duda también marca una disminución pedida con claridad: no se culpa a la solicitud.
        return "confirmar la cantidad y el alcance de este trabajo"
    if not unidad:
        return "indicar la unidad de medida de la cantidad"
    return None


# Partes de la carta


def _encabezado(doc, contrato: ContratoLeido) -> None:
    _parrafo(doc, "Fecha: ", None).alignment = DERECHA
    destinatario = _parrafo(doc, "Señores")
    destinatario.paragraph_format.space_after = Pt(0)
    _parrafo(doc, _limpiar(contrato.mandante) or None, negrita=True).paragraph_format.space_after = Pt(0)
    _parrafo(doc, "Presente").paragraph_format.space_after = Pt(12)
    referencia = _parrafo(doc, "Ref.: Responde su solicitud de fecha ", None, ".", negrita=True)
    referencia.paragraph_format.space_after = Pt(0)
    _parrafo(doc, "Proyecto: ", _limpiar(contrato.proyecto) or None, negrita=True).paragraph_format.space_after = Pt(12)
    _parrafo(doc, "De nuestra consideración:")


def _cierre(doc) -> None:
    ultimo = _parrafo(
        doc,
        "La ejecución de estos trabajos queda sujeta a su aprobación escrita y a la firma del anexo "
        "de contrato correspondiente.",
    )
    ultimo.paragraph_format.space_before = Pt(10)
    _parrafo(doc, "Quedamos atentos a su respuesta.")
    _parrafo(doc, "Saluda atentamente,").paragraph_format.space_after = Pt(36)
    for rotulo in ("Firma", "Nombre y cargo", "Contratista"):
        linea = _parrafo(doc, f"{rotulo}: ", None)
        linea.paragraph_format.space_after = Pt(0)
        linea.paragraph_format.keep_with_next = rotulo != "Contratista"


def _fila_convenido(trabajo: Trabajo) -> tuple[str | None, ...]:
    return (
        _limpiar(trabajo.descripcion),
        _limpiar(trabajo.unidad) or None,
        _numero(trabajo.cantidad_extra),
        _pesos(trabajo.precio_unitario),
    )


# Formato


def _documento():
    doc = Document()
    # La plantilla de python-docx trae su nombre y una fecha antigua en los metadatos.
    propiedades = doc.core_properties._element
    for dato in list(propiedades):
        propiedades.remove(dato)
    doc.core_properties.title = "Carta al mandante"

    pagina = doc.sections[0]
    pagina.page_width, pagina.page_height = Cm(21.59), Cm(27.94)
    pagina.left_margin = pagina.right_margin = Cm(2.5)
    pagina.top_margin = pagina.bottom_margin = Cm(2)

    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(11)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.1
    idioma = OxmlElement("w:lang")
    idioma.set(qn("w:val"), "es-CL")
    normal.element.get_or_add_rPr().append(idioma)
    return doc


def _parrafo(doc, *partes: str | None, negrita: bool = False, estilo: str | None = None):
    """Una parte nula es un dato que no se sabe: queda resaltado."""
    parrafo = doc.add_paragraph(style=estilo)
    for parte in partes:
        _tramo(parrafo, parte, negrita)
    return parrafo


def _tramo(parrafo, texto: str | None, negrita: bool) -> None:
    tramo = parrafo.add_run(POR_COMPLETAR if texto is None else texto)
    tramo.bold = negrita or None
    if texto is None:
        tramo.font.highlight_color = WD_COLOR_INDEX.YELLOW


def _titulo(doc, texto: str) -> None:
    parrafo = _parrafo(doc, texto, negrita=True)
    parrafo.paragraph_format.space_before = Pt(10)
    parrafo.paragraph_format.space_after = Pt(3)
    parrafo.paragraph_format.keep_with_next = True


def _tabla(doc, filas, anchos: list[float], a_la_derecha: set[int], con_titulos: bool = False) -> None:
    tabla = doc.add_table(rows=0, cols=len(anchos), style="Table Grid")
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    tabla.autofit = False
    for columna, ancho in zip(tabla.columns, anchos):
        columna.width = Cm(ancho)
    for numero, valores in enumerate(filas):
        fila = tabla.add_row()
        propiedades = fila._tr.get_or_add_trPr()
        propiedades.append(OxmlElement("w:cantSplit"))
        titulo = con_titulos and numero == 0
        if titulo:
            propiedades.append(OxmlElement("w:tblHeader"))
        for columna, (celda, valor) in enumerate(zip(fila.cells, valores)):
            celda.width = Cm(anchos[columna])
            parrafo = celda.paragraphs[0]
            parrafo.paragraph_format.space_after = Pt(0)
            _tramo(parrafo, valor, titulo)
            if columna in a_la_derecha:
                parrafo.alignment = DERECHA


def _pesos(monto: int) -> str:
    return f"${_numero(monto)}"


def _numero(valor: int | float) -> str:
    texto = format(Decimal(str(valor)), ",f")
    if "." in texto:
        texto = texto.rstrip("0").rstrip(".")
    return texto.translate(str.maketrans(",.", ".,"))


def _limpiar(texto: str | None) -> str:
    return NO_IMPRIMIBLES.sub(" ", texto or "").strip()
