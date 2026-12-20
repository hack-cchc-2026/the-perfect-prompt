"""Deja la base como si la persona ya hubiera usado AnexOS: 4 obras y 7 solicitudes en distintos estados.

Uso (desde la raíz del repo):
    .venv/bin/python scripts/sembrar_demo.py            # escribe data/analisis.sqlite3
    .venv/bin/python scripts/sembrar_demo.py --db /ruta # otra base

Si la base ya existe, se guarda una copia al lado y se parte de cero. No llama a Gemini: los trabajos
extraídos están escritos a mano con citas del texto real de cada solicitud, y las correcciones, el
historial y las aprobaciones pasan por las mismas funciones de dominio que usa la API.
Los IDs son fijos, así que los enlaces `#id/paso` de la demo no cambian entre siembras.
"""

import argparse
import json
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app import persistencia  # noqa: E402
from app.persistencia import AlmacenAnalisis  # noqa: E402
from domain.bases import NOMBRES_REGLAS, UNIDADES, Bases, ReglaBases  # noqa: E402
from domain.modelos import Cita, Duda, TrabajoExtraido  # noqa: E402
from domain.recomendacion import DatosPlazo  # noqa: E402
from domain.reglas import Cambio, Registro  # noqa: E402
from domain.seguimiento import CambioAnexo, Seguimiento, cambiar_anexo, corregir_trabajo  # noqa: E402
from ingest.excel_reader import leer_presupuesto  # noqa: E402

MUESTRA = RAIZ / "data" / "sample"
DEMO = RAIZ / "data" / "demo"
UTC = timezone.utc


def hora(dia: int, h: int, m: int = 0) -> datetime:
    return datetime(2026, 12, dia, h, m, tzinfo=UTC)


# --- Obras ---------------------------------------------------------------------------------------

# El orden importa: la lista de obras parte por la última guardada, y la demo parte por Quebrada Clara.
OBRAS = {
    "bodega-pudahuel": {
        "creada": hora(2, 8, 55),
        "contrato": DEMO / "presupuesto-bodega-pudahuel.xlsx",
        "especificaciones": DEMO / "especificaciones-bodega-pudahuel.pdf",
        "bases": DEMO / "bases-bodega-pudahuel.pdf",
    },
    "los-aromos": {
        "creada": hora(4, 16, 30),
        "contrato": DEMO / "presupuesto-los-aromos.xlsx",
        "especificaciones": DEMO / "especificaciones-los-aromos.pdf",
        "bases": DEMO / "bases-los-aromos.pdf",
    },
    "romeral": {
        "creada": hora(6, 11, 5),
        "contrato": DEMO / "presupuesto-romeral.xlsx",
        "especificaciones": DEMO / "especificaciones-romeral.pdf",
        "bases": DEMO / "bases-romeral.pdf",
    },
    "quebrada-clara": {
        "creada": hora(8, 9, 40),
        "contrato": MUESTRA / "presupuesto-centro-cultural.xlsx",
        "especificaciones": MUESTRA / "especificaciones-centro-cultural.pdf",
        "bases": MUESTRA / "bases-centro-cultural.pdf",
    },
}

