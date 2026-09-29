# Implementación de PuertoCarpetas (B16, INTF-catalogo-carpetas) sobre Repositorio: única
# vía por la que `web`, a través de `catalogo`, organiza orígenes en carpetas sin SQL propio.
#
# Misma disciplina que RepositorioOrigenes/RepositorioEjecuciones (B23/B24): abre una
# conexión nueva por llamada (``repositorio_fabrica``) porque sqlite3 exige que cada
# conexión se use desde el hilo que la creó, y el hilo que atiende una petición ASGI no
# tiene por qué ser el que montó la composición.
#
# Las validaciones (nombre, colisión entre hermanas, ciclos) se ejecutan DENTRO del
# BEGIN IMMEDIATE y antes de la escritura, así que ningún rechazo deja cambios parciales
# y dos escrituras concurrentes no pueden colarse entre la comprobación y el alta.

from collections.abc import Callable

from ingesta.catalogo import (
    CarpetaConsulta,
    ContenidoCarpeta,
    ErrorCarpeta,
    NodoCarpeta,
    ResumenEliminacion,
    construir_arbol,
    forma_canonica_carpeta,
    forma_ciclo,
    validar_nombre_carpeta,
)

from .modelos import CarpetaRegistro
from .repositorio import Repositorio


def _consulta(carpeta: CarpetaRegistro) -> CarpetaConsulta:
    """Del registro interno al DTO público del puerto (nunca tipos de este subsistema)."""
    return CarpetaConsulta(
        id=carpeta.id,
        nombre=carpeta.nombre,
        carpeta_padre_id=carpeta.carpeta_padre_id,
        creado_en=carpeta.creado_en,
    )


