import httpx
import pytest

from agent.tavily import ErrorTavily, TavilyNoConfigurado, buscar_productos


def cliente_tavily(respuesta, capturado=None):
    def manejar(request):
        if capturado is not None:
            capturado.append(request)
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    return httpx.Client(transport=httpx.MockTransport(manejar))


def test_busca_referencias_en_chile_y_detecta_precios_con_fuente():
    capturado = []
    respuesta = httpx.Response(
        200,
        json={
            "results": [
                {
                    "title": "Cemento gris 25 kg",
                    "url": "https://tienda.cl/cemento",
                    "content": "Precio: CLP $6.990 por saco.",
                },
                {
                    "title": "Cemento alternativo",
                    "url": "https://proveedor.cl/producto",
                    "content": "Oferta web: $9.990.",
                },
                {
                    "title": "Resultado inválido",
                    "url": "javascript:alert(1)",
                    "content": "No debe mostrarse.",
                },
            ]
        },
    )
    with cliente_tavily(respuesta, capturado) as cliente:
        resultados = buscar_productos("cemento gris 25 kg", api_key="tvly-prueba", cliente=cliente)

    assert len(capturado) == 1
    solicitud = capturado[0]
    assert str(solicitud.url) == "https://api.tavily.com/search"
    assert solicitud.headers["Authorization"] == "Bearer tvly-prueba"
    assert solicitud.read() == (
        b'{"query":"cemento gris 25 kg","search_depth":"basic","topic":"general",'
        b'"max_results":5,"include_answer":false,"include_raw_content":false,'
        b'"include_images":false,"country":"chile","language":"es"}'
    )
    assert resultados == [
        {
            "titulo": "Cemento gris 25 kg",
            "url": "https://tienda.cl/cemento",
            "fragmento": "Precio: CLP $6.990 por saco.",
            "precio_mencionado": "CLP $6.990",
            "monto_detectado": 6990,
            "moneda_detectada": "CLP",
        },
        {
            "titulo": "Cemento alternativo",
            "url": "https://proveedor.cl/producto",
            "fragmento": "Oferta web: $9.990.",
            "precio_mencionado": "$9.990",
            "monto_detectado": 9990,
            "moneda_detectada": "Por confirmar",
        },
    ]


def test_buscar_sin_clave_falla_sin_hacer_la_solicitud(monkeypatch):
    monkeypatch.setattr("agent.tavily.load_dotenv", lambda: None)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    with pytest.raises(TavilyNoConfigurado, match="TAVILY_API_KEY"):
        buscar_productos("cemento")


@pytest.mark.parametrize(
    "estado, error",
    [
        (401, "Tavily rechazó la clave"),
        (403, "Tavily rechazó la clave"),
        (429, "límite de búsquedas"),
        (500, "Tavily no está disponible"),
    ],
)
def test_traduce_errores_http_sin_exponer_detalles(estado, error):
    respuesta = httpx.Response(estado, text="detalle interno de la API")
    with cliente_tavily(respuesta) as cliente:
        with pytest.raises(ErrorTavily, match=error) as recibido:
            buscar_productos("cemento", api_key="tvly-prueba", cliente=cliente)

    assert "detalle interno" not in str(recibido.value)


def test_error_de_red_se_muestra_sin_detalles_internos():
    with cliente_tavily(httpx.ConnectError("detalle interno")) as cliente:
        with pytest.raises(ErrorTavily, match="conexión con Tavily"):
            buscar_productos("cemento", api_key="tvly-prueba", cliente=cliente)


def test_respuesta_con_formato_invalido_se_rechaza():
    with cliente_tavily(httpx.Response(200, json={"results": "no es una lista"})) as cliente:
        with pytest.raises(ErrorTavily, match="formato inválido"):
            buscar_productos("cemento", api_key="tvly-prueba", cliente=cliente)
