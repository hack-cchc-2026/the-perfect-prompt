"""Flujo completo por HTTP con los documentos de ejemplo y un modelo falso."""

from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook
from fastapi.testclient import TestClient

from agent.bases import ReglaExtraida, ResultadoBases
from agent.extractor import ResultadoExtraccion
from agent.provider import ErrorProveedor
from app import analizar, persistencia, rutas
from app.main import app
from domain.modelos import Cita, TrabajoExtraido

MUESTRA = Path("data/sample")
CONTRATO = MUESTRA / "presupuesto-centro-cultural.xlsx"
PETICION = MUESTRA / "peticion-escenario.pdf"
ESPECIFICACIONES = MUESTRA / "especificaciones-centro-cultural.pdf"
BASES = MUESTRA / "bases-centro-cultural.pdf"

REGLAS = ResultadoBases(reglas=[
    ReglaExtraida(nombre=nombre, valor=valor, fragmento=fragmento, pagina=pagina)
    for nombre, valor, fragmento, pagina in [
        ("dias_tramo_inicial", 5, "los primeros 5 días", 2),
        ("tasa_tramo_inicial_por_mil", 1, "una multa de 1 ‰", 2),
        ("tasa_desde_sexto_porcentaje", 1, "la multa será de 1 %", 2),
        ("tope_porcentaje", 30, "no podrá superar el 30 %", 2),
        ("tope_aumento_porcentaje", 20, "no podrán superar el 20 %", 2),
        ("garantia_porcentaje", 5, "fiel cumplimiento será de 5 %", 1),
    ]
])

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
    def __init__(self, respuesta=None, bases=REGLAS):
        self.respuesta = respuesta or ResultadoExtraccion(trabajos=[PINTURA])
        self.bases = bases
        self.prompts = []

    def generar(self, prompt, esquema):
        self.prompts.append(prompt)
        respuesta = self.bases if esquema is ResultadoBases else self.respuesta
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta.model_copy(deep=True)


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
    "campo, texto", [("contrato", "Excel"), ("peticion_archivo", "La solicitud"), ("especificaciones", "Las espec"), ("bases", "Las bases")]
)
def test_un_documento_danado_dice_cual_es(entorno, tmp_path, campo, texto):
    archivos = {
        "contrato": CONTRATO, "peticion_archivo": PETICION, "especificaciones": ESPECIFICACIONES, "bases": BASES,
    }  # fmt: skip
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


# Reglas desde las bases

SIN_BASES = {"contrato": CONTRATO, "peticion_archivo": PETICION, "especificaciones": ESPECIFICACIONES}
CON_BASES = SIN_BASES | {"bases": BASES}


def decidir(cuerpo, **plazo):
    """Aprueba el trabajo, ingresa el plazo y devuelve el análisis."""
    cliente = TestClient(app)
    ruta = f"/analisis/{cuerpo['id']}"
    assert cliente.patch(f"{ruta}/trabajos/t1", json={"decision": "aprobada"}).status_code == 200
    return cliente.patch(f"{ruta}/plazo", json=plazo).json()


def control_del_excel(cuerpo) -> dict:
    contenido = TestClient(app).get(f"/analisis/{cuerpo['id']}/solicitud").content
    return {f[0].value: f[1].value for f in load_workbook(BytesIO(contenido))["Control Bases"].iter_rows(max_col=2)}


def sin_regla(nombre, reemplazo=None):
    reglas = [r for r in REGLAS.reglas if r.nombre != nombre]
    return ResultadoBases(reglas=reglas + ([reemplazo] if reemplazo else []))


def test_con_bases_recomienda_con_sus_reglas_y_muestra_las_citas(entorno):
    cuerpo = decidir(entorno(Modelo(), CON_BASES), dias_agregados=12, holgura=2, ampliacion=0)
    recomendacion = cuerpo["recomendacion"]
    assert (recomendacion["estado"], recomendacion["multa"]["valor"]) == ("no_conviene", 103_433_729)
    assert "las bases" in recomendacion["multa"]["origen"]
    assert "las bases" in recomendacion["tope_aumento"]["origen"]
    assert cuerpo["bases"]["error"] is None
    reglas = {r["nombre"]: (r["valor"], r["cita"]["fragmento"], r["cita"]["pagina"]) for r in cuerpo["bases"]["reglas"]}
    assert reglas["tope_porcentaje"] == (30, "no podrá superar el 30 %", 2)
    assert len(reglas) == 6


