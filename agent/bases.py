"""Lee las reglas de multa, aumento y garantía en las bases. El modelo propone; el código comprueba."""

import re
import unicodedata
from bisect import bisect_right

from agent.cantidades import Cantidad, buscar_cantidades, plegar
from agent.prompts import construir_prompt_bases
from agent.provider import ErrorProveedor, ProveedorIA, RespuestaInvalida
from agent.validator import compactar
from domain.bases import NOMBRES_REGLAS, UNIDADES, Bases, NombreRegla, ReglaBases, Unidad
from domain.modelos import Cita, Modelo

# De qué habla un texto. "fiel cumplimiento y correcta ejecución" es una sola garantía.
TEMAS = re.compile(
    r"(?P<garantia>fiel(?:\s+y\s+oportuno)?\s+cumplimiento(?:[\w\s]{0,30}?\s+y\s+[\w\s]{0,10}?(?:correcta|buena)\s+ejecucion)?)"
    r"|(?P<multa>\bmultas?\b|\batras)"
    r"|(?P<aumento>\baument|\bextraordinari|\bmodificacion|\bampliacion(?:es)?\s+del?\s+contrato)"
    r"|(?P<otro>\bretenci|\bretendr|\banticipos?\b|\bseriedad\b|\b(?:correcta|buena)\s+ejecucion|\bresponsabilidad\s+civil)"
)
TEMA_DE_REGLA: dict[NombreRegla, str] = {
    "dias_tramo_inicial": "multa",
    "tasa_tramo_inicial_por_mil": "multa",
    "tasa_desde_sexto_porcentaje": "multa",
    "tope_porcentaje": "multa",
    "tope_aumento_porcentaje": "aumento",
    "garantia_porcentaje": "garantia",
}
FIN_DE_FRASE = re.compile(r"[.;]\s+(?=[A-Z0-9«“(])")
# Letras hacia atrás en que se busca el tema si la frase del valor no lo nombra.
ALCANCE_TEMA = 600


class ReglaExtraida(Modelo):
    nombre: NombreRegla
    valor: float | None = None
    fragmento: str | None = None
    pagina: int | None = None


class ResultadoBases(Modelo):
    reglas: list[ReglaExtraida]


def leer_reglas(proveedor: ProveedorIA, paginas: list[str]) -> Bases:
    """Usa el modelo dos veces como máximo. Si falla, no lanza: las reglas quedan sin valor y con el error."""
    prompt = construir_prompt_bases(paginas)
    try:
        try:
            resultado = proveedor.generar(prompt, ResultadoBases)
        except RespuestaInvalida:
            resultado = proveedor.generar(prompt, ResultadoBases)
    except ErrorProveedor as error:
        detalle = "No se pudieron leer las bases."
        return Bases(
            error=str(error), reglas=[ReglaBases(nombre=n, unidad=UNIDADES[n], detalle=detalle) for n in NOMBRES_REGLAS]
        )
    documento = _Documento(paginas)
    return Bases(
        reglas=[_comprobar(n, [r for r in resultado.reglas if r.nombre == n], documento) for n in NOMBRES_REGLAS]
    )


class _Documento:
    """Texto de las bases, para comprobar el valor en su lugar y no solo en lo que copió el modelo.

    Así una cita cortada, como "0 %" de "30 %", no respalda un valor que el documento no dice.
    """

    def __init__(self, paginas: list[str]):
        self.texto = ""
        self._inicios = []
        for pagina in paginas:
            self._inicios.append(len(self.texto))
            self.texto += unicodedata.normalize("NFKC", pagina) + "\n"
        self.plegado = plegar(self.texto)
        self._cantidades = {unidad: buscar_cantidades(self.plegado, unidad) for unidad in set(UNIDADES.values())}

    def ubicar(self, fragmento: str) -> list[tuple[int, int]]:
        """Dónde está el fragmento, sin importar espacios ni saltos de línea."""
        patron = r"\s*".join(map(re.escape, compactar(fragmento)))
        return [m.span() for m in re.finditer(patron, self.texto)]

    def cantidades(self, lugar: tuple[int, int], unidad: Unidad) -> list[Cantidad]:
        """Las que están completas dentro de ese lugar."""
        return [c for c in self._cantidades[unidad] if lugar[0] <= c.inicio and c.fin <= lugar[1]]

    def pagina(self, posicion: int) -> int:
        return bisect_right(self._inicios, posicion)

    def tema(self, cantidad: Cantidad) -> str | None:
        """El último que se nombra antes del valor en su frase; si no hay, después; si no, en lo anterior."""
        inicio = max((m.end() for m in FIN_DE_FRASE.finditer(self.texto, 0, cantidad.inicio)), default=0)
        final = FIN_DE_FRASE.search(self.texto, cantidad.fin)
        antes = self._temas(inicio, cantidad.inicio)
        despues = self._temas(cantidad.fin, final.start() if final else len(self.texto))
        previos = self._temas(max(0, inicio - ALCANCE_TEMA), inicio)
        return (antes[-1:] or despues[:1] or previos[-1:] or [None])[0]

    def _temas(self, desde: int, hasta: int) -> list[str]:
        return [m.lastgroup for m in TEMAS.finditer(self.plegado, desde, hasta)]


def _comprobar(nombre: NombreRegla, propuestas: list[ReglaExtraida], documento: _Documento) -> ReglaBases:
    validas: list[ReglaBases] = []
    detalle = "Las bases no la indican."
    for propuesta in propuestas:
        if propuesta.valor is None:
            continue
        resultado = _respaldar(nombre, propuesta, documento)
        if isinstance(resultado, str):
            detalle = resultado
        else:
            validas.append(ReglaBases(nombre=nombre, unidad=UNIDADES[nombre], valor=propuesta.valor, cita=resultado))
    if len({r.valor for r in validas}) > 1:
        detalle = "Las bases muestran más de un valor. Revísalas."
        validas = []
    return validas[0] if validas else ReglaBases(nombre=nombre, unidad=UNIDADES[nombre], detalle=detalle)


def _respaldar(nombre: NombreRegla, propuesta: ReglaExtraida, documento: _Documento) -> Cita | str:
    """La cita con su página real, o por qué no respalda el valor."""
    unidad = UNIDADES[nombre]
    fragmento = (propuesta.fragmento or "").strip()
    if not fragmento:
        return "El agente no entregó una cita que la respalde."
    lugares = documento.ubicar(fragmento)
    if not lugares:
        return "La cita que entregó el agente no está en las bases."
    if not _en_rango(propuesta.valor, unidad):
        return "El valor que entregó el agente no es posible para esta regla."
    con_valor = [
        (lugar, c) for lugar in lugares for c in documento.cantidades(lugar, unidad) if c.valor == propuesta.valor
    ]
    if not con_valor:
        return "El valor que entregó el agente no aparece en su cita."
    paginas = [documento.pagina(lugar[0]) for lugar, c in con_valor if documento.tema(c) == TEMA_DE_REGLA[nombre]]
    if not paginas:
        return "La cita que entregó el agente no habla de esta regla."
    pagina = propuesta.pagina if propuesta.pagina in paginas else paginas[0]
    return Cita(documento="bases", fragmento=fragmento, pagina=pagina)


def _en_rango(valor: float, unidad: Unidad) -> bool:
    if unidad == "días":
        return valor >= 1 and valor == int(valor)
    return 0 < valor <= 100
