# Scheduler por origen (B22): exactamente un trabajo persistido por origen activo, con id
# estable `ingesta:<origen_id>`, reconciliado contra el catálogo al arrancar. El trabajo
# persiste solo una función por ruta de importación y argumentos primitivos: las
# dependencias de ejecución (repositorio y factoría de fuentes) las registra el proceso
# antes de arrancar y se resuelven al disparar. Sin SQL ni HTTP directo (lo hace cumplir
# el atlas): el SQL lo ve a través de `Repositorio` y el job store por `PuertoTrabajos`.

import logging
from collections.abc import Callable, Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from typing import Protocol

from apscheduler.jobstores.base import JobLookupError
from apscheduler.schedulers.base import BaseScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ingesta.almacenamiento import OrigenRegistro, Repositorio
from ingesta.config import (
    entero_positivo,
    frecuencia_canonica,
    leer_limites_frecuencia,
    validar_intervalo_frecuencia,
)

from .ejecutor import Fuente, ejecutar_ingesta

REGISTRO = logging.getLogger(__name__)

PREFIJO_TRABAJO = "ingesta:"


def id_trabajo(origen_id: str) -> str:
    """Id estable del trabajo de un origen, derivado exclusivamente de su id (criterio 3)."""
    return f"{PREFIJO_TRABAJO}{origen_id}"


# -- dependencias de ejecución por proceso ----------------------------------------------
# El job store solo serializa ruta de función y primitivos; si un trabajo guardara el
# Repositorio o un conector, se pickle-aría una conexión abierta. La composición de cada
# proceso registra sus dependencias antes de iniciar el scheduler (criterio 5).


@dataclass(frozen=True)
class DependenciasEjecucion:
    """Lo que un proceso vivo aporta a los trabajos programados de su cometido."""

    repositorio: Repositorio
    factoria_fuentes: Callable[[OrigenRegistro], Fuente]


_REGISTRO_DEPENDENCIAS: dict[str, DependenciasEjecucion] = {}


def registrar_dependencias(clave: str, dependencias: DependenciasEjecucion) -> None:
    """Registra (o reemplaza) las dependencias del proceso bajo una clave estable."""
    _REGISTRO_DEPENDENCIAS[clave] = dependencias


def dependencias_registradas(clave: str) -> DependenciasEjecucion:
    try:
        return _REGISTRO_DEPENDENCIAS[clave]
    except KeyError:
        raise KeyError(
            f"No hay dependencias de ejecución registradas bajo {clave!r}: el proceso debe "
            "registrarlas (registrar_dependencias) antes de arrancar el scheduler"
        ) from None


class FuentePerezosa:
    """``Fuente`` que construye el conector al pedirle las filas.

    Así un fallo de la factoría ocurre dentro de ``ejecutar_ingesta`` y queda registrado
    como ``Ejecucion`` en ``error`` (criterio 7), en lugar de escapar al scheduler sin
    registro cuando ya existe origen y puede abrirse la ejecución.
    """

    def __init__(self, factoria: Callable[[OrigenRegistro], Fuente]) -> None:
        self._factoria = factoria

    def leer(self, origen: OrigenRegistro) -> Iterable[Mapping[str, object]]:
        return self._factoria(origen).leer(origen)


def ejecutar_ingesta_programada(clave_dependencias: str, origen_id: str) -> None:
    """Punto de entrada del trabajo persistido: función importable, argumentos primitivos.

    Resuelve las dependencias registradas en este proceso, el origen vigente y su
    conector, e invoca exactamente una vez ``ejecutar_ingesta(..., tipo="programada")``
    (criterio 6). Si el origen ya no existe, la excepción sube al scheduler, que la
    comunica por su log/eventos sin secretos (criterio 7): el trabajo no se elimina ni
    afecta a los demás; la reconciliación retirará ese huérfano en el próximo arranque.
    """
    dependencias = dependencias_registradas(clave_dependencias)
    origen = dependencias.repositorio.origen(origen_id)  # KeyError: sube al scheduler
    ejecutar_ingesta(
        dependencias.repositorio,
        origen,
        FuentePerezosa(dependencias.factoria_fuentes),
        tipo="programada",
    )


