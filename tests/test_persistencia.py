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