# Reglas de las bases de cada obra: (valor, fragmento citado, página). Las de Quebrada Clara y Los Aromos
# están en los PDF de la demo; las de Romeral, en las bases reales (puntos 15.2, 19 y 29).
REGLAS = {
    "quebrada-clara": {
        "dias_tramo_inicial": (5, "durante los primeros 5 días", 2),
        "tasa_tramo_inicial_por_mil": (1, "una multa de 1 ‰ del valor neto del contrato por cada día corrido de atraso durante los primeros 5 días.", 2),
        "tasa_desde_sexto_porcentaje": (1, "la multa será de 1 % del valor neto del contrato por cada día corrido.", 2),
        "tope_porcentaje": (30, "El total de las multas no podrá superar el 30 % del valor neto del contrato.", 2),
        "tope_aumento_porcentaje": (20, "Los aumentos y obras extraordinarias, sumados, no podrán superar el 20 % del valor neto del contrato original.", 2),
        "garantia_porcentaje": (5, "La garantía de fiel cumplimiento será de 5 % del valor del contrato", 1),
    },
    "romeral": {
        "dias_tramo_inicial": (5, "durante los primeros 5 días corridos de atraso", 21),
        "tasa_tramo_inicial_por_mil": (1, "equivalente al uno por mil (1‰) diario aplicado sobre el monto total del contrato durante los primeros 5 días corridos de atraso", 21),
        "tasa_desde_sexto_porcentaje": (1, "y al uno por ciento (1%) diario a contar del día 6 de atraso en adelante", 21),
        "tope_porcentaje": (30, "El monto total de las multas aplicadas no podrá superar el 30% del monto total del contrato.", 21),
        "tope_aumento_porcentaje": (20, "Se considera aumento de obras por un máximo del 20% del valor adjudicado", 26),
        "garantia_porcentaje": (5, "Garantía por fiel cumplimiento de contrato, equivalente al 5% del monto contratado", 19),
    },
    "los-aromos": {
        "dias_tramo_inicial": (3, "durante los primeros 3 días", 1),
        "tasa_tramo_inicial_por_mil": (2, "una multa de 2 ‰ del valor neto del contrato por cada día corrido de atraso durante los primeros 3 días", 1),
        "tasa_desde_sexto_porcentaje": (0.5, "la multa será de 0,5 % del valor neto del contrato por cada día corrido", 1),
        "tope_porcentaje": (15, "El total de las multas no podrá superar el 15 % del valor neto del contrato.", 1),
        "tope_aumento_porcentaje": (25, "no podrán superar el 25 % del valor neto del contrato original", 1),
        "garantia_porcentaje": (5, "La garantía de fiel cumplimiento será de 5 % del valor del subcontrato", 1),
    },
    "bodega-pudahuel": {
        "dias_tramo_inicial": (7, "durante los primeros 7 días", 1),
        "tasa_tramo_inicial_por_mil": (3, "una multa de 3 ‰ del valor neto del contrato por cada día corrido de atraso durante los primeros 7 días", 1),
        "tasa_desde_sexto_porcentaje": (0.8, "la multa será de 0,8 % del valor neto del contrato por cada día corrido", 1),
        "tope_porcentaje": (20, "El total de las multas no podrá superar el 20 % del valor neto del contrato.", 1),
        "tope_aumento_porcentaje": (15, "no podrán superar el 15 % del valor neto del contrato original", 1),
        "garantia_porcentaje": (10, "La garantía de fiel cumplimiento será de 10 % del valor del contrato", 1),
    },
}


def bases_de(obra: str) -> Bases:
    return Bases(reglas=[
        ReglaBases(
            nombre=nombre,
            unidad=UNIDADES[nombre],
            valor=float(REGLAS[obra][nombre][0]),
            cita=Cita(documento="bases", fragmento=REGLAS[obra][nombre][1], pagina=REGLAS[obra][nombre][2]),
        )
        for nombre in NOMBRES_REGLAS
    ])


# --- Trabajos ------------------------------------------------------------------------------------


def peticion(texto: str, pagina: int = 1) -> Cita:
    return Cita(documento="peticion", fragmento=texto, pagina=pagina)


def contrato_(obra, codigo: str) -> Cita:
    partida = next(p for p in obra.partidas if p.codigo == codigo)
    return Cita(documento="contrato", fragmento=partida.descripcion)


def trabajo(id, descripcion, capitulo, partida, cantidad, unidad, tipo, motivo, citas, dudas=()):
    return TrabajoExtraido(
        id=id, descripcion=descripcion, capitulo=capitulo, partida=partida, cantidad=cantidad, unidad=unidad,
        tipo_cantidad=tipo, motivo=motivo, citas=list(citas), dudas=list(dudas),
    )


def escenario_exterior() -> list[TrabajoExtraido]:
    """Lo que contestó Gemini a la solicitud del escenario: ya está grabado en data/sample."""
    grabado = json.loads((MUESTRA / "respuesta-grabada.json").read_text(encoding="utf-8"))
    return [TrabajoExtraido.model_validate(t) for t in next(r for r in grabado.values() if len(r.get("trabajos", [])) == 10)["trabajos"]]


