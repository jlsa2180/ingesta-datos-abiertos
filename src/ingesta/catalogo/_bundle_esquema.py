# Validación completa del esquema 1 del bundle (B15): estructura, tipos, valores
# cerrados, referencias y versión, en una sola pasada y antes de escribir nada. Módulo
# privado: la API pública vive en `bundle.py` y en `ingesta.catalogo`.
#
# Todo defecto sale como `ErrorBundle` con código estable y la instalación no cambia:
# el importador valida aquí ANTES de abrir transacción alguna.

import json
from decimal import Decimal, InvalidOperation

from .bundle import (
    CLAVES_CORTESIA,
    POLITICAS_VERSIONES_BUNDLE,
    SCHEMA_VERSION,
    TIPOS_DESTINO_BUNDLE,
    TIPOS_ORIGEN_BUNDLE,
    BundleCampo,
    BundleCarpeta,
    BundleDatos,
    BundleDestino,
    BundleOrigen,
    ErrorBundle,
    exigir_url_sin_credenciales,
)
from .carpetas import forma_canonica_carpeta


def bundle_de_texto(contenido: bytes | str) -> BundleDatos:
    """Parsea y valida de una pasada; cualquier defecto sale como `ErrorBundle` estable."""
    try:
        texto = contenido.decode("utf-8") if isinstance(contenido, bytes) else contenido
        datos = json.loads(texto)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ErrorBundle("bundle_error_json_invalido", detalle=str(error)) from None
    return bundle_de_dict(datos)


def bundle_de_dict(datos: object) -> BundleDatos:
    """Valida versión, estructura, tipos, valores cerrados y referencias del esquema 1.

    Las listas del DTO devuelto quedan en orden canónico SEMÁNTICO (destinos por tipo y
    nombre, carpetas ancestros primero y hermanas por nombre, orígenes y campos por
    nombre), de modo que la serialización no depende del orden en que viniera el JSON
    ni de los identificadores locales de cada instalación.
    """
    if not isinstance(datos, dict):
        raise ErrorBundle("bundle_error_estructura", entidad="raíz", detalle="no es un objeto JSON")
    if "schema_version" not in datos:
        raise ErrorBundle("bundle_error_version", detalle="falta schema_version")
    _version_de(datos["schema_version"])
    _mismas_claves(datos, ("schema_version", "destinos", "carpetas", "origenes", "campos"), "raíz")
    # El orden canónico es SEMÁNTICO (nombre; id solo de desempate): dos instalaciones
    # con la misma configuración producen listas en el mismo orden, aunque sus
    # identificadores locales difieran — es lo que hace comparable una reexportación.
    destinos = tuple(
        sorted(
            (_destino_de(d) for d in _lista_de(datos["destinos"], "destinos")),
            key=lambda d: (d.tipo, d.nombre, d.id),
        )
    )
    carpetas = _carpetas_coherentes(
        tuple(_carpeta_de(c) for c in _lista_de(datos["carpetas"], "carpetas"))
    )
    origenes = tuple(
        sorted(
            (_origen_de(o) for o in _lista_de(datos["origenes"], "origenes")),
            key=lambda o: (o.nombre, o.id),
        )
    )
    nombre_de_origen = {origen.id: origen.nombre for origen in origenes}
    campos = tuple(
        sorted(
            (_campo_de(c) for c in _lista_de(datos["campos"], "campos")),
            key=lambda c: (nombre_de_origen.get(c.origen_id, ""), c.nombre_tecnico, c.id),
        )
    )
    _sin_duplicados(destinos, "destinos", lambda d: d.id)
    _sin_duplicados(carpetas, "carpetas", lambda c: c.id)
    _sin_duplicados(origenes, "origenes", lambda o: o.id)
    _sin_duplicados(campos, "campos", lambda c: c.id, _pareja_unica_de_campo)
    _referencias_de(carpetas, destinos, origenes, campos)
    return BundleDatos(SCHEMA_VERSION, destinos, carpetas, origenes, campos)


