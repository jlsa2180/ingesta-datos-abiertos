# Puerto de organización de orígenes en carpetas (B16, INTF-catalogo-carpetas): DTOs
# inmutables, reglas puras de nombres/orden/ciclos y el protocolo de acceso, sin SQL ni
# HTTP. `almacenamiento` lo implementa sobre `Repositorio`; `web` solo conoce este módulo
# (misma regla de dependencias que INTF-catalogo-origenes). Es también el contrato
# estable que B15 serializará en el bundle: B16 NO implementa exportación/importación.

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable
from unicodedata import combining, normalize


class ErrorCarpeta(ValueError):
    """Una operación de carpetas no puede completarse; ``codigo`` explica cuál fue el motivo.

    Igual que `ErrorAltaOrigen`, no transporta texto de usuario: ``codigo`` es una clave
    estable de los catálogos i18n y ``parametros`` aporta los valores para interpolar en
    la plantilla de cada idioma, que resuelve `web` al presentar el error (400). Lo que
    la web responde 404 (carpeta u origen inexistente, padre inexistente) sale del puerto
    como ``KeyError``, nunca como `ErrorCarpeta`.
    """

    def __init__(self, codigo: str, /, **parametros: str) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.parametros: dict[str, str] = {clave: str(valor) for clave, valor in parametros.items()}


@dataclass(frozen=True)
class CarpetaConsulta:
    """Una carpeta del catálogo lista para presentar: nada de filas SQL ni registros ajenos."""

    id: str
    nombre: str
    carpeta_padre_id: str | None
    creado_en: datetime


@dataclass(frozen=True)
class NodoCarpeta:
    """Una carpeta del árbol con su subárbol ya ordenado (los identificadores se conservan)."""

    carpeta: CarpetaConsulta
    subcarpetas: tuple["NodoCarpeta", ...] = ()


@dataclass(frozen=True)
class ContenidoCarpeta:
    """Lo que la web informa antes de confirmar la eliminación de una carpeta.

    Solo afectados directos: los orígenes de las subcarpetas no se reubican uno a uno,
    siguen a su carpeta (que pasa al padre con todo su subárbol intacto).
    """

    origenes_directos: int
    subcarpetas: int


@dataclass(frozen=True)
class ResumenEliminacion:
    """Resultado de eliminar una carpeta: qué se reubicó y dónde queda ahora el contenido."""

    origenes_reubicados: int
    subcarpetas_reubicadas: int
    carpeta_padre_id: str | None


@runtime_checkable
class PuertoCarpetas(Protocol):
    """Lo que `web` consume para organizar orígenes en carpetas y subcarpetas (B16).

    Todo lo que la interfaz responde 404 sale como ``KeyError``: carpeta inexistente,
    origen inexistente o padre inexistente. Las operaciones inválidas (nombre vacío,
    colisión normalizada entre hermanas, ciclo al mover) salen como `ErrorCarpeta` y
    jamás dejan cambios parciales: cada operación válida se confirma completa.
    """

    def arbol(self) -> tuple[NodoCarpeta, ...]: ...

    def carpeta(self, carpeta_id: str) -> CarpetaConsulta: ...

    def contenido(self, carpeta_id: str) -> ContenidoCarpeta: ...

    def crear(self, nombre: str, carpeta_padre_id: str | None = None) -> CarpetaConsulta: ...

    def renombrar(self, carpeta_id: str, nombre_nuevo: str) -> CarpetaConsulta: ...

    def mover(self, carpeta_id: str, nuevo_padre_id: str | None) -> CarpetaConsulta: ...

    def eliminar(self, carpeta_id: str) -> ResumenEliminacion: ...

    def mover_origen(self, origen_id: str, carpeta_id: str | None) -> None: ...


def forma_canonica_carpeta(nombre: str) -> str:
    """La forma con la que dos carpetas hermanas chocarían: espacios colapsados y casefold.

    «Datos», ``" datos "`` y «DATOS» comparten forma; en carpetas distintas no chocan
    (el aislamiento entre hermanas es lo que se exige, no la unicidad global).
    """
    return " ".join(nombre.split()).casefold()


def validar_nombre_carpeta(nombre: str) -> str:
    """El nombre recortado listo para persistir, o `ErrorCarpeta` si queda vacío."""
    nombre_limpio = (nombre or "").strip()
    if not nombre_limpio:
        raise ErrorCarpeta("carpetas_error_nombre_vacio")
    return nombre_limpio