def solicitudes() -> list[dict]:
    """Cada solicitud: obra, título, fecha, trabajos, lo que hizo la persona y cómo quedó el anexo."""
    qc = leer_presupuesto(OBRAS["quebrada-clara"]["contrato"])
    ro = leer_presupuesto(OBRAS["romeral"]["contrato"])
    la = leer_presupuesto(OBRAS["los-aromos"]["contrato"])
    bo = leer_presupuesto(OBRAS["bodega-pudahuel"]["contrato"])

    aprobar = lambda *ids: [(i, Cambio(decision="aprobada")) for i in ids]  # noqa: E731

    return [
        # 1. Quebrada Clara: el caso principal de la demo, ya cerrado con el mandante.
        {
            "obra": "quebrada-clara",
            "titulo": "Escenario exterior en el patio",
            "creada": hora(14, 10, 20),
            "trabajos": escenario_exterior(),
            "acciones": [
                ("t3", Cambio(partida="2.1.2")), *aprobar("t3"),
                ("t8", Cambio(partida="3.11.1")), *aprobar("t8"),
                ("t2", Cambio(precio_unitario=48_000)), *aprobar("t2"),
                ("t5", Cambio(precio_unitario=64_000)), *aprobar("t5"),
                ("t6", Cambio(precio_unitario=79_500)), *aprobar("t6"),
                *aprobar("t1", "t4", "t7", "t9"),
                ("t10", Cambio(decision="descartada")),
                ("t5", Cambio(subcontratado=True)),
                ("t6", Cambio(subcontratado=True)),
            ],
            "plazo": DatosPlazo(dias_agregados=14, holgura=6, ampliacion=8),
            "anexo": CambioAnexo(estado="aprobado", documento_numero="Decreto Alcaldicio N° 1.482", documento_fecha=date(2026, 12, 17)),
        },
        # 2. Quebrada Clara: la solicitud de ayer, a medio revisar.
        {
            "obra": "quebrada-clara",
            "titulo": "Accesibilidad universal en baños y pasillos",
            "creada": hora(18, 15, 45),
            "trabajos": [
                trabajo("t1", "Barras de apoyo adicionales en baños de accesibilidad universal", "Accesibilidad", "3.15.5", 4, "Unid", "adicional",
                        "Pide 4 barras de accesibilidad universal más; el ítem 3.15.5 del contrato las cubre.",
                        [peticion("Instalar 4 barras de accesibilidad universal adicionales en los baños del segundo piso."), contrato_(qc, "3.15.5")]),
                trabajo("t2", "Barra de apoyo en pasillos de circulación", "Accesibilidad", "3.11.3", 18, "ml", "adicional",
                        "Pide 18 ml de barra de apoyo en pasillos; coincide con el ítem 3.11.3.",
                        [peticion("Barra de apoyo continua en pasillos de circulación: 18 ml."), contrato_(qc, "3.11.3")]),
                trabajo("t3", "Cierrapuertas en puertas de baños accesibles", "Accesibilidad", "3.10.4", 20, "Unid", "total",
                        "La solicitud dice que deben quedar 20 cierrapuertas en total; el contrato ya trae 14.",
                        [peticion("Las puertas de baños y salas deben quedar con 20 cierrapuertas en total."), contrato_(qc, "3.10.4")]),
                trabajo("t4", "Señalética podotáctil en accesos y escalera", "Accesibilidad", None, 60, "ml", "adicional",
                        "No hay un ítem de señalética podotáctil en el contrato: es una partida nueva con precio por convenir.",
                        [peticion("Señalética podotáctil en accesos y escalera principal: 60 ml.")]),
                trabajo("t5", "Reposición de cerámica en baño del primer piso", "Accesibilidad", "3.1.1.1", None, "m2", "ambigua",
                        "Pide reponer cerámica pero no indica la superficie.",
                        [peticion("Reponer la cerámica del baño del primer piso tras instalar las barras."), contrato_(qc, "3.1.1.1")],
                        [Duda(tipo="cantidad", texto="La solicitud no indica cuántos metros cuadrados se reponen.")]),
            ],
            "acciones": [*aprobar("t1", "t2", "t3"), ("t4", Cambio(precio_unitario=18_500))],
            "plazo": DatosPlazo(dias_agregados=7),
            "anexo": None,
        },
        # 3. Romeral: el plazo pedido hace que no convenga aceptar. El anexo se rechazó.
        {
            "obra": "romeral",
            "titulo": "Ampliación de bodega de utilería",
            "creada": hora(9, 16, 10),
            "trabajos": [
                trabajo("t1", "Fundaciones de hormigón para la ampliación de la bodega", "Obra gruesa", "2.1.2", 18, "m3", "adicional",
                        "Pide 18 m3 de hormigón de fundaciones; corresponde al ítem 2.1.2.",
                        [peticion("Fundaciones de la ampliación en hormigón: 18 m3."), contrato_(ro, "2.1.2")]),
                trabajo("t2", "Moldaje de fundaciones de la ampliación", "Obra gruesa", "2.1.3", 52, "m2", "adicional",
                        "Pide 52 m2 de moldaje; corresponde al ítem 2.1.3.",
                        [peticion("Moldaje de fundaciones: 52 m2."), contrato_(ro, "2.1.3")]),
                trabajo("t3", "Enfierradura de fundaciones de la ampliación", "Obra gruesa", "2.1.4", 2400, "kg", "adicional",
                        "Pide 2.400 kg de enfierradura; corresponde al ítem 2.1.4.",
                        [peticion("Enfierradura de fundaciones: 2.400 kg."), contrato_(ro, "2.1.4")]),
                trabajo("t4", "Muros de hormigón armado de la bodega", "Obra gruesa", "2.2.1", 24, "m3", "adicional",
                        "Pide 24 m3 de muros de hormigón armado; corresponde al ítem 2.2.1.",
                        [peticion("Muros perimetrales de hormigón armado: 24 m3."), contrato_(ro, "2.2.1")]),
                trabajo("t5", "Cubierta metálica de la ampliación", "Terminaciones", "2.7.1", 40, "m2", "adicional",
                        "Pide 40 m2 de cubierta; corresponde al ítem 2.7.1.",
                        [peticion("Cubierta metálica sobre la ampliación: 40 m2."), contrato_(ro, "2.7.1")]),
            ],
            "acciones": aprobar("t1", "t2", "t3", "t4", "t5"),
            "plazo": DatosPlazo(dias_agregados=25, holgura=0, ampliacion=0),
            "anexo": CambioAnexo(estado="rechazado"),
        },
        # 4. Romeral: conviene y está aprobado.
        {
            "obra": "romeral",
            "titulo": "Mejoramiento de baños y puertas de acceso",
            "creada": hora(12, 9, 30),
            "trabajos": [
                trabajo("t1", "Inodoro de accesibilidad universal adicional", "Terminaciones", "3.13.2", 1, "Unid", "adicional",
                        "Pide un inodoro de accesibilidad universal más.",
                        [peticion("Agregar un inodoro de accesibilidad universal en el segundo piso."), contrato_(ro, "3.13.2")]),
                trabajo("t2", "Lavamanos de accesibilidad universal adicional", "Terminaciones", "3.13.4", 1, "Unid", "adicional",
                        "Pide un lavamanos de accesibilidad universal más.",
                        [peticion("Un lavamanos de accesibilidad universal junto al inodoro."), contrato_(ro, "3.13.4")]),
                trabajo("t3", "Fitting y grifería para baño accesible", "Terminaciones", "3.14.3", 1, "Unid", "adicional",
                        "Pide la grifería del baño accesible adicional.",
                        [peticion("Con su fitting y grifería para minusválidos."), contrato_(ro, "3.14.3")]),
                trabajo("t4", "Puertas de aluminio y vidrio de una hoja", "Terminaciones", "3.6.2", 4, "Unid", "total",
                        "Dicen que deben quedar 4 puertas en total; el contrato ya trae 2, así que se agregan 2.",
                        [peticion("Las puertas de aluminio y vidrio de una hoja deben quedar en 4 en total."), contrato_(ro, "3.6.2")]),
                trabajo("t5", "Barras de apoyo en baño accesible", "Terminaciones", "3.11.3", 12, "ml", "adicional",
                        "Pide 12 ml de barras de apoyo.",
                        [peticion("Barras de apoyo en el baño accesible: 12 ml."), contrato_(ro, "3.11.3")]),
            ],
            "acciones": aprobar("t1", "t2", "t3", "t4", "t5") + [("t4", Cambio(subcontratado=True))],
            "plazo": DatosPlazo(dias_agregados=4, holgura=5, ampliacion=0),
            "anexo": CambioAnexo(estado="aprobado", documento_numero="Decreto Alcaldicio N° 2.310", documento_fecha=date(2026, 12, 16)),
        },
        # 5. Los Aromos: la solicitud de pintura de data/sample/peticion-cambio.txt, aprobada.
        {
            "obra": "los-aromos",
            "titulo": "Cambios en pintura, Edificio Los Aromos",
            "creada": hora(15, 12, 5),
            "trabajos": [
                trabajo("t1", "Esmalte sintético en puertas y protecciones metálicas del subterráneo", "Pintura", "3.12.2.4", 240, "m2", "total",
                        "Dicen que el esmalte sintético queda en un total de 240 m²; el contrato trae 120 m², así que se agregan 120 m².",
                        [peticion("Con eso, el esmalte sintético queda en un total de 240 m²."), contrato_(la, "3.12.2.4")]),
                trabajo("t2", "Revestimiento texturado en el muro del frente", "Pintura", "3.12.1.2", 36, "m2", "adicional",
                        "Reemplazan la reja por un muro con revestimiento texturado de 36 m².",
                        [peticion("Ese muro va con revestimiento texturado de grano grueso, no con látex. Son 36 m²."), contrato_(la, "3.12.1.2")],
                        [Duda(tipo="calce", texto="El contrato tiene revestimiento texturado de grano fino y la solicitud pide grano grueso.")]),
                trabajo("t3", "Látex en muros que dan a los vecinos", "Pintura", "3.12.1.1", 140, "m2", "adicional",
                        "Falta pintar por fuera los muros medianeros, 140 m², con el mismo látex de la fachada.",
                        [peticion("Falta pintar por fuera los muros que dan a los vecinos. Son 140 m² y van con el mismo látex de la fachada."), contrato_(la, "3.12.1.1")]),
                trabajo("t4", "Repintado del sector donde se demolió el tabique", "Pintura", "3.12.2.2", None, "m2", "ambigua",
                        "Piden repintar el sector del tabique demolido pero no dan la superficie.",
                        [peticion("En el segundo piso se demolió el tabique de la sala de reuniones. Hay que repintar ese sector."), contrato_(la, "3.12.2.2")],
                        [Duda(tipo="cantidad", texto="La solicitud no indica cuántos m² hay que repintar.")]),
            ],
            "acciones": [("t2", Cambio(partida="3.12.1.2")), ("t4", Cambio(cantidad=18)), *aprobar("t1", "t2", "t3", "t4")],
            "plazo": DatosPlazo(dias_agregados=6, holgura=3, ampliacion=0),
            "anexo": CambioAnexo(estado="aprobado", documento_numero="Orden de cambio OC-07", documento_fecha=date(2026, 12, 16)),
        },
        # 6. Los Aromos: cabe en el plazo, solo falta enviarlo.
        {
            "obra": "los-aromos",
            "titulo": "Pintura de cajas de escalera y subterráneo",
            "creada": hora(18, 11, 20),
            "trabajos": [
                trabajo("t1", "Látex interior en cajas de escalera del subterráneo al piso 3", "Pintura", "3.12.2.3", 150, "m2", "adicional",
                        "Pide 150 m² más de látex interior en escaleras.",
                        [peticion("Pintar las escaleras de emergencia del subterráneo al piso 3: 150 m²."), contrato_(la, "3.12.2.3")]),
                trabajo("t2", "Demarcación de estacionamientos del subterráneo", "Pintura", None, 38, "Unid", "adicional",
                        "No hay un precio por estacionamiento en el contrato (solo un global): es una partida nueva.",
                        [peticion("Demarcar los 38 estacionamientos del subterráneo con numeración.")]),
                trabajo("t3", "Lijado y sellado de cielos del subterráneo", "Pintura", "2.10.2", 220, "m2", "adicional",
                        "Pide lijar y sellar 220 m² de cielos antes de pintar.",
                        [peticion("Lijar y sellar los cielos del subterráneo antes de pintar: 220 m²."), contrato_(la, "2.10.2")]),
            ],
            "acciones": [("t2", Cambio(precio_unitario=12_000)), *aprobar("t1", "t2", "t3")],
            "plazo": DatosPlazo(dias_agregados=3, holgura=4, ampliacion=0),
            "anexo": None,
        },
        # 7. Bodega Pudahuel: llegó hoy, sin revisar ni plazo.
        {
            "obra": "bodega-pudahuel",
            "titulo": "Dos andenes de carga adicionales",
            "creada": hora(19, 17, 40),
            "trabajos": [
                trabajo("t1", "Portones seccionales para los andenes nuevos", "Andenes", "4.1", 2, "Unid", "adicional",
                        "Pide 2 portones seccionales más, con las mismas características.",
                        [peticion("Dos andenes de carga adicionales, cada uno con portón seccional."), contrato_(bo, "4.1")]),
                trabajo("t2", "Niveladores hidráulicos para los andenes nuevos", "Andenes", "4.2", 2, "Unid", "adicional",
                        "Pide 2 niveladores de andén más.",
                        [peticion("Cada andén lleva su nivelador hidráulico de 10 toneladas."), contrato_(bo, "4.2")]),
                trabajo("t3", "Hormigón de fundaciones de los andenes", "Andenes", "2.1", 14, "m3", "adicional",
                        "Pide 14 m3 de hormigón de fundaciones.",
                        [peticion("Fundaciones de los andenes: 14 m3 de hormigón."), contrato_(bo, "2.1")]),
                trabajo("t4", "Radier de los andenes", "Andenes", "2.3", 120, "m2", "adicional",
                        "Pide 120 m2 de radier.",
                        [peticion("Radier de ambos andenes: 120 m2."), contrato_(bo, "2.3")]),
                trabajo("t5", "Ampliación del patio de maniobras", "Exteriores", "6.1", 5600, "m2", "total",
                        "Piden que el patio quede en 5.600 m2 en total; el contrato trae 5.200, así que se agregan 400.",
                        [peticion("El patio de maniobras debe quedar en 5.600 m2 en total."), contrato_(bo, "6.1")]),
                trabajo("t6", "Extensión de la red eléctrica a los andenes", "Instalaciones", None, None, None, "ambigua",
                        "Piden extender la red eléctrica pero no dan metros ni capacidad.",
                        [peticion("Extender la red eléctrica a los dos andenes nuevos.")],
                        [Duda(tipo="cantidad", texto="La solicitud no indica la cantidad ni la unidad.")]),
            ],
            "acciones": [],
            "plazo": DatosPlazo(),
            "anexo": None,
        },
    ]


