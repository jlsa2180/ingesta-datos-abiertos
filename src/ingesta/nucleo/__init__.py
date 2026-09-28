"""Ejecución de ingestas, programación por origen y detección de cambios por hash.

Sin SQL ni HTTP directo: delega en fuentes y almacenamiento.
"""

from .cambios import Deteccion, clave_canonica, detectar_cambios, hash_archivo, hash_fila
from .despachador import Despachador, PuertoDespacho
from .ejecutor import Fuente, ResumenIngesta, ejecutar_ingesta
from .programador import (
    PREFIJO_TRABAJO,
    DependenciasEjecucion,
    Programador,
    PuertoTrabajos,
    ResumenSincronizacion,
    TrabajosApscheduler,
    dependencias_registradas,
    ejecutar_ingesta_programada,
    id_trabajo,
    registrar_dependencias,
)

__all__ = [
    "DependenciasEjecucion",
    "Despachador",
    "Deteccion",
    "Fuente",
    "PREFIJO_TRABAJO",
    "Programador",
    "PuertoDespacho",
    "PuertoTrabajos",
    "ResumenIngesta",
    "ResumenSincronizacion",
    "TrabajosApscheduler",
    "clave_canonica",
    "dependencias_registradas",
    "detectar_cambios",
    "ejecutar_ingesta",
    "ejecutar_ingesta_programada",
    "hash_archivo",
    "hash_fila",
    "id_trabajo",
    "registrar_dependencias",
]
