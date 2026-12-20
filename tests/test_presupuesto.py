import zipfile
from decimal import Decimal

import pytest

from openpyxl import Workbook

from ingest.excel_reader import leer_presupuesto


@pytest.fixture
def presupuesto(tmp_path):

    ruta = tmp_path / "presupuesto.xlsx"

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Presupuesto"

    hoja.append(["PRESUPUESTO SIMULADO"])
    hoja.append(["MANDANTE", "Mandante ficticio"])
    hoja.append(["PROYECTO", "Proyecto de prueba"])
    hoja.append(["DIRECCION", "Direccion ficticia"])

    hoja.append([
        "Item",
        "Partida",
        "Unidad",
        "Cantidad",
        "Precio unitario neto",
        "Total neto"
    ])

    hoja.append([
        "3",
        "OBRAS CIVILES"
    ])

    hoja.append([
        "3.1",
        "Hormigon",
        "m3",
        "1.250,5",
        "5.500",
        6877750
    ])

    hoja.append([
        "3.2",
        "Instalaciones provisorias",
        None,
        None,
        "INCLUIDO EN GASTOS GENERALES"
    ])

    hoja.append([
        None,
        "TOTAL NETO",
        None,
        None,
        None,
        8000000
    ])
    hoja.append([None, "Gastos Generales (10%)"])
    hoja.append([None, "Utilidades (20%)"])

    libro.save(ruta)
    libro.close()

    return ruta


def test_lee_partidas_validas(presupuesto):

    contrato = leer_presupuesto(presupuesto)

    assert len(contrato.partidas) == 1

    partida = contrato.partidas[0]

    assert partida.codigo == "3.1"
    assert partida.cantidad == 1250.5
    assert partida.precio_unitario == 5500
    assert partida.celda_origen == "Presupuesto!B7"


def test_total_neto_no_es_suma_partidas(presupuesto):

    contrato = leer_presupuesto(presupuesto)

    assert contrato.total_neto == 8000000


def test_encabezado_contrato(presupuesto):

    contrato = leer_presupuesto(presupuesto)

    assert contrato.mandante == "Mandante ficticio"
    assert contrato.proyecto == "Proyecto de prueba"
    assert contrato.direccion == "Direccion ficticia"


def test_encabezado_ausente(tmp_path):

    ruta = tmp_path / "sin_encabezado.xlsx"

    libro = Workbook()
    hoja = libro.active

    hoja.append([
        "Item",
        "Partida",
        "Unidad",
        "Cantidad",
        "Precio unitario neto",
        "Total neto"
    ])

    hoja.append([
        "1.1",
        "Pintura",
        "m2",
        10,
        5000,
        50000
    ])
    hoja.append([None, "Gastos Generales (10%)"])
    hoja.append([None, "Utilidades (20%)"])

    hoja.append([
        None,
        "TOTAL NETO",
        None,
        None,
        None,
        50000
    ])

    libro.save(ruta)
    libro.close()

    contrato = leer_presupuesto(ruta)

    assert contrato.mandante is None
    assert contrato.proyecto is None
    assert contrato.direccion is None


def test_rechaza_pdf(tmp_path):

    ruta = tmp_path / "contrato.pdf"
    ruta.write_bytes(b"PDF de prueba")

    with pytest.raises(ValueError) as error:
        leer_presupuesto(ruta)

    assert str(error.value) == (
        "El presupuesto del contrato debe estar en Excel (.xlsx). "
        "Si lo tienes en PDF, copia las partidas a una planilla"
    )


def test_columna_obligatoria_ausente(tmp_path):

    ruta = tmp_path / "incompleto.xlsx"

    libro = Workbook()
    hoja = libro.active

    hoja.append([
        "Item",
        "Partida",
        "Unidad",
        "Cantidad"
    ])

    libro.save(ruta)
    libro.close()

    with pytest.raises(ValueError, match="columnas"):
        leer_presupuesto(ruta)


