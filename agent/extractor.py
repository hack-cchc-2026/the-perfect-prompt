import json

from pydantic import Field

from domain.modelos import (
    Modelo,
    Partida,
    TrabajoExtraido
)

from agent.provider import ProveedorIA
from agent.prompts import construir_prompt
from agent.validator import validar_trabajo


class ResultadoExtraccion(Modelo):

    trabajos: list[TrabajoExtraido] = Field(
        min_length=1
    )


class AgenteExtractor:

    def __init__(self, proveedor: ProveedorIA):

        self.proveedor = proveedor

    def extraer(
        self,
        partidas: list[Partida],
        peticion: str
    ) -> list[TrabajoExtraido]:

        if not partidas:
            raise ValueError("Contrato sin partidas")

        if not peticion.strip():
            raise ValueError("Peticion vacia")

        prompt = construir_prompt(
            partidas,
            peticion
        )

        resultado = self.proveedor.generar(
            prompt,
            ResultadoExtraccion
        )

        errores = self._validar(
            resultado,
            partidas,
            peticion
        )

        if errores:

            correccion = (
                prompt
                + "\nRESULTADO ANTERIOR:\n"
                + resultado.model_dump_json()
                + "\nERRORES DETECTADOS:\n"
                + json.dumps(
                    errores,
                    ensure_ascii=False
                )
                + "\nCorrige los errores y devuelve "
                + "todos los trabajos nuevamente."
            )

            resultado = self.proveedor.generar(
                correccion,
                ResultadoExtraccion
            )

        ids = set()

        for i, trabajo in enumerate(resultado.trabajos):

            if not trabajo.id.strip() or trabajo.id in ids:
                trabajo.id = f"trabajo-{i + 1}"

                while trabajo.id in ids:
                    trabajo.id += "-r"

            ids.add(trabajo.id)

            errores_trabajo = validar_trabajo(
                trabajo,
                partidas,
                peticion
            )

            if errores_trabajo:

                trabajo.dudas = list(dict.fromkeys(
                    trabajo.dudas + errores_trabajo
                ))

                trabajo.tipo_cantidad = "ambigua"

                trabajo.citas = [
                    cita for cita in trabajo.citas
                    if (
                        cita.fragmento.strip()
                        and (
                            (
                                cita.documento == "peticion"
                                and cita.fragmento.strip()
                                in peticion
                            )
                            or (
                                cita.documento == "contrato"
                                and any(
                                    p.codigo == trabajo.partida
                                    and cita.fragmento.strip()
                                    in p.descripcion
                                    for p in partidas
                                )
                            )
                        )
                    )
                ]

                if trabajo.partida not in {
                    p.codigo for p in partidas
                }:
                    trabajo.partida = None

        return resultado.trabajos

    def _validar(
        self,
        resultado,
        partidas,
        peticion
    ):

        errores = []

        for trabajo in resultado.trabajos:

            problemas = validar_trabajo(
                trabajo,
                partidas,
                peticion
            )

            if problemas:

                errores.append({
                    "id": trabajo.id,
                    "errores": problemas
                })

        return errores


#Validador de trabajos extraidos, que verifica que cada trabajo cumpla con las reglas establecidas y que las citas sean correctas. 