# --- Armado --------------------------------------------------------------------------------------


def armar(solicitud: dict, obra_id: str, contrato) -> dict:
    registros = {t.id: Registro(extraido=t) for t in solicitud["trabajos"]}
    seguimiento = Seguimiento()
    ahora = solicitud["creada"]
    for paso, (trabajo_id, cambio) in enumerate(solicitud["acciones"], start=1):
        ahora = solicitud["creada"] + timedelta(minutes=4 * paso)
        registros[trabajo_id], seguimiento = corregir_trabajo(seguimiento, registros[trabajo_id], cambio, contrato.partidas, ahora)
    if solicitud["anexo"] is not None:
        ahora += timedelta(hours=3)
        seguimiento = cambiar_anexo(seguimiento, solicitud["anexo"], registros.values(), contrato.partidas, ahora)
    obra = solicitud["obra"]
    return {
        "id": str(uuid5(NAMESPACE_URL, f"anexos-demo/{obra}/{solicitud['titulo']}")),
        "estado": "listo",
        "error": None,
        "obra_id": obra_id,
        "titulo": solicitud["titulo"],
        "grabada": False,
        "contrato": contrato.model_dump(mode="json"),
        "bases": bases_de(obra).model_dump(mode="json"),
        "plazo": solicitud["plazo"].model_dump(mode="json"),
        "registros": [r.model_dump(mode="json") for r in registros.values()],
        **seguimiento.model_dump(mode="json"),
    }


