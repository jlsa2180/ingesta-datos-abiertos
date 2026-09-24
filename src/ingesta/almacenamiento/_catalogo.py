# Catálogo del plano de control: altas y consultas de destinos, carpetas, orígenes y campos.

import json
import sqlite3
import uuid
from collections.abc import Iterable

from .identificadores import SUFIJO_HISTORICO, normalizar_identificador, tabla_historico
from .modelos import (
    POLITICAS_VERSIONES,
    TIPOS_DESTINO,
    CampoRegistro,
    CarpetaRegistro,
    DestinoRegistro,
    OrigenRegistro,
)


class MixinCatalogo:
    """Mitad de catálogo de ``Repositorio``, extraída a este módulo privado por cohesión.

    Los métodos siguen siendo los de ``Repositorio``: el anfitrión aporta ``self._conexion``,
    ``self._ahora``, ``self.transaccion()`` y ``self._fila``, de modo que las altas participan
    de su misma conexión y frontera transaccional.
    """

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


def _nuevo_id() -> str:
    return uuid.uuid4().hex


def _ultimo_id(conexion: sqlite3.Connection, tabla: str) -> str:
    fila = conexion.execute(f"SELECT id FROM {tabla} ORDER BY rowid DESC LIMIT 1").fetchone()
    return fila["id"]
