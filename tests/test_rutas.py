import shutil
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import persistencia, rutas
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo
from app.esquemas import AnalisisRespuesta
from app.main import app
from domain.reglas import Registro
from domain.recomendacion import DatosPlazo

# Los guardaban los análisis anteriores a la lectura de las bases.
PARAMETROS_DEL_CASO = {
    "dias_tramo_inicial": 5,
    "tasa_tramo_inicial_por_mil": 1,
    "tasa_desde_sexto_porcentaje": 1,
    "tope_porcentaje": 30,
}
EXCEL = ("contrato.xlsx", b"contenido")
PDF = ("peticion.pdf", b"contenido")


@pytest.fixture(autouse=True)
def base_temporal(tmp_path, monkeypatch):
    """Ningún test toca data/analisis.sqlite3."""
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")


@pytest.fixture(autouse=True)
def analisis_de_ejemplo(monkeypatch):
    """Aquí se prueban las rutas; el análisis real se prueba en test_flujo.py."""

    def procesar(identificador, carpeta, peticion):
        shutil.rmtree(carpeta)
        persistencia.guardar({
            "id": identificador,
            "estado": "listo",
            "error": None,
            "contrato": crear_contrato_demo().model_dump(mode="json"),
            "registros": [Registro(extraido=t).model_dump(mode="json") for t in crear_trabajos_demo()],
            "plazo": DatosPlazo().model_dump(mode="json"),
            "reglas_multa": PARAMETROS_DEL_CASO,
        })

    monkeypatch.setattr(rutas, "procesar", procesar)


@pytest.fixture
def cliente():
    return TestClient(app)


@pytest.fixture
def analisis(cliente) -> str:
    """ID de un análisis de ejemplo ya listo."""
    respuesta = cliente.post("/analisis", files={"contrato": EXCEL}, data={"peticion": "Escenario exterior"})
    assert respuesta.status_code == 202
    return respuesta.json()["id"]


def guardar_en_estado(estado: str, error: str | None = None) -> str:
    persistencia.guardar({"id": "a1", "estado": estado, "error": error, "contrato": None, "registros": []})
    return "a1"


def por_id(cuerpo: dict) -> dict:
    return {t["id"]: t for t in cuerpo["trabajos"]}


# Carga


def test_crear_devuelve_solo_el_id(cliente):
    respuesta = cliente.post("/analisis", files={"contrato": EXCEL, "peticion_archivo": PDF, "especificaciones": PDF})
    assert respuesta.status_code == 202
    assert list(respuesta.json()) == ["id"]


@pytest.mark.parametrize(
    "archivos, datos, texto",
    [
        ({"contrato": ("contrato.pdf", b"x")}, {"peticion": "x"}, "Excel (.xlsx)"),
        ({"contrato": EXCEL}, {}, "texto o como PDF"),
        ({"contrato": EXCEL}, {"peticion": "  "}, "texto o como PDF"),
        ({"contrato": EXCEL, "peticion_archivo": PDF}, {"peticion": "x"}, "texto o como PDF"),
        ({"contrato": EXCEL, "peticion_archivo": ("p.docx", b"x")}, {}, "PDF"),
        ({"contrato": EXCEL, "especificaciones": ("e.docx", b"x")}, {"peticion": "x"}, "PDF"),
    ],
    ids=["contrato en PDF", "sin petición", "petición en blanco", "dos peticiones", "petición en Word", "ET en Word"],
)
def test_errores_de_carga(cliente, archivos, datos, texto):
    respuesta = cliente.post("/analisis", files=archivos, data=datos)
    assert respuesta.status_code == 400
    assert texto in respuesta.json()["detail"]


@pytest.mark.parametrize("datos", [{"peticion": "x"}, {"peticion": "x", "contrato": "no es un archivo"}])
def test_sin_contrato_el_error_es_un_texto(cliente, datos):
    respuesta = cliente.post("/analisis", data=datos)
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": "Falta el presupuesto del contrato en Excel (.xlsx)."}


# Consulta


