# Publicación de versiones: escritura atómica destino + plano de control y retención versiones_max.

from typing import TYPE_CHECKING

from .destino import Destino, VersionAEscribir

if TYPE_CHECKING:
    from .modelos import OrigenRegistro
    from .repositorio import Repositorio


def publicar_version(
    repositorio: "Repositorio", destino: Destino, escritura: VersionAEscribir
) -> list[str]:
    """Escribe una versión en el destino y la publica en el plano de control de forma atómica.

    Con ``sqlite_interna`` todo comparte transacción: si algo falla, SQLite revierte datos,
    historico y ``EstadoFila`` a la vez. Con ``csv`` primero se escribe el fichero temporal
    y se confirma el plano de control; solo entonces el renombrado hace visible la versión,
    así un corte a mitad deja el CSV anterior y el ``EstadoFila`` intactos.

    Devuelve los avisos de la escritura (p. ej., columnas nuevas o desaparecidas) para
    que la ejecución los registre; la detección de cambios y sus conteos son de B20.
    """
    origen = repositorio.origen(escritura.origen_id)
    limite = repositorio.versiones_max_de(origen.id)
    if destino.tipo == "sqlite_interna":
        with repositorio.transaccion():
            with destino.abrir_escritura(escritura, origen.nombre) as en_curso:
                en_curso.aplicar()
            version = repositorio.registrar_version(
                origen.id,
                version_id=escritura.version_id,
                hash_archivo=escritura.hash_archivo,
                n_filas=len(escritura.filas),
                destino_id=destino.id,
                ubicacion=destino.ubicacion_vigente(origen.nombre),
            )
            repositorio.reemplazar_estado_fila(origen.id, escritura.filas, version.id)
            _retener(repositorio, destino, origen, limite)
    elif destino.tipo == "csv":
        with destino.abrir_escritura(escritura, origen.nombre) as en_curso:
            en_curso.aplicar()
            with repositorio.transaccion():
                version = repositorio.registrar_version(
                    origen.id,
                    version_id=escritura.version_id,
                    hash_archivo=escritura.hash_archivo,
                    n_filas=len(escritura.filas),
                    destino_id=destino.id,
                    ubicacion=destino.ubicacion_vigente(origen.nombre),
                )
                repositorio.reemplazar_estado_fila(origen.id, escritura.filas, version.id)
            _retener(repositorio, destino, origen, limite)
    else:
        raise NotImplementedError(
            f"publicar_version no soporta destinos de tipo {destino.tipo!r} (F03: B27)"
        )
    return en_curso.avisos


def _retener(
    repositorio: "Repositorio", destino: Destino, origen: "OrigenRegistro", limite: int
) -> None:
    """Aplica ``versiones_max``: retira antes la versión histórica más antigua; la vigente no."""
    versiones = repositorio.versiones(origen.id)
    if len(versiones) <= limite:
        return
    for version in versiones[:-limite]:
        if not version.vigente:
            destino.eliminar_version(origen.nombre, version.id)
