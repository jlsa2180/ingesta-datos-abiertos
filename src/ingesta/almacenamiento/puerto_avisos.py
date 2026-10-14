# Implementación de PuertoAvisos (B54, INTF-catalogo-avisos) sobre Repositorio: la
# persistencia del núcleo de avisos de fallo y recuperación, única vía por la que se
# escribe y consulta, sin exponer SQL a los consumidores.
#
# Misma propiedad de conexiones que los puertos de B23/B24/B16: abre una conexión nueva
# por llamada (``repositorio_fabrica``) porque el hilo que dispare o presente un aviso
# (B58) no tiene por qué ser el que montó la composición.

from collections.abc import Callable
from datetime import datetime

from ingesta.catalogo import (
    AvisoConsulta,
    detalle_error_seguro,
    validar_categoria,
)

from ._catalogo import _nuevo_id
from .repositorio import Repositorio

# La consulta ordena `ultima_ocurrencia DESC, rowid DESC`: lo más reciente primero y, a
# igual instante (absorciones en el mismo tick del reloj), el orden de inserción — el
# mismo desempate estable que `ejecuciones_de`.
_ORDEN = " ORDER BY ultima_ocurrencia DESC, rowid DESC"


class RepositorioAvisos:
    """Adaptación de `Repositorio` al `PuertoAvisos` de `catalogo` (B54).

    Cada escritura confirma completa en su `transaccion()` (BEGIN IMMEDIATE) y el aviso
    abierto se busca DENTRO de esa transacción: dos fallos concurrentes no pueden colar
    dos avisos abiertos para la misma pareja (además lo impide el índice único parcial de
    la migración 4). La validación de la categoría ocurre antes de abrir la base y el
    detalle se sanea con `detalle_error_seguro` antes de escribir: en el plano de control
    solo entra evidencia mínima saneada (criterio 3 de B54). El estado de entrega se
    actualiza en la misma fila y transacción que el aviso: sin cola aparte.
    """

    def __init__(self, repositorio_fabrica: Callable[[], Repositorio]) -> None:
        self._fabrica = repositorio_fabrica

    def registrar_fallo(
        self,
        origen_id: str,
        categoria: str,
        *,
        detalle: str | None = None,
        ejecucion_id: str | None = None,
    ) -> AvisoConsulta:
        categoria = validar_categoria(categoria)  # ErrorAviso antes de abrir la base
        detalle_sano = detalle_error_seguro(detalle)  # evidencia mínima saneada
        with self._fabrica() as repo, repo.transaccion():
            repo.origen(origen_id)  # KeyError: el origen no existe, nada escrito
            ahora = repo.ahora().isoformat()
            abierto = repo.conexion.execute(
                "SELECT id FROM aviso WHERE origen_id = ? AND categoria = ? AND cerrado_en IS NULL",
                (origen_id, categoria),
            ).fetchone()
            if abierto is None:
                # transición abierto: nace el aviso del episodio, pendiente de entrega
                id_aviso = _nuevo_id()
                repo.conexion.execute(
                    "INSERT INTO aviso (id, origen_id, categoria, detalle, ejecucion_id, "
                    "primera_ocurrencia, ultima_ocurrencia, ocurrencias) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
                    (id_aviso, origen_id, categoria, detalle_sano, ejecucion_id, ahora, ahora),
                )
            else:
                # repetición absorbida: última ocurrencia y contador; SIN reaviso, así
                # que el estado de entrega no se toca (criterio 1 de B54). La evidencia
                # (detalle y ejecución enlazada) pasa a ser la de la ocurrencia más
                # reciente, la del fallo vigente.
                id_aviso = abierto["id"]
                repo.conexion.execute(
                    "UPDATE aviso SET ultima_ocurrencia = ?, ocurrencias = ocurrencias + 1, "
                    "detalle = ?, ejecucion_id = ? WHERE id = ?",
                    (ahora, detalle_sano, ejecucion_id, id_aviso),
                )
            return self._consulta(repo, id_aviso)

    def registrar_recuperacion(self, origen_id: str, categoria: str) -> AvisoConsulta | None:
        categoria = validar_categoria(categoria)
        with self._fabrica() as repo, repo.transaccion():
            repo.origen(origen_id)
            abierto = repo.conexion.execute(
                "SELECT id FROM aviso WHERE origen_id = ? AND categoria = ? AND cerrado_en IS NULL",
                (origen_id, categoria),
            ).fetchone()
            if abierto is None:
                # sin aviso abierto no hay recuperación que registrar: ninguna
                # recuperación fantasma ni aviso nuevo (criterio 1 de B54)
                return None
            repo.conexion.execute(
                "UPDATE aviso SET cerrado_en = ? WHERE id = ? AND cerrado_en IS NULL",
                (repo.ahora().isoformat(), abierto["id"]),
            )
            return self._consulta(repo, abierto["id"])

    def avisos(self, origen_id: str | None = None) -> list[AvisoConsulta]:
        """Todos los avisos (historial completo: abiertos y cerrados), sin política de purga.

        De más reciente a más antigua `ultima_ocurrencia`; a igual instante, el orden de
        inserción. Con ``origen_id`` filtra el historial de ese origen (``KeyError`` si
        no existe: misma excepción estable que el resto del catálogo).
        """
        with self._fabrica() as repo:
            if origen_id is not None:
                repo.origen(origen_id)
                sentencia = "SELECT id FROM aviso WHERE origen_id = ?" + _ORDEN
                parametros: tuple[str, ...] = (origen_id,)
            else:
                sentencia, parametros = "SELECT id FROM aviso" + _ORDEN, ()
            filas = repo.conexion.execute(sentencia, parametros).fetchall()
            return [self._consulta(repo, fila["id"]) for fila in filas]

    def pendientes_de_entrega(self) -> list[AvisoConsulta]:
        """Los avisos con entrega pendiente o fallida (reintento), estén abiertos o cerrados.

        Un aviso ya entregado no vuelve a esta lista aunque absorba repeticiones mientras
        sigue abierto (sin reaviso); uno cuya entrega falló sigue aquí hasta que un
        reintento lo complete: fallar la entrega no pierde el aviso (criterio 3 de B54).
        """
        with self._fabrica() as repo:
            filas = repo.conexion.execute(
                "SELECT id FROM aviso WHERE estado_entrega <> 'entregado'" + _ORDEN
            ).fetchall()
            return [self._consulta(repo, fila["id"]) for fila in filas]

    def registrar_intento_entrega(self, aviso_id: str, *, entregado: bool) -> AvisoConsulta:
        """Registra un intento de entrega en la misma fila del aviso, de forma atómica.

        Éxito ⇒ ``entregado``; fallo ⇒ ``fallida`` (pendiente de reintento). En ambos
        casos el contador de intentos avanza y queda el instante del último. Un aviso
        inexistente es ``KeyError`` y no escribe nada.
        """
        with self._fabrica() as repo, repo.transaccion():
            existe = repo.conexion.execute(
                "SELECT 1 FROM aviso WHERE id = ?", (aviso_id,)
            ).fetchone()
            if existe is None:
                raise KeyError(f"No existe el aviso {aviso_id!r}")
            repo.conexion.execute(
                "UPDATE aviso SET estado_entrega = ?, intentos_entrega = intentos_entrega + 1, "
                "ultimo_intento_entrega = ? WHERE id = ?",
                ("entregado" if entregado else "fallida", repo.ahora().isoformat(), aviso_id),
            )
            return self._consulta(repo, aviso_id)

    @staticmethod
    def _consulta(repo: Repositorio, aviso_id: str) -> AvisoConsulta:
        """La fila del aviso convertida al DTO público congelado, campo a campo."""
        fila = repo.conexion.execute("SELECT * FROM aviso WHERE id = ?", (aviso_id,)).fetchone()
        if fila is None:  # inalcanzable: se consulta dentro de la misma transacción que escribió
            raise KeyError(f"No existe el aviso {aviso_id!r}")
        return AvisoConsulta(
            id=fila["id"],
            origen_id=fila["origen_id"],
            categoria=fila["categoria"],
            detalle=fila["detalle"],
            ejecucion_id=fila["ejecucion_id"],
            primera_ocurrencia=datetime.fromisoformat(fila["primera_ocurrencia"]),
            ultima_ocurrencia=datetime.fromisoformat(fila["ultima_ocurrencia"]),
            ocurrencias=fila["ocurrencias"],
            cerrado_en=(
                datetime.fromisoformat(fila["cerrado_en"])
                if fila["cerrado_en"] is not None
                else None
            ),
            estado_entrega=fila["estado_entrega"],
            intentos_entrega=fila["intentos_entrega"],
            ultimo_intento_entrega=(
                datetime.fromisoformat(fila["ultimo_intento_entrega"])
                if fila["ultimo_intento_entrega"] is not None
                else None
            ),
        )
