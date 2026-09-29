"""Modelo de datos y consultas del catálogo: orígenes, campos, ejecuciones y versiones.

También genera el bundle de exportación de configuración; publica el puerto del
historial de rutas de extracción (INTF-catalogo-rutas-extraccion) que consume B09, el
puerto de alta/listado de orígenes (INTF-catalogo-origenes) que consume B23, el puerto
de consulta del historial de ejecuciones (INTF-catalogo-ejecuciones) que consume B24 y
el puerto de carpetas (INTF-catalogo-carpetas) que consume B16 (y más tarde B15).
"""

from .carpetas import (
    CarpetaConsulta,
    ContenidoCarpeta,
    ErrorCarpeta,
    NodoCarpeta,
    PuertoCarpetas,
    ResumenEliminacion,
    buscar_nodo,
    camino_hasta,
    construir_arbol,
    forma_canonica_carpeta,
    forma_ciclo,
    validar_nombre_carpeta,
)
from .ejecuciones import (
    FILTRO_EN_CURSO,
    FILTROS_EJECUCION,
    RESULTADOS_FILTRO,
    EjecucionConsulta,
    ErrorFiltroEjecucion,
    PuertoEjecuciones,
    validar_filtro_ejecucion,
)
from .origenes import (
    ESTADOS_ORIGEN,
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    ErrorAltaOrigen,
    PuertoOrigenes,
    ResumenOrigen,
    SolicitudAltaOrigen,
    SolicitudDestino,
    calcular_estado_origen,
    validar_configuracion_extraccion,
)
from .rutas import (
    ORIGENES_CAMBIO,
    EventoRutaExtraccion,
    PuertoRutasExtraccion,
    validar_contexto_cambio,
)

__all__ = [
    "CarpetaConsulta",
    "ContenidoCarpeta",
    "ESTADOS_ORIGEN",
    "FILTRO_EN_CURSO",
    "FILTROS_EJECUCION",
    "NodoCarpeta",
    "ORIGENES_CAMBIO",
    "PuertoCarpetas",
    "RESULTADOS_FILTRO",
    "ResumenEliminacion",
    "TIPOS_DESTINO_DISPONIBLES",
    "TIPOS_ORIGEN_DISPONIBLES",
    "ErrorAltaOrigen",
    "ErrorCarpeta",
    "ErrorFiltroEjecucion",
    "EjecucionConsulta",
    "EventoRutaExtraccion",
    "PuertoEjecuciones",
    "PuertoOrigenes",
    "PuertoRutasExtraccion",
    "ResumenOrigen",
    "SolicitudAltaOrigen",
    "SolicitudDestino",
    "buscar_nodo",
    "calcular_estado_origen",
    "camino_hasta",
    "construir_arbol",
    "forma_canonica_carpeta",
    "forma_ciclo",
    "validar_configuracion_extraccion",
    "validar_contexto_cambio",
    "validar_filtro_ejecucion",
    "validar_nombre_carpeta",
]
