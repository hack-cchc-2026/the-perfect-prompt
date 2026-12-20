from domain.modelos import Partida, TrabajoExtraido


def validar_trabajo(
    trabajo: TrabajoExtraido,
    partidas: list[Partida],
    peticion: str
) -> list[str]:

    errores = []

    indice = {
        p.codigo: p
        for p in partidas
    }

    partida = indice.get(trabajo.partida)

    if trabajo.partida is not None and partida is None:
        errores.append(
            "La partida propuesta no existe"
        )

    cita_peticion = False
    cita_contrato = False

    for cita in trabajo.citas:

        fragmento = cita.fragmento.strip()

        if not fragmento:
            errores.append("Cita vacia")
            continue

        if cita.documento == "peticion":

            if fragmento not in peticion:
                errores.append(
                    "Cita de peticion no verificable"
                )
            else:
                cita_peticion = True

        elif cita.documento == "contrato":

            if partida is None:
                errores.append(
                    "Cita contractual sin partida valida"
                )

            elif fragmento not in partida.descripcion:
                errores.append(
                    "Cita contractual no verificable"
                )

            else:
                cita_contrato = True

        else:
            errores.append(
                "Documento de origen desconocido"
            )

    if not cita_peticion:
        errores.append(
            "Falta evidencia de la peticion"
        )

    if partida is not None and not cita_contrato:
        errores.append(
            "Falta evidencia contractual"
        )

    if partida is not None and trabajo.unidad:

        if trabajo.unidad.strip() != partida.unidad.strip():
            errores.append(
                "Unidad incompatible con el contrato"
            )

    if trabajo.cantidad_pedida is None:
        if trabajo.tipo_cantidad != "ambigua":
            errores.append(
                "Tipo de cantidad sin cantidad explicita"
            )

    return errores
