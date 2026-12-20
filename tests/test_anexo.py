import re
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app import persistencia
from ejemplo_demo import crear_contrato_demo, crear_trabajos_demo
from app.main import app
from domain.modelos import Cita, ContratoLeido, Partida, TrabajoExtraido
from domain.reglas import Cambio, Registro, aplicar_cambio, resumir
from output.anexo import SinTrabajosAprobados, generar_anexo

TIPO_EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TOTALES = {
    "costo_directo": "TOTAL COSTO DIRECTO",
    "gastos_generales": "Gastos generales (10 %)",
    "utilidades": "Utilidades (20 %)",
    "total_adicionales": "TOTAL NETO",
    "iva": "IVA (19 %)",
    "total": "TOTAL",
}

# Verificador: openpyxl no calcula, así que los tests evalúan las fórmulas del anexo.


def redondear(valor, decimales):
    # Excel redondea sobre 15 dígitos significativos.
    exacto = Decimal(f"{valor:.15g}").quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    return float(exacto) if decimales else int(exacto)


def numeros(rango):
    return [v for v in rango if isinstance(v, (int, float))]


def evaluar(hoja, celda):
    celda = hoja[celda]
    if celda.data_type != "f":
        return celda.value

    def ref(titulo, desde, hasta):
        otra = hoja.parent[titulo or hoja.title]
        if hasta is None:
            valor = evaluar(otra, desde)
            return 0 if valor is None else valor
        return [evaluar(otra, c.coordinate) for fila in otra[f"{desde}:{hasta}"] for c in fila]

    funciones = {
        "ref": ref,
        "ROUND": redondear,
        "SUM": lambda rango: sum(numeros(rango)),
        "COUNT": lambda rango: len(numeros(rango)),
    }
    return eval(a_python(celda.value[1:]), {"__builtins__": {}, **funciones})


def a_python(formula):
    """Traduce el subconjunto de Excel que usa el anexo; IF va siempre al comienzo de la expresión."""
    if formula.startswith('"'):
        return formula
    if formula.startswith("IF("):
        condicion, si, no = map(a_python, argumentos(formula[3:-1]))
        return f"(({si}) if ({condicion}) else ({no}))"
    formula = re.sub(r"(?<![<>])=", "==", formula)
    return re.sub(r"(?:(\w+)!)?([A-Z]+\d+)(?::([A-Z]+\d+))?", lambda m: f"ref{m.groups()!r}", formula)


def argumentos(texto):
    partes, nivel = [""], 0
    for letra in texto:
        nivel += (letra == "(") - (letra == ")")
        if letra == "," and nivel == 0:
            partes.append("")
        else:
            partes[-1] += letra
    return partes


def abrir(datos: bytes):
    return load_workbook(BytesIO(datos))


def fila_de(hoja, texto, columna="A"):
    return next(c.row for c in hoja[columna] if isinstance(c.value, str) and c.value.startswith(texto))


def totales(libro):
    hoja = libro["General"]
    filas = {c.value: c.row for c in hoja["B"]}
    return {k: evaluar(hoja, f"F{filas[v]}") for k, v in TOTALES.items()}


def control(libro, concepto):
    hoja = libro["Control Bases"]
    return evaluar(hoja, f"B{fila_de(hoja, concepto)}")


def textos(hoja):
    return " ".join(c.value for fila in hoja.iter_rows() for c in fila if isinstance(c.value, str))


def registro(n, cantidad=1.0, precio=1000, decision="aprobada", **datos) -> Registro:
    campos = {
        "descripcion": f"Trabajo {n}",
        "capitulo": "Obra gruesa",
        "unidad": "m2",
        "tipo_cantidad": "adicional",
        "motivo": "x",
        "citas": [Cita(documento="p.pdf", fragmento="x")],
        **datos,
    }
    r = Registro(extraido=TrabajoExtraido(id=f"T{n}", cantidad=cantidad, **campos), decision=decision)
    r.correccion.precio_unitario = precio
    return r


def contrato(total_neto=1_000_000, partidas=(), **datos) -> ContratoLeido:
    return ContratoLeido(partidas=list(partidas), total_neto=total_neto, **datos)


@pytest.fixture
def caso_demo():
    """Caso completo de la spec, con todo resuelto y aprobado."""
    datos = crear_contrato_demo()
    cambios = {
        "T2": {"precio_unitario": 12_500},
        "T3": {"partida": None, "precio_unitario": 175_000},
        "T5": {"precio_unitario": 48_000},
        "T6": {"precio_unitario": 85_000},
        "T8": {"partida": "3.11.1"},
        "T10": {"cantidad": 4, "precio_unitario": 185_000},
    }
    registros = [
        aplicar_cambio(Registro(extraido=t), Cambio(decision="aprobada", **cambios.get(t.id, {})), datos.partidas)
        for t in crear_trabajos_demo()
    ]
    return datos, registros


