# Puerto de alta y listado de orígenes (B23, INTF-catalogo-origenes): DTOs inmutables,
# reglas de validación puras y protocolo de acceso, sin SQL ni HTTP. `almacenamiento` lo
# implementa sobre `Repositorio`; `web` solo conoce este módulo.

import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable
from urllib.parse import urlsplit, urlunsplit

# Conectores realmente disponibles para el alta manual (subconjunto de
# almacenamiento.modelos.TIPOS_FUENTE): "socrata" aún no tiene conector (queda para su
# propia tarjeta), así que no se ofrece aquí (criterio 6 de B23).
TIPOS_ORIGEN_DISPONIBLES = ("json_api", "ckan", "archivo_csv", "archivo_excel", "tabla_html")

# Destinos que el alta manual puede elegir; "bd_externa" no aparece (criterio 3 de B23, F03).
TIPOS_DESTINO_DISPONIBLES = ("sqlite_interna", "csv")

# Estados derivados que puede mostrar el listado (criterio 1 de B23).
ESTADOS_ORIGEN = ("nunca_ejecutado", "ok", "ok_con_cambios", "error", "pausado")

# Estados del cálculo de salud (B53, criterio 1): los cinco del listado más
# "retrasado" (D1 de estudio-changedetection.md §6): un origen activo cuya próxima
# ejecución esperada lleva más de umbral_retraso_segundos sin producirse.
ESTADOS_SALUD = (*ESTADOS_ORIGEN, "retrasado")

# Señal contractual de F02 (criterio 3 de B53): ``_cerrar_en_error`` (nucleo/ejecutor)
# antepone ``type(error).__name__`` al detalle persistido, de modo que una rotura
# estructural de B52 (``ErrorEstructura``) queda con este prefijo exacto al inicio de
# ``detalle_error``. Se reconoce con el prefijo completo, nunca por subcadenas: una
# tabla que conserva la cabecera y pierde las filas cierra en «entrada vacía: ...»
# (error genérico) y NO recibe esta categoría.
PREFIJO_ERROR_ESTRUCTURA = "ErrorEstructura:"

# La misma forma decimal canónica que el programador (`entero_positivo`/`_DECIMAL` de
# `config.limites`): texto ASCII de dígitos, sin signo, espacios, separadores ni
# dígitos de otra escritura. Se replica aquí a propósito: `catalogo` no importa `config`
# ni nada fuera de la stdlib (criterio 3 de B57).
_DECIMAL = re.compile(r"[0-9]+")

# Una URL http(s) dentro del texto. Los mensajes que `fuentes` hace persistir intercalan
# la URL sin escapar (p. ej. «la API respondió 500 para https://…?token=…»), y la ruta o
# el userinfo pueden traer CUALQUIER carácter no blanco: la clave entre comillas de OData
# («…/Productos('abc')», que httpx no codifica), comillas dobles o ángulos de una
# `config.url` cruda, signos en la contraseña. Por eso la regla no recorta carácter a
# carácter — cada remiende dejó un hueco nuevo: hallazgos 1 y 8 de B57 —: la URL ES todo
# lo que va del esquema al siguiente blanco, que `\s`/`\S` entienden en Unicode (también
# cortan en NBSP, salto o tabulación), y el recorte fino (query, fragmento, credenciales,
# puntuación final de prosa) lo hace `_url_presentable` después, siempre del lado de
# quitar.
_URL_EN_TEXTO = re.compile(r"https?://\S+", re.IGNORECASE)

# Una query puede llevar un blanco sin codificar y quedar partida en dos palabras: lo que
# siga al blanco con forma de parámetro (`=` o `&`, y sin ser otra URL, en cualquier caja:
# HTTPS:// también detiene la continuación) es query también.
_CONTINUACION_DE_QUERY = re.compile(r"(?:\s+(?!https?://)\S*[=&]\S*)+", re.IGNORECASE)

# Puntuación de prosa que puede quedar pegada al final de una URL sin query, fragmento ni
# arroba («…/v1: timeout», «(mira https://h.es/a).»): se devuelve al texto para no
# comérsela. Con `?`, `#` o `@` en la URL no se devuelve: cortar por el final sería
# adivinar si el signo es prosa o resto del secreto (nota 4 de la ronda 1 de B57).
_PUNTUACION_FINAL = "'\")]}.,;:!>"