def test_contrato_pintura_anterior():

    contrato = leer_presupuesto(
        "data/sample/contrato-pintura.xlsx"
    )

    assert len(contrato.partidas) == 4
    assert contrato.total_neto == 18001500


DEMO = "data/sample/presupuesto-centro-cultural.xlsx"


@pytest.fixture(scope="module")
def demo():

    return leer_presupuesto(DEMO)


@pytest.fixture
def crear(tmp_path):

    """Planilla con los titulos del presupuesto de la demo."""

    def _crear(*filas, titulos=None, total=1000, porcentajes=("10", "20")):

        ruta = tmp_path / "planilla.xlsx"

        libro = Workbook()
        hoja = libro.active

        hoja.append(titulos or [
            "Item", "DESCRIPCION", "Unid", "Cant", "P. unitario", "Total"
        ])

        for fila in filas:
            hoja.append(fila)

        hoja.append([None, "TOTAL COSTO DIRECTO", None, None, None, 700])
        hoja.append([None, "TOTAL NETO", None, None, None, total])
        hoja.append([None, "TOTAL", None, None, None, 1190])
        for etiqueta, porcentaje in zip(("Gastos Generales", "Utilidades"), porcentajes):
            if porcentaje is not None:
                hoja.append([None, f"{etiqueta} ({porcentaje}%)"])

        libro.save(ruta)
        libro.close()

        return ruta

    return _crear


BUENA = ["1.1", "Pintura", "m2", 10, 50, 500]


def test_demo_total_y_encabezado(demo):

    assert demo.total_neto == 1880613260
    assert (demo.gastos_generales_porcentaje, demo.utilidades_porcentaje) == (Decimal("10"), Decimal("20"))
    assert demo.mandante == "MUNICIPALIDAD DE QUEBRADA CLARA"
    assert demo.proyecto == (
        "Construcción Centro Cultural, comuna de Quebrada Clara"
    )
    assert demo.direccion == "Los Coigües 450, Quebrada Clara"


@pytest.mark.parametrize("codigo, unidad, cantidad, precio", [
    ("1.5.1", "m2", 786, 2800),
    ("2.1.2", "m3", 74, 165000),
    ("2.1.4", "kg", 1405, 2100),
    ("3.2.1", "m2", 63.5, 24000),
    ("3.11.1", "ml", 7, 140000),
    ("4.3.1", "m2", 142, 32000),
])
def test_demo_partidas_de_la_spec(demo, codigo, unidad, cantidad, precio):

    partida = next(p for p in demo.partidas if p.codigo == codigo)

    assert partida.unidad == unidad
    assert partida.cantidad == cantidad
    assert partida.precio_unitario == precio


def test_demo_partidas_completas(demo):

    """Costo directo, recargos y equipamiento reconstruyen el total neto.

    Si el lector omitiera una partida con precio, esto no cuadraria.
    """

    directo = sum(
        p.cantidad * p.precio_unitario
        for p in demo.partidas
        if p.codigo[0] in "1234"
    )
    equipamiento = sum(
        p.cantidad * p.precio_unitario
        for p in demo.partidas
        if p.codigo[0] in "56"
    )

    assert directo == pytest.approx(1419320200)
    assert directo * 1.3 + equipamiento == pytest.approx(demo.total_neto)


def test_demo_ignora_titulos_y_partidas_sin_precio_propio(demo):

    codigos = {p.codigo for p in demo.partidas}

    assert codigos.isdisjoint({
        "1", "1.1.1", "2.2", "2.7.3.3", "2.9.1", "2.9.3",
        "3.8.1", "3.9.2", "3.10.3", "3.15.1", "5.", "6."
    })
    assert all(c == c.strip() for c in codigos)


def test_celda_origen_de_la_demo(demo):

    partida = next(p for p in demo.partidas if p.codigo == "3.2.1")

    assert partida.celda_origen == "General!B112"