def _pareja_unica_de_campo(campo: BundleCampo) -> str:
    """La pareja que el catálogo declara única: UNIQUE (origen_id, nombre_tecnico)."""
    return f"{campo.origen_id}/{campo.nombre_tecnico}"


def _sin_duplicados(entidades: tuple, entidad: str, *claves) -> None:
    """Ni ids repetidos por clase ni, en los campos, la pareja única del catálogo."""
    vistos: list[set[str]] = [set() for _ in claves]
    for item in entidades:
        for indice, clave in enumerate(claves):
            valor = clave(item)
            if valor in vistos[indice]:
                raise ErrorBundle("bundle_error_duplicado", entidad=entidad, id=str(valor))
            vistos[indice].add(valor)


def _version_de(valor: object) -> None:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ErrorBundle("bundle_error_version", detalle=f"schema_version no es entero: {valor!r}")
    if valor != SCHEMA_VERSION:
        raise ErrorBundle(
            "bundle_error_version_no_soportada",
            version=str(valor),
            soportada=str(SCHEMA_VERSION),
        )


def _mismas_claves(datos: dict, claves: tuple[str, ...], entidad: str) -> None:
    esperadas, obtenidas = set(claves), set(datos)
    if obtenidas != esperadas:
        raise ErrorBundle(
            "bundle_error_estructura",
            entidad=entidad,
            detalle=f"claves esperadas {sorted(esperadas)}, obtenidas {sorted(obtenidas)}",
        )


def _lista_de(valor: object, entidad: str) -> list:
    if not isinstance(valor, list) or any(not isinstance(item, dict) for item in valor):
        raise ErrorBundle(
            "bundle_error_estructura", entidad=entidad, detalle="se esperaba una lista de objetos"
        )
    return valor


def _texto_de(datos: dict, campo: str, entidad: str) -> str:
    valor = datos[campo]
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorBundle(
            "bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="texto no vacío"
        )
    return valor


def _texto_o_nulo_de(datos: dict, campo: str, entidad: str) -> str | None:
    valor = datos[campo]
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ErrorBundle(
            "bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="texto o nulo"
        )
    return valor


def _bool_de(datos: dict, campo: str, entidad: str) -> bool:
    if not isinstance(datos[campo], bool):
        raise ErrorBundle(
            "bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="booleano"
        )
    return datos[campo]


