# Fachada del plano de control SQLite (WAL): núcleo, ejecuciones y configuración; catálogo y
# versiones viven en los módulos privados _catalogo y _versiones.

import sqlite3
from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ingesta.catalogo import FILTRO_EN_CURSO
from ingesta.config import cifrar_credenciales, descifrar_credenciales, validar_clave

from ._carpetas import MixinCarpetas
from ._catalogo import MixinCatalogo, _nuevo_id
from ._versiones import MixinVersiones
from .migraciones import aplicar_migraciones, transaccion
from .modelos import (
    RESULTADOS_EJECUCION,
    TIPOS_EJECUCION,
    EjecucionRegistro,
    OrigenRegistro,
)


class Repositorio(MixinCatalogo, MixinCarpetas, MixinVersiones):
    """Única puerta al plano de control SQLite; abre en WAL y aplica migraciones al crear.

    ``reloj`` inyecta el tiempo (pruebas deterministas). El destino ``sqlite_interna``
    comparte esta conexión: sus escrituras participan de ``transaccion()``. El catálogo
    se reparte en mixins privados de esta misma clase — `_catalogo` (destinos, orígenes,
    campos), `_carpetas` (carpetas, B16) y `_versiones` (versiones y estado de filas) —,
    así que los métodos públicos, sus firmas y su frontera transaccional no cambian.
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

    def _fila(self, tabla: str, id_entidad: str) -> sqlite3.Row:
        fila = self._conexion.execute(
            f"SELECT * FROM {tabla} WHERE id = ?", (id_entidad,)
        ).fetchone()
        if fila is None:
            raise KeyError(f"No existe {tabla} {id_entidad!r}")
        return fila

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

    def ultima_ejecucion_completada(self, origen_id: str) -> EjecucionRegistro | None:
        """La ejecución completada más reciente del origen, o ``None`` si nunca terminó una.

        Una ejecución en curso (``resultado`` aún nulo) no cuenta: el estado derivado del
        origen (B23) se apoya en la última que sí cerró, para no mostrar un estado roto
        mientras el despachador la tiene en marcha.
        """
        fila = self._conexion.execute(
            "SELECT id FROM ejecucion WHERE origen_id = ? AND resultado IS NOT NULL "
            "ORDER BY iniciada DESC, rowid DESC LIMIT 1",
            (origen_id,),
        ).fetchone()
        return self.ejecucion(fila["id"]) if fila else None

    def ejecuciones_de(self, origen_id: str, filtro: str | None = None) -> list[EjecucionRegistro]:
        """Las ejecuciones del origen, de más reciente a más antigua (criterio 1 de B24).

        Incluye las que siguen en curso (``resultado`` aún nulo). A igual ``iniciada``, el
        desempate es el orden de inserción (``rowid DESC``), el mismo criterio estable de
        ``ultima_ejecucion_completada``. El ``filtro`` debe venir validado con
        ``catalogo.validar_filtro_ejecucion``: aquí se re-comprueba contra los conjuntos
        cerrados y se traduce a una condición parametrizada, nunca a SQL libre.
        """
        if filtro is None:
            condicion, parametros = "", ()
        elif filtro == FILTRO_EN_CURSO:
            condicion, parametros = " AND resultado IS NULL", ()
        elif filtro in RESULTADOS_EJECUCION:
            condicion, parametros = " AND resultado = ?", (filtro,)
        else:
            raise ValueError(f"Filtro de ejecuciones no válido: {filtro!r}")
        filas = self._conexion.execute(
            f"SELECT id FROM ejecucion WHERE origen_id = ?{condicion} "
            "ORDER BY iniciada DESC, rowid DESC",
            (origen_id, *parametros),
        ).fetchall()
        return [self.ejecucion(fila["id"]) for fila in filas]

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

    # -- credenciales (B25, NFR5)

    def guardar_credenciales(
        self,
        origen_id: str,
        credenciales: Mapping[str, Any] | None,
        *,
        clave: bytes,
    ) -> OrigenRegistro:
        """Cifra y persiste las credenciales de un origen existente (CONTRACT-credenciales-locales).

        El cifrado ocurre ANTES de escribir: un fallo de clave o de valor deja la
        referencia como estaba. En ``credenciales_ref`` solo entra el valor opaco
        (cifrado autenticado con versión de formato); eliminar SOLO ocurre con ``None``
        o un mapeo sin entradas — cualquier otro tipo, también los falsy como ``[]``,
        ``""`` o ``0``, es un ``ErrorCredencial`` que no altera lo guardado. La clave se
        exige y valida en todas las operaciones (también al eliminar): ausente o mal
        formada falla con ``ErrorClaveCifrados`` sin escribir. Origen inexistente es un
        ``KeyError`` estable sin secretos. La clave la aporta el llamador (la
        composición la lee de ``INGESTA_CLAVE_CIFRADO``): aquí no hay lectura de entorno.
        """
        eliminar = credenciales is None or (isinstance(credenciales, Mapping) and not credenciales)
        if eliminar:
            # la clave se valida también al eliminar (mismo cierre que al guardar):
            # el sobre que produce se descarta, la referencia pasa a NULL
            cifrar_credenciales({}, clave)
            valor_opaco = None
        else:
            # cifrar antes de abrir la transacción: nada se escribe si la clave o el
            # valor no valen (ErrorClaveCifrados / ErrorCredencial de secretos)
            valor_opaco = cifrar_credenciales(credenciales, clave)
        with self.transaccion():
            self._fila("origen", origen_id)  # KeyError si no existe: nada escrito aún
            self._conexion.execute(
                "UPDATE origen SET credenciales_ref = ?, actualizado_en = ? WHERE id = ?",
                (valor_opaco, self._ahora().isoformat(), origen_id),
            )
        return self.origen(origen_id)

    def leer_credenciales(self, origen_id: str, *, clave: bytes) -> dict[str, Any] | None:
        """Descifra las credenciales del origen, SOLO bajo petición explícita con su clave.

        Devuelve ``None`` si el origen no tiene credenciales guardadas; la clave se
        valida SIEMPRE — también en esa lectura vacía, como el resto de operaciones
        (CONTRACT-credenciales-locales): ausente o mal formada es ``ErrorClaveCifrados``
        aunque no haya sobre que descifrar. Ni el listado ni ``origen()`` descifran
        nunca: exponen únicamente el valor opaco. Origen inexistente es el mismo
        ``KeyError`` estable que el resto del catálogo.
        """
        fila = self._conexion.execute(
            "SELECT credenciales_ref FROM origen WHERE id = ?", (origen_id,)
        ).fetchone()
        if fila is None:
            raise KeyError(f"No existe origen {origen_id!r}")
        validar_clave(clave)
        if fila["credenciales_ref"] is None:
            return None
        return descifrar_credenciales(fila["credenciales_ref"], clave)
