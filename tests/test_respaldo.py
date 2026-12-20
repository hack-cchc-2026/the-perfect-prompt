"""Respaldo de la demo: la respuesta grabada de Gemini, sin red ni clave.

Si falla `test_la_demo_completa_sin_red` por un cambio de prompt o de documentos, hay que
volver a grabar: `python grabar_respuesta.py`.
"""

import json
import socket
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agent.extractor import ResultadoExtraccion
from agent.grabado import Grabador, ProveedorGrabado
from agent.gemini_provider import GeminiProvider
from agent.provider import ErrorProveedor
from app import analizar, persistencia
from app.main import app
from domain.modelos import TrabajoExtraido
from grabar_respuesta import ESPERADO, ESPERADO_BASES

MUESTRA = Path("data/sample")
CONTRATO = MUESTRA / "presupuesto-centro-cultural.xlsx"
PETICION = MUESTRA / "peticion-escenario.pdf"
ESPECIFICACIONES = MUESTRA / "especificaciones-centro-cultural.pdf"
BASES = MUESTRA / "bases-centro-cultural.pdf"

RESULTADO = ResultadoExtraccion(
    trabajos=[TrabajoExtraido(id="t1", descripcion="Deck", tipo_cantidad="adicional", motivo="No está.", citas=[])]
)


class Falso:
    def generar(self, prompt, esquema):
        return RESULTADO.model_copy(deep=True)


# Proveedor


@pytest.fixture
def ruta(tmp_path):
    grabador = Grabador(Falso())
    grabador.generar("contrato secreto", ResultadoExtraccion)
    grabador.guardar(tmp_path / "grabada.json")
    return tmp_path / "grabada.json"


def test_entrega_lo_grabado_para_el_mismo_prompt(ruta):
    assert ProveedorGrabado(ruta).generar("contrato secreto", ResultadoExtraccion) == RESULTADO


def test_otro_prompt_no_recibe_la_respuesta_de_la_demo(ruta):
    with pytest.raises(ErrorProveedor, match="solo sirve para los documentos de la demo"):
        ProveedorGrabado(ruta).generar("contrato secreto.", ResultadoExtraccion)


def test_el_archivo_no_guarda_el_prompt(ruta):
    assert "secreto" not in ruta.read_text(encoding="utf-8")


def test_grabar_un_cambio_posterior_no_altera_lo_guardado():
    grabador = Grabador(Falso())
    grabador.generar("x", ResultadoExtraccion).trabajos[0].id = "otro"
    [respuesta] = grabador.respuestas.values()
    assert respuesta["trabajos"][0]["id"] == "t1"


@pytest.mark.parametrize("contenido", [None, "{", "[]"])
def test_sin_una_grabacion_legible_lo_dice(tmp_path, contenido):
    archivo = tmp_path / "x.json"
    if contenido is not None:
        archivo.write_text(contenido, encoding="utf-8")
    with pytest.raises(ErrorProveedor, match="grabar_respuesta.py"):
        ProveedorGrabado(archivo)


def test_una_respuesta_que_ya_no_cumple_el_esquema_lo_dice(ruta):
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    ruta.write_text(json.dumps(dict.fromkeys(datos, {"trabajos": [{}]})), encoding="utf-8")
    with pytest.raises(ErrorProveedor, match="grabar_respuesta.py"):
        ProveedorGrabado(ruta).generar("contrato secreto", ResultadoExtraccion)


# Configuración


@pytest.mark.parametrize("valor", ["", "0", "false"])
def test_apagada_usa_gemini(monkeypatch, valor):
    monkeypatch.setenv("RESPUESTA_GRABADA", valor)
    monkeypatch.setenv("GEMINI_API_KEY", "falsa")
    assert isinstance(analizar.crear_proveedor(), GeminiProvider)


def test_activada_no_exige_clave(monkeypatch):
    monkeypatch.setenv("RESPUESTA_GRABADA", "1")
    assert isinstance(analizar.crear_proveedor(), ProveedorGrabado)


# Por HTTP, con los documentos de la demo


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    cliente = TestClient(app)
    with cliente:  # El bucle de eventos abre sus sockets antes de cortar la red.

        def sin_red(*_, **__):
            raise AssertionError("El respaldo intentó usar la red.")

        monkeypatch.setattr(socket.socket, "connect", sin_red)
        monkeypatch.setattr(socket, "getaddrinfo", sin_red)
        yield cliente


