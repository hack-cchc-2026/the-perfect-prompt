from fastapi import APIRouter, HTTPException

from app.esquemas import AnalisisRespuesta
from app.persistencia import modificar
from app.respuesta import armar_respuesta, leer_seguimiento
from domain.recomendacion import CambioPlazo, DatosPlazo
from domain.seguimiento import AnexoAprobado, cambiar_plazo

router = APIRouter()


@router.patch("/analisis/{identificador}/plazo", response_model=AnalisisRespuesta)
def cambiar_datos_plazo(identificador: str, cambio: CambioPlazo):
    def aplicar(datos: dict) -> dict:
        if datos["estado"] != "listo":
            raise HTTPException(409, "El análisis no está listo, así que todavía no se puede cambiar el plazo.")
        plazo = DatosPlazo.model_validate(datos.get("plazo") or {})
        try:
            nuevo = cambiar_plazo(leer_seguimiento(datos), plazo, cambio)
        except AnexoAprobado as error:
            raise HTTPException(409, str(error)) from error
        datos["plazo"] = nuevo.model_dump(mode="json")
        return datos

    datos = modificar(identificador, aplicar)
    if datos is None:
        raise HTTPException(404, "Análisis no encontrado.")
    return armar_respuesta(datos)
