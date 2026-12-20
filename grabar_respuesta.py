"""Vuelve a grabar el respaldo de la demo con Gemini. Necesita GEMINI_API_KEY en .env y red.

    python grabar_respuesta.py
    python grabar_respuesta.py --solo-bases   # conserva lo grabado de la solicitud

Hay que correrlo si cambian las reglas del prompt o los documentos de la demo. Solo guarda
si los dos casos (petición en PDF y pegada) dan el resultado esperado de la spec y si las bases
dan los valores esperados en tres corridas seguidas.
"""

import sys
import tempfile
from pathlib import Path

from agent.bases import leer_reglas
from agent.extractor import AgenteExtractor
from agent.gemini_provider import GeminiProvider
from agent.grabado import RUTA, Grabador, ProveedorGrabado
from agent.provider import ErrorProveedor
from app.analizar import limpiar_texto
from domain.reglas import Registro, calcular
from ingest.excel_reader import leer_presupuesto
from ingest.pdf_reader import leer_pdf

MUESTRA = Path(__file__).resolve().parent / "data" / "sample"
MAXIMO_LLAMADAS = 5
CORRIDAS_BASES = 3

# Tabla de .scratch/adicionales/spec.md: clase, ítem, cantidad y unidad, en el orden de la petición.
ESPERADO = [
    ("cantidad_extra", "1.5.1", 142, "m2"),
    ("partida_nueva", None, 28, "m2"),
    ("requiere_revision", "2.1.2", 9.3, "m3"),
    ("cantidad_extra", "2.1.4", 380, "kg"),
    ("partida_nueva", None, 36, "m2"),
    ("partida_nueva", None, 26, "m2"),
    ("cantidad_extra", "3.2.1", 19, "m2"),
    ("requiere_revision", "3.11.1", 11.2, "ml"),
    ("cantidad_extra", "4.3.1", 12, "m2"),
    ("requiere_revision", None, None, "Unid"),
]

# Valor y página de cada regla en data/sample/bases-centro-cultural.pdf.
ESPERADO_BASES = {
    "dias_tramo_inicial": (5, 2),
    "tasa_tramo_inicial_por_mil": (1, 2),
    "tasa_desde_sexto_porcentaje": (1, 2),
    "tope_porcentaje": (30, 2),
    "tope_aumento_porcentaje": (20, 2),
    "garantia_porcentaje": (5, 1),
}


class ConLimite:
    """Cuenta las llamadas al modelo y no pasa del máximo por caso."""

    def __init__(self, proveedor):
        self.proveedor = proveedor
        self.llamadas = 0

    def generar(self, prompt, esquema):
        if self.llamadas >= MAXIMO_LLAMADAS:
            raise ErrorProveedor("Se llegó al máximo de llamadas.")
        self.llamadas += 1
        return self.proveedor.generar(prompt, esquema)


def resumir(trabajos, partidas):
    calculados = [calcular(Registro(extraido=t), partidas) for t in trabajos]
    return [(t.clase, t.partida, t.cantidad_pedida, t.unidad) for t in calculados]


def sirve(grabador, trabajos, contrato, peticion, especificaciones) -> bool:
    """Da el resultado esperado, y al repetirlo desde el archivo sale lo mismo."""
    obtenido = resumir(trabajos, contrato.partidas)
    for numero, (real, esperado) in enumerate(zip(obtenido, ESPERADO), 1):
        if real != esperado:
            print(f"  Trabajo {numero}: se obtuvo {real} y se esperaba {esperado}")
    if obtenido != ESPERADO:
        print(f"  No coincide: {len(obtenido)} trabajos de {len(ESPERADO)} esperados.")
        return False
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "prueba.json"
        grabador.guardar(ruta)
        repetido = AgenteExtractor(ProveedorGrabado(ruta)).extraer(contrato.partidas, peticion, especificaciones)
    if repetido != trabajos:
        print("  La grabación no reproduce el resultado.")
    return repetido == trabajos


def grabar(contrato, peticion, especificaciones) -> dict | None:
    proveedor = ConLimite(GeminiProvider())
    while proveedor.llamadas < MAXIMO_LLAMADAS:
        grabador = Grabador(proveedor)
        try:
            trabajos = AgenteExtractor(grabador).extraer(contrato.partidas, peticion, especificaciones)
        except (ErrorProveedor, ValueError) as error:
            print(f"  Falló: {error}")
            continue
        finally:
            print(f"  Llamadas al modelo: {proveedor.llamadas}")
        if sirve(grabador, trabajos, contrato, peticion, especificaciones):
            return grabador.respuestas
    return None


def grabar_bases(paginas) -> dict | None:
    """La última de las corridas, si todas dieron lo esperado."""
    proveedor = ConLimite(GeminiProvider())
    for corrida in range(1, CORRIDAS_BASES + 1):
        grabador = Grabador(proveedor)
        bases = leer_reglas(grabador, paginas)
        obtenido = {r.nombre: (r.valor, r.cita.pagina if r.cita else None) for r in bases.reglas}
        if obtenido != ESPERADO_BASES:
            print(f"  Corrida {corrida}: {bases.error or [r.model_dump() for r in bases.reglas]}")
            return None
        print(f"  Corrida {corrida} de {CORRIDAS_BASES}: correcta")
    return grabador.respuestas


def main() -> int:
    final = Grabador(None)
    if "--solo-bases" in sys.argv[1:]:
        final.respuestas |= ProveedorGrabado().respuestas
    elif not grabar_solicitud(final):
        return 1
    print("Bases")
    try:
        respuestas = grabar_bases(leer_pdf(MUESTRA / "bases-centro-cultural.pdf"))
    except ErrorProveedor as error:
        print(f"  {error}")
        respuestas = None
    if respuestas is None:
        print("No se grabó nada; queda la grabación anterior.")
        return 1
    final.respuestas |= respuestas
    final.guardar()
    print(f"Guardado en {RUTA}")
    return 0


def grabar_solicitud(final: Grabador) -> bool:
    contrato = leer_presupuesto(MUESTRA / "presupuesto-centro-cultural.xlsx")
    especificaciones = leer_pdf(MUESTRA / "especificaciones-centro-cultural.pdf")
    casos = {
        "Petición en PDF": leer_pdf(MUESTRA / "peticion-escenario.pdf"),
        "Petición pegada": limpiar_texto((MUESTRA / "peticion-escenario.txt").read_text(encoding="utf-8-sig")),
    }
    for nombre, peticion in casos.items():
        print(nombre)
        try:
            respuestas = grabar(contrato, peticion, especificaciones)
        except ErrorProveedor as error:
            print(f"  {error}")
            respuestas = None
        if respuestas is None:
            print("No se grabó nada; queda la grabación anterior.")
            return False
        final.respuestas |= respuestas
    return True


if __name__ == "__main__":
    sys.exit(main())
