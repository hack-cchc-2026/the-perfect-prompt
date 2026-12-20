import os

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.errores import datos_invalidos
from app.rutas import router
from app.rutas_anexo import router as router_anexo
from app.rutas_carta import router as router_carta
from app.rutas_seguimiento import router as router_seguimiento
from app.rutas_trabajos import router as router_trabajos
from app.rutas_plazo import router as router_plazo
from app.rutas_precios import router as router_precios
from app.rutas_obras import router as router_obras


load_dotenv()


app = FastAPI(
    title="Nexo Obra API",
    description="Agente de anexos de contrato",
    version="0.1.0"
)


origenes = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origen.strip()
        for origen in origenes.split(",")
        if origen.strip()
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(router)
app.include_router(router_trabajos)
app.include_router(router_anexo)
app.include_router(router_carta)
app.include_router(router_seguimiento)
app.include_router(router_plazo)
app.include_router(router_precios)
app.include_router(router_obras)

app.add_exception_handler(RequestValidationError, datos_invalidos)


@app.get("/")
def inicio():

    return {
        "servicio": "Nexo Obra",
        "estado": "operativo",
        "version": "0.1.0"
    }


@app.get("/health")
def health():

    return {
        "status": "ok"
    }
