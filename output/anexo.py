"""Anexo de contrato en Excel. Función pura: sin red y sin guardado.

Los montos van como fórmulas con el mismo redondeo de `domain.reglas`, así la persona
puede editar una cantidad y todo se recalcula. openpyxl no calcula: Excel lo hace al abrir.
"""

import re
from collections.abc import Iterable
from decimal import Decimal
from io import BytesIO
from math import ceil

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from domain.modelos import ContratoLeido
from domain.reglas import GARANTIA, IVA, TOPE_AUMENTO, Registro, Trabajo, calcular

POR_COMPLETAR = "Por completar"
SIN_CAPITULO = "Sin capítulo"

PESOS = '"$"#,##0'
DIAS = "#,##0"
AMARILLO = PatternFill("solid", fgColor="FFFFF2CC")
GRIS = PatternFill("solid", fgColor="FFBFBFBF")
GRIS_CLARO = PatternFill("solid", fgColor="FFD8D8D8")
NEGRITA = Font(name="Calibri", size=11, bold=True)
NORMAL = Font(name="Calibri", size=11)
LINEA = Side(style="thin", color="FFA5A5A5")
BORDE = Border(left=LINEA, right=LINEA, top=LINEA, bottom=LINEA)

# Lo que el XML de Excel no admite, además de los saltos de línea.
NO_IMPRIMIBLES = re.compile("[\x00-\x20\x7f-\x9f\ud800-\udfff\ufffe\uffff]+")

GESTIONES = [
    ("Informe técnico del ITO y de la Secretaría de Planificación.", "30"),
    (
        "Aprobación del mandante por acto administrativo, con acuerdo del Concejo cuando corresponda, "
        "antes de que venza el plazo de la obra.",
        "29 a",
    ),
    ("Aviso por escrito al Ministerio.", "29 e"),
    (
        "Garantía complementaria dentro de 10 días hábiles desde la total tramitación del acto que aprueba.",
        "15.2",
    ),
    ("Aumentos anteriores: revisar si los hay, porque cuentan para el tope{tope}.", "29 y 30"),
]
ADVERTENCIAS = [
    "El control del tope{tope} supone que no hay aumentos anteriores del contrato.",
    "El sistema no comprueba que el cambio no modifique el diseño original: revísalo antes de enviar el presupuesto.",
    "Este documento no reemplaza el informe técnico del ITO ni la aprobación del mandante, "
    "y por sí solo no habilita el cobro.",
]


class SinTrabajosAprobados(ValueError):
    """El mensaje se muestra a la persona."""


def generar_anexo(
    contrato: ContratoLeido,
    registros: Iterable[Registro],
    tope: Decimal | int | None = TOPE_AUMENTO,
    garantia: Decimal | int | None = GARANTIA,
) -> bytes:
    """Devuelve el .xlsx con los trabajos aprobados y con precio.

    Un `tope` o una `garantia` nulos no se encontraron en las bases y quedan por completar.
    """
    trabajos = [calcular(r, contrato.partidas) for r in registros if r.decision == "aprobada"]
    trabajos = [t for t in trabajos if t.monto]
    if not trabajos:
        raise SinTrabajosAprobados(
            "No hay trabajos aprobados con precio. Aprueba al menos un trabajo, con su cantidad y su precio, "
            "para descargar el presupuesto."
        )

    libro = Workbook()
    neto, total = _hoja_general(libro.active, contrato, trabajos)
    _hoja_control(libro.create_sheet("Control Bases"), contrato, neto, total, tope, garantia)
    libro.calculation.fullCalcOnLoad = True
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()


