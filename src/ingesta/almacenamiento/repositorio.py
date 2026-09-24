# Plano de control: catálogo, ejecuciones, versiones y estado de filas en SQLite (WAL).

import json
import sqlite3
import uuid
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from pathlib import Path

from .identificadores import SUFIJO_HISTORICO, normalizar_identificador, tabla_historico
from .migraciones import aplicar_migraciones, transaccion
from .modelos import (
    POLITICAS_VERSIONES,
    RESULTADOS_EJECUCION,
    TIPOS_DESTINO,
    TIPOS_EJECUCION,
    CampoRegistro,
    CarpetaRegistro,
    DestinoRegistro,
    EjecucionRegistro,
    FilaDatos,
    OrigenRegistro,
    VersionRegistro,
)


class Repositorio:
    """Única puerta al plano de control SQLite; abre en WAL y aplica migraciones al crear.

    ``reloj`` inyecta el tiempo (pruebas deterministas). El destino ``sqlite_interna``
    comparte esta conexión: sus escrituras participan de ``transaccion()``.
    """

    def __init__(self, ruta: str | Path, *, reloj: Callable[[], datetime] | None = None) -> None:
        self._ahora = reloj or (lambda: datetime.now(UTC))
        self._conexion = sqlite3.connect(str(ruta), isolation_level=None)
        self._conexion.row_factory = sqlite3.Row
        self._conexion.execute("PRAGMA journal_mode=WAL")
        self._conexion.execute("PRAGMA synchronous=NORMAL")
        self._conexion.execute("PRAGMA foreign_keys=ON")
        aplicar_migraciones(self._conexion, ahora=lambda: self._ahora().isoformat())

    @property
    def conexion(self) -> sqlite3.Connection:
        """Conexión compartida (la usa el destino ``sqlite_interna``; no cerrar aquí)."""
        return self._conexion

    def ahora(self) -> datetime:
        return self._ahora()

    def transaccion(self) -> AbstractContextManager[sqlite3.Connection]:
        """Contexto transaccional: si el bloque falla, nada de lo escrito se confirma."""
        return transaccion(self._conexion)

    def close(self) -> None:
        self._conexion.close()

    def __enter__(self) -> "Repositorio":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- destinos

    def crear_destino(
        self,
        nombre: str,
        tipo: str,
        *,
        configuracion: dict | None = None,
        credenciales_ref: str | None = None,
    ) -> DestinoRegistro:
        """Registra un destino; el por defecto (SQLite interna) solo lo siembran las migraciones."""
        if tipo not in TIPOS_DESTINO:
            raise ValueError(f"Tipo de destino no válido: {tipo!r}")
        if not nombre:
            raise ValueError("El destino necesita nombre")
        self._conexion.execute(
            "INSERT INTO destino (id, nombre, tipo, configuracion, credenciales_ref, por_defecto)"
            " VALUES (?, ?, ?, ?, ?, 0)",
            (
                _nuevo_id(),
                nombre,
                tipo,
                json.dumps(configuracion or {}, ensure_ascii=False),
                credenciales_ref,
            ),
        )
        return self.destino(_ultimo_id(self._conexion, "destino"))

    def _fila(self, tabla: str, id_entidad: str) -> sqlite3.Row:
        fila = self._conexion.execute(
            f"SELECT * FROM {tabla} WHERE id = ?", (id_entidad,)
        ).fetchone()
        if fila is None:
            raise KeyError(f"No existe {tabla} {id_entidad!r}")
        return fila

    def destino(self, destino_id: str) -> DestinoRegistro:
        return DestinoRegistro.desde_fila(self._fila("destino", destino_id))

    def destino_por_defecto(self) -> DestinoRegistro:
        """El destino ``sqlite_interna`` sembrado por las migraciones (exactamente uno)."""
        fila = self._conexion.execute("SELECT id FROM destino WHERE por_defecto = 1").fetchone()
        if fila is None:
            raise RuntimeError("No hay destino por defecto: el plano de control está corrupto")
        return self.destino(fila["id"])

    # -- carpetas y orígenes

    def crear_carpeta(self, nombre: str, carpeta_padre_id: str | None = None) -> CarpetaRegistro:
        id_carpeta = _nuevo_id()
        self._conexion.execute(
            "INSERT INTO carpeta (id, nombre, carpeta_padre_id, creado_en) VALUES (?, ?, ?, ?)",
            (id_carpeta, nombre, carpeta_padre_id, self._ahora().isoformat()),
        )
        return self.carpeta(id_carpeta)

    def carpeta(self, carpeta_id: str) -> CarpetaRegistro:
        return CarpetaRegistro.desde_fila(self._fila("carpeta", carpeta_id))

    def crear_origen(
        self,
        nombre: str,
        tipo: str,
        *,
        url: str = "",
        descripcion: str = "",
        carpeta_id: str | None = None,
        configuracion_extraccion: dict | None = None,
        programacion_activa: bool = False,
        frecuencia: str | None = None,
        politica_versiones: str = "solo_ultima",
        cortesia: dict | None = None,
        destino_id: str | None = None,
        clave: Iterable[str] = (),
        versiones_max: int | None = None,
        credenciales_ref: str | None = None,
    ) -> OrigenRegistro:
        """Registra un origen; sin ``destino_id`` sus datos van al destino por defecto.

        Rechaza un nombre cuya forma normalizada ya tenga otro origen, o que sea la de
        otro con el sufijo ``__historico`` (o a la inversa): tabla, tabla histórica y
        carpeta se derivan de esas formas y dos orígenes compartirían ubicación física.
        """
        if not nombre:
            raise ValueError("El origen necesita nombre")
        if politica_versiones not in POLITICAS_VERSIONES:
            raise ValueError(f"Política de versiones no válida: {politica_versiones!r}")
        forma = normalizar_identificador(nombre)  # la tabla/fichero del origen se formará con él
        destino_id = destino_id or self.destino_por_defecto().id
        instante = self._ahora().isoformat()
        with self.transaccion():  # la comprobación de colisión y el alta, atómicas
            for fila in self._conexion.execute("SELECT nombre FROM origen"):
                forma_existente = normalizar_identificador(fila["nombre"])
                if forma_existente == forma:
                    raise ValueError(
                        f"El origen {nombre!r} colisiona con el origen {fila['nombre']!r}: "
                        f"ambos normalizan a {forma!r} y compartirían tabla y carpeta"
                    )
                # el sufijo del histórico está reservado: en cualquiera de los dos órdenes
                # de creación, la tabla de datos de uno sería la histórica del otro
                if forma == forma_existente + SUFIJO_HISTORICO:
                    raise ValueError(
                        f"El origen {nombre!r} colisiona con el origen {fila['nombre']!r}: su "
                        f"tabla de datos sería la tabla histórica reservada de aquel "
                        f"({tabla_historico(fila['nombre'])!r})"
                    )
                if forma_existente == forma + SUFIJO_HISTORICO:
                    raise ValueError(
                        f"El origen {nombre!r} colisiona con el origen {fila['nombre']!r}: su "
                        f"tabla histórica ({tabla_historico(nombre)!r}) es la tabla de datos "
                        "de aquel; el sufijo __historico está reservado"
                    )
            self._conexion.execute(
                """INSERT INTO origen (id, nombre, descripcion, carpeta_id, tipo, url,
                       configuracion_extraccion, programacion_activa, frecuencia,
                       politica_versiones, cortesia, destino_id, clave, versiones_max,
                       credenciales_ref, creado_en, actualizado_en, ultimo_error)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)""",
                (
                    _nuevo_id(),
                    nombre,
                    descripcion,
                    carpeta_id,
                    tipo,
                    url,
                    json.dumps(configuracion_extraccion or {}, ensure_ascii=False),
                    int(programacion_activa),
                    frecuencia,
                    politica_versiones,
                    json.dumps(cortesia or {}, ensure_ascii=False),
                    destino_id,
                    json.dumps(list(clave), ensure_ascii=False),
                    versiones_max,
                    credenciales_ref,
                    instante,
                    instante,
                ),
            )
        return self.origen(_ultimo_id(self._conexion, "origen"))

    def origen(self, origen_id: str) -> OrigenRegistro:
        return OrigenRegistro.desde_fila(self._fila("origen", origen_id))

    # -- campos

    def crear_campo(
        self,
        origen_id: str,
        nombre_tecnico: str,
        nombre_visible: str,
        *,
        descripcion: str = "",
        tipo_dato: str | None = None,
        ruta_extraccion: str | None = None,
        incluido: bool = True,
    ) -> CampoRegistro:
        id_campo = _nuevo_id()
        self._conexion.execute(
            """INSERT INTO campo (id, origen_id, nombre_tecnico, nombre_visible, descripcion,
                   tipo_dato, ruta_extraccion, incluido)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                id_campo,
                origen_id,
                nombre_tecnico,
                nombre_visible,
                descripcion,
                tipo_dato,
                ruta_extraccion,
                int(incluido),
            ),
        )
        return self.campo(id_campo)

    def campo(self, campo_id: str) -> CampoRegistro:
        return CampoRegistro.desde_fila(self._fila("campo", campo_id))

    def campos_de(self, origen_id: str) -> list[CampoRegistro]:
        return [
            self.campo(fila["id"])
            for fila in self._conexion.execute(
                "SELECT id FROM campo WHERE origen_id = ? ORDER BY nombre_tecnico", (origen_id,)
            )
        ]

    # -- ejecuciones

    def iniciar_ejecucion(self, origen_id: str, tipo: str = "manual") -> EjecucionRegistro:
        if tipo not in TIPOS_EJECUCION:
            raise ValueError(f"Tipo de ejecución no válido: {tipo!r}")
        id_ejecucion = _nuevo_id()
        self._conexion.execute(
            "INSERT INTO ejecucion (id, origen_id, tipo, iniciada) VALUES (?, ?, ?, ?)",
            (id_ejecucion, origen_id, tipo, self._ahora().isoformat()),
        )
        return self.ejecucion(id_ejecucion)

    def cerrar_ejecucion(
        self,
        ejecucion_id: str,
        resultado: str,
        *,
        detalle_error: str | None = None,
        filas_nuevas: int | None = None,
        filas_cambiadas: int | None = None,
        filas_eliminadas: int | None = None,
    ) -> EjecucionRegistro:
        if resultado not in RESULTADOS_EJECUCION:
            raise ValueError(f"Resultado no válido: {resultado!r}")
        fila = self._conexion.execute(
            "SELECT iniciada FROM ejecucion WHERE id = ?", (ejecucion_id,)
        ).fetchone()
        if fila is None:
            raise KeyError(f"No existe la ejecución {ejecucion_id!r}")
        terminada = self._ahora()
        transcurrido = terminada - datetime.fromisoformat(fila["iniciada"])
        duracion_ms = int(transcurrido.total_seconds() * 1000)
        self._conexion.execute(
            """UPDATE ejecucion SET terminada = ?, duracion_ms = ?, resultado = ?,
                   detalle_error = ?, filas_nuevas = ?, filas_cambiadas = ?, filas_eliminadas = ?
               WHERE id = ?""",
            (
                terminada.isoformat(),
                duracion_ms,
                resultado,
                detalle_error,
                filas_nuevas,
                filas_cambiadas,
                filas_eliminadas,
                ejecucion_id,
            ),
        )
        return self.ejecucion(ejecucion_id)

    def ejecucion(self, ejecucion_id: str) -> EjecucionRegistro:
        return EjecucionRegistro.desde_fila(self._fila("ejecucion", ejecucion_id))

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

    # -- configuración

    def poner_configuracion(self, clave: str, valor: str) -> None:
        self._conexion.execute(
            "INSERT OR REPLACE INTO configuracion (clave, valor) VALUES (?, ?)", (clave, valor)
        )

    def configuracion(self, clave: str) -> str | None:
        fila = self._conexion.execute(
            "SELECT valor FROM configuracion WHERE clave = ?", (clave,)
        ).fetchone()
        return fila["valor"] if fila else None

    def versiones_max_de(self, origen_id: str) -> int:
        """Retención efectiva del origen: su ``versiones_max`` o la global de ``Configuracion``."""
        origen = self.origen(origen_id)
        if origen.versiones_max is not None:
            return origen.versiones_max
        global_max = self.configuracion("versiones_max")
        if global_max is None:
            raise ValueError(
                f"El origen {origen.nombre!r} no fija versiones_max y la configuración global "
                "tampoco: no se puede aplicar la retención (NFR6: nada en duro)"
            )
        return int(global_max)


def _nuevo_id() -> str:
    return uuid.uuid4().hex


def _ultimo_id(conexion: sqlite3.Connection, tabla: str) -> str:
    fila = conexion.execute(f"SELECT id FROM {tabla} ORDER BY rowid DESC LIMIT 1").fetchone()
    return fila["id"]
