from ast import While
import json
import time

from pathlib import Path
from ingest.excel_reader import leer_contrato
from agent.gemini_provider import GeminiProvider
from agent.extractor import AgenteExtractor


def main():

    inicio = time.perf_counter()

    partidas = leer_contrato(
        "data/sample/contrato-pintura.xlsx"
    )

    peticion = Path(
        "data/sample/peticion-cambio.txt"
    ).read_text(encoding="utf-8-sig")

    proveedor = GeminiProvider()

    agente = AgenteExtractor(proveedor)

    trabajos = agente.extraer(
        partidas,
        peticion
    )

    print("\nRESULTADO DEL AGENTE:\n")

    print(json.dumps(
        [t.model_dump() for t in trabajos],
        indent=2,
        ensure_ascii=False
    ))

    print("\nTrabajos detectados:", len(trabajos))

    print(
        "Tiempo de procesamiento:",
        round(time.perf_counter() - inicio, 2),
        "segundos"
    )


if __name__ == "__main__":
    main()