# Hoja General


def test_caso_de_la_spec(caso_demo):
    libro = abrir(generar_anexo(*caso_demo))
    assert libro.sheetnames == ["General", "Control Bases"]
    assert totales(libro) == {
        "costo_directo": 10_259_100,
        "gastos_generales": 1_025_910,
        "utilidades": 2_051_820,
        "total_adicionales": 13_336_830,
        "iva": 2_533_998,
        "total": 15_870_828,
    }
    assert round(control(libro, "Porcentaje") * 100, 2) == 0.71
    assert control(libro, "¿Dentro del tope") == "Sí"
    assert control(libro, "Complemento de la garantía") == 793_541


def test_porcentajes_del_contrato_cambian_rotulos_y_formulas(caso_demo):
    datos, registros = caso_demo
    datos.gastos_generales_porcentaje = Decimal("12.5")
    datos.utilidades_porcentaje = Decimal("7.25")

    libro = abrir(generar_anexo(datos, registros))
    hoja = libro["General"]
    fila_generales = fila_de(hoja, "Gastos generales", "B")
    fila_utilidades = fila_de(hoja, "Utilidades", "B")
    esperado = resumir(
        registros,
        datos.partidas,
        datos.total_neto,
        gastos_generales_porcentaje=Decimal("12.5"),
        utilidades_porcentaje=Decimal("7.25"),
    )

    assert hoja[f"B{fila_generales}"].value == "Gastos generales (12,5 %)"
    assert hoja[f"B{fila_utilidades}"].value == "Utilidades (7,25 %)"
    assert evaluar(hoja, f"F{fila_generales}") == esperado.gastos_generales
    assert evaluar(hoja, f"F{fila_utilidades}") == esperado.utilidades


def test_encabezado_copia_lo_leido_y_marca_lo_que_falta(caso_demo):
    hoja = abrir(generar_anexo(*caso_demo))["General"]
    valores = {hoja[f"A{n}"].value: hoja[f"B{n}"] for n in range(2, 8)}
    assert valores["PROYECTO"].value == "Centro cultural - DEMO SIMULADA"
    for rotulo in ("MANDANTE", "DIRECCIÓN", "OBRA EXTRAORDINARIA", "PRESUPUESTO N°", "FECHA"):
        assert valores[rotulo].value == "Por completar"
        assert valores[rotulo].fill.fgColor.rgb != valores["PROYECTO"].fill.fgColor.rgb


def test_los_totales_son_formulas_y_se_recalculan(caso_demo):
    datos, registros = caso_demo
    libro = abrir(generar_anexo(datos, registros))
    hoja = libro["General"]
    fila = fila_de(hoja, "Trazado y niveles", "B")
    assert all(hoja[f"F{n}"].data_type == "f" for n in [fila, *(fila_de(hoja, t, "B") for t in TOTALES.values())])
    assert libro.calculation.fullCalcOnLoad
    hoja[f"D{fila}"] = 100
    registros[0] = aplicar_cambio(registros[0], Cambio(cantidad=100, decision="aprobada"), datos.partidas)
    esperado = resumir(registros, datos.partidas, datos.total_neto)
    assert totales(libro) == {k: getattr(esperado, k) for k in TOTALES}


@pytest.mark.parametrize(
    "lineas",
    [
        [(0.145, 100)],
        [(1.005, 100), (2.675, 100)],
        [(0.5, 1), (0.5, 1), (0.5, 1)],
        [(9.333, 1777), (0.07, 14_350), (11.2, 139_999)],
        [(1, 5)],
        [(1, 35)],
    ],
)
def test_los_totales_coinciden_al_peso_con_decimales(lineas):
    registros = [registro(i, c, p) for i, (c, p) in enumerate(lineas)]
    libro = abrir(generar_anexo(contrato(), registros))
    esperado = resumir(registros, [], 1_000_000)
    assert totales(libro) == {k: getattr(esperado, k) for k in TOTALES}
    assert control(libro, "Complemento de la garantía") == esperado.garantia_complementaria