def test_el_ejemplo_cumple_el_esquema(cliente, analisis):
    respuesta = cliente.get(f"/analisis/{analisis}")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    AnalisisRespuesta.model_validate(cuerpo)
    assert set(cuerpo) == {
        "id", "estado", "error", "grabada", "total_contrato", "costo_directo", "gastos_generales", "utilidades",
        "gastos_generales_porcentaje", "utilidades_porcentaje", "total_adicionales", "iva", "total", "porcentaje",
        "anexo", "plazo", "bases", "recomendacion", "sugerencia", "ejecucion", "trabajos",
        "cotizaciones", "presupuesto_preliminar",
    }  # fmt: skip
    assert (cuerpo["id"], cuerpo["estado"], cuerpo["error"]) == (analisis, "listo", None)
    assert (cuerpo["total_contrato"], cuerpo["total"], cuerpo["porcentaje"]) == (1_880_613_260, 0, 0)
    assert all(t["capitulo"] and "pagina" in t["citas"][0] for t in cuerpo["trabajos"])
    assert {t["clase"] for t in cuerpo["trabajos"]} == {"cantidad_extra", "partida_nueva", "requiere_revision"}
    assert por_id(cuerpo)["T8"]["precio_unitario"] == 140_000


def test_consultar_un_analisis_inexistente(cliente):
    respuesta = cliente.get("/analisis/no-existe")
    assert respuesta.status_code == 404
    assert isinstance(respuesta.json()["detail"], str)


@pytest.mark.parametrize("estado, error", [("procesando", None), ("error", "No se pudo leer el contrato.")])
def test_sin_resultado_los_totales_van_nulos(cliente, estado, error):
    cuerpo = cliente.get(f"/analisis/{guardar_en_estado(estado, error)}").json()
    assert (cuerpo["estado"], cuerpo["error"], cuerpo["trabajos"]) == (estado, error, [])
    assert cuerpo["total"] is cuerpo["total_contrato"] is cuerpo["porcentaje"] is None


# Correcciones


def test_el_cambio_se_guarda_y_devuelve_el_analisis_recalculado(cliente, analisis):
    respuesta = cliente.patch(f"/analisis/{analisis}/trabajos/T1", json={"decision": "aprobada"})
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert (cuerpo["costo_directo"], cuerpo["total_adicionales"]) == (397_600, 516_880)
    assert len(cuerpo["trabajos"]) == 10
    assert cliente.get(f"/analisis/{analisis}").json() == cuerpo


def test_partida_ausente_no_es_lo_mismo_que_nula(cliente, analisis):
    ruta = f"/analisis/{analisis}/trabajos/T3"
    ausente = por_id(cliente.patch(ruta, json={"cantidad": 5}).json())["T3"]
    assert (ausente["partida"], ausente["clase"]) == ("2.1.2", "requiere_revision")
    nula = por_id(cliente.patch(ruta, json={"partida": None}).json())["T3"]
    assert (nula["partida"], nula["clase"]) == (None, "partida_nueva")


def test_un_cambio_invalido_explica_el_motivo_y_no_se_guarda(cliente, analisis):
    antes = cliente.get(f"/analisis/{analisis}").json()
    respuesta = cliente.patch(f"/analisis/{analisis}/trabajos/T2", json={"cantidad": 5, "decision": "aprobada"})
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detail": "No se puede aprobar un trabajo sin monto. Completa sus datos primero."}
    assert cliente.get(f"/analisis/{analisis}").json() == antes


def test_cambiar_un_analisis_o_trabajo_inexistente(cliente, analisis):
    for ruta in ("/analisis/no-existe/trabajos/T1", f"/analisis/{analisis}/trabajos/T99"):
        respuesta = cliente.patch(ruta, json={"decision": "aprobada"})
        assert respuesta.status_code == 404
        assert isinstance(respuesta.json()["detail"], str)


