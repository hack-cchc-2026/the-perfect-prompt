"""Seguimiento del anexo por HTTP. El historial no está en la API: se lee de la base."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import persistencia
from app.main import app
from domain.reglas import Registro
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo

PENDIENTE = {"estado": "pendiente", "documento_numero": None, "documento_fecha": None}
RECHAZADO = PENDIENTE | {"estado": "rechazado"}
APROBADO = {"estado": "aprobado", "documento_numero": "ORD-12", "documento_fecha": "2026-12-18"}


@pytest.fixture(autouse=True)
def ruta_base(tmp_path, monkeypatch):
    """Ningún test toca data/analisis.sqlite3."""
    ruta = tmp_path / "prueba.sqlite3"
    monkeypatch.setattr(persistencia, "RUTA_DB", ruta)
    return ruta


@pytest.fixture
def cliente():
    return TestClient(app)


@pytest.fixture(autouse=True)
def analisis_antiguo(ruta_base):
    """Guardado antes de existir el seguimiento: no trae `anexo` ni `historial`."""
    persistencia.guardar({
        "id": "a1",
        "estado": "listo",
        "error": None,
        "contrato": crear_contrato_demo().model_dump(mode="json"),
        "registros": [Registro(extraido=t).model_dump(mode="json") for t in crear_trabajos_demo()],
    })


def corregir(cliente, trabajo="T1", **cambio):
    return cliente.patch(f"/analisis/a1/trabajos/{trabajo}", json=cambio)


def marcar(cliente, datos, identificador="a1"):
    return cliente.patch(f"/analisis/{identificador}/anexo", json=datos)


def consultar(cliente) -> dict:
    return cliente.get("/analisis/a1").json()


def historial(ruta) -> list[tuple]:
    """Con un almacén nuevo sobre el mismo archivo, como tras un reinicio."""
    entradas = persistencia.AlmacenAnalisis(ruta).cargar("a1").get("historial", [])
    return [(e["trabajo_id"], e["campo"], e["valor_anterior"], e["valor_nuevo"]) for e in entradas]


def test_un_analisis_antiguo_abre_pendiente_y_se_puede_corregir(cliente):
    assert consultar(cliente)["anexo"] == PENDIENTE
    assert corregir(cliente, decision="aprobada").status_code == 200


@pytest.mark.parametrize("estado", ["procesando", "error"])
def test_sin_resultado_no_hay_anexo_ni_se_puede_marcar(cliente, estado):
    persistencia.guardar({"id": "a2", "estado": estado, "error": None, "contrato": None, "registros": []})
    assert cliente.get("/analisis/a2").json()["anexo"] is None
    respuesta = marcar(cliente, RECHAZADO, "a2")
    assert respuesta.status_code == 409
    assert "no está listo" in respuesta.json()["detail"]


def test_marcar_un_analisis_inexistente(cliente):
    respuesta = marcar(cliente, RECHAZADO, "no-existe")
    assert (respuesta.status_code, respuesta.json()) == (404, {"detail": "Análisis no encontrado."})


def test_aprobar_el_anexo_sobrevive_a_un_reinicio(cliente, ruta_base):
    corregir(cliente, decision="aprobada")
    respuesta = marcar(cliente, APROBADO)
    assert respuesta.status_code == 200
    assert respuesta.json()["anexo"] == APROBADO
    assert "historial" not in respuesta.json()
    assert consultar(cliente) == respuesta.json()
    assert persistencia.AlmacenAnalisis(ruta_base).cargar("a1")["anexo"] == APROBADO
    assert (None, "estado_anexo", "pendiente", "aprobado") in historial(ruta_base)


def test_aprobar_sin_lo_exigido_explica_y_no_guarda(cliente, ruta_base):
    sin_trabajos = marcar(cliente, APROBADO)
    corregir(cliente, decision="aprobada")
    antes = persistencia.cargar("a1")
    sin_documento = marcar(cliente, {"estado": "aprobado"})
    assert (sin_trabajos.status_code, sin_documento.status_code) == (400, 400)
    assert "al menos un trabajo" in sin_trabajos.json()["detail"]
    assert "el número y la fecha" in sin_documento.json()["detail"]
    assert persistencia.cargar("a1") == antes


def test_con_el_anexo_aprobado_hay_que_volver_a_pendiente_para_corregir(cliente, ruta_base):
    corregir(cliente, decision="aprobada")
    marcar(cliente, APROBADO)
    antes = persistencia.cargar("a1")
    respuesta = corregir(cliente, cantidad=5)
    assert respuesta.status_code == 409
    assert "vuelve el presupuesto a pendiente" in respuesta.json()["detail"]
    assert persistencia.cargar("a1") == antes

    assert marcar(cliente, {"estado": "pendiente"}).json()["anexo"] == PENDIENTE
    assert corregir(cliente, cantidad=5).status_code == 200


def test_corregir_un_anexo_rechazado_lo_deja_pendiente(cliente):
    assert marcar(cliente, {"estado": "rechazado"}).json()["anexo"] == RECHAZADO
    assert corregir(cliente, cantidad=5).json()["anexo"] == PENDIENTE


def test_el_historial_guarda_anterior_nuevo_y_fecha_tras_un_reinicio(cliente, ruta_base):
    corregir(cliente, decision="aprobada")
    corregir(cliente, cantidad=150)
    corregir(cliente, "T3", partida=None, precio_unitario=175_000)
    assert historial(ruta_base) == [
        ("T1", "decision", "pendiente", "aprobada"),
        ("T1", "cantidad", 142, 150),
        ("T1", "decision", "aprobada", "pendiente"),
        ("T3", "partida", "2.1.2", None),
        ("T3", "precio_unitario", 165_000, 175_000),
    ]
    for entrada in persistencia.cargar("a1")["historial"]:
        assert datetime.fromisoformat(entrada["fecha"]).utcoffset() == timedelta(0)


def test_un_cambio_rechazado_no_deja_entrada(cliente, ruta_base):
    assert corregir(cliente, "T2", cantidad=5, decision="aprobada").status_code == 400
    assert historial(ruta_base) == []


def test_correcciones_simultaneas_dejan_todas_sus_entradas(cliente, ruta_base):
    trabajos = ["T1", "T4", "T7", "T9"]
    with ThreadPoolExecutor(len(trabajos)) as hilos:
        list(hilos.map(lambda t: corregir(cliente, t, decision="aprobada"), trabajos))
    assert sorted(e[0] for e in historial(ruta_base)) == trabajos


@pytest.mark.parametrize(
    "datos, texto",
    [
        ({}, "El estado del presupuesto debe ser pendiente, aprobado o rechazado."),
        ({"estado": "enviado"}, "El estado del presupuesto debe ser pendiente, aprobado o rechazado."),
        (APROBADO | {"documento_numero": 12}, "El número del documento debe ser un texto."),
        (APROBADO | {"documento_fecha": "31-02-2026"}, "La fecha del documento no es válida."),
    ],
)
def test_datos_mal_formados_dan_un_texto(cliente, datos, texto):
    respuesta = marcar(cliente, datos)
    assert (respuesta.status_code, respuesta.json()) == (422, {"detail": texto})
