# Ejecución de una ingesta: extrae vía una Fuente, detecta cambios por hash y publica la
# versión de forma atómica con almacenamiento; sin SQL ni HTTP directo (lo hace cumplir el atlas).
# Desde B58 también traduce el resultado YA cerrado de una ejecución a transiciones de avisos
# (`disparar_avisos`), la regla única que comparten el disparo manual y el programado.

import logging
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
from ingesta.catalogo import Notificador, PuertoAvisos, categoria_de_fallo, entregar_pendientes

from .cambios import detectar_cambios

REGISTRO = logging.getLogger(__name__)

# Categorías que una ejecución correcta cierra al recuperarse (criterio 1 de B58). Desde
# B60 incluye `retraso`: una ejecución `ok_*` ES la ejecución a tiempo que renueva la
# evidencia de cadencia, así que el episodio de retraso termina ahí mismo. La APERTURA del
# retraso no sale de aquí: la vigila la salud (`vigilar_retrasos`), que sí ve el tiempo
# pasar entre ejecuciones.
_RECUPERABLES = ("fallo", "rotura_estructural", "retraso")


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


def disparar_avisos(
    resumen: ResumenIngesta,
    puerto_avisos: PuertoAvisos | None,
    notificador: Notificador | None,
) -> None:
    """La regla común de B58: traduce a avisos el resultado YA persistido de una ingesta.

    Se llama siempre DESPUÉS de que ``ejecutar_ingesta`` haya fijado y persistido el estado
    final, y fuera del camino que decide ese estado: el disparo no puede alterar el resultado
    cerrado, ni provocar un segundo cierre, ni escapar como fallo de la ingesta (criterio 2).
    Por eso envuelve TODO el trabajo del puerto —la transición y ``entregar_pendientes``,
    que ya absorbe el fallo del notificador pero no el suyo propio (SQLite bloqueada al
    consultar pendientes o registrar el intento)— y un fallo del ``PuertoAvisos`` queda en
    el log sin más consecuencia: la transición se reintentará de forma natural con la
    próxima ejecución del origen, porque la deduplicación de B54 es por transición.

    Con ``error`` registra ``fallo`` o ``rotura_estructural`` según ``categoria_de_fallo``
    del detalle (``ErrorEstructura:`` al inicio); con ``ok_*`` cierra una sola vez las
    categorías abiertas, ``retraso`` incluida desde B60 (``registrar_recuperacion`` ya es
    idempotente): la ejecución a tiempo es la recuperación del retraso. La apertura del
    retraso no ocurre aquí — la vigila la salud (``vigilar_retrasos``, B60) — porque entre
    ejecuciones no hay resultado que traducir. Sin puerto o sin notificador inyectados no
    hay disparo (composiciones mínimas y pruebas sin avisos).
    """
    if puerto_avisos is None or notificador is None:
        return
    ejecucion = resumen.ejecucion
    try:
        if ejecucion.resultado == "error":
            puerto_avisos.registrar_fallo(
                ejecucion.origen_id,
                categoria_de_fallo(ejecucion.detalle_error),
                detalle=ejecucion.detalle_error,
                ejecucion_id=ejecucion.id,
            )
        else:
            for categoria in _RECUPERABLES:
                puerto_avisos.registrar_recuperacion(ejecucion.origen_id, categoria)
        entregar_pendientes(puerto_avisos, notificador)
    except Exception:
        REGISTRO.exception(
            "El disparo de avisos falló tras cerrar la ejecución %s en %s; "
            "el resultado de la ingesta no se toca",
            ejecucion.id,
            ejecucion.resultado,
        )