def _hoja_general(hoja, contrato: ContratoLeido, trabajos: list[Trabajo]) -> tuple[str, str]:
    """Devuelve las celdas del total neto y del total con IVA."""
    hoja.title = "General"
    _anchos(hoja, {"A": 24, "B": 58, "C": 9, "D": 11, "E": 15, "F": 19})
    _texto(hoja, "A1", "PRESUPUESTO – OBRA EXTRAORDINARIA", NEGRITA)
    hoja.merge_cells("A1:F1")
    hoja["A1"].alignment = Alignment(horizontal="center", vertical="center")
    hoja.row_dimensions[1].height = 24

    encabezado = {
        "MANDANTE": contrato.mandante,
        "PROYECTO": contrato.proyecto,
        "DIRECCIÓN": contrato.direccion,
        "OBRA EXTRAORDINARIA": None,
        "PRESUPUESTO N°": None,
        "FECHA": None,
    }
    for fila, (rotulo, valor) in enumerate(encabezado.items(), start=2):
        _texto(hoja, f"A{fila}", rotulo, NEGRITA)
        _texto(hoja, f"B{fila}", valor)
        if hoja[f"B{fila}"].value is None:
            _texto(hoja, f"B{fila}", POR_COMPLETAR)
            _marcar(hoja[f"B{fila}"])
        _combinar(hoja, fila, "B", "F", 110)
    hoja[f"B{fila}"].number_format = "dd-mm-yyyy"

    fila_titulos = fila = fila + 2
    for columna, titulo in zip("ABCDEF", ["Ítem", "Descripción", "Unid", "Cant", "P. unitario", "Total"]):
        _texto(hoja, f"{columna}{fila}", titulo, NEGRITA, GRIS)
        hoja[f"{columna}{fila}"].alignment = Alignment(horizontal="center", vertical="center")

    descripciones = {p.codigo: p.descripcion for p in contrato.partidas}
    for numero, (capitulo, del_capitulo) in enumerate(_por_capitulo(trabajos), start=1):
        fila += 1
        for columna in "ABCDEF":
            _texto(hoja, f"{columna}{fila}", None, NEGRITA, GRIS_CLARO)
        _texto(hoja, f"A{fila}", str(numero), NEGRITA, GRIS_CLARO)
        _texto(hoja, f"B{fila}", capitulo, NEGRITA, GRIS_CLARO)
        for orden, trabajo in enumerate(del_capitulo, start=1):
            fila += 1
            _texto(hoja, f"A{fila}", f"{numero}.{orden}")
            _texto(hoja, f"B{fila}", trabajo.descripcion)
            _texto(hoja, f"C{fila}", trabajo.unidad)
            hoja[f"C{fila}"].alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
            _valor(hoja, f"D{fila}", trabajo.cantidad_extra)
            _valor(hoja, f"E{fila}", trabajo.precio_unitario, PESOS)
            _valor(hoja, f"F{fila}", f"=ROUND(D{fila}*E{fila},0)", PESOS)
            if trabajo.partida is not None:
                nota = f"Precio del presupuesto del contrato, ítem {trabajo.partida}: {descripciones[trabajo.partida]}"
                hoja[f"E{fila}"].comment = Comment(_limpiar(nota)[:1000], "Presupuesto", width=320, height=90)

    # La fila en blanco entra en la suma: un trabajo agregado al final también cuenta.
    primera, fila = fila_titulos + 1, fila + 2
    directo, generales, utilidades, neto, iva, total = (f"F{fila + n}" for n in range(6))
    filas = [
        ("TOTAL COSTO DIRECTO", f"=SUM(F{primera}:F{fila - 1})"),
        (
            f"Gastos generales ({_formatear_porcentaje(contrato.gastos_generales_porcentaje)} %)",
            _porcentaje_de(directo, contrato.gastos_generales_porcentaje),
        ),
        (
            f"Utilidades ({_formatear_porcentaje(contrato.utilidades_porcentaje)} %)",
            _porcentaje_de(directo, contrato.utilidades_porcentaje),
        ),
        ("TOTAL NETO", f"=SUM({directo}:{utilidades})"),
        (f"IVA ({IVA} %)", _porcentaje_de(neto, IVA)),
        ("TOTAL", f"={neto}+{iva}"),
    ]
    for rotulo, formula in filas:
        fondo = GRIS if rotulo in ("TOTAL NETO", "TOTAL") else None
        for columna in "BCDE":
            _texto(hoja, f"{columna}{fila}", None, NEGRITA, fondo)
        _texto(hoja, f"B{fila}", rotulo, NEGRITA, fondo)
        hoja.merge_cells(f"B{fila}:E{fila}")
        _valor(hoja, f"F{fila}", formula, PESOS, NEGRITA, fondo)
        fila += 1

    for leyenda in (
        "Un precio con nota es el precio unitario del presupuesto del contrato; la nota indica su ítem. "
        "Un precio sin nota es un precio convenido, que debe aceptar el mandante.",
        "Las celdas amarillas están por completar.",
    ):
        fila += 1
        _texto(hoja, f"A{fila}", leyenda, borde=False)
        _combinar(hoja, fila, "A", "F", 130)

    _impresion(hoja, f"A1:F{fila}")
    hoja.print_title_rows = f"{fila_titulos}:{fila_titulos}"
    hoja.freeze_panes = f"A{fila_titulos + 1}"
    # Las notas también salen en el papel o PDF, en una página al final.
    hoja.page_setup.cellComments = "atEnd"
    return neto, total