def analizar_por_http(cliente, archivos, datos=None):
    cargados = {campo: (ruta.name, ruta.read_bytes()) for campo, ruta in archivos.items()}
    creado = cliente.post("/analisis", files=cargados, data=datos or {})
    assert creado.status_code == 202
    return cliente.get(f"/analisis/{creado.json()['id']}").json()


def peticion_pegada():
    """Como la manda el navegador: un formulario lleva los saltos de línea como CRLF."""
    texto = (MUESTRA / "peticion-escenario.txt").read_text(encoding="utf-8")
    return "\r\n".join(texto.splitlines())


@pytest.mark.parametrize("pegada", [False, True], ids=["petición en PDF", "petición pegada"])
def test_la_demo_completa_sin_red(cliente, monkeypatch, pegada):
    monkeypatch.setenv("RESPUESTA_GRABADA", "1")
    archivos = {"contrato": CONTRATO, "especificaciones": ESPECIFICACIONES, "bases": BASES}
    if pegada:
        cuerpo = analizar_por_http(cliente, archivos, {"peticion": peticion_pegada()})
    else:
        cuerpo = analizar_por_http(cliente, archivos | {"peticion_archivo": PETICION})

    assert (cuerpo["estado"], cuerpo["error"], cuerpo["grabada"]) == ("listo", None, True)
    trabajos = cuerpo["trabajos"]
    assert [(t["clase"], t["partida"], t["cantidad_pedida"], t["unidad"]) for t in trabajos] == ESPERADO

    assert cuerpo["bases"]["error"] is None
    assert {r["nombre"]: (r["valor"], r["cita"]["pagina"]) for r in cuerpo["bases"]["reglas"]} == ESPERADO_BASES

    datos = {
        1: {"precio_unitario": 12_500},
        2: {"partida": None, "precio_unitario": 175_000},
        4: {"precio_unitario": 48_000},
        5: {"precio_unitario": 85_000},
        7: {"partida": "3.11.1"},
        9: {"cantidad": 4, "precio_unitario": 185_000},
    }
    for n, trabajo in enumerate(trabajos):
        cambio = datos.get(n, {}) | {"decision": "aprobada"}
        respuesta = cliente.patch(f"/analisis/{cuerpo['id']}/trabajos/{trabajo['id']}", json=cambio)
        assert respuesta.status_code == 200, respuesta.json()
    final = respuesta.json()
    assert (final["costo_directo"], final["total_adicionales"], final["total"], final["porcentaje"]) == (
        10_259_100, 13_336_830, 15_870_828, 0.71,
    )  # fmt: skip
    assert final["grabada"] is True

    for ampliacion, esperado in ((0, ("no_conviene", 103_433_729)), (10, ("conviene_condiciones", 0))):
        plazo = {"dias_agregados": 12, "holgura": 2, "ampliacion": ampliacion}
        recomendacion = cliente.patch(f"/analisis/{cuerpo['id']}/plazo", json=plazo).json()["recomendacion"]
        assert (recomendacion["estado"], recomendacion["multa"]["valor"]) == esperado


def test_con_otros_documentos_muestra_el_error_y_ningun_trabajo(cliente, monkeypatch):
    monkeypatch.setenv("RESPUESTA_GRABADA", "1")
    cuerpo = analizar_por_http(cliente, {"contrato": CONTRATO}, {"peticion": "Construir una bodega de 20 m2."})
    assert (cuerpo["estado"], cuerpo["trabajos"]) == ("error", [])
    assert "solo sirve para los documentos de la demo" in cuerpo["error"]


def test_una_falla_de_gemini_no_activa_el_respaldo(cliente, monkeypatch):
    class SinRed:
        def generar(self, prompt, esquema):
            raise ErrorProveedor("No hay conexión con el modelo.")

    monkeypatch.setattr(analizar, "GeminiProvider", SinRed)
    cuerpo = analizar_por_http(
        cliente, {"contrato": CONTRATO, "peticion_archivo": PETICION, "especificaciones": ESPECIFICACIONES}
    )
    assert (cuerpo["estado"], cuerpo["error"], cuerpo["grabada"]) == ("error", "No hay conexión con el modelo.", False)


def test_un_analisis_guardado_antes_abre_sin_el_aviso(cliente):
    persistencia.guardar({"id": "viejo", "estado": "error", "error": "x", "contrato": None, "registros": []})
    assert cliente.get("/analisis/viejo").json()["grabada"] is False
