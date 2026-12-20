from typing import Literal

from pydantic import Field

from domain.bases import Bases
from domain.ejecucion import Ejecucion
from domain.modelos import Modelo
from domain.reglas import Trabajo
from domain.sugerencia import SugerenciaPlazo
from domain.recomendacion import DatosPlazo, Recomendacion
from domain.seguimiento import Anexo


EstadoAnalisis = Literal[
    "procesando",
    "listo",
    "error"
]


class DocumentoObra(Modelo):
    tipo: Literal["contrato", "especificaciones", "bases"]
    nombre: str


class Obra(Modelo):
    id: str
    nombre: str
    creada_en: str
    documentos: list[DocumentoObra]


class AnalisisCreado(Modelo):
    id: str


class AnalisisRespuesta(Modelo):
    id: str
    estado: EstadoAnalisis
    error: str | None = None
    # El modelo no se consultó en vivo: es el respaldo de la demo.
    grabada: bool = False

    total_contrato: int | None = None
    costo_directo: int | None = None
    gastos_generales: int | None = None
    utilidades: int | None = None
    gastos_generales_porcentaje: float | None = None
    utilidades_porcentaje: float | None = None
    total_adicionales: int | None = None
    iva: int | None = None
    total: int | None = None
    porcentaje: float | None = None

    anexo: Anexo | None = None
    plazo: DatosPlazo = Field(default_factory=DatosPlazo)
    # Nulo si no se cargaron las bases.
    bases: Bases | None = None
    recomendacion: Recomendacion | None = None
    # Propuesta de días, holgura y ampliación. No se guarda: se recalcula con los trabajos aprobados.
    sugerencia: SugerenciaPlazo | None = None
    # Nulo si no hay trabajos aprobados con monto. No interviene en la recomendación.
    ejecucion: Ejecucion | None = None

    trabajos: list[Trabajo] = Field(
        default_factory=list
    )
