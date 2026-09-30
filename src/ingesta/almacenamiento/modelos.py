# Registros del plano de control y filas: entidades de definicion-tecnica.md §Modelo de datos.

import json
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

TIPOS_DESTINO = ("sqlite_interna", "csv", "bd_externa")
TIPOS_FUENTE = ("json_api", "ckan", "socrata", "archivo_csv", "archivo_excel", "tabla_html")
POLITICAS_VERSIONES = ("solo_ultima", "historico")
TIPOS_EJECUCION = ("programada", "manual")
RESULTADOS_EJECUCION = ("ok", "ok_sin_cambios", "ok_con_cambios", "error")


class ErrorNombreColisiona(ValueError):
    """Dos orígenes compartirían tabla o carpeta al normalizar sus nombres.

    El texto de la excepción es interno de `almacenamiento`; quien la presente a una
    persona (p. ej. `RepositorioOrigenes` ante la web) usa los atributos ``nombre`` y
    ``existente``, no el mensaje (criterio 8 de B23: nada de texto por idioma aquí).
    """

    def __init__(self, mensaje: str, *, nombre: str, existente: str) -> None:
        super().__init__(mensaje)
        self.nombre = nombre
        self.existente = existente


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
    credenciales_ref: str | None = field(repr=False)  # el opaco no viaja en repr/str
    por_defecto: bool

    @classmethod
    def desde_fila(cls, fila: sqlite3.Row) -> "DestinoRegistro":
        return cls(
            id=fila["id"],
            nombre=fila["nombre"],
            tipo=fila["tipo"],
            configuracion=json.loads(fila["configuracion"]),
            credenciales_ref=fila["credenciales_ref"],
            por_defecto=bool(fila["por_defecto"]),
        )


@dataclass(frozen=True)
class CarpetaRegistro:
    id: str
    nombre: str
    carpeta_padre_id: str | None
    creado_en: datetime

    @classmethod
    def desde_fila(cls, fila: sqlite3.Row) -> "CarpetaRegistro":
        return cls(
            id=fila["id"],
            nombre=fila["nombre"],
            carpeta_padre_id=fila["carpeta_padre_id"],
            creado_en=datetime.fromisoformat(fila["creado_en"]),
        )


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
    credenciales_ref: str | None = field(repr=False)  # el opaco no viaja en repr/str
    creado_en: datetime
    actualizado_en: datetime
    ultimo_error: str | None

    @classmethod
    def desde_fila(cls, fila: sqlite3.Row) -> "OrigenRegistro":
        return cls(
            id=fila["id"],
            nombre=fila["nombre"],
            descripcion=fila["descripcion"],
            carpeta_id=fila["carpeta_id"],
            tipo=fila["tipo"],
            url=fila["url"],
            configuracion_extraccion=json.loads(fila["configuracion_extraccion"]),
            programacion_activa=bool(fila["programacion_activa"]),
            frecuencia=fila["frecuencia"],
            politica_versiones=fila["politica_versiones"],
            cortesia=json.loads(fila["cortesia"]),
            destino_id=fila["destino_id"],
            clave=tuple(json.loads(fila["clave"])),
            versiones_max=fila["versiones_max"],
            credenciales_ref=fila["credenciales_ref"],
            creado_en=datetime.fromisoformat(fila["creado_en"]),
            actualizado_en=datetime.fromisoformat(fila["actualizado_en"]),
            ultimo_error=fila["ultimo_error"],
        )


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

    @classmethod
    def desde_fila(cls, fila: sqlite3.Row) -> "CampoRegistro":
        return cls(
            id=fila["id"],
            origen_id=fila["origen_id"],
            nombre_tecnico=fila["nombre_tecnico"],
            nombre_visible=fila["nombre_visible"],
            descripcion=fila["descripcion"],
            tipo_dato=fila["tipo_dato"],
            ruta_extraccion=fila["ruta_extraccion"],
            incluido=bool(fila["incluido"]),
        )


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

    @classmethod
    def desde_fila(cls, fila: sqlite3.Row) -> "EjecucionRegistro":
        return cls(
            id=fila["id"],
            origen_id=fila["origen_id"],
            tipo=fila["tipo"],
            iniciada=datetime.fromisoformat(fila["iniciada"]),
            terminada=(datetime.fromisoformat(fila["terminada"]) if fila["terminada"] else None),
            duracion_ms=fila["duracion_ms"],
            resultado=fila["resultado"],
            detalle_error=fila["detalle_error"],
            filas_nuevas=fila["filas_nuevas"],
            filas_cambiadas=fila["filas_cambiadas"],
            filas_eliminadas=fila["filas_eliminadas"],
        )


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

    @classmethod
    def desde_fila(cls, fila: sqlite3.Row) -> "VersionRegistro":
        return cls(
            id=fila["id"],
            origen_id=fila["origen_id"],
            fecha=datetime.fromisoformat(fila["fecha"]),
            hash_archivo=fila["hash_archivo"],
            n_filas=fila["n_filas"],
            destino_id=fila["destino_id"],
            ubicacion=fila["ubicacion"],
            vigente=bool(fila["vigente"]),
        )
