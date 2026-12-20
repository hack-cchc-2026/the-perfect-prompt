import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.rutas import router


load_dotenv()


app = FastAPI(
    title="Nexo Obra API",
    description="Agente de anexos de contrato - Modo demo",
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


@app.get("/")
def inicio():

    return {
        "servicio": "Nexo Obra",
        "estado": "operativo",
        "modo": "demo",
        "version": "0.1.0"
    }


@app.get("/health")
def health():

    return {
        "status": "ok"
    }
