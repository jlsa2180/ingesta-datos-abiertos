# Plan de importación del bundle (B15): clasifica cada entidad del bundle contra el
# estado actual del catálogo SIN escribir nada — altas, reutilizaciones compatibles y
# conflictos. Módulo privado: la API pública vive en `puerto_bundle.py`.
#
# Es la pieza que ejecutan por igual la vista previa (solo lectura) y la importación
# (dentro del BEGIN IMMEDIATE), de modo que ambas usan exactamente las mismas reglas.

from collections.abc import Mapping
from dataclasses import dataclass

from ingesta.catalogo import (
    AltaPrevista,
    BundleCampo,
    BundleCarpeta,
    BundleDatos,
    BundleDestino,
    BundleOrigen,
    ConflictoBundle,
    ErrorBundle,
    ReutilizacionPrevista,
    VistaPreviaBundle,
    cortesia_exportable,
    forma_canonica_carpeta,
)

from .identificadores import SUFIJO_HISTORICO, normalizar_identificador
from .modelos import CampoRegistro, CarpetaRegistro, DestinoRegistro, OrigenRegistro
from .repositorio import Repositorio


@dataclass(frozen=True)
class _Plan:
    """Lo que la importación haría contra el estado actual del catálogo."""

    vista: VistaPreviaBundle
    altas_carpeta: tuple[BundleCarpeta, ...]
    local_carpeta_de: Mapping[str, str]
    altas_destino: tuple[BundleDestino, ...]
    local_destino_de: Mapping[str, str]
    destinos_reutilizados: int
    altas_origen: tuple[BundleOrigen, ...]
    campos_de: Mapping[str, tuple[BundleCampo, ...]]


def _primer_choque_de(forma: str, pares: list[tuple[str, str]]) -> str | None:
    """El nombre de la forma que ya está tomada, con las reglas de `crear_origen`.

    Chocan la forma idéntica y la reserva del sufijo ``__historico`` en cualquiera de
    los dos órdenes: la tabla de datos de uno sería la tabla histórica del otro.
    """
    return next(
        (
            nombre
            for nombre, forma_local in pares
            if forma == forma_local
            or forma == forma_local + SUFIJO_HISTORICO
            or forma_local == forma + SUFIJO_HISTORICO
        ),
        None,
    )


