# Parseo y validación de la tabla HTML sencilla del conector tabla_html: el selector
# debe resolver una única <table> con una única fila de cabecera <th> y filas de
# datos <td> sin rowspan/colspan ni tablas anidadas, y el texto de las celdas se
# normaliza colapsando blancos (entidades decodificadas), sin coercionar tipos.
# Todo cambio de estructura —tabla ausente, selector no único, cabeceras cambiadas,
# celdas o filas incompatibles— es `ErrorEstructura` (B52), la categoría estable que
# consumen el monitor y las alertas; un HTML que ya no es UTF-8 legible sigue siendo
# `ErrorRespuesta` (cambió la codificación de la respuesta, no la tabla). Funciones
# puras sobre el árbol de selectolax, al margen del HTTP y de la entrega del mapeo.
# Módulo privado: la API pública vive en el paquete `fuentes`.

from collections.abc import Mapping
from typing import Any

from selectolax.parser import HTMLParser

from ._config import ErrorRespuesta
from ._config_tabla_html import ErrorEstructura


def tabla_de(contenido: bytes, selector: str, url: str) -> Any:
    """Resuelve el selector contra el HTML y devuelve la única tabla sencilla.

    Un selector que no resuelva nada, que resuelva varios nodos o que acierte
    en algo que no es una ``<table>`` es ``ErrorEstructura``; una tabla con
    tablas anidadas o celdas con rowspan/colspan también: es el alcance
    sencillo de B12, no un parser de wikitables arbitrarias. Un HTML que ya no
    es UTF-8 legible es ``ErrorRespuesta``: cambió la codificación, no la tabla.
    """
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ErrorRespuesta(f"el HTML de {url} no es UTF-8 legible: {error}") from error
    coincidentes = HTMLParser(texto).css(selector)
    if not coincidentes:
        raise ErrorEstructura(f"el selector {selector!r} no resolvió ninguna <table> en {url}")
    if len(coincidentes) > 1:
        raise ErrorEstructura(
            f"el selector {selector!r} resolvió {len(coincidentes)} nodos en {url}: "
            "debe resolver exactamente una <table>"
        )
    tabla = coincidentes[0]
    if tabla.tag != "table":
        raise ErrorEstructura(
            f"el selector {selector!r} resolvió un <{tabla.tag}> en {url}, no una <table>"
        )
    if contiene_tabla(tabla):
        raise ErrorEstructura(
            f"la tabla de {url} contiene tablas anidadas: fuera del alcance de tablas sencillas"
        )
    rechazar_spans(tabla, url)
    return tabla


def rechazar_spans(tabla: Any, url: str) -> None:
    for celda in tabla.css("th") + tabla.css("td"):
        if "rowspan" in celda.attributes or "colspan" in celda.attributes:
            raise ErrorEstructura(
                f"la tabla de {url} usa rowspan/colspan: fuera del alcance de tablas sencillas"
            )


def cabecera_de(tabla: Any, url: str) -> list[str]:
    """El texto normalizado de la única fila de cabecera ``<th>``.

    Una tabla sin filas, una primera fila que mezcle ``<td>`` o que no lleve
    ``<th>``, celdas de cabecera vacías o dos con el mismo texto normalizado
    son ``ErrorEstructura``: sin cabecera no hay mapeo posible. El mensaje
    nombra la URL del origen: el detalle debe identificar origen y causa (B52).
    """
    filas = tabla.css("tr")
    if not filas:
        raise ErrorEstructura(f"la tabla de {url} no tiene filas: falta la fila de cabecera <th>")
    if filas[0].css("td"):
        raise ErrorEstructura(
            f"la primera fila de la tabla de {url} mezcla <td> con la cabecera: "
            "la cabecera debe ser una única fila de celdas <th>"
        )
    ths = filas[0].css("th")
    if not ths:
        raise ErrorEstructura(
            f"la primera fila de la tabla de {url} no es una cabecera de celdas <th>"
        )
    nombres = [normalizado(texto_de(th)) for th in ths]
    for posicion, nombre in enumerate(nombres):
        if not nombre:
            raise ErrorEstructura(
                f"la celda {posicion} de la cabecera de la tabla de {url} está vacía"
            )
    duplicadas = sorted({nombre for nombre in nombres if nombres.count(nombre) > 1})
    if duplicadas:
        raise ErrorEstructura(
            f"la cabecera de la tabla de {url} tiene columnas duplicadas: {duplicadas}"
        )
    return nombres


def celdas_de(tabla: Any, ancho: int, url: str) -> list[list[str | None]]:
    """Lee y valida todas las filas de datos ``<td>`` antes de entregar nada.

    Cada fila debe llevar exactamente el número de celdas de la cabecera y
    ninguna ``<th>``; la celda vacía es un nulo y el resto, texto visible
    normalizado, sin inferencia ni coerción de tipos. Se materializa la tabla
    (pequeña por el alcance y el límite de tamaño) para que la entrega del
    mapeo al catálogo no llegue nunca con filas inválidas por descubrir. Los
    mensajes nombran la URL del origen: el detalle debe identificar origen y
    causa (B52), sin copiar el contenido de las celdas.
    """
    celdas: list[list[str | None]] = []
    for numero, fila in enumerate(tabla.css("tr")[1:], start=2):
        if fila.css("th"):
            raise ErrorEstructura(
                f"la fila {numero} de la tabla de {url} mezcla <th> con las celdas <td> de datos"
            )
        tds = fila.css("td")
        if not tds:
            raise ErrorEstructura(f"la fila {numero} de la tabla de {url} no tiene celdas <td>")
        if len(tds) != ancho:
            raise ErrorEstructura(
                f"la fila {numero} de la tabla de {url} tiene {len(tds)} celdas "
                f"y la cabecera {ancho} columnas"
            )
        celdas.append([normalizado(texto_de(td)) or None for td in tds])
    return celdas


def seleccion_de(cabecera: list[str], mapeo: Mapping[str, str], url: str) -> list[int]:
    """Resuelve contra la cabecera la posición que alimenta cada campo del mapeo.

    El mapeo declara cabeceras visibles: se comparan normalizadas con la
    cabecera de la tabla. Un mapeo hacia una cabecera que no está falla aquí,
    ANTES de entregar nada al catálogo: el alta no se hace a medias. El mensaje
    nombra la URL del origen y las cabeceras (estructura declarada), nunca el
    contenido de las celdas.
    """
    posicion_de = {nombre: posicion for posicion, nombre in enumerate(cabecera)}
    faltan = [visible for visible in mapeo.values() if normalizado(visible) not in posicion_de]
    if faltan:
        raise ErrorEstructura(
            f"el mapeo declara cabeceras que no están en la tabla de {url}: "
            f"{faltan} (cabecera: {cabecera})"
        )
    return [posicion_de[normalizado(visible)] for visible in mapeo.values()]


def texto_de(nodo: Any) -> str:
    """El texto visible del nodo, descendiendo por los hijos y decodificando entidades."""
    return nodo.text(deep=True, separator=" ", strip=True)


def contiene_tabla(nodo: Any) -> bool:
    """¿Hay alguna ``<table>`` en el subárbol del nodo, excluido él mismo?

    El CSS de selectolax incluye al propio nodo en la búsqueda, así que la
    detección de tablas anidadas va por recorrido recursivo del subárbol.
    """
    hijo = nodo.child
    while hijo is not None:
        if hijo.tag == "table" or contiene_tabla(hijo):
            return True
        hijo = hijo.next
    return False


def normalizado(texto: str) -> str:
    """Colapsa las rachas de blancos internas a un espacio y recorta los bordes."""
    return " ".join(texto.split())
