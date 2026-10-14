"""Plano de control SQLite (WAL) y destinos por origen: sqlite_interna y csv (bd_externa en F03).

Es el único módulo que toca SQL: `nucleo` publica versiones vía `publicar_version` y
consulta el estado sin escribir SQL; el bundle de configuración (B15) se traslada por
`RepositorioBundle`, el único que exporta, previsualiza e importa atómicamente.
"""

from .destino import Destino, EscrituraDestino, VersionAEscribir, abrir_destino
from .destino_csv import DestinoCsv
from .destino_sqlite import DestinoSqliteInterna
from .identificadores import (
    SUFIJO_HISTORICO,
    normalizar_identificador,
    tabla_datos,
    tabla_historico,
)
from .migraciones import MIGRACIONES
from .modelos import (
    CampoRegistro,
    CarpetaRegistro,
    DestinoRegistro,
    EjecucionRegistro,
    FilaDatos,
    OrigenRegistro,
    VersionRegistro,
)
from .publicar import publicar_version
from .puerto_avisos import RepositorioAvisos
from .puerto_bundle import RepositorioBundle
from .puerto_carpetas import RepositorioCarpetas
from .puerto_ejecuciones import RepositorioEjecuciones
from .puerto_origenes import RepositorioOrigenes
from .repositorio import Repositorio
from .trabajos import AlmacenTrabajosSQLite

__all__ = [
    "AlmacenTrabajosSQLite",
    "CarpetaRegistro",
    "CampoRegistro",
    "Destino",
    "DestinoCsv",
    "DestinoRegistro",
    "DestinoSqliteInterna",
    "EjecucionRegistro",
    "EscrituraDestino",
    "FilaDatos",
    "MIGRACIONES",
    "OrigenRegistro",
    "Repositorio",
    "RepositorioAvisos",
    "RepositorioBundle",
    "RepositorioCarpetas",
    "RepositorioEjecuciones",
    "RepositorioOrigenes",
    "SUFIJO_HISTORICO",
    "VersionAEscribir",
    "VersionRegistro",
    "abrir_destino",
    "normalizar_identificador",
    "publicar_version",
    "tabla_datos",
    "tabla_historico",
]