def fijar_fechas(almacen: AlmacenAnalisis, tabla: str, identificador: str, fecha: datetime) -> None:
    columnas = "creada_en = ?" if tabla == "obras" else "creado_en = ?, actualizado_en = ?"
    valores = (fecha.isoformat(),) if tabla == "obras" else (fecha.isoformat(), fecha.isoformat())
    with almacen._conexion() as conexion:  # noqa: SLF001 — script de siembra, mismo paquete
        conexion.execute(f"UPDATE {tabla} SET {columnas} WHERE id = ?", (*valores, identificador))


def sembrar(ruta: Path) -> None:
    if ruta.exists():
        copia = ruta.with_name(f"{ruta.name}.respaldo-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(ruta, copia)
        print(f"Copia de la base anterior: {copia}")
        for sufijo in ("", "-wal", "-shm"):
            Path(f"{ruta}{sufijo}").unlink(missing_ok=True)
    almacen = AlmacenAnalisis(ruta)

    ids, contratos = {}, {}
    for clave, datos in OBRAS.items():
        contratos[clave] = leer_presupuesto(datos["contrato"])
        archivos = [(tipo, datos[tipo].name, datos[tipo].read_bytes()) for tipo in ("contrato", "especificaciones", "bases")]
        obra = almacen.guardar_obra(contratos[clave].proyecto, archivos)
        ids[clave] = obra["id"]
        fijar_fechas(almacen, "obras", obra["id"], datos["creada"])

    for solicitud in solicitudes():
        datos = armar(solicitud, ids[solicitud["obra"]], contratos[solicitud["obra"]])
        almacen.guardar(datos)
        fijar_fechas(almacen, "analisis", datos["id"], solicitud["creada"])

    print(f"Base lista en {ruta}: {len(ids)} obras, {len(solicitudes())} solicitudes.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=persistencia.RUTA_DB)
    sembrar(parser.parse_args().db)


if __name__ == "__main__":
    main()
