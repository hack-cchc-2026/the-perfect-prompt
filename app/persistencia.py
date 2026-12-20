import json
import sqlite3

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
from contextlib import contextmanager


RUTA_DB = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "analisis.sqlite3"
)


class AlmacenAnalisis:

    def __init__(self, ruta=None):

        # Se lee al llamar para que los tests usen otra base.
        self.ruta = Path(ruta or RUTA_DB)

        self.ruta.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._inicializar()


    @contextmanager
    def _conexion(self):

        conexion = sqlite3.connect(
            str(self.ruta),
            timeout=30
        )

        try:

            conexion.execute(
                "PRAGMA busy_timeout = 30000"
            )

            yield conexion

            conexion.commit()

        except Exception:

            conexion.rollback()

            raise

        finally:

            conexion.close()


    def _inicializar(self):

        with self._conexion() as conexion:

            conexion.execute(
                "PRAGMA journal_mode = WAL"
            )

            conexion.execute("""
                CREATE TABLE IF NOT EXISTS analisis (
                    id TEXT PRIMARY KEY,
                    datos TEXT NOT NULL,
                    creado_en TEXT NOT NULL,
                    actualizado_en TEXT NOT NULL
                )
            """)

            conexion.execute("""
                CREATE TABLE IF NOT EXISTS obras (
                    id TEXT PRIMARY KEY,
                    nombre TEXT NOT NULL,
                    creada_en TEXT NOT NULL
                )
            """)

            conexion.execute("""
                CREATE TABLE IF NOT EXISTS documentos_obra (
                    obra_id TEXT NOT NULL REFERENCES obras(id),
                    tipo TEXT NOT NULL,
                    nombre TEXT NOT NULL,
                    contenido BLOB NOT NULL,
                    PRIMARY KEY (obra_id, tipo)
                )
            """)


    def guardar(self, datos):

        if not isinstance(datos, dict):

            raise TypeError(
                "El analisis debe ser un diccionario"
            )

        identificador = datos.get("id")

        if (
            not isinstance(identificador, str)
            or not identificador.strip()
        ):

            raise ValueError(
                "El analisis debe tener un ID valido"
            )

        contenido = json.dumps(
            datos,
            ensure_ascii=False,
            allow_nan=False
        )

        fecha = datetime.now(
            timezone.utc
        ).isoformat()

        with self._conexion() as conexion:

            conexion.execute(
                """
                INSERT INTO analisis (
                    id,
                    datos,
                    creado_en,
                    actualizado_en
                )
                VALUES (?, ?, ?, ?)

                ON CONFLICT(id) DO UPDATE SET
                    datos = excluded.datos,
                    actualizado_en = excluded.actualizado_en
                """,
                (
                    identificador,
                    contenido,
                    fecha,
                    fecha
                )
            )


    def cargar(self, identificador):

        with self._conexion() as conexion:

            resultado = conexion.execute(
                """
                SELECT datos
                FROM analisis
                WHERE id = ?
                """,
                (identificador,)
            ).fetchone()

        if resultado is None:

            return None

        return json.loads(resultado[0])


    def modificar(self, identificador, cambio):
        """Guarda `cambio(datos)` y lo devuelve, o None si el análisis no existe.

        Toma el turno de escritura antes de leer, así dos cambios a la vez no se pisan.
        Si `cambio` falla, no se guarda nada.
        """

        with self._conexion() as conexion:

            conexion.execute("BEGIN IMMEDIATE")

            fila = conexion.execute(
                "SELECT datos FROM analisis WHERE id = ?",
                (identificador,)
            ).fetchone()

            if fila is None:

                return None

            datos = cambio(json.loads(fila[0]))

            conexion.execute(
                """
                UPDATE analisis
                SET datos = ?, actualizado_en = ?
                WHERE id = ?
                """,
                (
                    json.dumps(datos, ensure_ascii=False, allow_nan=False),
                    datetime.now(timezone.utc).isoformat(),
                    identificador
                )
            )

        return datos


    def guardar_obra(self, nombre, archivos):
        """`archivos` trae (tipo, nombre del archivo, contenido).

        Con los mismos documentos de una obra guardada, devuelve esa y no la repite.
        """

        contenidos = {tipo: contenido for tipo, _, contenido in archivos}

        for guardada in self.listar_obras():

            if self.cargar_documentos(guardada["id"]) == contenidos:

                return guardada

        obra = {
            "id": str(uuid4()),
            "nombre": nombre,
            "creada_en": datetime.now(timezone.utc).isoformat(),
            "documentos": [
                {"tipo": tipo, "nombre": archivo}
                for tipo, archivo, _ in archivos
            ]
        }

        with self._conexion() as conexion:

            conexion.execute(
                "INSERT INTO obras (id, nombre, creada_en) VALUES (?, ?, ?)",
                (obra["id"], nombre, obra["creada_en"])
            )

            conexion.executemany(
                """
                INSERT INTO documentos_obra (obra_id, tipo, nombre, contenido)
                VALUES (?, ?, ?, ?)
                """,
                [(obra["id"], *archivo) for archivo in archivos]
            )

        return obra


    def listar_obras(self):
        """Primero la última que se guardó. No lee el contenido de los documentos."""

        with self._conexion() as conexion:

            obras = [
                {"id": i, "nombre": n, "creada_en": c, "documentos": []}
                for i, n, c in conexion.execute(
                    "SELECT id, nombre, creada_en FROM obras ORDER BY rowid DESC"
                )
            ]

            por_id = {obra["id"]: obra for obra in obras}

            for obra_id, tipo, nombre in conexion.execute(
                "SELECT obra_id, tipo, nombre FROM documentos_obra ORDER BY rowid"
            ):

                por_id[obra_id]["documentos"].append(
                    {"tipo": tipo, "nombre": nombre}
                )

        return obras


    def reemplazar_documento(self, obra_id, tipo, nombre, contenido):
        """Cambia (o agrega) un documento de la obra. Devuelve la obra, o None si no existe."""

        with self._conexion() as conexion:

            if conexion.execute("SELECT 1 FROM obras WHERE id = ?", (obra_id,)).fetchone() is None:

                return None

            conexion.execute(
                """
                INSERT INTO documentos_obra (obra_id, tipo, nombre, contenido)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (obra_id, tipo)
                DO UPDATE SET nombre = excluded.nombre, contenido = excluded.contenido
                """,
                (obra_id, tipo, nombre, contenido)
            )

        return next(o for o in self.listar_obras() if o["id"] == obra_id)


    def listar_analisis(self, obra_id):
        """Los análisis de una obra como (datos, creado_en), el último primero."""

        with self._conexion() as conexion:

            filas = conexion.execute(
                "SELECT datos, creado_en FROM analisis ORDER BY creado_en DESC, rowid DESC"
            ).fetchall()

        encontrados = []

        for contenido, creado_en in filas:

            datos = json.loads(contenido)

            if datos.get("obra_id") == obra_id:

                encontrados.append((datos, creado_en))

        return encontrados


    def existe_obra(self, obra_id):

        with self._conexion() as conexion:

            return conexion.execute(
                "SELECT 1 FROM obras WHERE id = ?", (obra_id,)
            ).fetchone() is not None


    def cargar_documentos(self, obra_id):
        """Contenido de cada documento por tipo, o None si la obra no existe."""

        with self._conexion() as conexion:

            documentos = dict(conexion.execute(
                "SELECT tipo, contenido FROM documentos_obra WHERE obra_id = ?",
                (obra_id,)
            ).fetchall())

        return documentos or None


def guardar_obra(nombre, archivos):

    return AlmacenAnalisis().guardar_obra(nombre, archivos)


def listar_obras():

    return AlmacenAnalisis().listar_obras()


def reemplazar_documento(obra_id, tipo, nombre, contenido):

    return AlmacenAnalisis().reemplazar_documento(obra_id, tipo, nombre, contenido)


def cargar_documentos(obra_id):

    return AlmacenAnalisis().cargar_documentos(obra_id)


def listar_analisis(obra_id):

    return AlmacenAnalisis().listar_analisis(obra_id)


def existe_obra(obra_id):

    return AlmacenAnalisis().existe_obra(obra_id)


def guardar(datos):

    AlmacenAnalisis().guardar(datos)


def cargar(identificador):

    return AlmacenAnalisis().cargar(
        identificador
    )


def modificar(identificador, cambio):

    return AlmacenAnalisis().modificar(
        identificador,
        cambio
    )
