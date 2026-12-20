from decimal import Decimal

import pytest

from agent.cotizador import normalizar_precio, normalizar_unidad


def test_precio_sin_iva():
    assert normalizar_precio(35819, False) == 35819


def test_precio_con_iva():
    assert normalizar_precio(49564, True) == 41650


def test_precio_redondeado():
    assert normalizar_precio(1190, True) == 1000


@pytest.mark.parametrize("precio", [0, -100, float("nan"), float("inf")])
def test_rechazar_precio_invalido(precio):
    with pytest.raises(ValueError):
        normalizar_precio(precio, False)


def test_iva_desconocido():
    with pytest.raises(ValueError):
        normalizar_precio(40000, None)


@pytest.mark.parametrize("unidad, esperada", [
    ("m2", "m2"),
    ("m\u00b2", "m2"),
    ("M2", "m2"),
    ("mt2", "m2"),
    ("m3", "m3"),
    ("m\u00b3", "m3"),
    ("kg", "kg"),
    ("ml", "ml"),
    ("unidad", "u"),
    ("und", "u"),
    ("un", "u"),
])
def test_normalizar_unidades(unidad, esperada):
    assert normalizar_unidad(unidad) == esperada


def test_unidades_incompatibles():
    assert normalizar_unidad("m2") != normalizar_unidad("ml")
    assert normalizar_unidad("kg") != normalizar_unidad("u")


from agent.cotizador import (
    PrecioEncontrado,
    ExtraccionPrecios,
    validar_cotizaciones,
)


@pytest.fixture
def fuente_comercial():
    return {
        "url": "https://proveedor.example/deck",
        "titulo": "Proveedor simulado",
        "contenido": (
            "Deck WPC suministro e instalacion "
            "$119.000 por m2 IVA incluido."
        ),
    }


@pytest.fixture
def precio_comercial(fuente_comercial):
    return PrecioEncontrado(
        fuente_id=0,
        proveedor="Proveedor simulado",
        producto="Deck WPC",
        precio_publicado=119000,
        unidad="m2",
        moneda="CLP",
        incluye_iva=True,
        alcance="suministro_instalacion",
        fragmento=fuente_comercial["contenido"],
    )


def validar(precio, fuente):
    return validar_cotizaciones(
        ExtraccionPrecios(precios=[precio]),
        [fuente],
        "m2",
    )


def test_cotizacion_valida(
    precio_comercial, fuente_comercial
):
    resultado = validar(
        precio_comercial, fuente_comercial
    )

    assert len(resultado) == 1
    assert resultado[0].apta is True
    assert resultado[0].precio_neto == 100000
    assert resultado[0].url == fuente_comercial["url"]


@pytest.mark.parametrize("cambio", [
    {"fuente_id": 99},
    {"fuente_id": -1},
    {"fragmento": "Texto inventado"},
    {"fragmento": ""},
    {"precio_publicado": 999999},
])
def test_rechazar_evidencia_invalida(
    precio_comercial, fuente_comercial, cambio
):
    precio = precio_comercial.model_copy(
        update=cambio
    )

    assert validar(precio, fuente_comercial) == []


@pytest.mark.parametrize("cambio", [
    {"incluye_iva": None},
    {"unidad": "tabla"},
    {"unidad": "kg"},
    {"alcance": "material"},
    {"alcance": "mano_de_obra"},
    {"moneda": "desconocida"},
])
def test_cotizacion_no_apta(
    precio_comercial, fuente_comercial, cambio
):
    precio = precio_comercial.model_copy(
        update=cambio
    )

    resultado = validar(precio, fuente_comercial)

    assert len(resultado) == 1
    assert resultado[0].apta is False
    assert resultado[0].observaciones


def test_rechazar_url_invalida(
    precio_comercial, fuente_comercial
):
    fuente_comercial["url"] = "javascript:invalido"

    assert validar(
        precio_comercial, fuente_comercial
    ) == []


def test_sin_resultados():
    assert validar_cotizaciones(
        ExtraccionPrecios(precios=[]),
        [],
        "m2",
    ) == []


import pytest

from agent.cotizador import (
    PrecioEncontrado,
    ExtraccionPrecios,
    validar_cotizaciones,
)


@pytest.mark.parametrize("texto", [
    "Desde $15.000 por m2 IVA incluido.",
    "Aproximadamente $15.000 por m2 IVA incluido.",
    "~$15.000 por m2 IVA incluido.",
    "$15.000 por m2 IVA incluido sujeto a visita.",
    "Precio referencial $15.000 por m2 IVA incluido.",
    "A partir de $15.000 por m2 IVA incluido.",
])
def test_precio_referencial_no_apto(texto):

    fuentes = [{
        "url": "https://proveedor.example/deck",
        "titulo": "Proveedor simulado",
        "contenido": texto,
    }]

    extraccion = ExtraccionPrecios(precios=[
        PrecioEncontrado(
            fuente_id=0,
            proveedor="Proveedor simulado",
            producto="Deck WPC",
            precio_publicado=15000,
            unidad="m2",
            moneda="CLP",
            incluye_iva=True,
            alcance="material",
            fragmento=texto,
        )
    ])

    resultados = validar_cotizaciones(
        extraccion,
        fuentes,
        "m2",
        "material",
    )

    assert len(resultados) == 1
    assert resultados[0].apta is False
    assert any(
        "referencial" in observacion
        for observacion in resultados[0].observaciones
    )


