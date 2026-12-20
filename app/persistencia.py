import json
import sqlite3

from pathlib import Path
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