_ESTADOS_POR_RESULTADO = {
    "ok_sin_cambios": "ok",
    "ok_con_cambios": "ok_con_cambios",
    "error": "error",
}


class ErrorAltaOrigen(ValueError):
    """El alta de un origen no puede completarse; ``codigo`` explica cuál fue el motivo.

    No transporta texto de usuario: ``codigo`` es una clave estable de los catálogos i18n
    y ``parametros`` aporta los valores para interpolar en la plantilla de cada idioma,
    que resuelve `web` al presentar el error (criterio 8 de B23). Así ni `catalogo` ni
    `almacenamiento` conocen idioma alguno.

    Se lanza siempre antes de escribir nada en el catálogo y antes de cualquier HTTP
    (criterio 6 de B23): tipo de conector desconocido, JSON de configuración inválido o
    destino no soportado.
    """

    def __init__(self, codigo: str, /, **parametros: str) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.parametros: dict[str, str] = {clave: str(valor) for clave, valor in parametros.items()}


@dataclass(frozen=True)
class SolicitudDestino:
    """El destino que el formulario de alta pide: sqlite_interna o csv con su carpeta."""

    tipo: str
    carpeta: str | None = None


@dataclass(frozen=True)
class SolicitudAltaOrigen:
    """Los datos de un alta manual, tal como los conserva el formulario ante un error.

    ``configuracion_extraccion_json`` llega como texto: el puerto la valida y convierte,
    nunca la web (que no sabe qué forma es válida para cada conector).
    """

    nombre: str
    tipo: str
    url: str
    configuracion_extraccion_json: str = "{}"
    clave: tuple[str, ...] = ()
    politica_versiones: str = "solo_ultima"
    descripcion: str = ""
    destino: SolicitudDestino = field(default_factory=lambda: SolicitudDestino("sqlite_interna"))


@dataclass(frozen=True)
class ResumenOrigen:
    """Un origen listo para presentar: nada de tipos de almacenamiento ni filas SQL.

    ``carpeta_id`` (B16) dice en qué carpeta está organizado; ``None`` es la raíz.
    """

    id: str
    nombre: str
    tipo: str
    destino_tipo: str
    estado: str
    carpeta_id: str | None = None


@dataclass(frozen=True)
class SaludOrigen:
    """La salud persistida de un origen, lista para presentar (B53); nada de filas SQL.

    ``iniciada``/``terminada``/``resultado``/``detalle_error`` son exactamente la última
    ejecución COMPLETADA (una abierta no sustituye ni completa la evidencia); sin
    completadas, todo ello es ``None`` y la ausencia de ejecuciones nunca equivale a
    éxito. ``referencia`` es la base del retraso (B60): la evidencia más reciente entre
    el inicio de esa ejecución y el inicio de la programación vigente que el trabajo
    acredita (``PuertoTrabajos.inicio_programacion``); solo sin ninguna de las dos
    vuelve a ``creado_en``. ``retraso_segundos``, los segundos que la evidencia lleva sin
    renovarse al reloj de la consulta (solo con programación activa y cadencia
    derivable). ``estado`` es uno de `ESTADOS_SALUD` y ``error_estructural`` sale del
    prefijo exacto del contrato de F02; al presentar, ``detalle_error`` se pasa por
    `detalle_error_seguro` (B57) y la evidencia queda intacta.
    """

    origen_id: str
    estado: str
    frecuencia: str | None
    cadencia_segundos: int | None
    referencia: datetime | None
    iniciada: datetime | None
    terminada: datetime | None
    resultado: str | None
    detalle_error: str | None
    error_estructural: bool
    retraso_segundos: int | None


@runtime_checkable
class PuertoOrigenes(Protocol):
    """Lo que `web` consume para listar, dar de alta y medir la salud de orígenes
    (INTF-catalogo-origenes).

    `almacenamiento` lo implementa sobre `Repositorio`: cada alta válida confirma el
    origen (y, si hace falta, un destino csv nuevo o reutilizado) en una operación del
    catálogo; el listado y la salud vuelven a leerlo siempre del catálogo persistido,
    nunca de un estado en memoria de la sesión (criterio 7 de B23).
    """

    def listar(self) -> list[ResumenOrigen]: ...

    def dar_de_alta(self, solicitud: SolicitudAltaOrigen) -> ResumenOrigen: ...

    def salud(self) -> list[SaludOrigen]: ...


