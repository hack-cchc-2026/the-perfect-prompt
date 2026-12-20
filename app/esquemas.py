from typing import Literal

from pydantic import Field

from domain.modelos import Modelo, Cita


EstadoAnalisis = Literal[
    "procesando",
    "listo",
    "error"
]

ClaseTrabajo = Literal[
    "ya_cubierto",
    "cantidad_extra",
    "partida_nueva",
    "requiere_revision"
]

DecisionTrabajo = Literal[
    "pendiente",
    "aprobada",
    "descartada"
]


class AnalisisCreado(Modelo):
    id: str


class TrabajoRespuesta(Modelo):
    id: str
    descripcion: str
    capitulo: str | None = None
    clase: ClaseTrabajo
    motivo: str
    partida: str | None = None
    cantidad_pedida: float | None = None
    cantidad_extra: float | None = None
    unidad: str | None = None
    precio_unitario: int | None = None
    monto: int | None = None
    citas: list[Cita] = Field(default_factory=list)
    faltantes: list[str] = Field(default_factory=list)
    decision: DecisionTrabajo = "pendiente"


class AnalisisRespuesta(Modelo):
    id: str
    estado: EstadoAnalisis
    error: str | None = None

    total_contrato: int | None = None
    costo_directo: int | None = None
    gastos_generales: int | None = None
    utilidades: int | None = None
    total_adicionales: int | None = None
    iva: int | None = None
    total: int | None = None
    porcentaje: float | None = None

    trabajos: list[TrabajoRespuesta] = Field(
        default_factory=list
    )