@pytest.mark.parametrize("fila", [
    ["2", "TITULO", " ", None, None, None],
    ["2", "Faena", "INCLUIDO EN GASTO GENERALES ", None, None, None],
    ["2", "Faena", "INCLUIDO EN GASTOS GENERALES", None, None, None],
    ["2", "Marco", "Unid", "Inc precio puerta", None, None],
    ["2", "Sello", "m3", None, "Inc precio Hormigon", None],
    ["2", "Ventana", "m2", None, "Inc item 3.6.1.1", None],
    ["2", "Tapa", "Unid", None, "Incluido precio WC", None],
    [" ", None, None, None, None, " "],
])
def test_ignora_filas_sin_precio_propio(crear, fila):

    contrato = leer_presupuesto(crear(BUENA, fila))

    assert [p.codigo for p in contrato.partidas] == ["1.1"]
    assert contrato.total_neto == 1000


@pytest.mark.parametrize("fila", [
    ["2", "Pintura", "m2", None, 5000, None],
    ["2", "Pintura", "m2", " ", 5000, None],
    ["2", "Pintura", "m2", 10, None, None],
    ["2", "Pintura", "m2", None, None, None],
    ["2", "Pintura", " ", 10, 5000, 50000],
    ["2", "Pintura", "m2", "por definir", 5000, None],
    ["2", "Pintura", "m2", 10, "por definir", None],
    ["2", "Pintura", "m2", 10, 5000.5, None],
    ["2", "Pintura", "m2", "Inc precio puerta", 5000, None],
    ["2", "Pintura", "m2", "Inc precio puerta", "5.000", None],
    [None, "Pintura", "m2", 10, 5000, 50000],
])
def test_dato_faltante_indica_la_fila(crear, fila):

    with pytest.raises(ValueError, match="fila 3"):
        leer_presupuesto(crear(BUENA, fila))


def test_columna_ausente_se_nombra(crear):

    ruta = crear(titulos=["Item", "DESCRIPCION", "Unid", "Cant", "Total"])

    with pytest.raises(ValueError, match="columnas.*precio unitario"):
        leer_presupuesto(ruta)


def test_total_neto_tolera_ruido_decimal(crear):

    contrato = leer_presupuesto(crear(BUENA, total=14515799.999999998))

    assert contrato.total_neto == 14515800


def test_lee_porcentajes_decimales_con_coma(crear):
    contrato = leer_presupuesto(crear(BUENA, porcentajes=("12,5", "7,25")))

    assert (contrato.gastos_generales_porcentaje, contrato.utilidades_porcentaje) == (
        Decimal("12.5"),
        Decimal("7.25"),
    )


@pytest.mark.parametrize(
    "porcentajes, faltante",
    [
        ((None, "20"), "gastos generales"),
        (("10", None), "utilidades"),
        ((None, None), "gastos generales y utilidades"),
    ],
)
def test_porcentaje_no_declarado_indica_cual_falta(crear, porcentajes, faltante):
    with pytest.raises(ValueError) as error:
        leer_presupuesto(crear(BUENA, porcentajes=porcentajes))

    assert f"Falta declarar el porcentaje de {faltante}" in str(error.value)


@pytest.mark.parametrize("caso", ["texto", "vacio", "truncado", "zip"])
def test_archivo_que_no_es_excel(tmp_path, caso):

    ruta = tmp_path / "presupuesto.xlsx"

    if caso == "zip":
        with zipfile.ZipFile(ruta, "w") as z:
            z.writestr("hola.txt", "hola")
    else:
        with open(DEMO, "rb") as archivo:
            original = archivo.read()

        ruta.write_bytes({
            "texto": b"esto no es una planilla",
            "vacio": b"",
            "truncado": original[:len(original) // 2],
        }[caso])

    with pytest.raises(ValueError, match="dañado o no es un Excel"):
        leer_presupuesto(ruta)