def _objeto_de(datos: dict, campo: str, entidad: str) -> dict:
    if not isinstance(datos[campo], dict):
        raise ErrorBundle("bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="objeto")
    return datos[campo]


def _entero_o_nulo_de(datos: dict, campo: str, entidad: str) -> int | None:
    valor = datos[campo]
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ErrorBundle(
            "bundle_error_tipo_campo",
            campo=campo,
            entidad=entidad,
            detalle="entero positivo o nulo",
        )
    return valor


def _elegido_de(valor: object, campo: str, entidad: str, opciones: tuple[str, ...]) -> str:
    if not isinstance(valor, str) or valor not in opciones:
        raise ErrorBundle(
            "bundle_error_valor_no_valido",
            campo=campo,
            entidad=entidad,
            valor=str(valor),
            opciones=", ".join(opciones),
        )
    return valor


def _destino_de(datos: dict) -> BundleDestino:
    _mismas_claves(datos, ("id", "nombre", "tipo", "configuracion"), "destinos")
    tipo = _elegido_de(datos["tipo"], "destinos.tipo", "destinos", TIPOS_DESTINO_BUNDLE)
    configuracion = _objeto_de(datos, "configuracion", "destinos")
    if tipo == "sqlite_interna" and configuracion != {}:
        raise ErrorBundle(
            "bundle_error_valor_no_valido",
            campo="destinos.configuracion",
            entidad="destinos",
            detalle="el destino interno viaja como tipo lógico, sin configuración local",
        )
    if tipo == "csv" and not isinstance(configuracion.get("carpeta"), str):
        raise ErrorBundle(
            "bundle_error_valor_no_valido",
            campo="destinos.configuracion.carpeta",
            entidad="destinos",
            detalle="un destino csv declara su carpeta",
        )
    return BundleDestino(
        id=_texto_de(datos, "id", "destinos"),
        nombre=_texto_de(datos, "nombre", "destinos"),
        tipo=tipo,
        configuracion=dict(configuracion),
    )


def _carpeta_de(datos: dict) -> BundleCarpeta:
    _mismas_claves(datos, ("id", "nombre", "carpeta_padre_id"), "carpetas")
    return BundleCarpeta(
        id=_texto_de(datos, "id", "carpetas"),
        nombre=_texto_de(datos, "nombre", "carpetas"),
        carpeta_padre_id=_texto_o_nulo_de(datos, "carpeta_padre_id", "carpetas"),
    )


def _origen_de(datos: dict) -> BundleOrigen:
    _mismas_claves(
        datos,
        (
            "id",
            "nombre",
            "descripcion",
            "tipo",
            "url",
            "configuracion_extraccion",
            "programacion_activa",
            "frecuencia",
            "politica_versiones",
            "cortesia",
            "destino_id",
            "carpeta_id",
            "clave",
            "versiones_max",
        ),
        "origenes",
    )
    tipo = _elegido_de(datos["tipo"], "origenes.tipo", "origenes", TIPOS_ORIGEN_BUNDLE)
    politica = _elegido_de(
        datos["politica_versiones"],
        "origenes.politica_versiones",
        "origenes",
        POLITICAS_VERSIONES_BUNDLE,
    )
    url = _texto_o_nulo_de(datos, "url", "origenes") or ""
    exigir_url_sin_credenciales(url)
    frecuencia = _texto_o_nulo_de(datos, "frecuencia", "origenes")
    if frecuencia is not None:
        _frecuencia_de(frecuencia)
    clave = datos["clave"]
    if not isinstance(clave, list) or any(
        not isinstance(item, str) or not item.strip() for item in clave
    ):
        raise ErrorBundle(
            "bundle_error_tipo_campo",
            campo="origenes.clave",
            entidad="origenes",
            detalle="lista de textos no vacíos",
        )
    return BundleOrigen(
        id=_texto_de(datos, "id", "origenes"),
        nombre=_texto_de(datos, "nombre", "origenes"),
        descripcion=_texto_o_nulo_de(datos, "descripcion", "origenes") or "",
        tipo=tipo,
        url=url,
        configuracion_extraccion=_objeto_de(datos, "configuracion_extraccion", "origenes"),
        programacion_activa=_bool_de(datos, "programacion_activa", "origenes"),
        frecuencia=frecuencia,
        politica_versiones=politica,
        cortesia=_cortesia_de(_objeto_de(datos, "cortesia", "origenes")),
        destino_id=_texto_de(datos, "destino_id", "origenes"),
        carpeta_id=_texto_o_nulo_de(datos, "carpeta_id", "origenes"),
        clave=tuple(clave),
        versiones_max=_entero_o_nulo_de(datos, "versiones_max", "origenes"),
    )


def _frecuencia_de(frecuencia: str) -> None:
    """La frecuencia viaja como texto de segundos decimales positivos (forma canónica)."""
    try:
        if Decimal(frecuencia) <= 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ErrorBundle(
            "bundle_error_valor_no_valido",
            campo="origenes.frecuencia",
            entidad="origenes",
            detalle="segundos decimales positivos",
        ) from None


def _cortesia_de(cortesia: dict) -> dict:
    for clave, valor in cortesia.items():
        if clave not in CLAVES_CORTESIA:
            raise ErrorBundle(
                "bundle_error_valor_no_valido",
                campo=f"cortesia.{clave}",
                entidad="origenes",
                detalle=f"las claves de cortesía son: {', '.join(CLAVES_CORTESIA)}",
            )
        if valor is not None and (
            isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor <= 0
        ):
            raise ErrorBundle(
                "bundle_error_valor_no_valido",
                campo=f"cortesia.{clave}",
                entidad="origenes",
                detalle="número positivo o nulo",
            )
    return dict(cortesia)


def _campo_de(datos: dict) -> BundleCampo:
    _mismas_claves(
        datos,
        (
            "id",
            "origen_id",
            "nombre_tecnico",
            "nombre_visible",
            "descripcion",
            "tipo_dato",
            "ruta_extraccion",
            "incluido",
        ),
        "campos",
    )
    return BundleCampo(
        id=_texto_de(datos, "id", "campos"),
        origen_id=_texto_de(datos, "origen_id", "campos"),
        nombre_tecnico=_texto_de(datos, "nombre_tecnico", "campos"),
        nombre_visible=_texto_de(datos, "nombre_visible", "campos"),
        descripcion=_texto_o_nulo_de(datos, "descripcion", "campos") or "",
        tipo_dato=_texto_o_nulo_de(datos, "tipo_dato", "campos"),
        ruta_extraccion=_texto_o_nulo_de(datos, "ruta_extraccion", "campos"),
        incluido=_bool_de(datos, "incluido", "campos"),
    )


def _referencias_de(
    carpetas: tuple[BundleCarpeta, ...],
    destinos: tuple[BundleDestino, ...],
    origenes: tuple[BundleOrigen, ...],
    campos: tuple[BundleCampo, ...],
) -> None:
    """Toda referencia apunta a una entidad del propio bundle: ninguna colgante."""
    ids_destino = {d.id for d in destinos}
    ids_carpeta = {c.id for c in carpetas}
    ids_origen = {o.id for o in origenes}
    for carpeta in carpetas:
        if carpeta.carpeta_padre_id is not None and carpeta.carpeta_padre_id not in ids_carpeta:
            raise ErrorBundle(
                "bundle_error_referencia",
                campo="carpetas.carpeta_padre_id",
                id=carpeta.carpeta_padre_id,
            )
    for origen in origenes:
        if origen.destino_id not in ids_destino:
            raise ErrorBundle(
                "bundle_error_referencia", campo="origenes.destino_id", id=origen.destino_id
            )
        if origen.carpeta_id is not None and origen.carpeta_id not in ids_carpeta:
            raise ErrorBundle(
                "bundle_error_referencia", campo="origenes.carpeta_id", id=origen.carpeta_id
            )
    for campo in campos:
        if campo.origen_id not in ids_origen:
            raise ErrorBundle(
                "bundle_error_referencia", campo="campos.origen_id", id=campo.origen_id
            )


def _carpetas_coherentes(carpetas: tuple[BundleCarpeta, ...]) -> tuple[BundleCarpeta, ...]:
    """Árbol sin ciclos y sin hermanas ambiguas; las devuelve ancestros primero.

    El orden canónico (profundidad y luego id) hace que el bundle serializado no dependa
    del orden en que viniera la lista y que un importador siempre resuelva el padre de
    una carpeta antes que la carpeta. Misma regla canónica entre hermanas que el
    puerto de carpetas (B16): espacios colapsados y casefold.
    """
    por_id = {c.id: c for c in carpetas}
    profundidad: dict[str, int] = {}
    for carpeta in carpetas:
        vistos = {carpeta.id}
        actual = carpeta
        caminada = 0
        while actual.carpeta_padre_id is not None:
            padre = por_id.get(actual.carpeta_padre_id)
            if padre is None:  # la referencia exacta se valida en `_referencias_de`
                break
            if padre.id in vistos:
                raise ErrorBundle("bundle_error_ciclo_carpetas", nombre=carpeta.nombre)
            vistos.add(padre.id)
            actual = padre
            caminada += 1
        profundidad[carpeta.id] = caminada
    ordenadas = tuple(
        sorted(
            carpetas,
            key=lambda c: (profundidad[c.id], forma_canonica_carpeta(c.nombre), c.id),
        )
    )
    formas_por_padre: dict[str, set[str]] = {}
    for carpeta in ordenadas:
        hermanas = formas_por_padre.setdefault(carpeta.carpeta_padre_id or "", set())
        forma = forma_canonica_carpeta(carpeta.nombre)
        if forma in hermanas:
            raise ErrorBundle("bundle_error_carpetas_ambiguas", nombre=carpeta.nombre)
        hermanas.add(forma)
    return ordenadas