def forma_ciclo(
    carpeta_id: str, nuevo_padre_id: str | None, padre_de: Mapping[str, str | None]
) -> bool:
    """True si mover ``carpeta_id`` bajo ``nuevo_padre_id`` crearía un ciclo.

    Mover una carpeta a sí misma o bajo cualquiera de sus descendientes dejaría un
    subárbol sin raíz: se camina hacia arriba desde el padre propuesto y basta con que
    aparezca la carpeta movida para rechazar el movimiento (antes de escribir nada).
    """
    visitado = nuevo_padre_id
    vistos: set[str] = set()
    while visitado is not None:
        if visitado == carpeta_id:
            return True
        if visitado in vistos:  # padres ya corruptos: no entrar en bucle infinito
            return True
        vistos.add(visitado)
        visitado = padre_de.get(visitado)
    return False


def _clave_orden(carpeta: CarpetaConsulta) -> tuple[str, str, str]:
    """Orden determinista de hermanas: sin diacríticos y casefold, nombre exacto al final.

    «áurea» se ordena como «aurea» (leyéndola, va entre «alfa» y «beta»); a igual forma,
    desempatan el casefold y después el nombre exacto, siempre igual en cualquier máquina.
    """
    sin_diacriticos = "".join(
        c for c in normalize("NFKD", carpeta.nombre) if not combining(c)
    )
    return (sin_diacriticos.casefold(), carpeta.nombre.casefold(), carpeta.nombre)


def construir_arbol(carpetas: Iterable[CarpetaConsulta]) -> tuple[NodoCarpeta, ...]:
    """El árbol completo con orden determinista, sin recursión (profundidad ilimitada).

    Las hermanas se ordenan por `_clave_orden`; la estructura se construye de las hojas
    hacia la raíz con una pasada por profundidad, de modo que ni la construcción ni la
    detección de ciclos dependen del límite de recursión de Python. Padres ausentes o
    ciclos ya persistidos son corrupción del plano de control: `ValueError`, nunca un
    árbol mudo que los esconda.
    """
    por_id: dict[str, CarpetaConsulta] = {carpeta.id: carpeta for carpeta in carpetas}
    hijas_de: dict[str | None, list[CarpetaConsulta]] = {}
    for carpeta in por_id.values():
        if carpeta.carpeta_padre_id is not None and carpeta.carpeta_padre_id not in por_id:
            raise ValueError(
                f"La carpeta {carpeta.nombre!r} ({carpeta.id}) apunta a un padre inexistente"
            )
        hijas_de.setdefault(carpeta.carpeta_padre_id, []).append(carpeta)
    for hermanas in hijas_de.values():
        hermanas.sort(key=_clave_orden)

    profundidad: dict[str, int] = {}
    for carpeta in por_id.values():
        vistos = {carpeta.id}
        actual = carpeta
        profundidad_caminada = 0
        while actual.carpeta_padre_id is not None:
            padre = por_id[actual.carpeta_padre_id]
            if padre.id in vistos:
                raise ValueError(f"Ciclo persistido en las carpetas a partir de {carpeta.nombre!r}")
            vistos.add(padre.id)
            actual = padre
            profundidad_caminada += 1
        profundidad[carpeta.id] = profundidad_caminada

    nodos: dict[str, NodoCarpeta] = {}
    # hojas primero (-profundidad) y, a igual profundidad, por id: el resultado no depende
    # del orden en que lleguen las carpetas
    for id_carpeta in sorted(por_id, key=lambda i: (-profundidad[i], i)):
        carpeta = por_id[id_carpeta]
        nodos[id_carpeta] = NodoCarpeta(
            carpeta=carpeta,
            subcarpetas=tuple(nodos[hija.id] for hija in hijas_de.get(id_carpeta, ())),
        )
    return tuple(nodos[carpeta.id] for carpeta in hijas_de.get(None, ()))


def buscar_nodo(arbol: tuple[NodoCarpeta, ...], carpeta_id: str) -> NodoCarpeta | None:
    """El nodo del árbol con esa carpeta, o ``None`` si no está (búsqueda en profundidad)."""
    pila: list[NodoCarpeta] = list(reversed(arbol))
    while pila:
        nodo = pila.pop()
        if nodo.carpeta.id == carpeta_id:
            return nodo
        pila.extend(reversed(nodo.subcarpetas))
    return None


def camino_hasta(arbol: tuple[NodoCarpeta, ...], carpeta_id: str) -> tuple[CarpetaConsulta, ...]:
    """El camino desde una raíz hasta la carpeta (inclusive), o vacío si no está en el árbol.

    Lo consume la web para la ruta de navegación («Raíz / Datos / Públicos») sin conocer
    cómo se persiste la jerarquía; iterativo, igual que `construir_arbol`.
    """
    pila: list[tuple[NodoCarpeta, tuple[CarpetaConsulta, ...]]] = [
        (nodo, (nodo.carpeta,)) for nodo in reversed(arbol)
    ]
    while pila:
        nodo, camino = pila.pop()
        if nodo.carpeta.id == carpeta_id:
            return camino
        for hija in reversed(nodo.subcarpetas):
            pila.append((hija, (*camino, hija.carpeta)))
    return ()