def test_las_tasas_del_contrato_se_usan_en_los_totales(cliente, analisis):
    persistencia.modificar(
        analisis,
        lambda datos: datos
        | {
            "contrato": datos["contrato"]
            | {
                "gastos_generales_porcentaje": "12.5",
                "utilidades_porcentaje": "7.25",
            }
        },
    )

    cuerpo = cliente.patch(f"/analisis/{analisis}/trabajos/T1", json={"decision": "aprobada"}).json()

    assert (
        cuerpo["gastos_generales_porcentaje"],
        cuerpo["gastos_generales"],
        cuerpo["utilidades_porcentaje"],
        cuerpo["utilidades"],
        cuerpo["total_adicionales"],
    ) == (12.5, 49_700, 7.25, 28_826, 476_126)


@pytest.mark.parametrize("estado", ["procesando", "error"])
def test_no_se_cambia_un_analisis_que_no_esta_listo(cliente, estado):
    respuesta = cliente.patch(f"/analisis/{guardar_en_estado(estado)}/trabajos/T1", json={"decision": "aprobada"})
    assert respuesta.status_code == 409
    assert isinstance(respuesta.json()["detail"], str)


@pytest.mark.parametrize(
    "contenido, texto",
    [
        ('{"decision": "quizás"}', "La decisión debe ser pendiente, aprobada o descartada."),
        ('{"cantidad": "mucho"}', "La cantidad debe ser un número."),
        ('{"cantidad": NaN}', "La cantidad debe ser un número."),
        ('{"subcontratado": "quizás"}', "Indica si el trabajo es propio o subcontratado."),
        ('{"precio_unitario": 10.5}', "El precio debe ser un número entero de pesos."),
        ("{", "Los datos enviados no son válidos."),
        ("", "Los datos enviados no son válidos."),
    ],
)
def test_datos_mal_formados_dan_un_texto(cliente, analisis, contenido, texto):
    respuesta = cliente.patch(
        f"/analisis/{analisis}/trabajos/T1", content=contenido, headers={"Content-Type": "application/json"}
    )
    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": texto}


def test_cambios_simultaneos_no_se_pierden(cliente, analisis):
    trabajos = ["T1", "T4", "T7", "T9"]
    with ThreadPoolExecutor(len(trabajos)) as hilos:
        respuestas = hilos.map(
            lambda t: cliente.patch(f"/analisis/{analisis}/trabajos/{t}", json={"decision": "aprobada"}), trabajos
        )
        assert [r.status_code for r in respuestas] == [200] * len(trabajos)
    finales = por_id(cliente.get(f"/analisis/{analisis}").json())
    assert [finales[t]["decision"] for t in trabajos] == ["aprobada"] * len(trabajos)


# Caso completo de la spec


def test_caso_de_la_demo_por_http(cliente, analisis):
    datos = {
        "T2": {"precio_unitario": 12_500},
        "T3": {"partida": None, "precio_unitario": 175_000},
        "T5": {"precio_unitario": 48_000},
        "T6": {"precio_unitario": 85_000},
        "T8": {"partida": "3.11.1"},
        "T10": {"cantidad": 4, "precio_unitario": 185_000},
    }
    for trabajo, cambio in datos.items():
        assert cliente.patch(f"/analisis/{analisis}/trabajos/{trabajo}", json=cambio).status_code == 200
    for n in range(1, 11):
        respuesta = cliente.patch(f"/analisis/{analisis}/trabajos/T{n}", json={"decision": "aprobada"})
        assert respuesta.status_code == 200

    cuerpo = cliente.get(f"/analisis/{analisis}").json()
    assert [t["monto"] for t in cuerpo["trabajos"]] == [
        397_600, 350_000, 1_627_500, 798_000, 1_728_000, 2_210_000, 456_000, 1_568_000, 384_000, 740_000,
    ]  # fmt: skip
    assert {
        k: v
        for k, v in cuerpo.items()
        if k
        not in (
            "id", "estado", "error", "grabada", "anexo", "plazo", "bases", "recomendacion", "sugerencia", "ejecucion", "trabajos",
        "cotizaciones", "presupuesto_preliminar",
        )  # fmt: skip
    } == {
        "total_contrato": 1_880_613_260,
        "costo_directo": 10_259_100,
        "gastos_generales": 1_025_910,
        "utilidades": 2_051_820,
        "gastos_generales_porcentaje": 10.0,
        "utilidades_porcentaje": 20.0,
        "total_adicionales": 13_336_830,
        "iva": 2_533_998,
        "total": 15_870_828,
        "porcentaje": 0.71,
    }
    assert cuerpo["cotizaciones"] == {}
    preliminar = cuerpo["presupuesto_preliminar"]
    assert preliminar["costo_directo"] == 10_259_100
    assert preliminar["total_adicionales"] == 13_336_830
    assert preliminar["iva"] == 2_533_998
    assert preliminar["total"] == 15_870_828

    resultado = cliente.patch(
        f"/analisis/{analisis}/plazo",
        json={"dias_agregados": 12, "holgura": 2, "ampliacion": 0},
    ).json()["recomendacion"]
    assert (resultado["estado"], resultado["multa"]["valor"]) == ("no_conviene", 103_433_729)
    resultado = cliente.patch(
        f"/analisis/{analisis}/plazo",
        json={"ampliacion": 10},
    ).json()["recomendacion"]
    assert (resultado["estado"], resultado["multa"]["valor"]) == ("conviene_condiciones", 0)


