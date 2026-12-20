from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.esquemas import AnalisisRespuesta
from app.persistencia import modificar
from app.respuesta import armar_respuesta, leer_registros, leer_seguimiento
from domain.reglas import CambioInvalido
from domain.seguimiento import CambioAnexo, cambiar_anexo

router = APIRouter()


@router.patch("/analisis/{identificador}/anexo", response_model=AnalisisRespuesta)
def cambiar_estado_anexo(identificador: str, cambio: CambioAnexo):
    def aplicar(datos: dict) -> dict:
        if datos["estado"] != "listo":
            raise HTTPException(409, "El análisis no está listo, así que todavía no hay un presupuesto que marcar.")
        contrato, registros = leer_registros(datos)
        try:
            seguimiento = cambiar_anexo(
                leer_seguimiento(datos), cambio, registros, contrato.partidas, datetime.now(timezone.utc)
            )
        except CambioInvalido as error:
            raise HTTPException(400, str(error)) from error
        return datos | seguimiento.model_dump(mode="json")

    datos = modificar(identificador, aplicar)
    if datos is None:
        raise HTTPException(404, "Análisis no encontrado.")
    return armar_respuesta(datos)
