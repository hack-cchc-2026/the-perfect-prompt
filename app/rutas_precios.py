from fastapi import APIRouter, HTTPException

from agent.tavily import ErrorTavily, TavilyNoConfigurado, buscar_productos
from app.esquemas import BuscarPreciosSolicitud, BuscarPreciosRespuesta

router = APIRouter()


@router.post("/precios/buscar", response_model=BuscarPreciosRespuesta)
def buscar_precios(solicitud: BuscarPreciosSolicitud):
    try:
        resultados = buscar_productos(solicitud.query)
    except TavilyNoConfigurado as error:
        raise HTTPException(503, str(error)) from error
    except ErrorTavily as error:
        raise HTTPException(502, str(error)) from error
    return BuscarPreciosRespuesta(resultados=resultados)