def test_datos_de_plazo_se_guardan_y_se_recuperan(cliente, analisis):
    cambio = {"dias_agregados": 12, "holgura": 2, "ampliacion": 10}
    respuesta = cliente.patch(f"/analisis/{analisis}/plazo", json=cambio)

    assert respuesta.status_code == 200
    assert respuesta.json()["plazo"] == cambio
    assert cliente.get(f"/analisis/{analisis}").json() == respuesta.json()


@pytest.mark.parametrize(
    "cambio, texto",
    [
        ({"dias_agregados": -1}, "Los días agregados deben ser un entero igual o mayor que cero."),
        ({"holgura": 1.5}, "La holgura debe ser un entero igual o mayor que cero."),
        ({"ampliacion": "2"}, "La ampliación debe ser un entero igual o mayor que cero."),
    ],
)
def test_datos_de_plazo_invalidos_se_rechazan(cliente, analisis, cambio, texto):
    respuesta = cliente.patch(f"/analisis/{analisis}/plazo", json=cambio)

    assert respuesta.status_code == 422
    assert respuesta.json() == {"detail": texto}


def test_datos_de_plazo_no_se_cambian_con_el_presupuesto_aprobado(cliente, analisis):
    persistencia.modificar(
        analisis,
        lambda datos: datos
        | {"anexo": {"estado": "aprobado", "documento_numero": "A-1", "documento_fecha": "2026-12-20"}},
    )
    respuesta = cliente.patch(f"/analisis/{analisis}/plazo", json={"dias_agregados": 12})

    assert respuesta.status_code == 409
    assert "presupuesto está aprobado" in respuesta.json()["detail"]


def test_analisis_antiguos_abren_con_faltan_datos(cliente):
    contrato = crear_contrato_demo().model_dump(mode="json")
    contrato.pop("gastos_generales_porcentaje")
    contrato.pop("utilidades_porcentaje")
    persistencia.guardar({
        "id": "anterior",
        "estado": "listo",
        "error": None,
        "contrato": contrato,
        "registros": [Registro(extraido=t).model_dump(mode="json") for t in crear_trabajos_demo()],
    })

    respuesta = cliente.get("/analisis/anterior")

    assert respuesta.status_code == 200
    assert respuesta.json()["plazo"] == {"dias_agregados": None, "holgura": None, "ampliacion": None}
    assert respuesta.json()["recomendacion"]["estado"] == "faltan_datos"
    assert "reglas de multa" in " ".join(respuesta.json()["recomendacion"]["faltantes"])
    assert (
        respuesta.json()["gastos_generales_porcentaje"],
        respuesta.json()["utilidades_porcentaje"],
    ) == (10, 20)