class RepositorioCarpetas:
    """Adaptación de `Repositorio` al `PuertoCarpetas` que consume `web` (B16).

    Eliminar una carpeta NUNCA elimina orígenes: sus orígenes directos y sus
    subcarpetas pasan a la carpeta padre (o a la raíz) conservando identificadores y
    subárbol, y todo ello se confirma en una sola transacción (criterio 4 de B16).
    """

    def __init__(self, repositorio_fabrica: Callable[[], Repositorio]) -> None:
        self._fabrica = repositorio_fabrica

    def arbol(self) -> tuple[NodoCarpeta, ...]:
        with self._fabrica() as repo:
            return construir_arbol(_consulta(c) for c in repo.carpetas())

    def carpeta(self, carpeta_id: str) -> CarpetaConsulta:
        with self._fabrica() as repo:
            return _consulta(repo.carpeta(carpeta_id))  # KeyError si no existe (→ 404)

    def contenido(self, carpeta_id: str) -> ContenidoCarpeta:
        with self._fabrica() as repo:
            repo.carpeta(carpeta_id)  # KeyError si no existe (→ 404), nada escrito
            origenes = self._contar(repo, "origen", "carpeta_id", carpeta_id)
            subcarpetas = self._contar(repo, "carpeta", "carpeta_padre_id", carpeta_id)
            return ContenidoCarpeta(origenes_directos=origenes, subcarpetas=subcarpetas)

    def crear(self, nombre: str, carpeta_padre_id: str | None = None) -> CarpetaConsulta:
        nombre = validar_nombre_carpeta(nombre)
        with self._fabrica() as repo:
            with repo.transaccion():
                if carpeta_padre_id is not None:
                    repo.carpeta(carpeta_padre_id)  # KeyError si no existe (→ 404)
                self._rechazar_colision(repo, nombre, carpeta_padre_id, excluir_id=None)
                nueva = repo.crear_carpeta(nombre, carpeta_padre_id)
            return _consulta(nueva)

    def renombrar(self, carpeta_id: str, nombre_nuevo: str) -> CarpetaConsulta:
        nombre = validar_nombre_carpeta(nombre_nuevo)
        with self._fabrica() as repo:
            with repo.transaccion():
                actual = repo.carpeta(carpeta_id)  # KeyError si no existe (→ 404)
                # excluirse a sí misma: renombrar solo cambiando mayúsculas/espacios no
                # colisiona consigo misma, es un cambio de nombre legítimo
                self._rechazar_colision(
                    repo, nombre, actual.carpeta_padre_id, excluir_id=carpeta_id
                )
                repo.conexion.execute(
                    "UPDATE carpeta SET nombre = ? WHERE id = ?", (nombre, carpeta_id)
                )
            return _consulta(repo.carpeta(carpeta_id))

    def mover(self, carpeta_id: str, nuevo_padre_id: str | None) -> CarpetaConsulta:
        with self._fabrica() as repo:
            with repo.transaccion():
                actual = repo.carpeta(carpeta_id)  # KeyError si no existe (→ 404)
                if nuevo_padre_id is not None:
                    repo.carpeta(nuevo_padre_id)  # KeyError si no existe (→ 404)
                mapa_de_padres = {
                    fila["id"]: fila["carpeta_padre_id"]
                    for fila in repo.conexion.execute("SELECT id, carpeta_padre_id FROM carpeta")
                }
                if forma_ciclo(carpeta_id, nuevo_padre_id, mapa_de_padres):
                    raise ErrorCarpeta("carpetas_error_movimiento_invalido", nombre=actual.nombre)
                if nuevo_padre_id == actual.carpeta_padre_id:
                    return _consulta(actual)  # mover donde ya está: no-op sin colisión
                self._rechazar_colision(repo, actual.nombre, nuevo_padre_id, excluir_id=carpeta_id)
                repo.conexion.execute(
                    "UPDATE carpeta SET carpeta_padre_id = ? WHERE id = ?",
                    (nuevo_padre_id, carpeta_id),
                )
            return _consulta(repo.carpeta(carpeta_id))

    def eliminar(self, carpeta_id: str) -> ResumenEliminacion:
        with self._fabrica() as repo:
            with repo.transaccion():
                victima = repo.carpeta(carpeta_id)  # KeyError si no existe (→ 404)
                padre = victima.carpeta_padre_id
                subcarpetas = self._contar(repo, "carpeta", "carpeta_padre_id", carpeta_id)
                origenes = self._contar(repo, "origen", "carpeta_id", carpeta_id)
                # reubicar ANTES de borrar: las claves ajenas inmediatas rechazarían
                # borrar una carpeta con hijos; solo se re-apadrinan los hijos directos,
                # así el subárbol entero cambia de sitio conservando cada identificador
                repo.conexion.execute(
                    "UPDATE carpeta SET carpeta_padre_id = ? WHERE carpeta_padre_id = ?",
                    (padre, carpeta_id),
                )
                repo.conexion.execute(
                    """UPDATE origen SET carpeta_id = ?, actualizado_en = ?
                       WHERE carpeta_id = ?""",
                    (padre, repo.ahora().isoformat(), carpeta_id),
                )
                repo.conexion.execute("DELETE FROM carpeta WHERE id = ?", (carpeta_id,))
            return ResumenEliminacion(
                origenes_reubicados=origenes,
                subcarpetas_reubicadas=subcarpetas,
                carpeta_padre_id=padre,
            )

    def mover_origen(self, origen_id: str, carpeta_id: str | None) -> None:
        with self._fabrica() as repo, repo.transaccion():
            repo.origen(origen_id)  # KeyError si no existe (→ 404)
            if carpeta_id is not None:
                repo.carpeta(carpeta_id)  # KeyError si no existe (→ 404)
            repo.conexion.execute(
                "UPDATE origen SET carpeta_id = ?, actualizado_en = ? WHERE id = ?",
                (carpeta_id, repo.ahora().isoformat(), origen_id),
            )

    def _rechazar_colision(
        self,
        repo: Repositorio,
        nombre: str,
        carpeta_padre_id: str | None,
        *,
        excluir_id: str | None,
    ) -> None:
        """Un nombre que otra hermana ya toma (en forma canónica) no llega a escribirse.

        ``IS ?`` cubre el caso de la raíz (``carpeta_padre_id`` nulo) con el mismo
        parámetro que para una carpeta concreta.
        """
        forma = forma_canonica_carpeta(nombre)
        for fila in repo.conexion.execute(
            "SELECT id, nombre FROM carpeta WHERE carpeta_padre_id IS ?", (carpeta_padre_id,)
        ):
            if excluir_id is not None and fila["id"] == excluir_id:
                continue
            if forma_canonica_carpeta(fila["nombre"]) == forma:
                raise ErrorCarpeta(
                    "carpetas_error_nombre_colisiona", nombre=nombre, existente=fila["nombre"]
                )

    def _contar(self, repo: Repositorio, tabla: str, columna: str, carpeta_id: str) -> int:
        fila = repo.conexion.execute(
            f"SELECT COUNT(*) FROM {tabla} WHERE {columna} = ?", (carpeta_id,)
        ).fetchone()
        return fila[0]
