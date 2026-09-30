# Ayudas de las pruebas de integración de almacenamiento: orígenes y versiones de una pieza.

import hashlib

from ingesta.almacenamiento import (
    FilaDatos,
    OrigenRegistro,
    Repositorio,
    VersionAEscribir,
)


def huella_opaca(valor: str) -> str:
    """Identificador abreviado NO reversible de un secreto canario para mensajes de
    aserción: si pytest muestra el mensaje de un fallo, ve la huella, nunca el valor."""
    return hashlib.sha256(valor.encode("utf-8")).hexdigest()[:12]


def origen_simple(
    repo: Repositorio,
    nombre: str = "origen_a",
    *,
    destino_id: str | None = None,
    politica: str = "solo_ultima",
    versiones_max: int | None = None,
) -> OrigenRegistro:
    return repo.crear_origen(
        nombre,
        "json_api",
        url="https://ejemplo.test/datos",
        politica_versiones=politica,
        destino_id=destino_id,
        versiones_max=versiones_max,
    )


def filas_de(claves: list[str], columnas: tuple[str, ...]) -> tuple[FilaDatos, ...]:
    """Filas deterministas: cada columna vale «<columna>-<clave>»."""
    return tuple(
        FilaDatos(clave=clave, hash=f"h-{clave}", valores={c: f"{c}-{clave}" for c in columnas})
        for clave in claves
    )


def version_de(
    origen: OrigenRegistro,
    version_id: str,
    columnas: tuple[str, ...],
    claves: list[str],
) -> VersionAEscribir:
    return VersionAEscribir(
        origen_id=origen.id,
        version_id=version_id,
        hash_archivo=f"hash-{version_id}",
        columnas=columnas,
        filas=filas_de(claves, columnas),
        politica_versiones=origen.politica_versiones,
    )