def validar_configuracion_extraccion(texto: str) -> dict:
    """Convierte el texto del formulario en un objeto JSON válido, o falla explicando por qué.

    Vacío o solo espacios equivale a `{}` (ningún parámetro extra). Cualquier JSON que no
    sea un objeto (una lista, un número...) se rechaza: la configuración de un conector
    siempre es un mapa de claves a valores.
    """
    if texto is None or not texto.strip():
        return {}
    try:
        valor = json.loads(texto)
    except json.JSONDecodeError as error:
        # ``detalle`` es el diagnóstico técnico de la librería json (en inglés, igual que
        # cualquier mensaje de excepción de Python), no un texto de interfaz nuestro.
        raise ErrorAltaOrigen(
            "alta_error_configuracion_json_invalido", detalle=str(error)
        ) from None
    if not isinstance(valor, dict):
        raise ErrorAltaOrigen("alta_error_configuracion_no_objeto")
    return valor


def calcular_estado_origen(
    *,
    programacion_activa: bool,
    frecuencia: str | None,
    resultado_ultima_ejecucion: str | None,
) -> str:
    """Deriva el estado de salud de un origen (criterio 1 de B23; definicion-tecnica.md).

    Un origen que tuvo programación y ahora está inactivo se ve `pausado`, sea cual sea
    su última ejecución. Si no, sin ejecuciones es `nunca_ejecutado`; con ejecuciones,
    el resultado de la última completada se traduce a `ok` / `ok_con_cambios` / `error`.
    """
    if frecuencia is not None and not programacion_activa:
        return "pausado"
    if resultado_ultima_ejecucion is None:
        return "nunca_ejecutado"
    return _ESTADOS_POR_RESULTADO.get(resultado_ultima_ejecucion, "nunca_ejecutado")


def es_error_estructural(detalle_error: str | None) -> bool:
    """¿Cierra esta ejecución en una rotura estructural (contrato de F02, criterio 3 de B53)?

    Solo el prefijo exacto `ErrorEstructura:` al INICIO del detalle cuenta (B52 persiste
    `type(error).__name__: ...` en `_cerrar_en_error`); nunca una subcadena interior:
    «xErrorEstructura: ...» o «... ErrorEstructura: ...» no lo son. El error genérico de
    entrada vacía (una tabla que conserva la cabecera y pierde las filas) tampoco.
    """
    return detalle_error is not None and detalle_error.startswith(PREFIJO_ERROR_ESTRUCTURA)


def cadencia_segundos(frecuencia: str | None) -> int | None:
    """La frecuencia configurada como segundos, o ``None`` si no hay cadencia derivable.

    La forma persistida es la canónica (`frecuencia_canonica`: texto decimal ASCII de
    segundos enteros, la misma de `entero_positivo`/`_DECIMAL` que valida el
    programador); una frecuencia ausente, no positiva o no canónica — ``+60``, `` 60``,
    ``6_0``, ``٦٠`` — no permite esperar nada de un origen y aquí no explota: la
    reconciliación del programador ya la descarta (criterio 3 de B57).
    """
    if frecuencia is None or not _DECIMAL.fullmatch(frecuencia):
        return None
    intervalo = int(frecuencia)
    return intervalo if intervalo > 0 else None


