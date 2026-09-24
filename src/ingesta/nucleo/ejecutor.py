# Ejecución de una ingesta: extrae vía una Fuente, detecta cambios por hash y publica la
# versión de forma atómica con almacenamiento; sin SQL ni HTTP directo (lo hace cumplir el atlas).

import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol

from ingesta.almacenamiento import (
    Destino,
    EjecucionRegistro,
    OrigenRegistro,
    Repositorio,
    VersionAEscribir,
    abrir_destino,
    publicar_version,
)

from .cambios import detectar_cambios


class Fuente(Protocol):
    """Lo que nucleo le pide a un conector: las filas crudas de un origen, sin persistir.

    Protocolo estructural (los conectores de ``fuentes``, B09, no importan nucleo para
    satisfacerlo). Las filas llevan valores JSON-serializables; las pruebas usan una
    ``Fuente`` falsa: nunca hay red aquí.
    """

    def leer(self, origen: OrigenRegistro) -> Iterable[Mapping[str, object]]: ...


@dataclass(frozen=True)
class ResumenIngesta:
    """Lo que una ejecución deja consultable: su registro cerrado y los avisos de publicación.

    Los avisos (p. ej. columnas nuevas o desaparecidas) vuelven al llamador: la entidad
    ``Ejecucion`` aún no los persiste y B23 decidirá su presentación.
    """

    ejecucion: EjecucionRegistro
    avisos: tuple[str, ...] = ()


def ejecutar_ingesta(
    repositorio: Repositorio,
    origen: OrigenRegistro,
    fuente: Fuente,
    *,
    destino: Destino | None = None,
    tipo: str = "manual",
) -> ResumenIngesta:
    """Ejecuta la ingesta de un origen y la deja terminada en exactamente un estado final.

    ``ok_con_cambios``: publica la versión nueva — destino y plano de control se confirman
    de forma atómica con ``publicar_version`` (B21); ante fallo aquél conserva la versión
    anterior — y registra los totales de filas nuevas, cambiadas y eliminadas.
    ``ok_sin_cambios``: no publica nada; la versión vigente sigue siéndolo.
    ``error``: registra el detalle y ningún conteo parcial; nada cambia para el origen.

    Política de entrada vacía (explícita, hallazgo 5 de B02): una extracción vacía se
    trata como fallo de la fuente, no como eliminación de lo ingerido — la ejecución
    termina en ``error`` y no se publica ni elimina nada.
    """
    ejecucion = repositorio.iniciar_ejecucion(origen.id, tipo)
    try:
        crudas = list(fuente.leer(origen))
        deteccion = detectar_cambios(crudas, repositorio.estado_fila(origen.id), origen.clave)
    except Exception as error:
        return ResumenIngesta(_cerrar_en_error(repositorio, ejecucion.id, error))
    if not crudas:
        cierre = repositorio.cerrar_ejecucion(
            ejecucion.id,
            "error",
            detalle_error=(
                "entrada vacía: la fuente no devolvió filas; por política no se publica "
                "nada ni se dan por eliminadas las filas anteriores"
            ),
        )
        return ResumenIngesta(cierre)
    if not deteccion.hay_cambios:
        cierre = repositorio.cerrar_ejecucion(
            ejecucion.id,
            "ok_sin_cambios",
            filas_nuevas=0,
            filas_cambiadas=0,
            filas_eliminadas=0,
        )
        return ResumenIngesta(cierre)
    escritura = VersionAEscribir(
        origen_id=origen.id,
        version_id=uuid.uuid4().hex,  # id de versión único en todo el plano de control
        hash_archivo=deteccion.hash_archivo,
        columnas=deteccion.columnas,
        filas=deteccion.filas,
        politica_versiones=origen.politica_versiones,
    )
    try:
        avisos = publicar_version(
            repositorio,
            destino or abrir_destino(repositorio.destino(origen.destino_id), repositorio),
            escritura,
        )
    except Exception as error:
        return ResumenIngesta(_cerrar_en_error(repositorio, ejecucion.id, error))
    cierre = repositorio.cerrar_ejecucion(
        ejecucion.id,
        "ok_con_cambios",
        filas_nuevas=deteccion.nuevas,
        filas_cambiadas=deteccion.cambiadas,
        filas_eliminadas=deteccion.eliminadas,
    )
    return ResumenIngesta(cierre, tuple(avisos))


def _cerrar_en_error(
    repositorio: Repositorio, ejecucion_id: str, error: Exception
) -> EjecucionRegistro:
    """Cierra la ejecución en ``error`` con el detalle; sin conteos parciales."""
    return repositorio.cerrar_ejecucion(
        ejecucion_id,
        "error",
        detalle_error=f"{type(error).__name__}: {error}",
    )