def test_sin_bases_funciona_sin_recomendacion_y_explica_por_que(entorno):
    modelo = Modelo()
    cuerpo = entorno(modelo, SIN_BASES)
    assert len(modelo.prompts) == 1
    cuerpo = decidir(cuerpo, dias_agregados=12, holgura=2, ampliacion=0)
    assert (cuerpo["bases"], cuerpo["recomendacion"]["estado"]) == (None, "faltan_datos")
    assert "no se cargaron las bases" in " ".join(cuerpo["recomendacion"]["faltantes"])
    control = control_del_excel(cuerpo)
    assert control["Tope de aumento del contrato"] == 0.2
    assert control["Complemento de la garantía de fiel cumplimiento (5 % del presupuesto con IVA)"]


@pytest.mark.parametrize(
    "nombre, texto", [("tope_porcentaje", "tope de multa"), ("tope_aumento_porcentaje", "tope de aumento")]
)
def test_si_falta_una_regla_necesaria_dice_cual(entorno, nombre, texto):
    cuerpo = decidir(entorno(Modelo(bases=sin_regla(nombre)), CON_BASES), dias_agregados=1, holgura=0, ampliacion=0)
    assert cuerpo["recomendacion"]["estado"] == "faltan_datos"
    assert [f for f in cuerpo["recomendacion"]["faltantes"] if texto in f]
    assert len(cuerpo["recomendacion"]["faltantes"]) == 1


def test_sin_garantia_hay_recomendacion_y_el_excel_la_deja_por_completar(entorno):
    cuerpo = entorno(Modelo(bases=sin_regla("garantia_porcentaje")), CON_BASES)
    cuerpo = decidir(cuerpo, dias_agregados=0, holgura=0, ampliacion=0)
    assert cuerpo["recomendacion"]["estado"] == "conviene"
    control = control_del_excel(cuerpo)
    rotulo = "Complemento de la garantía de fiel cumplimiento (porcentaje no encontrado en las bases)"
    assert rotulo in control and control[rotulo] is None


def test_si_el_modelo_falla_con_las_bases_los_trabajos_igual_se_muestran(entorno):
    cuerpo = entorno(Modelo(bases=ErrorProveedor("Se agotó la cuota.")), CON_BASES)
    assert (cuerpo["estado"], len(cuerpo["trabajos"]), cuerpo["bases"]["error"]) == ("listo", 1, "Se agotó la cuota.")
    cuerpo = decidir(cuerpo, dias_agregados=0, holgura=0, ampliacion=0)
    assert cuerpo["recomendacion"]["estado"] == "faltan_datos"
    assert "no se pudieron leer las bases" in " ".join(cuerpo["recomendacion"]["faltantes"])
    # Las bases pueden decir otra cosa: el Excel no supone los porcentajes habituales.
    assert control_del_excel(cuerpo)["Tope de aumento del contrato (no encontrado en las bases)"] is None


def test_el_control_usa_el_tope_y_la_garantia_de_las_bases(entorno, tmp_path, monkeypatch):
    textos = ["Los aumentos no podrán superar el 12,5 %. La garantía de fiel cumplimiento será de 8 %."]
    leer = analizar.leer_pdf
    monkeypatch.setattr(analizar, "leer_pdf", lambda ruta: textos if ruta.name == "bases.pdf" else leer(ruta))
    reglas = ResultadoBases(reglas=[
        ReglaExtraida(nombre="tope_aumento_porcentaje", valor=12.5, fragmento="no podrán superar el 12,5 %", pagina=1),
        ReglaExtraida(nombre="garantia_porcentaje", valor=8, fragmento="fiel cumplimiento será de 8 %", pagina=1),
    ])
    control = control_del_excel(decidir(entorno(Modelo(bases=reglas), CON_BASES), dias_agregados=0))
    assert control["Tope de aumento del contrato"] == 0.125
    assert any(str(c).startswith("¿Dentro del tope de 12,5 %?") for c in control)
    assert "*8" in control["Complemento de la garantía de fiel cumplimiento (8 % del presupuesto con IVA)"]


def test_las_bases_deben_estar_en_pdf():
    respuesta = TestClient(app).post(
        "/analisis",
        files={"contrato": ("c.xlsx", b"x"), "bases": ("bases.docx", b"x")},
        data={"peticion": "x"},
    )
    assert respuesta.status_code == 400
    assert "las bases" in respuesta.json()["detail"]
