from agent.prompts import construir_correccion, construir_prompt
from agent.provider import ErrorProveedor, ProveedorIA, RespuestaInvalida
from agent.validator import Documentos, marcar, revisar
from domain.modelos import Modelo, Partida, TrabajoExtraido


class ResultadoExtraccion(Modelo):
    trabajos: list[TrabajoExtraido]


class AgenteExtractor:
    """Desglosa la petición en trabajos y propone el ítem del contrato que da el precio."""

    def __init__(self, proveedor: ProveedorIA):
        self.proveedor = proveedor

    def extraer(
        self,
        partidas: list[Partida],
        peticion: str | list[str],
        especificaciones: list[str] | None = None,
    ) -> list[TrabajoExtraido]:
        """Una lista es el texto de un PDF por página. Usa el modelo dos veces como máximo.

        Lanza `ValueError` si falta una entrada o no hay trabajos, y `ErrorProveedor` si el
        modelo no responde. Lo que no se pudo comprobar sale marcado en `dudas`.
        """
        if not partidas:
            raise ValueError("El contrato no tiene partidas.")
        if not "".join(peticion).strip():
            raise ValueError("La solicitud está vacía.")

        prompt = construir_prompt(partidas, peticion, especificaciones)
        puede_corregir = True
        try:
            resultado = self.proveedor.generar(prompt, ResultadoExtraccion)
        except RespuestaInvalida:
            puede_corregir = False
            resultado = self.proveedor.generar(prompt, ResultadoExtraccion)
        if not resultado.trabajos:
            raise ValueError("No se encontraron trabajos en la solicitud.")

        documentos = Documentos(partidas, peticion, especificaciones)
        revisados = {t.id: revisar(t, documentos) for t in _con_id_unico(resultado.trabajos)}
        fallidos = {id_: errores for id_, (_, errores) in revisados.items() if errores}

        if fallidos and puede_corregir:
            originales = [t for t in resultado.trabajos if t.id in fallidos]
            correccion = construir_correccion(prompt, originales, fallidos)
            try:
                corregidos = self.proveedor.generar(correccion, ResultadoExtraccion).trabajos
            except ErrorProveedor:
                corregidos = []  # Queda lo de la primera llamada, marcado con sus dudas.
            for trabajo in corregidos:
                if trabajo.id in fallidos:
                    revisados[trabajo.id] = revisar(trabajo, documentos)

        return [marcar(trabajo, errores) for trabajo, errores in revisados.values()]


def _con_id_unico(trabajos: list[TrabajoExtraido]) -> list[TrabajoExtraido]:
    """Corrige en el lugar los id vacíos o repetidos."""
    usados = {t.id for t in trabajos}
    vistos = set()
    for i, trabajo in enumerate(trabajos, 1):
        if not trabajo.id.strip() or trabajo.id in vistos:
            nuevo = f"trabajo-{i}"
            while nuevo in usados:
                nuevo += "-r"
            trabajo.id = nuevo
            usados.add(nuevo)
        vistos.add(trabajo.id)
    return trabajos
