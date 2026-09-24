# Detección de cambios por hash: clave canónica desde Origen.clave, hash determinista de fila
# y de archivo, y clasificación de filas nuevas, cambiadas y eliminadas contra el estado de filas.

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from ingesta.almacenamiento import FilaDatos


def hash_fila(valores: Mapping[str, object]) -> str:
    """SHA-256 del contenido de la fila normalizado a JSON canónico (columnas ordenadas).

    Determinista entre ejecuciones y máquinas: el mismo contenido da el mismo hash sea
    cual sea el orden en que la fuente entregue las columnas. Los valores deben ser
    JSON-serializables (los conectores normalizan tipos y nulos); si no lo son, se rechaza.
    """
    canonico = json.dumps(valores, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def clave_canonica(valores: Mapping[str, object], campos_clave: Iterable[str]) -> str:
    """Clave de fila con los campos declarados en ``Origen.clave``, en su orden declarado.

    Nunca usa una constante global: los campos salen siempre de la configuración del
    origen. Cada valor se serializa con prefijo de longitud, así que dos composiciones
    distintas de campos no pueden producir la misma clave. Si la fuente no entrega un
    campo declarado, se rechaza (ValueError) en lugar de inventar una clave parcial.
    """
    partes = []
    for campo in campos_clave:
        if campo not in valores:
            raise ValueError(
                f"La fila no trae el campo de clave {campo!r} declarado en el origen: "
                "revisa la clave configurada o la fuente"
            )
        valor = valores[campo]
        texto = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False)
        partes.append(f"{len(texto)}:{texto}")
    return "".join(partes)


def hash_archivo(hashes_fila: Iterable[str]) -> str:
    """SHA-256 del conjunto de hashes de fila ordenados: el orden de las filas no cuenta.

    Dos entradas con las mismas filas en otro orden son el mismo archivo (una API que
    reordena filas no genera una versión falsamente nueva).
    """
    return hashlib.sha256("\n".join(sorted(hashes_fila)).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Deteccion:
    """Resultado de comparar una entrada con el estado de filas del plano de control."""

    filas: tuple[FilaDatos, ...]
    columnas: tuple[str, ...]
    hash_archivo: str
    nuevas: int
    cambiadas: int
    eliminadas: int

    @property
    def hay_cambios(self) -> bool:
        return bool(self.nuevas or self.cambiadas or self.eliminadas)


def detectar_cambios(
    entrada: Iterable[Mapping[str, object]],
    estado_previo: Mapping[str, tuple[str, str]],
    campos_clave: Iterable[str] = (),
) -> Deteccion:
    """Clasifica la entrada contra el estado de filas: nuevas, cambiadas y eliminadas.

    Con ``campos_clave`` (``Origen.clave``), la clave canónica se forma con esos campos y
    una fila existente cuyo hash cambió es *cambiada*. Sin clave, el propio hash de fila
    hace de clave (una celda cambiada es una fila nueva y su anterior, eliminada): no
    existe la categoría *cambiada*. Las claves duplicadas se rechazan con ValueError
    listándolas: nunca se colapsan en silencio, aunque el contenido sea idéntico.
    """
    campos = tuple(campos_clave)
    filas: list[FilaDatos] = []
    hash_de_clave: dict[str, str] = {}
    duplicadas: set[str] = set()
    columnas: list[str] = []
    for valores in entrada:
        columnas += [c for c in valores if c not in columnas]
        hash_fila_actual = hash_fila(valores)
        clave = clave_canonica(valores, campos) if campos else hash_fila_actual
        if clave in hash_de_clave:
            duplicadas.add(clave)
            continue
        hash_de_clave[clave] = hash_fila_actual
        filas.append(FilaDatos(clave=clave, hash=hash_fila_actual, valores=dict(valores)))
    if duplicadas:
        raise ValueError(
            f"Claves duplicadas en la entrada: {sorted(duplicadas)}. La clave debe "
            "identificar una sola fila; la entrada se rechaza y no se colapsa en silencio"
        )
    hash_de_archivo = hash_archivo(fila.hash for fila in filas)
    claves_entrada = set(hash_de_clave)
    nuevas = sum(1 for clave in claves_entrada if clave not in estado_previo)
    cambiadas = sum(
        1
        for clave, hash_actual in hash_de_clave.items()
        if clave in estado_previo and estado_previo[clave][0] != hash_actual
    )
    eliminadas = sum(1 for clave in estado_previo if clave not in claves_entrada)
    return Deteccion(
        filas=tuple(filas),
        columnas=tuple(columnas),
        hash_archivo=hash_de_archivo,
        nuevas=nuevas,
        cambiadas=cambiadas,
        eliminadas=eliminadas,
    )
