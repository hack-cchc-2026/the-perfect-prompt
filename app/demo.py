from domain.modelos import Cita, Duda, TrabajoExtraido


TOTAL_CONTRATO_DEMO = 1880613260


def crear_trabajos_demo():

    datos = [
        (
            "T1",
            "Trazado y niveles",
            "1.5.1",
            142,
            "m2",
            "Precio disponible en el contrato.",
            []
        ),
        (
            "T2",
            "Demolición de pavimento existente",
            None,
            28,
            "m2",
            "Requiere ingresar un precio convenido.",
            []
        ),
        (
            "T3",
            "Hormigón de fundaciones G-25",
            "2.1.2",
            9.3,
            "m3",
            "Existe una partida similar en el contrato.",
            [
                Duda(
                    tipo="calce",
                    texto="El contrato contempla G-30 y la petición solicita G-25."
                )
            ]
        ),
        (
            "T4",
            "Enfierradura de fundaciones",
            "2.1.4",
            380,
            "kg",
            "Precio disponible en el contrato.",
            []
        ),
        (
            "T5",
            "Cubierta de policarbonato 6 mm",
            None,
            36,
            "m2",
            "Requiere ingresar un precio convenido.",
            []
        ),
        (
            "T6",
            "Deck WPC del escenario",
            None,
            26,
            "m2",
            "Requiere ingresar un precio convenido.",
            []
        ),
        (
            "T7",
            "Pintura antideslizante",
            "3.2.1",
            19,
            "m2",
            "Calce con Pintura Chilcorrofin según el caso de la especificación.",
            []
        ),
        (
            "T8",
            "Baranda de doble pasamanos",
            "3.11.1",
            11.2,
            "ml",
            "Existe una partida similar en el contrato.",
            [
                Duda(
                    tipo="calce",
                    texto="La partida Baranda Metálica no confirma el doble pasamanos."
                )
            ]
        ),
        (
            "T9",
            "Reposición de pavimento G-20",
            "4.3.1",
            12,
            "m2",
            "Precio disponible en el contrato.",
            []
        ),
        (
            "T10",
            "Proyector LED 150 W",
            None,
            None,
            "Unid",
            "La petición no indica la cantidad.",
            []
        )
    ]

    trabajos = []

    for (
        identificador,
        descripcion,
        partida,
        cantidad,
        unidad,
        motivo,
        dudas
    ) in datos:

        trabajo = TrabajoExtraido(
            id=identificador,
            descripcion=descripcion,
            capitulo=None,
            partida=partida,
            cantidad=cantidad,
            unidad=unidad,
            tipo_cantidad=(
                "adicional"
                if cantidad is not None
                else "ambigua"
            ),
            motivo=motivo,
            citas=[
                Cita(
                    documento="spec.md - caso ficticio de la demo",
                    fragmento=descripcion,
                    pagina=None
                )
            ],
            dudas=dudas
        )

        trabajos.append(trabajo)

    return trabajos


def crear_contrato_demo():

    from domain.modelos import Partida, ContratoLeido

    datos = [
        ("1.5.1", "Trazado y niveles", "m2", 1000, 2800),
        ("2.1.2", "Hormigón G-30", "m3", 100, 165000),
        ("2.1.4", "Enfierradura de fundaciones", "kg", 1000, 2100),
        ("3.2.1", "Pintura Chilcorrofin", "m2", 100, 24000),
        ("3.11.1", "Baranda Metálica", "ml", 100, 0),
        ("4.3.1", "Reposición de pavimento G-20", "m2", 100, 32000)
    ]

    partidas = [
        Partida(
            codigo=codigo,
            descripcion=descripcion,
            unidad=unidad,
            cantidad=cantidad,
            precio_unitario=precio
        )
        for codigo, descripcion, unidad, cantidad, precio in datos
    ]

    return ContratoLeido(
        partidas=partidas,
        total_neto=TOTAL_CONTRATO_DEMO,
        mandante=None,
        proyecto="Centro cultural - DEMO SIMULADA",
        direccion=None
    )
