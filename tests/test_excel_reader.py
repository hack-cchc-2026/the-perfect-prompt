import pytest

from ingest.excel_reader import (
    leer_contrato,
    numero_chileno
)


def test_cantidad_partidas():
    partidas = leer_contrato(
        "data/sample/contrato-pintura.xlsx"
    )

    assert len(partidas) == 4


def test_esmalte_sintetico():
    partidas = leer_contrato(
        "data/sample/contrato-pintura.xlsx"
    )

    partida = next(
        p for p in partidas
        if p.codigo == "3.12.2.4"
    )

    assert partida.cantidad == 120
    assert partida.precio_unitario == 5500
    assert partida.celda_origen == "Contrato!B12"


def test_numero_chileno():
    assert numero_chileno("1.250,5") == 1250.5
    assert numero_chileno("5.500") == 5500
    assert numero_chileno(120) == 120


def test_numero_invalido():
    with pytest.raises(ValueError):
        numero_chileno("sin cantidad")


def test_total_contrato():
    partidas = leer_contrato(
        "data/sample/contrato-pintura.xlsx"
    )

    total = sum(
        p.cantidad * p.precio_unitario
        for p in partidas
    )

    assert total == 18001500
