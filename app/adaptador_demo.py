from domain.reglas import Registro, calcular

from app.esquemas import TrabajoRespuesta


def calcular_trabajo_demo(registro, partidas):

    resultado = calcular(registro, partidas)

    datos = resultado.model_dump()

    if resultado.id == "T8" and resultado.partida == "3.11.1":
        datos["precio_unitario"] = None
        datos["monto"] = None

    return TrabajoRespuesta.model_validate(datos)


def crear_registros_demo():

    from app.demo import crear_trabajos_demo

    return [
        Registro(
            extraido=trabajo.model_dump(
                exclude={"capitulo"}
            )
        )
        for trabajo in crear_trabajos_demo()
    ]
