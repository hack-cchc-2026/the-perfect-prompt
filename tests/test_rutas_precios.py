import pytest
from fastapi.testclient import TestClient

from agent.tavily import ErrorTavily, TavilyNoConfigurado
from app import rutas_precios
from app.main import app


@pytest.fixture
def cliente():
    return TestClient(app)


def resultado():
    return {
        "titulo": "Cemento gris 25 kg",
        "url": "https://tienda.cl/cemento",
        "fragmento": "Precio: CLP $6.990 por saco.",
        "precio_mencionado": "CLP $6.990",
        "monto_detectado": 6990,
        "moneda_detectada": "CLP",
    }


def test_buscar_precios_valida_y_devuelve_fuentes(cliente, monkeypatch):
    consultas = []
    monkeypatch.setattr(rutas_precios, "buscar_productos", lambda consulta: consultas.append(consulta) or [resultado()])

    respuesta = cliente.post("/precios/buscar", json={"query": "  cemento gris 25 kg  "})

    assert respuesta.status_code == 200
    assert consultas == ["cemento gris 25 kg"]
    assert respuesta.json() == {"resultados": [resultado()]}


def test_buscar_precios_sin_clave_devuelve_error_claro(cliente, monkeypatch):
    def sin_clave(_):
        raise TavilyNoConfigurado("Falta TAVILY_API_KEY en .env.")

    monkeypatch.setattr(rutas_precios, "buscar_productos", sin_clave)

    respuesta = cliente.post("/precios/buscar", json={"query": "cemento"})

    assert respuesta.status_code == 503
    assert respuesta.json() == {"detail": "Falta TAVILY_API_KEY en .env."}


def test_buscar_precios_propaga_errores_controlados(cliente, monkeypatch):
    def fallo(_):
        raise ErrorTavily("Tavily no está disponible en este momento.")

    monkeypatch.setattr(rutas_precios, "buscar_productos", fallo)

    respuesta = cliente.post("/precios/buscar", json={"query": "cemento"})

    assert respuesta.status_code == 502
    assert respuesta.json() == {"detail": "Tavily no está disponible en este momento."}


def test_buscar_precios_rechaza_consultas_vacias(cliente):
    respuesta = cliente.post("/precios/buscar", json={"query": "   "})

    assert respuesta.status_code == 422
    assert "búsqueda" in respuesta.json()["detail"]
