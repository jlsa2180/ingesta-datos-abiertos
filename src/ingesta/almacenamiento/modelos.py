# Registros del plano de control y filas: entidades de definicion-tecnica.md §Modelo de datos.

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

TIPOS_DESTINO = ("sqlite_interna", "csv", "bd_externa")
TIPOS_FUENTE = ("json_api", "ckan", "socrata", "archivo_csv", "archivo_excel", "tabla_html")
POLITICAS_VERSIONES = ("solo_ultima", "historico")
TIPOS_EJECUCION = ("programada", "manual")
RESULTADOS_EJECUCION = ("ok", "ok_sin_cambios", "ok_con_cambios", "error")


@dataclass(frozen=True)
class FilaDatos:
    """Una fila ingerida: clave canónica, hash de fila y valores por columna técnica."""

    clave: str
    hash: str
    valores: Mapping[str, object]


@dataclass(frozen=True)
class DestinoRegistro:
    """Un destino de datos registrado (ADR-0005); solo uno es el por defecto."""

    id: str
    nombre: str
    tipo: str
    configuracion: dict
    credenciales_ref: str | None
    por_defecto: bool


@dataclass(frozen=True)
class CarpetaRegistro:
    id: str
    nombre: str
    carpeta_padre_id: str | None
    creado_en: datetime


@dataclass(frozen=True)
class OrigenRegistro:
    """Una fuente registrada; ``destino_id`` dice dónde se escriben sus datos."""

    id: str
    nombre: str
    descripcion: str
    carpeta_id: str | None
    tipo: str
    url: str
    configuracion_extraccion: dict
    programacion_activa: bool
    frecuencia: str | None
    politica_versiones: str
    cortesia: dict
    destino_id: str
    clave: tuple[str, ...]
    versiones_max: int | None
    credenciales_ref: str | None
    creado_en: datetime
    actualizado_en: datetime
    ultimo_error: str | None


@dataclass(frozen=True)
class CampoRegistro:
    id: str
    origen_id: str
    nombre_tecnico: str
    nombre_visible: str
    descripcion: str
    tipo_dato: str | None
    ruta_extraccion: str | None
    incluido: bool


@dataclass(frozen=True)
class EjecucionRegistro:
    id: str
    origen_id: str
    tipo: str
    iniciada: datetime
    terminada: datetime | None
    duracion_ms: int | None
    resultado: str | None
    detalle_error: str | None
    filas_nuevas: int | None
    filas_cambiadas: int | None
    filas_eliminadas: int | None


@dataclass(frozen=True)
class VersionRegistro:
    """Una versión publicada de un origen; ``ubicacion`` es la tabla o fichero en el destino."""

    id: str
    origen_id: str
    fecha: datetime
    hash_archivo: str
    n_filas: int
    destino_id: str
    ubicacion: str
    vigente: bool
