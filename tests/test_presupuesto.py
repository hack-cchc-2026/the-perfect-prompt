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