def test_conversion_comercial_plancha_m2():
    from agent.cotizador import convertir_plancha_a_m2

    assert convertir_plancha_a_m2(73714, 2.10, 2.95) == 11899
    assert convertir_plancha_a_m2(10000, 2, 5) == 1000


def test_conversion_comercial_dimensiones_invalidas():
    import pytest
    from agent.cotizador import convertir_plancha_a_m2

    casos = [
        (73714, 0, 2.95),
        (73714, -2.10, 2.95),
        (0, 2.10, 2.95),
        (-100, 2.10, 2.95),
        (73714, float("nan"), 2.95),
        (73714, 2.10, float("inf")),
        (True, 2.10, 2.95),
    ]

    for precio, ancho, largo in casos:
        with pytest.raises(ValueError):
            convertir_plancha_a_m2(precio, ancho, largo)


def test_extraer_dimensiones_comerciales():
    from decimal import Decimal
    from agent.cotizador import extraer_dimensiones_plancha

    esperado = (Decimal("2.10"), Decimal("2.95"))

    casos = [
        "Policarbonato 6 mm - 2.10 x 2.95 MT",
        "Plancha 2,10 x 2,95 m",
        "Plancha 210 x 295 cm",
        "Plancha 2100 x 2950 mm",
        "Plancha 2.10 X 2.95 metros",
    ]

    for texto in casos:
        assert extraer_dimensiones_plancha(texto) == esperado


def test_rechazar_dimensiones_no_acreditadas():
    from agent.cotizador import extraer_dimensiones_plancha

    casos = [
        "Policarbonato 6 mm",
        "Plancha 2.10 x 2.95",
        "Plancha 0 x 2.95 m",
        "Plancha 2 x 3 m o 4 x 5 m",
        "Precio por plancha $73714",
        "",
    ]

    for texto in casos:
        assert extraer_dimensiones_plancha(texto) is None


def test_validar_conversion_comercial_integrada():
    from agent.cotizador import (
        PrecioEncontrado,
        ExtraccionPrecios,
        validar_cotizaciones,
    )

    fragmento = (
        "Suministro de policarbonato alveolar 6 mm "
        "2.10 x 2.95 MT. "
        "CLP $73.714 por plancha sin IVA."
    )

    fuentes = [{
        "url": "https://proveedor.example/policarbonato",
        "titulo": "Policarbonato alveolar",
        "contenido": fragmento,
    }]

    precio = PrecioEncontrado(
        fuente_id=0,
        proveedor="Proveedor simulado",
        producto="Policarbonato alveolar 6 mm",
        precio_publicado=73714,
        unidad="plancha",
        moneda="CLP",
        incluye_iva=False,
        alcance="material",
        fragmento=fragmento,
    )

    extraccion = ExtraccionPrecios(precios=[precio])

    resultado = validar_cotizaciones(
        extraccion,
        fuentes,
        "m2",
        "material",
    )

    assert len(resultado) == 1

    cotizacion = resultado[0]

    assert cotizacion.apta
    assert cotizacion.precio_publicado == 73714
    assert cotizacion.precio_neto == 11899
    assert cotizacion.unidad == "m2"

    conversion = cotizacion.conversion

    assert conversion is not None
    assert conversion.unidad_original == "plancha"
    assert conversion.unidad_destino == "m2"
    assert conversion.precio_neto_original == 73714
    assert conversion.superficie_m2 == 6.195
    assert conversion.precio_neto_convertido == 11899

    # No utilizar un precio de material para una instalacion.
    incompatible = validar_cotizaciones(
        extraccion,
        fuentes,
        "m2",
        "suministro_instalacion",
    )[0]

    assert not incompatible.apta
    assert incompatible.conversion is None

    # No convertir cuando se desconoce el IVA.
    sin_iva = precio.model_copy(
        update={"incluye_iva": None}
    )

    incompatible = validar_cotizaciones(
        ExtraccionPrecios(precios=[sin_iva]),
        fuentes,
        "m2",
        "material",
    )[0]

    assert not incompatible.apta
    assert incompatible.conversion is None

    # No convertir dimensiones ambiguas.
    ambiguo = fragmento + " Otra medida: 3 x 4 m."

    fuentes_ambiguas = [{
        **fuentes[0],
        "contenido": ambiguo,
    }]

    precio_ambiguo = precio.model_copy(
        update={"fragmento": ambiguo}
    )

    incompatible = validar_cotizaciones(
        ExtraccionPrecios(precios=[precio_ambiguo]),
        fuentes_ambiguas,
        "m2",
        "material",
    )[0]

    assert not incompatible.apta
    assert incompatible.conversion is None


