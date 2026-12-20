"""Obras guardadas: sus documentos se cargan una vez y sirven para varias solicitudes."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agent.bases import ResultadoBases
from agent.extractor import ResultadoExtraccion
from app import analizar, persistencia
from app.main import app
from domain.modelos import TrabajoExtraido

MUESTRA = Path("data/sample")
CONTRATO = MUESTRA / "presupuesto-centro-cultural.xlsx"
ESPECIFICACIONES = MUESTRA / "especificaciones-centro-cultural.pdf"
BASES = MUESTRA / "bases-centro-cultural.pdf"
COMPLETA = {"contrato": CONTRATO, "especificaciones": ESPECIFICACIONES, "bases": BASES}

TRABAJO = TrabajoExtraido(id="t1", descripcion="Deck", cantidad=26, unidad="m2", motivo="No está en el contrato.")


class Modelo:
    def __init__(self):
        self.prompts = []

    def generar(self, prompt, esquema):
        self.prompts.append(prompt)
        return ResultadoBases(reglas=[]) if esquema is ResultadoBases else ResultadoExtraccion(trabajos=[TRABAJO])


@pytest.fixture
def modelo(monkeypatch):
    falso = Modelo()
    monkeypatch.setattr(analizar, "crear_proveedor", lambda: falso)
    return falso


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    return TestClient(app)


def cargar(rutas):
    return {campo: (ruta.name, ruta.read_bytes()) for campo, ruta in rutas.items()}


def crear(cliente, rutas=COMPLETA):
    respuesta = cliente.post("/obras", files=cargar(rutas))
    assert respuesta.status_code == 201
    return respuesta.json()


def test_la_obra_toma_el_nombre_del_presupuesto_y_queda_en_la_lista(cliente):
    obra = crear(cliente)
    assert obra["nombre"] == "Construcción Centro Cultural, comuna de Quebrada Clara"
    assert obra["documentos"] == [
        {"tipo": "contrato", "nombre": CONTRATO.name},
        {"tipo": "especificaciones", "nombre": ESPECIFICACIONES.name},
        {"tipo": "bases", "nombre": BASES.name},
    ]
    assert cliente.get("/obras").json() == [obra]


def test_sin_nombre_en_el_presupuesto_usa_el_del_archivo(cliente):
    obra = crear(cliente, {"contrato": MUESTRA / "contrato-pintura.xlsx"})
    assert obra["nombre"] == "contrato-pintura"
    assert [d["tipo"] for d in obra["documentos"]] == ["contrato"]


def test_la_lista_parte_por_la_ultima_obra(cliente):
    primera, segunda = crear(cliente), crear(cliente, {"contrato": CONTRATO})
    assert [o["id"] for o in cliente.get("/obras").json()] == [segunda["id"], primera["id"]]


def test_cargar_la_misma_obra_no_la_repite(cliente):
    obra = crear(cliente)
    assert crear(cliente) == obra
    assert cliente.get("/obras").json() == [obra]


def test_con_otros_documentos_es_otra_obra(cliente):
    """El mismo presupuesto con las bases agregadas después no reemplaza a la obra guardada."""
    crear(cliente, {"contrato": CONTRATO})
    crear(cliente)
    assert len(cliente.get("/obras").json()) == 2


def test_dos_solicitudes_usan_los_mismos_documentos(cliente, modelo):
    """El prompt es el mismo que con los archivos cargados: así el respaldo grabado también sirve."""
    cliente.post("/analisis", files=cargar(COMPLETA), data={"peticion": "Escenario exterior"})
    esperados = list(modelo.prompts)
    obra = crear(cliente)
    for _ in range(2):
        modelo.prompts.clear()
        creado = cliente.post("/analisis", data={"peticion": "Escenario exterior", "obra_id": obra["id"]})
        assert creado.status_code == 202
        analisis = cliente.get(f"/analisis/{creado.json()['id']}").json()
        assert analisis["error"] is None
        assert (analisis["estado"], analisis["total_contrato"]) == ("listo", 1_880_613_260)
        assert modelo.prompts == esperados


def test_analizar_con_una_obra_inexistente(cliente):
    respuesta = cliente.post("/analisis", data={"peticion": "x", "obra_id": "no-existe"})
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "La obra no existe. Vuelve a cargar sus documentos."}


def test_una_obra_guardada_no_se_mezcla_con_otros_documentos(cliente):
    obra = crear(cliente)
    respuesta = cliente.post("/analisis", files=cargar({"bases": BASES}), data={"peticion": "x", "obra_id": obra["id"]})
    assert respuesta.status_code == 400
    assert "solo se carga la solicitud" in respuesta.json()["detail"]


@pytest.mark.parametrize(
    "archivos, texto",
    [
        ({"contrato": ("contrato.pdf", b"x")}, "Excel (.xlsx)"),
        ({"contrato": ("contrato.xlsx", b"x")}, "Excel"),
        ({"contrato": CONTRATO, "bases": ("bases.docx", b"x")}, "PDF"),
        ({"contrato": CONTRATO, "bases": ("bases.pdf", b"x")}, "Las bases: No se pudo leer el PDF"),
    ],
    ids=["contrato en PDF", "Excel dañado", "bases en Word", "bases dañadas"],
)
def test_una_obra_que_no_se_puede_leer_no_se_guarda(cliente, archivos, texto):
    archivos = {c: (a.name, a.read_bytes()) if isinstance(a, Path) else a for c, a in archivos.items()}
    respuesta = cliente.post("/obras", files=archivos)
    assert respuesta.status_code == 400
    assert texto in respuesta.json()["detail"]
    assert cliente.get("/obras").json() == []


def test_sin_contrato_no_hay_obra(cliente):
    respuesta = cliente.post("/obras", files=cargar({"bases": BASES}))
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "Falta el presupuesto del contrato en Excel (.xlsx)."}


def reemplazar(cliente, obra_id, tipo, ruta=None, nombre=None, contenido=None):
    archivo = (nombre or ruta.name, contenido if contenido is not None else ruta.read_bytes())
    return cliente.put(f"/obras/{obra_id}/documentos/{tipo}", files={"archivo": archivo})


def test_reemplazar_un_documento_cambia_su_nombre_y_su_contenido(cliente):
    obra = crear(cliente)
    otro = MUESTRA / "contrato-pintura.xlsx"
    respuesta = reemplazar(cliente, obra["id"], "contrato", otro)
    assert respuesta.status_code == 200
    nuevo = respuesta.json()
    assert [d for d in nuevo["documentos"] if d["tipo"] == "contrato"] == [{"tipo": "contrato", "nombre": otro.name}]
    assert [d["tipo"] for d in nuevo["documentos"]] == ["contrato", "especificaciones", "bases"]
    assert nuevo["nombre"] == obra["nombre"]
    assert persistencia.cargar_documentos(obra["id"])["contrato"] == otro.read_bytes()
    assert cliente.get("/obras").json() == [nuevo]


def test_un_documento_ilegible_deja_el_original_intacto(cliente):
    obra = crear(cliente)
    respuesta = reemplazar(cliente, obra["id"], "bases", nombre="bases.pdf", contenido=b"x")
    assert respuesta.status_code == 400
    assert "Las bases: No se pudo leer el PDF" in respuesta.json()["detail"]
    assert cliente.get("/obras").json() == [obra]
    assert persistencia.cargar_documentos(obra["id"])["bases"] == BASES.read_bytes()


def test_un_documento_con_otra_extension_se_rechaza(cliente):
    obra = crear(cliente)
    assert reemplazar(cliente, obra["id"], "contrato", nombre="contrato.pdf", contenido=b"x").status_code == 400
    assert reemplazar(cliente, obra["id"], "bases", nombre="bases.docx", contenido=b"x").status_code == 400
    assert cliente.get("/obras").json() == [obra]


def test_un_documento_que_faltaba_se_puede_cargar(cliente):
    obra = crear(cliente, {"contrato": CONTRATO})
    respuesta = reemplazar(cliente, obra["id"], "bases", BASES)
    assert respuesta.status_code == 200
    assert [d["tipo"] for d in respuesta.json()["documentos"]] == ["contrato", "bases"]
    assert persistencia.cargar_documentos(obra["id"])["bases"] == BASES.read_bytes()


@pytest.mark.parametrize("obra_id, tipo", [("existente", "planos"), ("no-existe", "contrato")], ids=["tipo inválido", "obra inexistente"])
def test_tipo_invalido_u_obra_inexistente_es_404(cliente, obra_id, tipo):
    obra = crear(cliente)
    obra_id = obra["id"] if obra_id == "existente" else obra_id
    assert reemplazar(cliente, obra_id, tipo, CONTRATO if tipo == "contrato" else BASES).status_code == 404
    assert cliente.get("/obras").json() == [obra]
