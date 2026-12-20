"""Historial de solicitudes de una obra: cada análisis guarda a qué obra pertenece y cómo se llama."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agent.bases import ResultadoBases
from agent.extractor import ResultadoExtraccion
from app import analizar, persistencia
from app.main import app
from domain.modelos import TrabajoExtraido
from domain.recomendacion import DatosPlazo
from domain.reglas import Registro
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo

MUESTRA = Path("data/sample")
CONTRATO = MUESTRA / "presupuesto-centro-cultural.xlsx"
TRABAJO = TrabajoExtraido(id="t1", descripcion="Deck", cantidad=26, unidad="m2", motivo="No está en el contrato.")


class Modelo:
    def generar(self, prompt, esquema):
        return ResultadoBases(reglas=[]) if esquema is ResultadoBases else ResultadoExtraccion(trabajos=[TRABAJO])


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    monkeypatch.setattr(analizar, "crear_proveedor", Modelo)
    return TestClient(app)


def crear_obra(cliente) -> str:
    return cliente.post("/obras", files={"contrato": (CONTRATO.name, CONTRATO.read_bytes())}).json()["id"]


def guardar_listo(identificador: str, obra_id: str | None, titulo: str | None = "Cambios") -> None:
    persistencia.guardar({
        "id": identificador,
        "estado": "listo",
        "error": None,
        "obra_id": obra_id,
        "titulo": titulo,
        "contrato": crear_contrato_demo().model_dump(mode="json"),
        "registros": [Registro(extraido=t).model_dump(mode="json") for t in crear_trabajos_demo()],
        "plazo": DatosPlazo().model_dump(mode="json"),
    })


def test_una_obra_sin_solicitudes_devuelve_lista_vacia(cliente):
    assert cliente.get(f"/obras/{crear_obra(cliente)}/analisis").json() == []


def test_una_obra_inexistente_es_404(cliente):
    respuesta = cliente.get("/obras/no-existe/analisis")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La obra no existe."}


def test_lista_solo_las_solicitudes_de_esa_obra_la_ultima_primero(cliente):
    obra, otra = crear_obra(cliente), cliente.post(
        "/obras", files={"contrato": (CONTRATO.name, CONTRATO.read_bytes()), "bases": ("b.pdf", (MUESTRA / "bases-centro-cultural.pdf").read_bytes())}
    ).json()["id"]
    guardar_listo("a1", obra, "Primera")
    guardar_listo("a2", otra, "De otra obra")
    guardar_listo("a3", obra, "Segunda")
    resumen = cliente.get(f"/obras/{obra}/analisis").json()
    assert [(r["id"], r["titulo"]) for r in resumen] == [("a3", "Segunda"), ("a1", "Primera")]


def test_el_resumen_trae_lo_que_se_muestra_en_la_lista(cliente):
    obra = crear_obra(cliente)
    guardar_listo("a1", obra)
    (r,) = cliente.get(f"/obras/{obra}/analisis").json()
    assert r["estado"] == "listo"
    assert r["anexo_estado"] == "pendiente"
    assert r["trabajos"] == len(crear_trabajos_demo())
    assert r["total_adicionales"] == 0  # nada aprobado todavía
    assert r["recomendacion"] == "faltan_datos"
    assert r["creado_en"]


def test_un_analisis_con_error_aparece_sin_montos(cliente):
    obra = crear_obra(cliente)
    persistencia.guardar({"id": "e1", "estado": "error", "error": "No se pudo.", "obra_id": obra, "titulo": "Rota"})
    (r,) = cliente.get(f"/obras/{obra}/analisis").json()
    assert (r["estado"], r["anexo_estado"], r["total_adicionales"], r["recomendacion"]) == ("error", None, None, None)


def test_los_analisis_sin_obra_no_aparecen_ni_rompen_la_lista(cliente):
    obra = crear_obra(cliente)
    guardar_listo("viejo", None, None)
    assert cliente.get(f"/obras/{obra}/analisis").json() == []


def test_analizar_con_una_obra_guarda_su_id_y_un_titulo_que_sobrevive_al_proceso(cliente):
    obra = crear_obra(cliente)
    texto = "De: Marcela\nPara: Héctor\nAsunto: Cambios en pintura, Edificio Los Aromos\n\nHola"
    creado = cliente.post("/analisis", data={"peticion": texto, "obra_id": obra}).json()["id"]
    (r,) = cliente.get(f"/obras/{obra}/analisis").json()
    assert r["id"] == creado
    assert r["titulo"] == "Cambios en pintura, Edificio Los Aromos"
    assert r["estado"] == "listo"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Asunto: Cambios\n\nHola", "Cambios"),
        ("   \nNecesitamos agregar un escenario en el patio\notra línea", "Necesitamos agregar un escenario en el patio"),
        ("x" * 200, "x" * 79 + "…"),
    ],
)
def test_titulo_de_un_texto(texto, esperado):
    from app.rutas import titular

    assert titular(texto, None) == esperado


def test_titulo_de_un_pdf_es_su_nombre_sin_extension():
    from app.rutas import titular

    assert titular(None, "peticion-escenario.pdf") == "peticion-escenario"
