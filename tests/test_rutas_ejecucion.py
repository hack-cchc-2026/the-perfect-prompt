"""Marcar trabajos como propios o subcontratados, por HTTP."""

import pytest
from fastapi.testclient import TestClient

from app import persistencia
from app.main import app
from domain.reglas import Registro
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    """El análisis es anterior a la marca: sus registros no traen `subcontratado`."""
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    persistencia.guardar({
        "id": "a1",
        "estado": "listo",
        "error": None,
        "contrato": crear_contrato_demo().model_dump(mode="json"),
        "registros": [
            Registro(extraido=t).model_dump(mode="json", exclude={"subcontratado"}) for t in crear_trabajos_demo()
        ],
        "reglas_multa": {
            "dias_tramo_inicial": 5,
            "tasa_tramo_inicial_por_mil": 1,
            "tasa_desde_sexto_porcentaje": 1,
            "tope_porcentaje": 30,
        },
    })
    return TestClient(app)


def corregir(cliente, trabajo, **cambio) -> dict:
    respuesta = cliente.patch(f"/analisis/a1/trabajos/{trabajo}", json=cambio)
    assert respuesta.status_code == 200
    return respuesta.json()


def consultar(cliente) -> dict:
    return cliente.get("/analisis/a1").json()


def sin_marcas(cuerpo: dict) -> dict:
    trabajos = [{k: v for k, v in t.items() if k != "subcontratado"} for t in cuerpo["trabajos"]]
    return {k: v for k, v in cuerpo.items() if k != "ejecucion"} | {"trabajos": trabajos}


def test_un_analisis_antiguo_abre_con_todo_propio_y_sin_porcentajes(cliente):
    cuerpo = consultar(cliente)
    assert {t["subcontratado"] for t in cuerpo["trabajos"]} == {False}
    assert cuerpo["ejecucion"] is None


def test_la_marca_sigue_al_recargar_y_se_puede_deshacer(cliente):
    marcado = corregir(cliente, "T4", subcontratado=True)
    assert [t["id"] for t in marcado["trabajos"] if t["subcontratado"]] == ["T4"]
    assert consultar(cliente) == marcado
    corregir(cliente, "T4", subcontratado=False)
    assert not any(t["subcontratado"] for t in consultar(cliente)["trabajos"])


def test_la_marca_solo_cambia_el_reparto(cliente):
    """T1 vale 397.600 y T4, 798.000. Los demás se descartan para que haya recomendación."""
    for n in range(1, 11):
        corregir(cliente, f"T{n}", decision="aprobada" if n in (1, 4) else "descartada")
    cliente.patch("/analisis/a1/plazo", json={"dias_agregados": 0, "holgura": 0, "ampliacion": 0})
    antes = consultar(cliente)
    assert antes["recomendacion"]["estado"] == "conviene"
    assert antes["ejecucion"] == {"propio_porcentaje": 100, "subcontratado_porcentaje": 0, "aviso": None}

    despues = corregir(cliente, "T4", subcontratado=True)
    assert sin_marcas(despues) == sin_marcas(antes)
    ejecucion = despues["ejecucion"]
    assert (ejecucion["propio_porcentaje"], ejecucion["subcontratado_porcentaje"]) == (33.26, 66.74)
    assert "confirma su precio y plazo" in ejecucion["aviso"]
