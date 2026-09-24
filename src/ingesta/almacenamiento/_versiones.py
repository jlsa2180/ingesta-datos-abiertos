# Versiones y estado de filas del plano de control: alta, consulta y compensación de publicaciones.

from collections.abc import Iterable

from .identificadores import normalizar_identificador
from .modelos import FilaDatos, VersionRegistro


class MixinVersiones:
    """Operaciones de ``VersionDatos`` y ``EstadoFila`` de ``Repositorio``, en módulo privado.

    El anfitrión ``Repositorio`` aporta ``self._conexion``, ``self._ahora`` y
    ``self.transaccion()``: ``revertir_publicacion`` conserva así la frontera transaccional
    de la publicación atómica (CONTRACT-publicacion-atomica).
    """

    # -- versiones y estado de filas

    def registrar_version(
        self,
        origen_id: str,
        *,
        version_id: str,
        hash_archivo: str,
        n_filas: int,
        destino_id: str,
        ubicacion: str,
    ) -> VersionRegistro:
        """Da de alta una versión con el id dado y la marca vigente; la anterior deja de serlo.

        El id lo aporta quien orquesta (B20) y es el mismo que marcan las filas del destino
        (``_version``), el ``EstadoFila`` y el fichero de versión: una sola identidad. Se
        rechaza un id ya registrado y uno que, normalizado, colisione con otra versión del
        mismo origen: el fichero ``versiones/<id>.csv`` perdería la distinción.
        """
        forma = normalizar_identificador(version_id)  # el id acaba en versiones/<id>.csv
        if self._conexion.execute(
            "SELECT 1 FROM version_datos WHERE id = ?", (version_id,)
        ).fetchone():
            raise ValueError(
                f"El id de versión {version_id!r} ya está registrado en el plano de control"
            )
        for fila in self._conexion.execute(
            "SELECT id FROM version_datos WHERE origen_id = ?", (origen_id,)
        ):
            if normalizar_identificador(fila["id"]) == forma:
                raise ValueError(
                    f"El id de versión {version_id!r} colisiona con {fila['id']!r} al "
                    f"normalizarlo ({forma!r}): elige un id que los distinga"
                )
        self._conexion.execute(
            "UPDATE version_datos SET vigente = 0 WHERE origen_id = ? AND vigente = 1",
            (origen_id,),
        )
        self._conexion.execute(
            """INSERT INTO version_datos (id, origen_id, fecha, hash_archivo, n_filas,
                   destino_id, ubicacion, vigente)
               VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
            (
                version_id,
                origen_id,
                self._ahora().isoformat(),
                hash_archivo,
                n_filas,
                destino_id,
                ubicacion,
            ),
        )
        return self.version(version_id)

    def version(self, version_id: str) -> VersionRegistro:
        return VersionRegistro.desde_fila(self._fila("version_datos", version_id))

    def versiones(self, origen_id: str) -> list[VersionRegistro]:
        """Versiones del origen de la más antigua a la más reciente."""
        return [
            VersionRegistro.desde_fila(fila)
            for fila in self._conexion.execute(
                "SELECT * FROM version_datos WHERE origen_id = ? ORDER BY fecha, id",
                (origen_id,),
            )
        ]

    def version_vigente(self, origen_id: str) -> VersionRegistro | None:
        fila = self._conexion.execute(
            "SELECT * FROM version_datos WHERE origen_id = ? AND vigente = 1", (origen_id,)
        ).fetchone()
        return VersionRegistro.desde_fila(fila) if fila else None

    def reemplazar_estado_fila(
        self, origen_id: str, filas: Iterable[FilaDatos], version_id: str
    ) -> None:
        """Sustituye el estado de filas del origen por el de la versión nueva.

        Borrado total + inserción por lotes: nunca un parámetro por clave, así el límite
        de variables de SQLite no limita el número de filas.
        """
        self._conexion.execute("DELETE FROM estado_fila WHERE origen_id = ?", (origen_id,))
        self._conexion.executemany(
            "INSERT INTO estado_fila (origen_id, clave, hash, version_id) VALUES (?, ?, ?, ?)",
            [(origen_id, fila.clave, fila.hash, version_id) for fila in filas],
        )

    def estado_fila(self, origen_id: str) -> dict[str, tuple[str, str]]:
        """Estado vigente del origen: clave → (hash de fila, versión en que se vio)."""
        return {
            fila["clave"]: (fila["hash"], fila["version_id"])
            for fila in self._conexion.execute(
                "SELECT clave, hash, version_id FROM estado_fila WHERE origen_id = ?",
                (origen_id,),
            )
        }

    def revertir_publicacion(
        self,
        origen_id: str,
        *,
        version_id: str,
        version_previa_id: str | None,
        estado_previo: dict[str, tuple[str, str]],
    ) -> None:
        """Compensa una publicación a medias en un destino no transaccional (csv).

        Quita del plano la versión nueva y restaura la vigencia y el estado de filas
        anteriores, dejando el plano coherente con el destino, que quedó como estaba.
        La usa ``publicar_version`` cuando el renombrado falla tras el COMMIT.
        """
        with self.transaccion():
            # el estado de filas primero: referencia a la versión que luego se retira (FK)
            self._conexion.execute("DELETE FROM estado_fila WHERE origen_id = ?", (origen_id,))
            self._conexion.executemany(
                "INSERT INTO estado_fila (origen_id, clave, hash, version_id) VALUES (?, ?, ?, ?)",
                [
                    (origen_id, clave, hash_fila, version)
                    for clave, (hash_fila, version) in estado_previo.items()
                ],
            )
            self._conexion.execute("DELETE FROM version_datos WHERE id = ?", (version_id,))
            if version_previa_id is not None:
                self._conexion.execute(
                    "UPDATE version_datos SET vigente = 1 WHERE id = ?", (version_previa_id,)
                )
