from unittest.mock import Mock

from agent.cotizador import CotizacionValidada
from app.cotizacion import cotizar_partidas_nuevas
from domain.modelos import Cita, Partida, TrabajoExtraido
from domain.reglas import Registro, Cambio, aplicar_cambio


def crear_registro(partida=None):
    return Registro(
        extraido=TrabajoExtraido(
            id="T1",
            descripcion="Suministro de deck WPC",
            partida=partida,
            cantidad=26,
            unidad="m2",
            tipo_cantidad="adicional",
            motivo="Solicitud de anexo.",
            citas=[
                Cita(
                    documento="peticion",
                    fragmento="26 m2 de deck WPC",
                )
            ],
        )
    )


def test_cotiza_partida_nueva():
    registro = crear_registro()
    buscador = Mock(return_value=[])

    registros, referencias = cotizar_partidas_nuevas(
        [registro], [], buscador
    )

    buscador.assert_called_once_with(
        descripcion="Suministro de deck WPC | 26 m2 de deck WPC",
        unidad="m2",
    )

    assert registros[0] == registro
    assert referencias["T1"]["estado"] == "sin_precio"


def test_no_cotiza_partida_contractual():
    partida = Partida(
        codigo="1.1",
        descripcion="Deck WPC",
        unidad="m2",
        cantidad=100,
        precio_unitario=85000,
    )

    registro = crear_registro("1.1")
    buscador = Mock(return_value=[])

    registros, referencias = cotizar_partidas_nuevas(
        [registro], [partida], buscador
    )

    buscador.assert_not_called()
    assert registros[0] == registro
    assert referencias == {}


def test_no_reemplaza_precio_existente():
    registro = aplicar_cambio(
        crear_registro(),
        Cambio(precio_unitario=85000),
        [],
    )

    buscador = Mock(return_value=[])

    registros, referencias = cotizar_partidas_nuevas(
        [registro], [], buscador
    )

    buscador.assert_not_called()
    assert registros[0].correccion.precio_unitario == 85000
    assert referencias == {}


def test_error_cotizador_no_detiene_analisis():
    registro = crear_registro()
    buscador = Mock(
        side_effect=RuntimeError("Error externo")
    )

    registros, referencias = cotizar_partidas_nuevas(
        [registro], [], buscador
    )

    assert registros[0] == registro
    assert referencias["T1"]["estado"] == "error"


def test_guarda_cotizacion_sin_aprobar():
    registro = crear_registro()

    cotizacion = CotizacionValidada(
        proveedor="Proveedor simulado",
        producto="Deck WPC",
        url="https://proveedor.example/deck",
        fragmento="CLP $119.000 por m2 IVA incluido",
        precio_publicado=119000,
        precio_neto=100000,
        unidad="m2",
        incluye_iva=True,
        alcance="material",
        apta=True,
        observaciones=[],
    )

    buscador = Mock(return_value=[cotizacion])

    registros, referencias = cotizar_partidas_nuevas(
        [registro], [], buscador
    )

    assert registros[0].decision == "pendiente"
    assert referencias["T1"]["estado"] == "requiere_validacion"
    assert len(referencias["T1"]["alternativas"]) == 1
    assert referencias["T1"]["alternativas"][0]["precio_neto"] == 100000


from domain.reglas import calcular


def crear_cotizacion(neto, acreditada=True):
    fragmento = (
        f"Suministro de deck WPC CLP ${neto} por m2 sin IVA."
        if acreditada
        else f"Deck WPC ${neto} por m2."
    )

    return CotizacionValidada(
        proveedor="Proveedor simulado",
        producto="Deck WPC",
        url="https://proveedor.example/deck",
        fragmento=fragmento,
        precio_publicado=neto,
        precio_neto=neto,
        unidad="m2",
        incluye_iva=False,
        alcance="material",
        apta=True,
        observaciones=[],
    )


def test_autocompleta_precio_unitario():
    buscador = Mock(
        return_value=[crear_cotizacion(85000)]
    )

    registros, referencias = cotizar_partidas_nuevas(
        [crear_registro()], [], buscador
    )

    trabajo = calcular(registros[0], [])

    assert trabajo.precio_unitario == 85000
    assert trabajo.monto == 2210000
    assert trabajo.decision == "pendiente"
    assert referencias["T1"]["estado"] == "precio_propuesto"
    assert referencias["T1"]["seleccionada"]["precio_neto"] == 85000


def test_selecciona_precio_central():
    buscador = Mock(return_value=[
        crear_cotizacion(98000),
        crear_cotizacion(75000),
        crear_cotizacion(85000),
    ])

    registros, referencias = cotizar_partidas_nuevas(
        [crear_registro()], [], buscador
    )

    assert calcular(registros[0], []).precio_unitario == 85000
    assert referencias["T1"]["seleccionada"]["precio_neto"] == 85000


def test_no_autocompleta_sin_evidencia():
    buscador = Mock(return_value=[
        crear_cotizacion(85000, acreditada=False)
    ])

    registros, referencias = cotizar_partidas_nuevas(
        [crear_registro()], [], buscador
    )

    assert calcular(registros[0], []).precio_unitario is None
    assert referencias["T1"]["estado"] == "requiere_validacion"
    assert referencias["T1"]["seleccionada"] is None


def cotizacion(precio_neto=10000, apta=True):
    return CotizacionValidada(
        proveedor="Proveedor", producto="Deck WPC", url="https://p.cl/deck",
        fragmento="Deck WPC $11.900 m2", precio_publicado=11900, precio_neto=precio_neto,
        unidad="m2", incluye_iva=True, alcance="suministro", apta=apta, observaciones=[],
    )


def test_cotizar_uno_usa_la_consulta_escrita_y_no_cambia_el_precio():
    from app.cotizacion import cotizar_trabajo_unico

    buscador = Mock(return_value=[cotizacion()])
    referencia = cotizar_trabajo_unico(crear_registro(), [], "  deck wpc 140x25  ", buscador)

    buscador.assert_called_once_with(descripcion="deck wpc 140x25", unidad="m2")
    assert referencia["estado"] == "requiere_validacion"
    assert referencia["seleccionada"] is None
    assert len(referencia["alternativas"]) == 1


def test_cotizar_uno_sin_consulta_usa_la_descripcion_del_analisis():
    from app.cotizacion import cotizar_trabajo_unico

    buscador = Mock(return_value=[])
    referencia = cotizar_trabajo_unico(crear_registro(), [], None, buscador)

    buscador.assert_called_once_with(
        descripcion="Suministro de deck WPC | 26 m2 de deck WPC", unidad="m2"
    )
    assert referencia == {"estado": "sin_precio", "seleccionada": None, "alternativas": []}