def _hoja_control(
    hoja,
    contrato: ContratoLeido,
    neto: str,
    total: str,
    tope: Decimal | int | None,
    garantia: Decimal | int | None,
) -> None:
    de_tope = "" if tope is None else f" de {_formatear_porcentaje(Decimal(tope))} %"
    de_garantia = "porcentaje no encontrado en las bases" if garantia is None else (
        f"{_formatear_porcentaje(Decimal(garantia))} % del presupuesto con IVA"
    )
    _anchos(hoja, {"A": 78, "B": 24})
    _texto(hoja, "A1", "CONTROL DEL PRESUPUESTO SEGÚN LAS BASES (PUNTOS 15.2, 29 Y 30)", NEGRITA)
    hoja.merge_cells("A1:B1")
    hoja["A1"].alignment = Alignment(vertical="center")
    hoja.row_dimensions[1].height = 24

    conocido = contrato.total_neto or None
    filas = [
        ("Total neto del presupuesto", f"=General!{neto}", PESOS),
        ("Total del presupuesto con IVA", f"=General!{total}", PESOS),
        ("Total neto del presupuesto del contrato", conocido, PESOS),
        ("Porcentaje del presupuesto sobre el presupuesto del contrato (netos)", f'=IF(B5>0,B3/B5,"{POR_COMPLETAR}")', "0.00%"),
        (
            "Tope de aumento del contrato" if tope is not None else "Tope de aumento del contrato (no encontrado en las bases)",
            None if tope is None else float(Decimal(tope) / 100),
            "0%" if tope is None or Decimal(tope) % 1 == 0 else "0.00%",
        ),
        # La resta redondeada evita que un decimal binario deje fuera el límite exacto.
        (
            f"¿Dentro del tope{de_tope}? (supone que no hay aumentos anteriores)",
            f'=IF(COUNT(B7:B7)=1,IF(B5>0,IF(ROUND(B3-B5*B7,2)<=0,"Sí","No: supera el tope"),"{POR_COMPLETAR}"),"{POR_COMPLETAR}")',
            "General",
        ),
        (
            f"Complemento de la garantía de fiel cumplimiento ({de_garantia})",
            None if garantia is None else _porcentaje_de("B4", garantia),
            PESOS,
        ),
        ("Plazo del contrato (días corridos)", None, DIAS),
        ("Aumento de plazo solicitado en el presupuesto (días corridos; si no hay, escribe 0)", None, DIAS),
        ("Nuevo plazo (días corridos)", f'=IF(COUNT(B10:B11)=2,B10+B11,"{POR_COMPLETAR}")', DIAS),
    ]
    for fila, (rotulo, valor, formato) in enumerate(filas, start=3):
        _texto(hoja, f"A{fila}", rotulo)
        _valor(hoja, f"B{fila}", valor, formato)
        hoja[f"B{fila}"].alignment = Alignment(horizontal="right", vertical="top")
        if valor is None:
            _marcar(hoja[f"B{fila}"])
    dias = DataValidation(
        type="whole",
        operator="greaterThanOrEqual",
        formula1="0",
        allow_blank=True,
        showErrorMessage=True,
        errorTitle="Plazo",
        error="Escribe un número entero de días corridos. Si no hay aumento, escribe 0.",
    )
    dias.add("B10:B11")
    hoja.add_data_validation(dias)

    fila += 2
    _texto(hoja, f"A{fila}", "Falta gestionar", NEGRITA, GRIS)
    _texto(hoja, f"B{fila}", "Punto de las bases", NEGRITA, GRIS)
    for gestion, punto in GESTIONES:
        fila += 1
        _texto(hoja, f"A{fila}", gestion.format(tope=de_tope))
        _texto(hoja, f"B{fila}", punto)

    fila += 2
    _texto(hoja, f"A{fila}", "Advertencias", NEGRITA, borde=False)
    for advertencia in [*ADVERTENCIAS, "Las celdas amarillas están por completar."]:
        fila += 1
        _texto(hoja, f"A{fila}", advertencia.format(tope=de_tope), borde=False)
        _combinar(hoja, fila, "A", "B", 110)
    _impresion(hoja, f"A1:B{fila}")


