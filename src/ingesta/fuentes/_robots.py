# Robot Exclusion Protocol para el conector tabla_html: el subconjunto mínimo de
# RFC 9309 acordado en B12 — grupos por User-agent (con el comodín `*`), directivas
# Allow/Disallow con los comodines `*` y `$`, y precedencia «gana el patrón más
# largo; a igual longitud, Allow» —. Sin Crawl-delay ni Sitemaps: la cortesía la
# fija `cortesia.rate_limit` del origen. Módulo privado: la API pública vive en el
# paquete `fuentes`.

import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit


@dataclass(frozen=True)
class ReglasRobots:
    """Un robots.txt ya parseado: grupos de (agentes, directivas) en orden de aparición.

    Cada directiva es ``(permitir, patrón)``; el patrón va tal cual se declaró
    (con sus comodines) y un ``Disallow`` con patrón vacío se conserva pero no
    coincide con nada (como en RFC 9309: es la forma de «permitir todo»).
    """

    grupos: tuple[tuple[tuple[str, ...], tuple[tuple[bool, str], ...]], ...] = ()


def url_robots(url_pagina: str) -> str:
    """El robots.txt del mismo origen que la página: ``esquema://autoridad/robots.txt``."""
    partes = urlsplit(url_pagina)
    return urlunsplit((partes.scheme, partes.netloc, "/robots.txt", "", ""))


def reglas_de(texto: str) -> ReglasRobots:
    """Parsea un robots.txt al subconjunto soportado; las líneas ajenas se ignoran.

    Los ``User-agent`` consecutivos comparten grupo; la primera directiva lo cierra,
    de modo que otro agent después de reglas abre un grupo nuevo. Comentarios con
    ``#`` y directivas sin grupo previo se descartan.
    """
    grupos: list[tuple[tuple[str, ...], tuple[tuple[bool, str], ...]]] = []
    agentes: list[str] = []
    reglas: list[tuple[bool, str]] = []
    for cruda in texto.splitlines():
        linea = cruda.split("#", 1)[0].strip()
        if not linea or ":" not in linea:
            continue
        clave, _, valor = linea.partition(":")
        clave, valor = clave.strip().lower(), valor.strip()
        if clave == "user-agent":
            if not valor:
                continue
            if reglas:
                grupos.append((tuple(agentes), tuple(reglas)))
                agentes, reglas = [], []
            if valor.lower() not in agentes:
                agentes.append(valor.lower())
        elif clave in ("allow", "disallow") and agentes:
            reglas.append((clave == "allow", valor))
    if reglas:
        grupos.append((tuple(agentes), tuple(reglas)))
    return ReglasRobots(tuple(grupos))


def permite(reglas: ReglasRobots, url_pagina: str, agente: str) -> bool:
    """¿Puede ``agente`` pedir ``url_pagina`` según las reglas?

    Se aplica el primer grupo cuyo User-agent coincide con el agente declarado —
    por su cadena completa o por su producto (lo que va antes de «/»), sin
    mayúsculas—; si no hay ninguno, manda el grupo comodín ``*``, y sin grupo no
    hay límite. Dentro del grupo gana el patrón más largo que coincida con la ruta
    (con su query) y, a igual longitud, Allow. Sin patrón coincidente: permitido.
    """
    partes = urlsplit(url_pagina)
    ruta = partes.path or "/"
    if partes.query:
        ruta = f"{ruta}?{partes.query}"
    tokens = {agente.strip().lower()} - {""}
    producto = agente.split("/", 1)[0].strip().lower()
    if producto:
        tokens.add(producto)
    aplicables: tuple[tuple[bool, str], ...] = ()
    for agentes, directivas in reglas.grupos:
        if tokens & set(agentes):
            aplicables = directivas
            break
    else:
        for agentes, directivas in reglas.grupos:
            if "*" in agentes:
                aplicables = directivas
                break
    gana_longitud, gana_permiso = -1, True
    for permitir, patron in aplicables:
        if not patron or not _coincide(patron, ruta):
            continue
        if len(patron) > gana_longitud or (len(patron) == gana_longitud and permitir):
            gana_longitud, gana_permiso = len(patron), permitir
    return gana_permiso


def _coincide(patron: str, ruta: str) -> bool:
    """Un patrón de directiva contra la ruta: `*` es cualquier secuencia y un `$`
    final ancla al final de la ruta; sin `$`, el patrón coincide como prefijo."""
    anclado = patron.endswith("$")
    cuerpo = patron[:-1] if anclado else patron
    expresion = re.compile("".join(".*" if c == "*" else re.escape(c) for c in cuerpo))
    return expresion.fullmatch(ruta) is not None if anclado else expresion.match(ruta) is not None