# -- puerto de trabajos -------------------------------------------------------------------


class PuertoTrabajos(Protocol):
    """Lo que el programador le pide al job store/scheduler, sin conocer APScheduler.

    ``start`` arranca sin aceptar disparos y ``reanudar`` los acepta: la reconciliación
    (criterio 4) ocurre entre ambos. ``añadir`` crea o reemplaza; ``intervalo`` devuelve
    los segundos del disparo periódico vigente o ``None`` si el trabajo no existe;
    ``quitar`` es idempotente. La composición aporta ``TrabajosApscheduler``; las pruebas
    un doble con reloj falso que dispara bajo demanda, sin esperas.
    """

    def start(self) -> None: ...
    def reanudar(self) -> None: ...
    def close(self) -> None: ...
    def añadir(self, id_trabajo: str, intervalo_segundos: int) -> None: ...
    def quitar(self, id_trabajo: str) -> None: ...
    def intervalo(self, id_trabajo: str) -> int | None: ...
    def ids(self) -> set[str]: ...


class TrabajosApscheduler:
    """Adaptación de un scheduler APScheduler 3.x real al ``PuertoTrabajos``.

    ``scheduler`` llega montado con el job store persistente que componga el proceso
    (``AlmacenTrabajosSQLite``); este adaptador solo traduce altas, bajas y consulta de
    intervalos. Política de ejecución (criterio 6): ``max_instances=1`` por origen (sin
    solapamientos), ``coalesce=True`` (vencimientos acumulados, una ejecución) y
    ``misfire_gracia`` en segundos leído de ``Configuracion`` por la composición — nada
    de umbrales en duro (NFR6).
    """

    def __init__(
        self,
        scheduler: BaseScheduler,
        clave_dependencias: str,
        *,
        misfire_gracia: int,
    ) -> None:
        self._scheduler = scheduler
        self._clave = clave_dependencias
        self._misfire_gracia = misfire_gracia

    def start(self) -> None:
        self._scheduler.start(paused=True)

    def reanudar(self) -> None:
        self._scheduler.resume()

    def close(self) -> None:
        self._scheduler.shutdown(wait=False)

    def añadir(self, id_trabajo: str, intervalo_segundos: int) -> None:
        self._scheduler.add_job(
            ejecutar_ingesta_programada,
            "interval",
            seconds=intervalo_segundos,
            kwargs={
                "clave_dependencias": self._clave,
                "origen_id": id_trabajo.removeprefix(PREFIJO_TRABAJO),
            },
            id=id_trabajo,
            replace_existing=True,  # mismo id → reemplazo idempotente, sin duplicados
            max_instances=1,
            coalesce=True,
            misfire_grace_time=self._misfire_gracia,
        )

    def quitar(self, id_trabajo: str) -> None:
        # ya no existe también vale: quitar es idempotente
        with suppress(JobLookupError):
            self._scheduler.remove_job(id_trabajo)

    def intervalo(self, id_trabajo: str) -> int | None:
        job = self._scheduler.get_job(id_trabajo)
        if job is None:
            return None
        if not isinstance(job.trigger, IntervalTrigger):
            raise TypeError(
                f"El trabajo {id_trabajo!r} no es de intervalo: {type(job.trigger).__name__}"
            )
        return int(job.trigger.interval_length)

    def ids(self) -> set[str]:
        return {job.id for job in self._scheduler.get_jobs()}


# -- programador --------------------------------------------------------------------------


@dataclass(frozen=True)
class ResumenSincronizacion:
    """Lo que una pasada de reconciliación cambió, trazable por ids de trabajo.

    ``descartadas`` lista ``(origen_id, motivo)``: orígenes activos cuya frecuencia no
    es reconciliable (ausente, no canónica o fuera de límites) y que por tanto no
    quedan programados hasta que el catálogo o los límites cambien.
    """

    altas: tuple[str, ...] = ()
    reprogramadas: tuple[str, ...] = ()
    retiradas: tuple[str, ...] = ()
    descartadas: tuple[tuple[str, str], ...] = ()