def test_agrupa_por_capitulo_aunque_falte_o_se_repita():
    registros = [
        registro(1, capitulo="Obra gruesa"),
        registro(2, capitulo=None),
        registro(3, capitulo="Terminaciones"),
        registro(4, capitulo=" obra  gruesa "),
        registro(5, capitulo="  "),
    ]
    libro = abrir(generar_anexo(contrato(), registros))
    hoja = libro["General"]
    inicio = fila_de(hoja, "Ítem") + 1
    filas = [(hoja[f"A{n}"].value, hoja[f"B{n}"].value) for n in range(inicio, inicio + 8)]
    assert filas == [
        ("1", "Obra gruesa"), ("1.1", "Trabajo 1"), ("1.2", "Trabajo 4"),
        ("2", "Sin capítulo"), ("2.1", "Trabajo 2"), ("2.2", "Trabajo 5"),
        ("3", "Terminaciones"), ("3.1", "Trabajo 3"),
    ]  # fmt: skip
    assert totales(libro)["costo_directo"] == 5000


def test_solo_el_precio_del_contrato_lleva_nota_con_su_item(caso_demo):
    hoja = abrir(generar_anexo(*caso_demo))["General"]
    assert "1.5.1" in hoja[f"E{fila_de(hoja, 'Trazado y niveles', 'B')}"].comment.text
    assert hoja[f"E{fila_de(hoja, 'Deck WPC', 'B')}"].comment is None
    assert "sin nota es un precio convenido" in textos(hoja)


def test_incluye_solo_lo_aprobado_y_con_precio():
    registros = [
        registro(1),
        registro(2, decision="pendiente"),
        registro(3, decision="descartada"),
        registro(4, precio=None),
        registro(5, cantidad=None),
    ]
    libro = abrir(generar_anexo(contrato(), registros))
    assert re.findall(r"Trabajo \d", textos(libro["General"])) == ["Trabajo 1"]
    assert totales(libro)["costo_directo"] == 1000


@pytest.mark.parametrize("registros", [[], [registro(1, decision="pendiente")], [registro(1, precio=None)]])
def test_sin_trabajos_aprobados_explica_que_falta(registros):
    with pytest.raises(SinTrabajosAprobados, match="Aprueba al menos un trabajo"):
        generar_anexo(contrato(), registros)


def test_los_textos_ajenos_nunca_son_formulas():
    malo = '=HYPERLINK("http://x","y")'
    partida = Partida(codigo="=1+1", descripcion="=2+2\x07", unidad="=A1", cantidad=1, precio_unitario=10)
    datos = contrato(partidas=[partida], mandante=malo, proyecto="+1\x00", direccion="#N/A")
    registros = [
        registro(1, descripcion=malo, capitulo="=3+3", unidad="@x"),
        registro(2, descripcion="a\x0bb\ufffe\nc", capitulo="=3+3", partida="=1+1", unidad="=A1", precio=None),
    ]
    libro = abrir(generar_anexo(datos, registros))
    hoja = libro["General"]
    assert [hoja[f"B{n}"].value for n in (2, 3, 4)] == [malo, "+1", "#N/A"]
    for celda in ("B2", "B3", "B4", f"B{fila_de(hoja, malo, 'B')}", f"C{fila_de(hoja, 'a b', 'B')}"):
        assert hoja[celda].data_type == "s", celda
        assert hoja[celda].quotePrefix == (hoja[celda].value[0] in "=+-@"), celda
    formulas = {c.column_letter for fila in hoja.iter_rows() for c in fila if c.data_type == "f"}
    assert formulas == {"F"}
    nota = hoja[f"E{fila_de(hoja, 'a b', 'B')}"].comment.text
    assert "=1+1" in nota and "\x07" not in nota
    assert totales(libro)["costo_directo"] == 1010


# Hoja Control Bases


@pytest.mark.parametrize(
    "plazo, aumento, esperado",
    [
        (None, None, "Por completar"),
        (420, None, "Por completar"),
        (None, 0, "Por completar"),
        (420, 0, 420),
        (420, 30, 450),
        (0, 0, 0),
    ],
)
def test_nuevo_plazo(caso_demo, plazo, aumento, esperado):
    libro = abrir(generar_anexo(*caso_demo))
    hoja = libro["Control Bases"]
    celdas = [hoja[f"B{fila_de(hoja, t)}"] for t in ("Plazo del contrato", "Aumento de plazo")]
    assert [c.value for c in celdas] == [None, None]
    celdas[0].value, celdas[1].value = plazo, aumento
    assert control(libro, "Nuevo plazo") == esperado


