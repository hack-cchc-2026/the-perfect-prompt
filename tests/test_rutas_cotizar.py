"""Cotizar un trabajo a pedido, con el mismo cotizador del análisis."""

import pytest
from fastapi.testclient import TestClient

from app import persistencia, rutas_trabajos
from app.main import app
from domain.reglas import Registro
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo


@pytest.fixture(autouse=True)
def analisis(tmp_path, monkeypatch):
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    persistencia.guardar({
        "id": "a1",
        "estado": "listo",
        "error": None,
        "contrato": crear_contrato_demo().model_dump(mode="json"),
        "registros": [Registro(extraido=t).model_dump(mode="json") for t in crear_trabajos_demo()],
    })


@pytest.fixture
def cliente():
    return TestClient(app)


REFERENCIA = {"estado": "requiere_validacion", "seleccionada": None, "alternativas": []}


def test_cotizar_guarda_las_referencias_y_las_devuelve(cliente, monkeypatch):
    pedidas = []
    monkeypatch.setattr(
        rutas_trabajos, "cotizar_trabajo_unico",
        lambda registro, partidas, consulta: pedidas.append((registro.extraido.id, consulta)) or REFERENCIA,
    )

    respuesta = cliente.post("/analisis/a1/trabajos/T1/cotizar", json={"consulta": "deck wpc"})

    assert respuesta.status_code == 200
    assert pedidas == [("T1", "deck wpc")]
    assert respuesta.json()["cotizaciones"]["T1"] == REFERENCIA
    assert cliente.get("/analisis/a1").json()["cotizaciones"]["T1"] == REFERENCIA


def test_cotizar_un_trabajo_inexistente(cliente):
    assert cliente.post("/analisis/a1/trabajos/X9/cotizar", json={}).status_code == 404


def test_si_falla_la_busqueda_explica_y_no_guarda(cliente, monkeypatch):
    def falla(*_):
        raise RuntimeError("tavily caído")

    monkeypatch.setattr(rutas_trabajos, "cotizar_trabajo_unico", falla)

    respuesta = cliente.post("/analisis/a1/trabajos/T1/cotizar", json={})

    assert respuesta.status_code == 502
    assert "No se pudo buscar" in respuesta.json()["detail"]
    assert "T1" not in cliente.get("/analisis/a1").json().get("cotizaciones", {})