def detalle_error_seguro(detalle_error: str | None) -> str | None:
    """El detalle listo para PRESENTAR (B57): URLs sin credenciales, query ni fragmento.

    La evidencia persistida no se toca (el detalle histórico de B24 y el contrato
    CONTRACT-error-estructura quedan intactos): este saneado es solo de presentación y
    vive en `catalogo` para que ni `web` ni nadie cuelgue un secreto por descuido.

    Alcance: toda URL http(s) CON ESQUEMA incrustada en el mensaje. Quedan fuera, sin
    sanear, las URLs sin esquema o de otro esquema (``ftp://…``, ``//h.es/a``,
    ``datos.ejemplo.es/api?token=…``) y un parámetro suelto fuera de una URL; los
    conectores solo piden http(s) con la URL completa de la configuración, así que los
    mensajes actuales no los traen (hallazgo 2, ronda 1 de B57).

    De cada URL del alcance se conservan esquema, host y ruta, y se eliminan las
    credenciales — el userinfo hasta el ÚLTIMO ``@`` de la autoridad — y TODO lo que
    siga del primer ``?`` o ``#``. Si la autoridad no se puede parsear (una contraseña
    donde iría el puerto, impostores Unicode de ``/``, ``?``, ``:`` o ``@``), no se
    emite nunca la autoridad cruda: se presenta a lo sumo el host según esa misma regla
    — sin puerto — y lo que no se pueda validar se oculta (hallazgo 11, ronda 3). La
    URL se toma ENTERA, del esquema al siguiente
    blanco (el corte de `re` es Unicode: espacio, tabulación, salto, NBSP…): ningún
    carácter de la ruta o de las credenciales — la clave OData entre comillas
    «…/Productos('abc')», comillas dobles o ángulos de una `config.url` cruda, signos
    de la contraseña — puede cortarla antes del ``?`` y dejar la query a la vista
    (hallazgo 8 de la ronda 2). Una URL sin query ni fragmento conserva la puntuación
    de prosa pegada al final («…/v1: timeout»): sin arroba se recorta del final y se
    devuelve al texto; con query o fragmento, esa puntuación se pierde (nota 4 de la
    ronda 1). Una query partida por un blanco sin codificar arrastra lo que siga con
    forma de parámetro. Así la causa del mensaje sigue siendo legible en cualquier
    idioma.

    Límite conocido (hallazgo 9 de la ronda 2): un blanco sin codificar DENTRO de la
    URL — un valor de query cuya segunda parte no lleva ``=`` ni ``&``, p. ej.
    «…?token=sec reto fin» → «https://h.es/a reto fin» — deja ver lo que sigue al
    blanco; solo ocurre interpolando `config.url` cruda, porque httpx codifica el
    blanco antes de pedir.
    """
    if detalle_error is None:
        return None

    partes: list[str] = []
    leido = 0
    for coincidencia in _URL_EN_TEXTO.finditer(detalle_error):
        partes.append(detalle_error[leido : coincidencia.start()])
        token = coincidencia.group(0)
        fin = coincidencia.end()
        if "?" in token or "#" in token:
            continuacion = _CONTINUACION_DE_QUERY.match(detalle_error, fin)
            if continuacion is not None:
                fin = continuacion.end()
        partes.append(_url_presentable(token))
        leido = fin
    partes.append(detalle_error[leido:])
    return "".join(partes)


def _url_presentable(token: str) -> str:
    """Lo que se presenta en lugar del token: esquema, host, ruta y, a lo sumo, prosa.

    El token llega ENTERO hasta el siguiente blanco (la detección ya no corta en
    comillas, ángulos ni signos). De él se eliminan TODO lo que siga al primer ``?``
    o ``#`` y las credenciales — el userinfo hasta el ÚLTIMO ``@`` de la autoridad,
    como hace ``urlsplit.hostname`` — y solo si no queda ni ``?``, ni ``#``, ni ``@``
    se devuelven al texto los signos de `_PUNTUACION_FINAL` pegados al final.

    Si ``urlsplit`` no puede parsear la autoridad (una contraseña donde iría el
    puerto, o impostores Unicode que NFKC convierte en ``/``, ``?``, ``:`` o ``@``),
    el fallback JAMÁS emite la autoridad cruda: sobre su forma NFKC descarta hasta el
    último ``@`` y el puerto tras el primer ``:`` — lo que no se puede validar se
    oculta (hallazgo 11 de la ronda 3 de B57).
    """
    corte = len(token)
    for separador in ("?", "#"):
        indice = token.find(separador)
        if indice != -1:
            corte = min(corte, indice)
    limpio = token[:corte]
    cola = ""
    if corte == len(token) and "@" not in limpio:
        cola = limpio[len(limpio.rstrip(_PUNTUACION_FINAL)) :]
        limpio = limpio[: len(limpio) - len(cola)]
    try:
        partes = urlsplit(limpio)
        puerto = f":{partes.port}" if partes.port else ""
        return (
            urlunsplit((partes.scheme, (partes.hostname or "") + puerto, partes.path, "", ""))
            + cola
        )
    except ValueError:
        # netloc irreconocible (p. ej. la contraseña ocupando el lugar del puerto, o
        # caracteres Unicode que NFKC convierte en '/', '?', ':' o '@'): la garantía no
        # puede depender de poder parsear, así que aquí JAMÁS se emite la autoridad
        # cruda (hallazgo 11 de la ronda 3 de B57). Sobre la forma NFKC de la autoridad
        # se descarta el userinfo hasta el ÚLTIMO '@' y el puerto tras el primer ':';
        # lo que no se puede validar se oculta, aunque se pierdan puerto y normalización.
        esquema, _, resto = limpio.partition("://")
        autoridad, _, camino = resto.partition("/")
        autoridad = unicodedata.normalize("NFKC", autoridad)
        if "@" in autoridad:
            autoridad = autoridad.rpartition("@")[2]
        return f"{esquema.lower()}://{autoridad.partition(':')[0]}/{camino}{cola}"