def _por_capitulo(trabajos: list[Trabajo]) -> list[tuple[str, list[Trabajo]]]:
    """Agrupa aunque los trabajos no vengan seguidos, en el orden en que aparece cada capítulo."""
    grupos: dict[str, tuple[str, list[Trabajo]]] = {}
    for trabajo in trabajos:
        capitulo = _limpiar(trabajo.capitulo) or SIN_CAPITULO
        grupos.setdefault(capitulo.casefold(), (capitulo, []))[1].append(trabajo)
    return list(grupos.values())


def _porcentaje_de(celda: str, porcentaje: Decimal | int) -> str:
    # Multiplicar antes de dividir da el medio peso exacto, igual que en `domain.reglas`.
    return f"=ROUND({celda}*{porcentaje}/100,0)"


def _formatear_porcentaje(porcentaje: Decimal) -> str:
    return format(porcentaje.normalize(), "f").replace(".", ",")


def _limpiar(texto: str | None) -> str:
    return NO_IMPRIMIBLES.sub(" ", texto or "").strip()


def _texto(hoja, celda: str, texto: str | None, fuente: Font = NORMAL, fondo=None, borde=True) -> None:
    """Escribe siempre como texto: lo que empieza con "=" no llega a ser una fórmula."""
    c = hoja[celda]
    c.value = _limpiar(texto) or None
    if c.value is not None:
        c.data_type = "s"
        # Mantiene el texto aunque la persona entre a la celda y la confirme.
        c.quotePrefix = c.value[0] in "=+-@"
    _estilo(c, fuente, fondo, borde)
    c.alignment = Alignment(vertical="top", wrap_text=True)


def _valor(hoja, celda: str, valor, formato: str = "General", fuente: Font = NORMAL, fondo=None) -> None:
    c = hoja[celda]
    c.value = valor
    c.number_format = formato
    _estilo(c, fuente, fondo, borde=True)
    c.alignment = Alignment(vertical="top")


def _estilo(celda, fuente: Font, fondo, borde: bool) -> None:
    celda.font = fuente
    if fondo:
        celda.fill = fondo
    if borde:
        celda.border = BORDE


def _marcar(celda) -> None:
    celda.fill = AMARILLO


def _combinar(hoja, fila: int, desde: str, hasta: str, letras_por_linea: int) -> None:
    """Combina y fija el alto: Excel no lo ajusta solo en celdas combinadas."""
    largo = len(hoja[f"{desde}{fila}"].value or "")
    hoja.merge_cells(f"{desde}{fila}:{hasta}{fila}")
    hoja.row_dimensions[fila].height = min(15 * max(1, ceil(largo / letras_por_linea)), 400)


def _anchos(hoja, anchos: dict[str, int]) -> None:
    for columna, ancho in anchos.items():
        hoja.column_dimensions[columna].width = ancho


def _impresion(hoja, area: str) -> None:
    hoja.print_area = area
    hoja.page_setup.paperSize = hoja.PAPERSIZE_LETTER
    hoja.page_setup.orientation = "portrait"
    hoja.sheet_properties.pageSetUpPr.fitToPage = True
    hoja.page_setup.fitToWidth, hoja.page_setup.fitToHeight = 1, 0
    hoja.print_options.horizontalCentered = True
