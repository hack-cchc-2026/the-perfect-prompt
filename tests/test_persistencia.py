import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.persistencia import AlmacenAnalisis


def datos_ejemplo():

    return {
        "id": "analisis-001",
        "estado": "listo",
        "error": None,
        "contrato": {
            "partidas": [],
            "total_neto": 1880613260,
            "mandante": None,
            "proyecto": "Centro cultural",
            "direccion": None
        },
        "registros": []
    }


def test_guardar_y_cargar(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    datos = datos_ejemplo()

    almacen.guardar(datos)

    assert almacen.cargar(
        "analisis-001"
    ) == datos


def test_persistencia_despues_de_reinicio(tmp_path):

    ruta = tmp_path / "prueba.sqlite3"

    almacen = AlmacenAnalisis(ruta)

    datos = datos_ejemplo()

    almacen.guardar(datos)

    del almacen

    nuevo_almacen = AlmacenAnalisis(ruta)

    assert nuevo_almacen.cargar(
        "analisis-001"
    ) == datos


def test_actualizar_analisis(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    datos = datos_ejemplo()

    datos["estado"] = "procesando"

    almacen.guardar(datos)

    datos["estado"] = "listo"

    almacen.guardar(datos)

    resultado = almacen.cargar(
        "analisis-001"
    )

    assert resultado["estado"] == "listo"


def test_analisis_inexistente(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    assert almacen.cargar(
        "no-existe"
    ) is None


def test_analisis_independientes(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    primero = datos_ejemplo()

    segundo = datos_ejemplo()

    segundo["id"] = "analisis-002"
    segundo["estado"] = "procesando"

    almacen.guardar(primero)
    almacen.guardar(segundo)

    assert almacen.cargar(
        "analisis-001"
    ) == primero

    assert almacen.cargar(
        "analisis-002"
    ) == segundo


def test_guardar_correcciones(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    datos = datos_ejemplo()

    datos["registros"] = [
        {
            "extraido": {
                "id": "T1",
                "descripcion": "Deck WPC",
                "cantidad": 26
            },
            "correccion": {
                "precio_unitario": 85000
            },
            "decision": "aprobada"
        }
    ]

    almacen.guardar(datos)

    resultado = almacen.cargar(
        "analisis-001"
    )

    registro = resultado["registros"][0]

    assert registro["decision"] == "aprobada"

    assert registro["correccion"][
        "precio_unitario"
    ] == 85000


def test_conservar_caracteres_espanoles(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    datos = datos_ejemplo()

    datos["contrato"]["proyecto"] = (
        "Construcción y ampliación"
    )

    almacen.guardar(datos)

    resultado = almacen.cargar(
        "analisis-001"
    )

    assert resultado["contrato"]["proyecto"] == (
        "Construcción y ampliación"
    )


def test_modificar_a_la_vez_no_pierde_cambios(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    almacen.guardar(datos_ejemplo())

    def agregar(numero):

        def cambio(datos):
            time.sleep(0.02)  # da tiempo a que otro hilo lea lo mismo
            datos["registros"].append(numero)
            return datos

        almacen.modificar("analisis-001", cambio)

    with ThreadPoolExecutor(5) as hilos:
        list(hilos.map(agregar, range(5)))

    assert sorted(
        almacen.cargar("analisis-001")["registros"]
    ) == [0, 1, 2, 3, 4]


def test_si_la_modificacion_falla_no_se_guarda_nada(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    almacen.guardar(datos_ejemplo())

    def cambio(datos):
        datos["estado"] = "error"
        raise ValueError("cambio inválido")

    with pytest.raises(ValueError):
        almacen.modificar("analisis-001", cambio)

    assert almacen.cargar("analisis-001") == datos_ejemplo()


def test_modificar_un_analisis_inexistente(tmp_path):

    almacen = AlmacenAnalisis(
        tmp_path / "prueba.sqlite3"
    )

    assert almacen.modificar("no-existe", lambda datos: datos) is None
