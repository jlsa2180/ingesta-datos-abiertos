# Modelo del bundle de exportación/importación de configuración (B15): tipos inmutables,
# el protocolo público y la serialización determinista, sin SQL ni HTTP. `almacenamiento`
# lo implementa sobre `Repositorio` (`puerto_bundle.py`); la validación completa del
# esquema 1 vive en `_bundle_esquema.py` y también se consume desde aquí (`bundle_de_texto`).
#
# El bundle traslada CONFIGURACIÓN y nada más (definicion-tecnica.md §Modelo de datos,
# regla del bundle): destinos sin credenciales —el interno solo como tipo lógico—, el
# árbol de carpetas, orígenes con su programación, política de versiones, cortesía, clave
# y organización, y sus campos con su ruta de extracción. Quedan fuera por diseño las
# ejecuciones, las versiones de datos, el EstadoFila, la salud, las fechas operativas y
# toda referencia a credenciales, claves o secretos.

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Protocol, runtime_checkable
from urllib.parse import urlparse

from .origenes import TIPOS_DESTINO_DISPONIBLES, TIPOS_ORIGEN_DISPONIBLES

SCHEMA_VERSION = 1

# Conjuntos cerrados del esquema 1: los mismos tipos que el alta manual ofrece; el
# destino interno viaja como tipo lógico (sin rutas ni identificadores de la
# instalación) y `bd_externa` queda fuera hasta F03.
TIPOS_DESTINO_BUNDLE = TIPOS_DESTINO_DISPONIBLES
TIPOS_ORIGEN_BUNDLE = TIPOS_ORIGEN_DISPONIBLES

# Espejo de almacenamiento.modelos.POLITICAS_VERSIONES: `catalogo` no importa SQL.
POLITICAS_VERSIONES_BUNDLE = ("solo_ultima", "historico")

# La cortesía del modelo de datos es exactamente esto; cualquier otra clave que hubiera
# junto a ellas no es cortesía: no se exporta ni se acepta al importar.
CLAVES_CORTESIA = ("rate_limit", "timeout", "reintentos")

ENTIDADES_BUNDLE = ("carpeta", "destino", "origen", "campo")

# Única confirmación que acepta la importación (B15 no fusiona ni sobrescribe).
DECISION_SIN_CONFLICTOS = "sin_conflictos"


class ErrorBundle(ValueError):
    """El bundle no puede exportarse, validarse o importarse; ``codigo`` dice por qué.

    Igual que `ErrorAltaOrigen` y `ErrorCarpeta`: no transporta texto de usuario;
    ``codigo`` es una clave estable (lista para los catálogos i18n cuando el bundle
    tenga interfaz) y ``parametros`` aporta los valores para interpolar.
    """

    def __init__(self, codigo: str, /, **parametros: str) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.parametros: dict[str, str] = {clave: str(valor) for clave, valor in parametros.items()}


@dataclass(frozen=True)
class BundleDestino:
    """Un destino del bundle: el interno sin configuración, el csv con su carpeta."""

    id: str
    nombre: str
    tipo: str
    configuracion: Mapping[str, object]


@dataclass(frozen=True)
class BundleCarpeta:
    """Una carpeta del bundle: nombre y padre; sin fechas ni identificadores locales."""

    id: str
    nombre: str
    carpeta_padre_id: str | None


@dataclass(frozen=True)
class BundleOrigen:
    """Un origen del bundle: todo lo exportable, nada operativo ni credencial."""

    id: str
    nombre: str
    descripcion: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, object]
    programacion_activa: bool
    frecuencia: str | None
    politica_versiones: str
    cortesia: Mapping[str, object]
    destino_id: str
    carpeta_id: str | None
    clave: tuple[str, ...]
    versiones_max: int | None


@dataclass(frozen=True)
class BundleCampo:
    """Un campo del bundle: identidad visible, tipo, inclusión y ruta de extracción."""

    id: str
    origen_id: str
    nombre_tecnico: str
    nombre_visible: str
    descripcion: str
    tipo_dato: str | None
    ruta_extraccion: str | None
    incluido: bool


@dataclass(frozen=True)
class BundleDatos:
    """El bundle validado: las listas quedan en orden canónico (determinista)."""

    schema_version: int
    destinos: tuple[BundleDestino, ...]
    carpetas: tuple[BundleCarpeta, ...]
    origenes: tuple[BundleOrigen, ...]
    campos: tuple[BundleCampo, ...]