@pytest.mark.parametrize("costo, dentro", [(1000, True), (1001, False)])
def test_el_tope_compara_netos_y_el_limite_exacto_esta_dentro(costo, dentro):
    # 1000 de costo directo son 1300 netos: justo el 20 % de 6500.
    registros = [registro(1, precio=costo)]
    libro = abrir(generar_anexo(contrato(6500), registros))
    assert (control(libro, "¿Dentro del tope") == "Sí") is dentro
    assert resumir(registros, [], 6500).supera_tope is not dentro


def test_sin_total_del_contrato_no_hay_porcentaje():
    libro = abrir(generar_anexo(contrato(0), [registro(1)]))
    assert control(libro, "Porcentaje") == control(libro, "¿Dentro del tope") == "Por completar"


def test_avisa_supuestos_y_lo_que_falta_gestionar(caso_demo):
    hoja = abrir(generar_anexo(*caso_demo))["Control Bases"]
    gestiones = {
        "Informe técnico del ITO y de la Secretaría de Planificación": "30",
        "Aprobación del mandante por acto administrativo": "29 a",
        "Aviso por escrito al Ministerio": "29 e",
        "Garantía complementaria dentro de 10 días hábiles": "15.2",
        "Aumentos anteriores": "29 y 30",
    }
    for texto, punto in gestiones.items():
        assert hoja[f"B{fila_de(hoja, texto)}"].value == punto
    assert "supone que no hay aumentos anteriores" in textos(hoja)
    assert "no modifique el diseño original" in textos(hoja)


# Descarga


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setattr(persistencia, "RUTA_DB", tmp_path / "prueba.sqlite3")
    return TestClient(app)


def guardar(estado="listo", caso=None):
    datos, registros = caso or (None, [])
    persistencia.guardar(
        {
            "id": "a1",
            "estado": estado,
            "error": None,
            "contrato": datos and datos.model_dump(mode="json"),
            "registros": [r.model_dump(mode="json") for r in registros],
        }
    )


def test_descarga_con_los_mismos_totales_de_la_pantalla(cliente, caso_demo):
    guardar(caso=caso_demo)
    respuesta = cliente.get("/analisis/a1/solicitud")
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"] == TIPO_EXCEL
    disposicion = unquote(respuesta.headers["content-disposition"])
    assert disposicion.startswith("attachment") and "presupuesto.xlsx" in disposicion
    pantalla = cliente.get("/analisis/a1").json()
    assert totales(abrir(respuesta.content)) == {k: pantalla[k] for k in TOTALES}


def test_descargar_un_analisis_inexistente(cliente):
    respuesta = cliente.get("/analisis/no-existe/solicitud")
    assert (respuesta.status_code, respuesta.json()) == (404, {"detail": "Análisis no encontrado."})


@pytest.mark.parametrize("estado, texto", [("procesando", "todavía se está procesando"), ("error", "terminó con un error")])
def test_descargar_un_analisis_que_no_esta_listo(cliente, estado, texto):
    guardar(estado)
    respuesta = cliente.get("/analisis/a1/solicitud")
    assert respuesta.status_code == 409
    assert texto in respuesta.json()["detail"]


def test_descargar_sin_trabajos_aprobados(cliente):
    guardar(caso=(contrato(), [registro(1, decision="pendiente")]))
    respuesta = cliente.get("/analisis/a1/solicitud")
    assert respuesta.status_code == 409
    assert "Aprueba al menos un trabajo" in respuesta.json()["detail"]


def test_un_trabajo_sin_precio_no_entra_en_el_presupuesto_hasta_tenerlo(cliente):
    sin_precio = registro(2, cantidad=3, precio=None, decision="pendiente")
    guardar(caso=(contrato(), [registro(1), sin_precio]))
    ruta = "/analisis/a1/trabajos/T2"

    def trabajos_y_costo():
        libro = abrir(cliente.get("/analisis/a1/solicitud").content)
        return re.findall(r"Trabajo \d", textos(libro["General"])), totales(libro)["costo_directo"]

    trabajo = cliente.get("/analisis/a1").json()["trabajos"][1]
    assert (trabajo["monto"], trabajo["faltantes"]) == (None, ["precio_unitario"])
    rechazo = cliente.patch(ruta, json={"decision": "aprobada"})
    assert rechazo.status_code == 400
    assert "sin monto" in rechazo.json()["detail"]
    assert trabajos_y_costo() == (["Trabajo 1"], 1000)

    assert cliente.patch(ruta, json={"precio_unitario": 500, "decision": "aprobada"}).status_code == 200
    assert trabajos_y_costo() == (["Trabajo 1", "Trabajo 2"], 2500)