def planificar(repo: Repositorio, datos: BundleDatos) -> _Plan:
    """Clasifica cada entidad del bundle contra el catálogo sin escribir nada.

    Reutilizaciones compatibles: el destino SQLite interno (siempre el de esta
    instalación) y todo csv ya registrado con la misma carpeta (la regla canónica de
    reutilización del alta de orígenes, B23); carpetas existentes con la misma forma
    canónica bajo el mismo padre (la regla de hermanas de B16). Conflictos: orígenes
    cuyo nombre normalizado choca con uno existente u ocupa su tabla histórica
    reservada (las mismas reglas de `crear_origen`), o con otro origen del propio
    bundle; y destinos cuyo nombre ya existe aquí con otra configuración (el UNIQUE
    de destino.nombre; B15 no fusiona ni renombra). Un hijo de una carpeta que sea
    alta es alta bajo ese mismo padre lógico: la búsqueda de compatibles solo procede
    con el padre ya resuelto a local. Todo lo demás se daría de alta.
    """
    reutilizaciones: list[ReutilizacionPrevista] = []
    conflictos: list[ConflictoBundle] = []

    destinos_locales = repo.destinos()
    local_destino_de: dict[str, str] = {}
    altas_destino: list[BundleDestino] = []
    for destino in datos.destinos:
        if destino.tipo == "sqlite_interna":
            por_defecto = repo.destino_por_defecto()
            local_destino_de[destino.id] = por_defecto.id
            reutilizaciones.append(
                ReutilizacionPrevista("destino", por_defecto.nombre, "destino interno local")
            )
            continue
        carpeta_csv = str(destino.configuracion["carpeta"])
        existente = next(
            (
                d
                for d in destinos_locales
                if d.tipo == "csv" and d.configuracion.get("carpeta") == carpeta_csv
            ),
            None,
        )
        if existente is not None:
            local_destino_de[destino.id] = existente.id
            reutilizaciones.append(
                ReutilizacionPrevista("destino", existente.nombre, f"csv en {carpeta_csv}")
            )
            continue
        homonimo = next((d for d in destinos_locales if d.nombre == destino.nombre), None)
        if homonimo is not None:
            # el nombre ya está tomado con otra configuración: el alta rompería el
            # UNIQUE de destino.nombre con un sqlite3.IntegrityError crudo; se registra
            # el conflicto y la confirmación queda impedida (B15 no fusiona ni renombra)
            conflictos.append(ConflictoBundle("destino", destino.nombre, homonimo.nombre))
            continue
        altas_destino.append(destino)

    carpetas_locales = repo.carpetas()
    local_carpeta_de: dict[str, str] = {}
    altas_carpeta: list[BundleCarpeta] = []
    altas_carpeta_ids: set[str] = set()
    for carpeta in datos.carpetas:  # ancestros primero (orden canónico de `bundle_de_dict`)
        # None solo significa «raíz auténtica del bundle»: si el padre es un alta del
        # propio bundle, el hijo también es alta bajo ese padre lógico — buscar contra
        # raíces locales reutilizaría una carpeta homónima y perdería el árbol
        if carpeta.carpeta_padre_id is None:
            padre_local = None
        elif carpeta.carpeta_padre_id in altas_carpeta_ids:
            altas_carpeta.append(carpeta)
            altas_carpeta_ids.add(carpeta.id)
            continue
        else:
            # el orden canónico resolvió ya el padre: reutilizado (en local_carpeta_de)
            padre_local = local_carpeta_de[carpeta.carpeta_padre_id]
        forma = forma_canonica_carpeta(carpeta.nombre)
        existente = next(
            (
                c
                for c in carpetas_locales
                if c.carpeta_padre_id == padre_local and forma_canonica_carpeta(c.nombre) == forma
            ),
            None,
        )
        if existente is not None:
            local_carpeta_de[carpeta.id] = existente.id
            reutilizaciones.append(
                ReutilizacionPrevista("carpeta", existente.nombre, "misma forma canónica")
            )
        else:
            altas_carpeta.append(carpeta)
            altas_carpeta_ids.add(carpeta.id)

    formas_locales = [
        (origen.nombre, normalizar_identificador(origen.nombre)) for origen in repo.origenes()
    ]
    formas_bundle: list[tuple[str, str]] = []  # (nombre, forma), igual que las locales
    altas_origen: list[BundleOrigen] = []
    campos_de: dict[str, tuple[BundleCampo, ...]] = {}
    for origen in datos.origenes:
        try:
            forma = normalizar_identificador(origen.nombre)
        except ValueError:
            raise ErrorBundle(
                "bundle_error_valor_no_valido",
                campo="origenes.nombre",
                entidad="origenes",
                detalle=f"el nombre {origen.nombre!r} no deriva identificador",
            ) from None
        choque = _primer_choque_de(forma, formas_locales)
        if choque is None:  # dos orígenes del propio bundle que chocan entre sí
            choque = _primer_choque_de(forma, formas_bundle)
        if choque is not None:
            conflictos.append(ConflictoBundle("origen", origen.nombre, choque))
            continue
        formas_bundle.append((origen.nombre, forma))
        altas_origen.append(origen)
        campos_de[origen.id] = tuple(c for c in datos.campos if c.origen_id == origen.id)

    nombre_de_origen = {origen.id: origen.nombre for origen in datos.origenes}
    nombre_de_carpeta = {carpeta.id: carpeta.nombre for carpeta in datos.carpetas}
    altas = [
        *(
            AltaPrevista(
                "carpeta",
                carpeta.nombre,
                "raíz"
                if carpeta.carpeta_padre_id is None
                else f"bajo {nombre_de_carpeta.get(carpeta.carpeta_padre_id, '?')}",
            )
            for carpeta in altas_carpeta
        ),
        *(AltaPrevista("destino", d.nombre, d.tipo) for d in altas_destino),
        *(AltaPrevista("origen", o.nombre, o.tipo) for o in altas_origen),
        *(
            AltaPrevista("campo", campo.nombre_tecnico, f"de {nombre_de_origen[campo.origen_id]}")
            for origen in altas_origen
            for campo in campos_de[origen.id]
        ),
    ]
    vista = VistaPreviaBundle(
        altas=tuple(altas),
        reutilizaciones=tuple(reutilizaciones),
        conflictos=tuple(conflictos),
    )
    return _Plan(
        vista=vista,
        altas_carpeta=tuple(altas_carpeta),
        local_carpeta_de=local_carpeta_de,
        altas_destino=tuple(altas_destino),
        local_destino_de=local_destino_de,
        destinos_reutilizados=len(local_destino_de),
        altas_origen=tuple(altas_origen),
        campos_de=campos_de,
    )


def destino_exportable(destino: DestinoRegistro) -> BundleDestino:
    """El destino exportable: el interno solo como tipo lógico; nunca credenciales."""
    return BundleDestino(
        id=destino.id,
        nombre=destino.nombre,
        tipo=destino.tipo,
        configuracion={} if destino.tipo == "sqlite_interna" else dict(destino.configuracion),
    )


def carpeta_exportable(carpeta: CarpetaRegistro) -> BundleCarpeta:
    return BundleCarpeta(
        id=carpeta.id, nombre=carpeta.nombre, carpeta_padre_id=carpeta.carpeta_padre_id
    )


def origen_exportable(origen: OrigenRegistro) -> BundleOrigen:
    """El origen exportable: todo lo configurado, nada operativo ni credencial."""
    return BundleOrigen(
        id=origen.id,
        nombre=origen.nombre,
        descripcion=origen.descripcion,
        tipo=origen.tipo,
        url=origen.url,
        configuracion_extraccion=dict(origen.configuracion_extraccion),
        programacion_activa=origen.programacion_activa,
        frecuencia=origen.frecuencia,
        politica_versiones=origen.politica_versiones,
        cortesia=cortesia_exportable(origen.cortesia),
        destino_id=origen.destino_id,
        carpeta_id=origen.carpeta_id,
        clave=tuple(origen.clave),
        versiones_max=origen.versiones_max,
    )


def campo_exportable(campo: CampoRegistro) -> BundleCampo:
    return BundleCampo(
        id=campo.id,
        origen_id=campo.origen_id,
        nombre_tecnico=campo.nombre_tecnico,
        nombre_visible=campo.nombre_visible,
        descripcion=campo.descripcion,
        tipo_dato=campo.tipo_dato,
        ruta_extraccion=campo.ruta_extraccion,
        incluido=campo.incluido,
    )
