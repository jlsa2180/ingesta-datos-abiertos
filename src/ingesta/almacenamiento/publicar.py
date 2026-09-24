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
    historico y ``EstadoFila`` a la vez. Con ``csv`` el orden es: temporales → COMMIT del
    plano → renombrado (primero ``versiones/`` y al final ``vigente.csv``, que es lo que
    hace visible la versión). Si el renombrado falla tras el COMMIT, se compensa el plano
    (se restaura la versión y el estado de filas anteriores) y se retiran los ficheros que
    el renombrado llegó a confirmar: plano y CSV no quedan divergentes. La retención
    ``versiones_max`` corre al final y no revierte lo publicado: si falla, devuelve un aviso.

    Devuelve los avisos de la escritura y de la retención (p. ej., columnas nuevas o
    desaparecidas) para que la ejecución los registre; la detección de cambios y sus
    conteos son de B20.
    """
    origen = repositorio.origen(escritura.origen_id)
    limite = repositorio.versiones_max_de(origen.id)
    if destino.tipo == "sqlite_interna":
        # transacción fuera y escritura dentro: el COMMIT llega tras confirmar el destino
        with (
            repositorio.transaccion(),
            destino.abrir_escritura(escritura, origen.nombre) as en_curso,
        ):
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
            avisos_retencion = _retener(repositorio, destino, origen, limite)
    elif destino.tipo == "csv":
        confirmado = False
        try:
            with destino.abrir_escritura(escritura, origen.nombre) as en_curso:
                en_curso.aplicar()
                # copia del estado previo, por si hay que compensar el plano
                estado_previo = repositorio.estado_fila(origen.id)
                vigente_previa = repositorio.version_vigente(origen.id)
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
                confirmado = True
                # al salir del bloque se renombran los temporales (_confirmar)
        except BaseException:
            if confirmado:
                repositorio.revertir_publicacion(
                    origen.id,
                    version_id=escritura.version_id,
                    version_previa_id=vigente_previa.id if vigente_previa else None,
                    estado_previo=estado_previo,
                )
                en_curso.deshacer()
            raise
        avisos_retencion = _retener(repositorio, destino, origen, limite)
    else:
        raise NotImplementedError(
            f"publicar_version no soporta destinos de tipo {destino.tipo!r} (F03: B27)"
        )
    return en_curso.avisos + avisos_retencion


def _retener(
    repositorio: "Repositorio", destino: Destino, origen: "OrigenRegistro", limite: int
) -> list[str]:
    """Aplica ``versiones_max``: retira antes la versión histórica más antigua; la vigente no.

    La retención nunca revierte lo publicado: si no puede retirar una versión histórica
    (permisos, fichero bloqueado…), devuelve el fallo como aviso y se detiene.
    """
    versiones = repositorio.versiones(origen.id)
    if len(versiones) <= limite:
        return []
    avisos: list[str] = []
    for version in versiones[:-limite]:
        if version.vigente:
            continue
        try:
            destino.eliminar_version(origen.nombre, version.id)
        except Exception as error:
            avisos.append(
                "retención incompleta: no se pudo retirar la versión histórica "
                f"{version.id!r} del destino: {error}"
            )
            break
    return avisos