@dataclass(frozen=True)
class AltaPrevista:
    """Un alta que la importación crearía: entidad (cerrada), nombre y contexto."""

    entidad: str
    nombre: str
    detalle: str = ""


@dataclass(frozen=True)
class ReutilizacionPrevista:
    """Una entidad existente que la importación reutilizaría por ser compatible."""

    entidad: str
    nombre: str
    detalle: str = ""


@dataclass(frozen=True)
class ConflictoBundle:
    """Una colisión que impide importar sin fusionar (fuera de alcance en B15)."""

    entidad: str
    nombre: str
    existente: str


@dataclass(frozen=True)
class VistaPreviaBundle:
    """Lo que haría la importación, calculado sin escribir nada."""

    altas: tuple[AltaPrevista, ...]
    reutilizaciones: tuple[ReutilizacionPrevista, ...]
    conflictos: tuple[ConflictoBundle, ...]

    @property
    def sin_conflictos(self) -> bool:
        return not self.conflictos


@dataclass(frozen=True)
class ResumenImportacion:
    """Conteo de lo creado; los reutilizables no cuentan como alta."""

    carpetas_creadas: int
    destinos_creados: int
    destinos_reutilizados: int
    origenes_creados: int
    campos_creados: int


@runtime_checkable
class PuertoBundle(Protocol):
    """El puerto público del bundle (B15): exportar, previsualizar e importar.

    `almacenamiento` lo implementa sobre `Repositorio` (`RepositorioBundle`). Ninguna
    operación toca la red ni programa trabajos; la vista previa jamás escribe; la
    importación exige el bundle ya validado y una decisión explícita sin conflictos,
    y confirma el lote completo en una única operación atómica.
    """

    def exportar(self, ids_origenes: Iterable[str]) -> bytes: ...

    def vista_previa(self, contenido: bytes | str) -> VistaPreviaBundle: ...

    def importar(
        self, contenido: bytes | str, *, actor: str, motivacion: str, decision: str
    ) -> ResumenImportacion: ...


# -- serialización determinista


def bundle_a_dict(bundle: BundleDatos) -> dict:
    """El bundle como diccionario del esquema 1, en el orden canónico del DTO."""
    return {
        "schema_version": bundle.schema_version,
        "destinos": [
            {
                "id": d.id,
                "nombre": d.nombre,
                "tipo": d.tipo,
                "configuracion": dict(d.configuracion),
            }
            for d in bundle.destinos
        ],
        "carpetas": [
            {"id": c.id, "nombre": c.nombre, "carpeta_padre_id": c.carpeta_padre_id}
            for c in bundle.carpetas
        ],
        "origenes": [
            {
                "id": o.id,
                "nombre": o.nombre,
                "descripcion": o.descripcion,
                "tipo": o.tipo,
                "url": o.url,
                "configuracion_extraccion": dict(o.configuracion_extraccion),
                "programacion_activa": o.programacion_activa,
                "frecuencia": o.frecuencia,
                "politica_versiones": o.politica_versiones,
                "cortesia": dict(o.cortesia),
                "destino_id": o.destino_id,
                "carpeta_id": o.carpeta_id,
                "clave": list(o.clave),
                "versiones_max": o.versiones_max,
            }
            for o in bundle.origenes
        ],
        "campos": [
            {
                "id": c.id,
                "origen_id": c.origen_id,
                "nombre_tecnico": c.nombre_tecnico,
                "nombre_visible": c.nombre_visible,
                "descripcion": c.descripcion,
                "tipo_dato": c.tipo_dato,
                "ruta_extraccion": c.ruta_extraccion,
                "incluido": c.incluido,
            }
            for c in bundle.campos
        ],
    }


def serializar_bundle(bundle: BundleDatos) -> bytes:
    """JSON UTF-8 determinista: claves ordenadas, separadores fijos, sin NaN y salto final."""
    texto = json.dumps(
        bundle_a_dict(bundle),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return (texto + "\n").encode("utf-8")


def cortesia_exportable(cortesia: Mapping[str, object]) -> dict:
    """Solo las claves de cortesía del modelo de datos; todo lo demás no viaja."""
    return {clave: cortesia[clave] for clave in CLAVES_CORTESIA if clave in cortesia}


def exigir_url_sin_credenciales(url: str) -> str:
    """Una URL con usuario o contraseña en la autoridad no se exporta ni se importa."""
    partes = urlparse(url)
    if partes.username is not None or partes.password is not None:
        raise ErrorBundle("bundle_error_url_con_credenciales")
    return url