def test_autocompletar_conversion_acreditada():
    from agent.cotizador import (
        CotizacionValidada,
        ConversionComercial,
        evidencia_autocompletable,
    )

    cotizacion = CotizacionValidada(
        proveedor="Proveedor simulado",
        producto="Policarbonato alveolar 6 mm",
        url="https://proveedor.example/policarbonato",
        fragmento=(
            "Suministro de policarbonato alveolar 6 mm "
            "2.10 x 2.95 MT. "
            "CLP $73.714 por plancha sin IVA."
        ),
        precio_publicado=73714,
        precio_neto=11899,
        unidad="m2",
        incluye_iva=False,
        alcance="material",
        apta=True,
        observaciones=[],
        conversion=ConversionComercial(
            unidad_original="plancha",
            unidad_destino="m2",
            precio_neto_original=73714,
            ancho_m=2.10,
            largo_m=2.95,
            superficie_m2=6.195,
            precio_neto_convertido=11899,
        ),
    )

    assert evidencia_autocompletable(cotizacion)

    alterada = cotizacion.model_copy(
        update={"precio_neto": 5000}
    )

    assert not evidencia_autocompletable(alterada)

    sin_dimensiones = cotizacion.model_copy(
        update={
            "fragmento": "Suministro CLP $73.714 por plancha sin IVA."
        }
    )

    assert not evidencia_autocompletable(sin_dimensiones)


def test_deduplicar_referencias_comerciales():
    from agent.cotizador import (
        CotizacionValidada,
        deduplicar_cotizaciones,
    )

    oferta = CotizacionValidada(
        proveedor="Proveedor simulado",
        producto="Policarbonato",
        url="https://proveedor.example/producto",
        fragmento="Suministro CLP $10000 por unidad sin IVA.",
        precio_publicado=10000,
        precio_neto=10000,
        unidad="unidad",
        incluye_iva=False,
        alcance="material",
        apta=True,
        observaciones=[],
    )

    duplicada = oferta.model_copy(
        update={"unidad": "u"}
    )

    inferior = oferta.model_copy(
        update={"apta": False}
    )

    diferente = oferta.model_copy(
        update={"url": "https://otro.example/producto"}
    )

    resultado = deduplicar_cotizaciones(
        [inferior, oferta, duplicada, diferente]
    )

    assert len(resultado) == 2
    assert resultado[0].apta
    assert resultado[1].url == diferente.url


def crear_oferta_catalogo_dimensionado():
    from agent.cotizador import (
        CotizacionValidada,
        ConversionComercial,
    )

    producto = "Policarbonato Alveolar Clear 6 mm - 2.10 x 2.95 MT"

    return CotizacionValidada(
        proveedor="Polymershapes",
        producto=producto,
        url="https://polymershapes.cl",
        fragmento=(
            producto + "\n\n"
            "$93.818El precio original era: $93.818."
            "$73.714El precio actual es: $73.714. +IVA"
        ),
        precio_publicado=73714,
        precio_neto=11899,
        unidad="m2",
        incluye_iva=False,
        alcance="material",
        apta=True,
        observaciones=[],
        conversion=ConversionComercial(
            unidad_original="unidad",
            unidad_destino="m2",
            precio_neto_original=73714,
            ancho_m=2.1,
            largo_m=2.95,
            superficie_m2=6.195,
            precio_neto_convertido=11899,
        ),
    )


def test_catalogo_dimensionado_evidencia_real():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    assert evidencia_autocompletable(oferta)


def test_catalogo_dimensionado_moneda_extranjera():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    oferta.fragmento += " USD"

    assert not evidencia_autocompletable(oferta)


def test_catalogo_dimensionado_iva_desconocido():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    oferta.incluye_iva = None
    oferta.fragmento = oferta.fragmento.replace("+IVA", "")

    assert not evidencia_autocompletable(oferta)


def test_catalogo_dimensionado_precio_antiguo():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    oferta.fragmento = oferta.fragmento.replace(
        "precio actual es: $73.714",
        "precio actual es: $80.000",
    )

    assert not evidencia_autocompletable(oferta)


def test_catalogo_dimensionado_conversion_alterada():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    oferta.precio_neto = 5000

    assert not evidencia_autocompletable(oferta)


def test_catalogo_dimensionado_dominio_extranjero():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    oferta.url = "https://proveedor.example"

    assert not evidencia_autocompletable(oferta)


def test_catalogo_dimensionado_alcance_incompatible():
    from agent.cotizador import evidencia_autocompletable

    oferta = crear_oferta_catalogo_dimensionado()

    oferta.alcance = "suministro_instalacion"

    assert not evidencia_autocompletable(oferta)