class Programador:
    """Mantiene el job store de acuerdo con el catálogo, que es la fuente de verdad.

    - Un origen con ``programacion_activa`` tiene exactamente un trabajo ``ingesta:<id>``
      (criterio 3); ``sincronizar`` es idempotente y no reemplaza los trabajos cuya
      definición no cambió, así un reinicio sobre la misma SQLite conserva su próxima
      ejecución y no dispara dos veces por el mero reinicio (criterio 4).
    - ``iniciar`` registra las dependencias del proceso, arranca el puerto sin aceptar
      disparos, reconcilia y recién entonces reanuda (criterio 4). ``programar``,
      ``pausar`` y ``reactivar`` se usan con el scheduler ya iniciado, como en la
      composición real (arranque de la aplicación y luego acciones del usuario).
    - ``programar``, ``pausar`` y ``reactivar`` validan el intervalo contra los límites
      vigentes (inclusivos) antes de tocar el catálogo; si el job store falla después,
      compensan restaurando el estado previo del origen: el catálogo nunca anuncia una
      programación que no pueda reconciliarse (criterio 2, orden documentado en cada uno).
    """

    def __init__(
        self,
        *,
        repositorio: Repositorio,
        factoria_fuentes: Callable[[OrigenRegistro], Fuente],
        trabajos: PuertoTrabajos,
        clave_dependencias: str,
    ) -> None:
        self._repositorio = repositorio
        self._trabajos = trabajos
        self._clave = clave_dependencias
        self._dependencias = DependenciasEjecucion(
            repositorio=repositorio, factoria_fuentes=factoria_fuentes
        )

    def iniciar(self) -> ResumenSincronizacion:
        """Arranca el scheduler reconciliado: dependencias, arranque en pausa, sync, reanudar.

        Devuelve lo que la reconciliación inicial cambió (útil al arrancar tras una caída).
        """
        registrar_dependencias(self._clave, self._dependencias)
        self._trabajos.start()
        try:
            resumen = self.sincronizar()
            self._trabajos.reanudar()
        except BaseException:
            # no dejar el puerto arrancado en pausa si la reconciliación no pudo completarse
            with suppress(Exception):
                self._trabajos.close()
            raise
        return resumen

    def cerrar(self) -> None:
        """Apaga el puerto de trabajos; la BD conserva los trabajos para el próximo arranque."""
        self._trabajos.close()

    def sincronizar(self) -> ResumenSincronizacion:
        """Reconcilia el job store con todos los orígenes (criterio 4); idempotente.

        Crea los trabajos ausentes de orígenes activos, reprograma los que tengan una
        frecuencia distinta (el reemplazo recalcula la próxima ejecución desde ahora) y
        elimina huérfanos, inactivos y los activos no reconciliables. Un origen en
        conflicto —frecuencia ausente, no canónica o fuera de los límites vigentes— no
        bloquea a los demás: queda en ``descartadas`` y en el log.
        """
        limites = leer_limites_frecuencia(self._repositorio.configuracion)
        altas: list[str] = []
        reprogramadas: list[str] = []
        descartadas: list[tuple[str, str]] = []
        ids_esperados: set[str] = set()
        for origen in self._repositorio.origenes():
            if not origen.programacion_activa:
                continue
            trabajo = id_trabajo(origen.id)
            try:
                intervalo = entero_positivo("frecuencia", origen.frecuencia)
                validar_intervalo_frecuencia(intervalo, limites)
            except ValueError as error:
                descartadas.append((origen.id, str(error)))
                continue
            ids_esperados.add(trabajo)
            actual = self._trabajos.intervalo(trabajo)
            if actual is None:
                self._trabajos.añadir(trabajo, intervalo)
                altas.append(trabajo)
            elif actual != intervalo:
                self._trabajos.añadir(trabajo, intervalo)
                reprogramadas.append(trabajo)
            # actual == intervalo: definición sin cambio → se conserva la próxima ejecución
        retiradas: list[str] = []
        for trabajo in sorted(self._trabajos.ids() - ids_esperados):
            self._trabajos.quitar(trabajo)
            retiradas.append(trabajo)
        if descartadas:
            REGISTRO.warning("Orígenes activos no reconciliables: %s", descartadas)
        return ResumenSincronizacion(
            altas=tuple(altas),
            reprogramadas=tuple(reprogramadas),
            retiradas=tuple(retiradas),
            descartadas=tuple(descartadas),
        )

    def programar(self, origen_id: str, frecuencia: int | str) -> OrigenRegistro:
        """Activa o cambia la programación de un origen (criterio 2).

        Orden de persistencias y compensación: primero se valida el intervalo contra los
        límites vigentes (inclusivos) —sin escribir nada—, luego se confirma el catálogo
        y por último se ajusta el trabajo; si el job store falla, se compensa restaurando
        ``programacion_activa``/``frecuencia`` previas, de modo que el catálogo no quede
        anunciando una programación que no pueda reconciliarse.
        """
        intervalo = entero_positivo("frecuencia", frecuencia)
        limites = leer_limites_frecuencia(self._repositorio.configuracion)
        validar_intervalo_frecuencia(intervalo, limites)
        origen = self._repositorio.origen(origen_id)
        previa = (origen.programacion_activa, origen.frecuencia)
        nuevo = self._repositorio.cambiar_programacion(
            origen_id,
            programacion_activa=True,
            frecuencia=frecuencia_canonica("frecuencia", frecuencia),
        )
        try:
            self._ajustar_trabajo(nuevo)
        except BaseException:
            self._compensar(origen_id, previa)
            raise
        return nuevo

    def pausar(self, origen_id: str) -> OrigenRegistro:
        """Deja el origen inactivo y retira su trabajo; idempotente (criterio 3).

        Mismo orden que ``programar`` con su compensación: catálogo primero, trabajo
        después; si el job store falla, el origen vuelve a estar activo para que ambos
        lados sigan contando la misma historia.
        """
        origen = self._repositorio.origen(origen_id)
        previa = (origen.programacion_activa, origen.frecuencia)
        nuevo = self._repositorio.cambiar_programacion(
            origen_id, programacion_activa=False, frecuencia=origen.frecuencia
        )
        try:
            self._trabajos.quitar(id_trabajo(origen_id))
        except BaseException:
            self._compensar(origen_id, previa)
            raise
        return nuevo

    def reactivar(self, origen_id: str) -> OrigenRegistro:
        """Reprograma un origen pausado con su frecuencia guardada, validada hoy (criterio 2).

        Si los límites cambiaron mientras estaba pausado y su frecuencia ya no cabe, se
        rechaza sin tocar nada: el origen sigue pausado hasta una ``programar`` explícita.
        """
        origen = self._repositorio.origen(origen_id)
        if origen.frecuencia is None:
            raise ValueError(
                f"El origen {origen.nombre!r} no tiene frecuencia guardada: usa programar()"
            )
        return self.programar(origen_id, origen.frecuencia)

    # -- internos

    def _ajustar_trabajo(self, origen: OrigenRegistro) -> None:
        """Crea o reprograma el trabajo de un origen activo ya validado; no-op si coincide."""
        trabajo = id_trabajo(origen.id)
        intervalo = entero_positivo("frecuencia", origen.frecuencia)
        if self._trabajos.intervalo(trabajo) != intervalo:
            self._trabajos.añadir(trabajo, intervalo)

    def _compensar(self, origen_id: str, previa: tuple[bool, str | None]) -> None:
        """Restaura la programación previa del origen si el job store falló a posteriori."""
        try:
            self._repositorio.cambiar_programacion(
                origen_id, programacion_activa=previa[0], frecuencia=previa[1]
            )
        except Exception:
            # el error original del job store sigue siendo la causa: no lo enmascares
            REGISTRO.exception("La compensación del origen %s también falló", origen_id)
