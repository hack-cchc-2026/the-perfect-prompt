"""Prueba el agente con Gemini. Necesita GEMINI_API_KEY en .env.

    python probar_agente.py contrato.xlsx peticion.pdf --especificaciones eett.pdf --repeticiones 3
"""

import argparse
import json
import sys
import time
from pathlib import Path

from agent.extractor import AgenteExtractor
from agent.gemini_provider import GeminiProvider
from agent.provider import ErrorProveedor
from domain.reglas import Registro, calcular
from ingest.excel_reader import leer_contrato


def leer_texto(ruta: str) -> str | list[str]:
    if Path(ruta).suffix.lower() == ".pdf":
        from ingest.pdf_reader import leer_pdf

        return leer_pdf(ruta)
    return Path(ruta).read_text(encoding="utf-8-sig")


def leer_argumentos():
    parser = argparse.ArgumentParser(description="Prueba el agente con Gemini.")
    parser.add_argument("contrato", nargs="?", default="data/sample/contrato-pintura.xlsx", help="Excel (.xlsx)")
    parser.add_argument("peticion", nargs="?", default="data/sample/peticion-cambio.txt", help=".txt o .pdf")
    parser.add_argument("--especificaciones", help=".pdf")
    parser.add_argument("--repeticiones", type=int, default=1)
    argumentos = parser.parse_args()
    if argumentos.especificaciones and not argumentos.especificaciones.lower().endswith(".pdf"):
        parser.error("las especificaciones deben estar en PDF")
    if argumentos.repeticiones < 1:
        parser.error("las repeticiones deben ser 1 o más")
    return argumentos


def main() -> int:
    argumentos = leer_argumentos()
    partidas = leer_contrato(argumentos.contrato)
    peticion = leer_texto(argumentos.peticion)
    especificaciones = leer_texto(argumentos.especificaciones) if argumentos.especificaciones else None
    try:
        agente = AgenteExtractor(GeminiProvider())
    except ErrorProveedor as error:
        print(error)
        return 1

    fallas = 0
    for corrida in range(1, argumentos.repeticiones + 1):
        print(f"\n=== Corrida {corrida} de {argumentos.repeticiones} ===")
        inicio = time.perf_counter()
        try:
            trabajos = agente.extraer(partidas, peticion, especificaciones)
        except (ErrorProveedor, ValueError) as error:
            fallas += 1
            print(f"Falló a los {time.perf_counter() - inicio:.1f} s: {error}")
            continue
        segundos = time.perf_counter() - inicio

        print(json.dumps([t.model_dump() for t in trabajos], indent=2, ensure_ascii=False))
        print(f"\n{len(trabajos)} trabajos en {segundos:.1f} s")
        for t in trabajos:
            clase = calcular(Registro(extraido=t.model_dump()), partidas).clase
            dudas = ", ".join(d.tipo for d in t.dudas) or "sin dudas"
            print(f"- {t.descripcion}: {t.cantidad} {t.unidad}, ítem {t.partida}, {t.tipo_cantidad}, {clase}, {dudas}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