def calcular_salud(
    *,
    origen_id: str,
    programacion_activa: bool,
    frecuencia: str | None,
    creado_en: datetime,
    ahora: datetime,
    umbral_retraso: int,
    inicio_programacion: datetime | None = None,
    iniciada: datetime | None = None,
    terminada: datetime | None = None,
    resultado: str | None = None,
    detalle_error: str | None = None,
) -> SaludOrigen:
    """Deriva la salud completa de un origen desde evidencia primitiva (B53; base B60).

    Función pura y de reloj inyectable (``ahora``; D1 del estudio): todo lo que usa entra
    como argumento y nada persiste. Precedencia del estado: `pausado` (inactivo con
    frecuencia, como `calcular_estado_origen`); después `retrasado`, porque la evidencia
    más fresca de un origen activo cuya cadencia venció es que la programación no se
    cumple, sea cual fuera el último resultado — que queda íntegro en el DTO para quien
    presente; si no, el resultado de la última completada traducido (`ok`,
    `ok_con_cambios`, `error`) o `nunca_ejecutado`.

    La base del retraso (criterio 2 de B60) es la evidencia MÁS RECIENTE entre la última
    ejecución completada — su ``iniciada``, que es como mide el scheduler — y el
    ``inicio_programacion`` que el trabajo acredita por el ``PuertoTrabajos`` (el
    ``start_date`` del trigger menos su intervalo: el instante del último
    ``programar()``/``reactivar()`` que reemplazó el trabajo, estable ante disparos sin
    ejecución y conservado al reiniciar): una reactivación tras una pausa larga o la
    activación tardía de un origen creado en pausa no heredan una referencia anterior al
    intervalo vigente y permanecen sin retraso hasta que venza la nueva ejecución
    esperada más el umbral. ``creado_en`` solo vuelve a ser la referencia cuando no hay
    ninguna de esas evidencias; un ``inicio_programacion`` ausente (trabajo inexistente)
    o de un origen sin cadencia derivable deja la base de B53. Igualar el límite
    ``cadencia + umbral_retraso`` no es retraso; un segundo más, sí. Una evidencia sin
    ``resultado`` no cuenta como completada: no aporta inicio, fin ni error (una abierta
    jamás sustituye ni completa la última evidencia).

    ``inicio_programacion`` debe ser una fecha CONSCIENTE (la del trabajo es UTC): una
    ingenua se rechaza aquí mismo en vez de admitir una comparación ingenua con el reloj.
    """
    if inicio_programacion is not None and inicio_programacion.tzinfo is None:
        raise ValueError(
            "inicio_programacion debe ser una fecha consciente (UTC, como la del trabajo): "
            "una ingenua no permite medir el retraso sin adivinar la zona horaria"
        )
    completada = resultado is not None
    if not completada:
        iniciada = terminada = detalle_error = None
    cadencia = cadencia_segundos(frecuencia)
    programada = programacion_activa and cadencia is not None
    evidencias: list[datetime] = []
    if completada:
        evidencias.append(iniciada)
    if programada and inicio_programacion is not None:
        evidencias.append(inicio_programacion)
    referencia = max(evidencias) if evidencias else creado_en
    retraso = max(0, int((ahora - referencia).total_seconds())) if programada else None
    if frecuencia is not None and not programacion_activa:
        estado = "pausado"
    elif retraso is not None and retraso > cadencia + umbral_retraso:
        estado = "retrasado"
    elif not completada:
        estado = "nunca_ejecutado"
    else:
        estado = _ESTADOS_POR_RESULTADO.get(resultado, "nunca_ejecutado")
    return SaludOrigen(
        origen_id=origen_id,
        estado=estado,
        frecuencia=frecuencia,
        cadencia_segundos=cadencia,
        referencia=referencia,
        iniciada=iniciada,
        terminada=terminada,
        resultado=resultado,
        detalle_error=detalle_error,
        error_estructural=es_error_estructural(detalle_error),
        retraso_segundos=retraso,
    )
