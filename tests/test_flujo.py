"""Flujo completo por HTTP con los documentos de ejemplo y un modelo falso."""

from pathlib import Path

import pytest
from openpyxl import Workbook
from fastapi.testclient import TestClient

from agent.extractor import ResultadoExtraccion
from agent.provider import ErrorProveedor
from app import analizar, persistencia, rutas
from app.main import app
from domain.modelos import Cita, TrabajoExtraido

MUESTRA = Path("data/sample")
CONTRATO = MUESTRA / "presupuesto-centro-cultural.xlsx"
PETICION = MUESTRA / "peticion-escenario.pdf"
ESPECIFICACIONES = MUESTRA / "especificaciones-centro-cultural.pdf"

PINTURA = TrabajoExtraido(
    id="t1",
    descripcion="Pintura antideslizante",
    capitulo="Terminaciones",
    partida="3.2.1",
    cantidad=19,
    unidad="m2",
    tipo_cantidad="adicional",
    motivo="Las especificaciones piden granos de cuarzo.",
    citas=[
        Cita(documento="peticion", fragmento="Pintura antideslizante en las gradas"),
        Cita(documento="especificaciones", fragmento="granos de cuarzo", pagina=1),
    ],
)


class Modelo:
    def __init__(self, respuesta=None):
        self.respuesta = respuesta or ResultadoExtraccion(trabajos=[PINTURA])
        self.prompts = []

    def generar(self, prompt, esquema):
        self.prompts.append(prompt)
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta.model_copy(deep=True)


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    """Función que analiza con un modelo falso y devuelve el análisis."""
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    carpetas = []

    def carpeta_temporal(**_):
        carpetas.append(tmp_path / f"carga-{len(carpetas)}")
        carpetas[-1].mkdir()
        return str(carpetas[-1])

    monkeypatch.setattr(rutas, "mkdtemp", carpeta_temporal)
    cliente = TestClient(app)

    def enviar(modelo, archivos, datos=None):
        monkeypatch.setattr(analizar, "crear_proveedor", lambda: modelo)
        cargados = {campo: (ruta.name, ruta.read_bytes()) for campo, ruta in archivos.items()}
        respuesta = cliente.post("/analisis", files=cargados, data=datos or {})
        assert respuesta.status_code == 202
        assert not any(c.exists() for c in carpetas)  # Los documentos no quedan guardados.
        return cliente.get(f"/analisis/{respuesta.json()['id']}").json()

    return enviar


def test_lee_los_documentos_y_calcula_con_el_precio_del_contrato(entorno):
    modelo = Modelo()
    archivos = {"contrato": CONTRATO, "peticion_archivo": PETICION, "especificaciones": ESPECIFICACIONES}
    cuerpo = entorno(modelo, archivos)
    assert (cuerpo["estado"], cuerpo["total_contrato"]) == ("listo", 1_880_613_260)
    [pintura] = cuerpo["trabajos"]
    assert (pintura["clase"], pintura["precio_unitario"], pintura["monto"]) == ("cantidad_extra", 24_000, 456_000)
    assert {c["documento"]: c["pagina"] for c in pintura["citas"]} == {
        "peticion": 1, "especificaciones": 3, "contrato": None,
    }  # fmt: skip
    assert len(modelo.prompts) == 1


def test_la_peticion_pegada_no_tiene_pagina(entorno):
    texto = (MUESTRA / "peticion-escenario.txt").read_text(encoding="utf-8")
    cuerpo = entorno(Modelo(), {"contrato": CONTRATO, "especificaciones": ESPECIFICACIONES}, {"peticion": texto})
    citas = {c["documento"]: c["pagina"] for c in cuerpo["trabajos"][0]["citas"]}
    assert citas["peticion"] is None


def test_el_error_del_modelo_se_muestra_y_se_puede_reintentar(entorno):
    archivos = {"contrato": CONTRATO, "peticion_archivo": PETICION}
    cuerpo = entorno(Modelo(ErrorProveedor("Se agotó la cuota.")), archivos)
    assert (cuerpo["estado"], cuerpo["error"], cuerpo["trabajos"]) == ("error", "Se agotó la cuota.", [])
    assert entorno(Modelo(), archivos)["estado"] == "listo"


def test_un_error_inesperado_no_muestra_detalles(entorno):
    cuerpo = entorno(Modelo(RuntimeError("detalle interno")), {"contrato": CONTRATO, "peticion_archivo": PETICION})
    assert cuerpo["estado"] == "error"
    assert "detalle interno" not in cuerpo["error"]


@pytest.mark.parametrize(
    "campo, texto", [("contrato", "Excel"), ("peticion_archivo", "La solicitud"), ("especificaciones", "Las espec")]
)
def test_un_documento_danado_dice_cual_es(entorno, tmp_path, campo, texto):
    archivos = {"contrato": CONTRATO, "peticion_archivo": PETICION, "especificaciones": ESPECIFICACIONES}
    danado = tmp_path / ("x" + archivos[campo].suffix)
    danado.write_bytes(b"no es un documento")
    modelo = Modelo()
    cuerpo = entorno(modelo, archivos | {campo: danado})
    assert cuerpo["estado"] == "error"
    assert texto in cuerpo["error"]
    assert modelo.prompts == []


def test_un_porcentaje_ausente_detiene_el_analisis_con_el_nombre(entorno, tmp_path):
    ruta = tmp_path / "contrato.xlsx"
    libro = Workbook()
    hoja = libro.active
    hoja.append(["Item", "Partida", "Unidad", "Cantidad", "Precio unitario", "Total"])
    hoja.append(["1.1", "Pintura", "m2", 10, 5000, 50000])
    hoja.append([None, "TOTAL NETO", None, None, None, 50000])
    hoja.append([None, "Gastos Generales (10%)"])
    libro.save(ruta)
    libro.close()

    modelo = Modelo()
    cuerpo = entorno(modelo, {"contrato": ruta, "peticion_archivo": PETICION})

    assert cuerpo["estado"] == "error"
    assert "Falta declarar el porcentaje de utilidades" in cuerpo["error"]
    assert modelo.prompts == []
