# Catálogo del plano de control: altas y consultas de destinos, carpetas, orígenes y campos.

import json
import sqlite3
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime

from ingesta.catalogo.rutas import EventoRutaExtraccion, validar_contexto_cambio

from .identificadores import SUFIJO_HISTORICO, normalizar_identificador, tabla_historico
from .modelos import (
    POLITICAS_VERSIONES,
    TIPOS_DESTINO,
    CampoRegistro,
    CarpetaRegistro,
    DestinoRegistro,
    ErrorNombreColisiona,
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

    def destinos(self) -> list[DestinoRegistro]:
        """Todos los destinos registrados, en orden determinista por nombre.

        La usa el puerto de alta de orígenes (B23) para reutilizar un destino csv ya
        registrado con la misma carpeta en lugar de duplicarlo.
        """
        return [
            self.destino(fila["id"])
            for fila in self._conexion.execute("SELECT id FROM destino ORDER BY nombre")
        ]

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

    def carpetas(self) -> list[CarpetaRegistro]:
        """Todas las carpetas registradas, sin orden de consulta impuesto.

        La consume el puerto de carpetas (B16), que las devuelve ordenadas de forma
        determinista; aquí el orden SQL no interfiere con ese contrato.
        """
        return [
            self.carpeta(fila["id"]) for fila in self._conexion.execute("SELECT id FROM carpeta")
        ]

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
                    raise ErrorNombreColisiona(
                        f"El origen {nombre!r} colisiona con el origen {fila['nombre']!r}: "
                        f"ambos normalizan a {forma!r} y compartirían tabla y carpeta",
                        nombre=nombre,
                        existente=fila["nombre"],
                    )
                # el sufijo del histórico está reservado: en cualquiera de los dos órdenes
                # de creación, la tabla de datos de uno sería la histórica del otro
                if forma == forma_existente + SUFIJO_HISTORICO:
                    raise ErrorNombreColisiona(
                        f"El origen {nombre!r} colisiona con el origen {fila['nombre']!r}: su "
                        f"tabla de datos sería la tabla histórica reservada de aquel "
                        f"({tabla_historico(fila['nombre'])!r})",
                        nombre=nombre,
                        existente=fila["nombre"],
                    )
                if forma_existente == forma + SUFIJO_HISTORICO:
                    raise ErrorNombreColisiona(
                        f"El origen {nombre!r} colisiona con el origen {fila['nombre']!r}: su "
                        f"tabla histórica ({tabla_historico(nombre)!r}) es la tabla de datos "
                        "de aquel; el sufijo __historico está reservado",
                        nombre=nombre,
                        existente=fila["nombre"],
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

    def origenes(self) -> list[OrigenRegistro]:
        """Todos los orígenes registrados, en orden determinista por nombre.

        El programador (B22) la usa para reconciliar el job store contra el catálogo
        completo, que es la fuente de verdad de la programación.
        """
        return [
            self.origen(fila["id"])
            for fila in self._conexion.execute("SELECT id FROM origen ORDER BY nombre")
        ]

    def cambiar_programacion(
        self, origen_id: str, *, programacion_activa: bool, frecuencia: str | None
    ) -> OrigenRegistro:
        """Actualiza ``programacion_activa`` y ``frecuencia`` del origen.

        La forma canónica del intervalo (texto decimal en segundos) la valida y produce
        el programador antes de llegar aquí: este método solo persiste. Confirma en una
        transacción y actualiza ``actualizado_en``.
        """
        with self.transaccion():
            self._fila("origen", origen_id)  # KeyError si no existe: nada escrito aún
            self._conexion.execute(
                """UPDATE origen SET programacion_activa = ?, frecuencia = ?, actualizado_en = ?
                   WHERE id = ?""",
                (
                    int(programacion_activa),
                    frecuencia,
                    self._ahora().isoformat(),
                    origen_id,
                ),
            )
        return self.origen(origen_id)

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
        actor: str = "sistema",
        motivacion: str = "",
        origen_cambio: str = "sistema",
    ) -> CampoRegistro:
        """Da de alta el campo y anexa su primer evento de ruta en la misma transacción.

        El evento registra ruta anterior y nueva nulas si el alta no declara ruta. Sin
        contexto declarado, es un alta automática: actor ``sistema`` y motivación vacía;
        un ``origen_cambio`` ``manual`` o ``importacion`` exige motivación.
        """
        validar_contexto_cambio(
            actor, motivacion, origen_cambio, motivacion_opcional=origen_cambio == "sistema"
        )
        id_campo = _nuevo_id()
        with self.transaccion():  # el alta y su primer evento, juntos o nada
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
            self._anexar_evento_ruta(
                campo_id=id_campo,
                origen_id=origen_id,
                ruta_anterior=None,
                ruta_nueva=ruta_extraccion,
                actor=actor,
                motivacion=motivacion,
                origen_cambio=origen_cambio,
            )
        return self.campo(id_campo)

    def cambiar_ruta_extraccion(
        self,
        campo_id: str,
        ruta_nueva: str | None,
        *,
        actor: str,
        motivacion: str,
        origen_cambio: str,
    ) -> CampoRegistro:
        """Cambia ``ruta_extraccion`` y anexa el evento del cambio en una sola transacción.

        Valida actor, motivación y origen del cambio antes de escribir; la lectura de la
        ruta vigente y su actualización comparten el ``BEGIN IMMEDIATE``, de modo que el
        evento nunca se encadena contra una ruta obsoleta leída antes de bloquear. Si la
        ruta nueva es idéntica a la vigente, es un no-op: devuelve el campo sin anexar
        evento. Solo toca la columna de la ruta: ``nombre_visible`` e ``incluido`` quedan
        como estaban. Cualquier fallo dentro del bloque deja ruta e historial en su estado
        anterior (CONTRACT-historial-rutas-atomico).
        """
        validar_contexto_cambio(actor, motivacion, origen_cambio)
        with self.transaccion():  # leer la vigente, escribir la nueva y su evento: todo junto
            actual = self.campo(campo_id)  # KeyError si no existe: nada se ha escrito aún
            if ruta_nueva == actual.ruta_extraccion:
                return actual  # sin cambio real: no-op, sin evento adicional
            self._conexion.execute(
                "UPDATE campo SET ruta_extraccion = ? WHERE id = ?", (ruta_nueva, campo_id)
            )
            self._anexar_evento_ruta(
                campo_id=campo_id,
                origen_id=actual.origen_id,
                ruta_anterior=actual.ruta_extraccion,
                ruta_nueva=ruta_nueva,
                actor=actor,
                motivacion=motivacion,
                origen_cambio=origen_cambio,
            )
        return self.campo(campo_id)

    def historial_rutas_extraccion(self, campo_id: str) -> list[EventoRutaExtraccion]:
        """Eventos de ruta del campo en orden cronológico determinista.

        Ordena por fecha (persistida normalizada a UTC) y, a igual fecha, por la
        ``secuencia`` explícita del evento, no por el ``rowid``. Devuelve registros
        inmutables, nunca filas SQL. Un campo sin eventos (creado antes de la migración
        2) devuelve una lista vacía; uno inexistente lanza ``KeyError``.
        """
        self._fila("campo", campo_id)
        return [
            EventoRutaExtraccion.desde_fila(fila)
            for fila in self._conexion.execute(
                "SELECT * FROM campo_ruta_evento WHERE campo_id = ? ORDER BY fecha, secuencia",
                (campo_id,),
            )
        ]

    def campo(self, campo_id: str) -> CampoRegistro:
        return CampoRegistro.desde_fila(self._fila("campo", campo_id))

    def _anexar_evento_ruta(
        self,
        *,
        campo_id: str,
        origen_id: str,
        ruta_anterior: str | None,
        ruta_nueva: str | None,
        actor: str,
        motivacion: str,
        origen_cambio: str,
    ) -> None:
        """Anexa un evento al historial; la transacción la abre el método público llamador.

        La ``secuencia`` es el consecutivo del campo: calculada aquí dentro del
        ``BEGIN IMMEDIATE`` del llamador, da un desempate estable sin depender del rowid.
        La fecha se persiste normalizada a UTC, para que el orden cronológico no dependa
        del huso del reloj inyectado (CONTRACT-historial-rutas-atomico).
        """
        secuencia = self._conexion.execute(
            "SELECT COALESCE(MAX(secuencia), 0) + 1 FROM campo_ruta_evento WHERE campo_id = ?",
            (campo_id,),
        ).fetchone()[0]
        self._conexion.execute(
            """INSERT INTO campo_ruta_evento (id, campo_id, origen_id, ruta_anterior,
                   ruta_nueva, fecha, actor, motivacion, origen_cambio, secuencia)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                _nuevo_id(),
                campo_id,
                origen_id,
                ruta_anterior,
                ruta_nueva,
                _fecha_utc(self._ahora()),
                actor,
                motivacion,
                origen_cambio,
                secuencia,
            ),
        )

    def campos_de(self, origen_id: str) -> list[CampoRegistro]:
        return [
            self.campo(fila["id"])
            for fila in self._conexion.execute(
                "SELECT id FROM campo WHERE origen_id = ? ORDER BY nombre_tecnico", (origen_id,)
            )
        ]


def _nuevo_id() -> str:
    return uuid.uuid4().hex


def _fecha_utc(instante: datetime) -> str:
    """El instante del reloj como texto ISO en UTC: un mismo orden para cualquier huso."""
    if instante.tzinfo is None:
        raise ValueError(
            "El reloj debe aportar fechas con huso horario: sin él no se puede "
            f"normalizar {instante!r} a UTC"
        )
    return instante.astimezone(UTC).isoformat()


def _ultimo_id(conexion: sqlite3.Connection, tabla: str) -> str:
    fila = conexion.execute(f"SELECT id FROM {tabla} ORDER BY rowid DESC LIMIT 1").fetchone()
    return fila["id"]
