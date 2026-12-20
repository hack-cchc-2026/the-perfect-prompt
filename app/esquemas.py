from typing import Literal

from pydantic import Field, field_validator

from agent.cotizador import CotizacionValidada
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


class ResumenSolicitud(Modelo):
    """Una fila del historial de la obra. Sin montos ni recomendación si el análisis no quedó listo."""

    id: str
    titulo: str | None
    creado_en: str
    estado: EstadoAnalisis
    anexo_estado: Literal["pendiente", "aprobado", "rechazado"] | None = None
    trabajos: int = 0
    total_adicionales: int | None = None
    porcentaje: float | None = None
    recomendacion: Literal["faltan_datos", "no_conviene", "conviene_condiciones", "conviene"] | None = None


class AnalisisCreado(Modelo):
    id: str


class CotizacionesTrabajo(Modelo):
    estado: Literal[
        "sin_precio", "requiere_validacion", "precio_propuesto",
        "modificado_manualmente", "error"
    ]
    seleccionada: CotizacionValidada | None = None
    alternativas: list[CotizacionValidada] = Field(default_factory=list)


class PresupuestoPreliminar(Modelo):
    total_contrato: int
    costo_directo: int
    gastos_generales: int
    utilidades: int
    gastos_generales_porcentaje: float
    utilidades_porcentaje: float
    total_adicionales: int
    iva: int
    total: int
    porcentaje: float | None = None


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

    cotizaciones: dict[str, CotizacionesTrabajo] = Field(default_factory=dict)
    presupuesto_preliminar: PresupuestoPreliminar | None = None

    trabajos: list[Trabajo] = Field(
        default_factory=list
    )


class CotizarSolicitud(Modelo):
    consulta: str | None = Field(default=None, max_length=200)


class BuscarPreciosSolicitud(Modelo):
    query: str = Field(min_length=2, max_length=200)

    @field_validator("query", mode="before")
    @classmethod
    def quitar_espacios_exteriores(cls, valor):
        return valor.strip() if isinstance(valor, str) else valor


class ResultadoPrecioWeb(Modelo):
    titulo: str
    url: str
    fragmento: str
    precio_mencionado: str | None
    monto_detectado: int | None
    moneda_detectada: str | None


class BuscarPreciosRespuesta(Modelo):
    resultados: list[ResultadoPrecioWeb]
