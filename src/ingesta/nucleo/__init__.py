"""Ejecución de ingestas, programación por origen y detección de cambios por hash.

Sin SQL ni HTTP directo: delega en fuentes y almacenamiento.
"""

from .cambios import Deteccion, clave_canonica, detectar_cambios, hash_archivo, hash_fila
from .ejecutor import Fuente, ResumenIngesta, ejecutar_ingesta

__all__ = [
    "Deteccion",
    "Fuente",
    "ResumenIngesta",
    "clave_canonica",
    "detectar_cambios",
    "ejecutar_ingesta",
    "hash_archivo",
    "hash_fila",
]
