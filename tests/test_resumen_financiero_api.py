from unittest.mock import patch

from app.demo import crear_contrato_demo
from app.adaptador_demo import crear_registros_demo
from app.rutas import consultar_analisis
from domain.reglas import aplicar_cambio, Cambio


def consultar_demo(aprobados):
    contrato = crear_contrato_demo()
    registros = crear_registros_demo()

    registros = [
        aplicar_cambio(
            r,
            Cambio(decision="aprobada"),
            contrato.partidas
        )
        if r.extraido.id in aprobados else r
        for r in registros
    ]

    datos = {
        "id": "test-financiero",
        "estado": "listo",
        "error": None,
        "contrato": contrato.model_dump(mode="json"),
        "registros": [
            r.model_dump(mode="json")
            for r in registros
        ]
    }

    with patch("app.rutas.cargar", return_value=datos):
        return consultar_analisis("test-financiero")


def test_resumen_con_trabajos_aprobados():
    respuesta = consultar_demo({"T1", "T4", "T7", "T9"})

    assert respuesta.estado == "listo"
    assert respuesta.total_contrato == 1880613260
    assert respuesta.costo_directo == 2035600
    assert respuesta.gastos_generales == 203560
    assert respuesta.utilidades == 407120
    assert respuesta.total_adicionales == 2646280
    assert respuesta.iva == 502793
    assert respuesta.total == 3149073
    assert respuesta.porcentaje == 0.14
    assert len(respuesta.trabajos) == 10


def test_resumen_sin_trabajos_aprobados():
    respuesta = consultar_demo(set())

    assert respuesta.estado == "listo"
    assert respuesta.total_contrato == 1880613260
    assert respuesta.costo_directo == 0
    assert respuesta.gastos_generales == 0
    assert respuesta.utilidades == 0
    assert respuesta.total_adicionales == 0
    assert respuesta.iva == 0
    assert respuesta.total == 0
    assert respuesta.porcentaje == 0.0
    assert len(respuesta.trabajos) == 10
