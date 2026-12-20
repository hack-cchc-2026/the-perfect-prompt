from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.esquemas import AnalisisRespuesta
from app.persistencia import modificar
from app.respuesta import armar_respuesta, leer_registros, leer_seguimiento
from domain.reglas import Cambio, CambioInvalido
from domain.seguimiento import AnexoAprobado, corregir_trabajo

router = APIRouter()


@router.patch("/analisis/{identificador}/trabajos/{trabajo_id}", response_model=AnalisisRespuesta)
def cambiar_trabajo(identificador: str, trabajo_id: str, cambio: Cambio):
    def aplicar(datos: dict) -> dict:
        if datos["estado"] != "listo":
            raise HTTPException(409, "El análisis no está listo, así que todavía no se puede corregir.")
        contrato, registros = leer_registros(datos)
        posicion = next((i for i, r in enumerate(registros) if r.extraido.id == trabajo_id), None)
        if posicion is None:
            raise HTTPException(404, "Trabajo no encontrado.")
        try:
            nuevo, seguimiento = corregir_trabajo(
                leer_seguimiento(datos), registros[posicion], cambio, contrato.partidas, datetime.now(timezone.utc)
            )
        except AnexoAprobado as error:
            raise HTTPException(409, str(error)) from error
        except CambioInvalido as error:
            raise HTTPException(400, str(error)) from error
        datos["registros"][posicion] = nuevo.model_dump(mode="json")
        cotizaciones = datos.get("cotizaciones", {})
        if trabajo_id in cotizaciones and (
            cambio.precio_unitario is not None
            or "partida" in cambio.model_fields_set
        ):
            cotizaciones[trabajo_id]["estado"] = "modificado_manualmente"
            cotizaciones[trabajo_id]["seleccionada"] = None
        return datos | seguimiento.model_dump(mode="json")

    datos = modificar(identificador, aplicar)
    if datos is None:
        raise HTTPException(404, "Análisis no encontrado.")
    return armar_respuesta(datos)
