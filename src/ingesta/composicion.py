# Raíz de composición de la aplicación local (B23, criterio 9): la única pieza que conecta
# `web` con `almacenamiento`, `fuentes` y el scheduler real. `web` nunca importa este
# módulo ni al revés en el sentido prohibido: aquí sí se importa `web.crear_app` y se le
# inyectan los puertos ya montados, cumpliendo "la composición puede conectar esos
# puertos con `almacenamiento` y `fuentes`, pero no introduce SQL ni HTTP en `web`".
#
# `make run` arranca uvicorn sobre `ingesta.composicion:app`. Importar este módulo SÍ abre
# el plano de control (a diferencia de `ingesta.web`, que debe seguir siendo inerte):
# es exactamente lo que uvicorn espera de `modulo:app`.

import os
from datetime import UTC
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI

from ingesta.almacenamiento import (
    AlmacenTrabajosSQLite,
    OrigenRegistro,
    Repositorio,
    RepositorioOrigenes,
)
from ingesta.config import (
    CLAVE_FRECUENCIA_MAXIMA,
    CLAVE_FRECUENCIA_MINIMA,
    CLAVE_MISFIRE_GRACIA,
    CLAVE_TAMANO_MAXIMO_FUENTE,
)
from ingesta.fuentes import FuenteArchivo, FuenteCkan, FuenteJsonApi, FuenteTablaHtml
from ingesta.nucleo import Despachador, Fuente, Programador, TrabajosApscheduler
from ingesta.web import crear_app

CLAVE_DEPENDENCIAS = "app-local"
USER_AGENT_TABLA_HTML = "ingesta-datos-abiertos/0.1 (+local)"

# Semillas de un plano de control nuevo: los límites viven en `Configuracion` (NFR6), no
# en el código de negocio; esto solo los siembra una vez para que una instalación limpia
# tenga con qué arrancar. Un despliegue real los reajusta escribiendo la tabla.
_CONFIGURACION_INICIAL = {
    CLAVE_FRECUENCIA_MINIMA: "60",
    CLAVE_FRECUENCIA_MAXIMA: "86400",
    CLAVE_MISFIRE_GRACIA: "60",
    CLAVE_TAMANO_MAXIMO_FUENTE: "104857600",  # 100 MiB
    "versiones_max": "5",
}


def ruta_bd_por_defecto() -> Path:
    return Path(os.environ.get("INGESTA_BD", "data/control.sqlite"))


def _sembrar_configuracion(repositorio: Repositorio) -> None:
    for clave, valor in _CONFIGURACION_INICIAL.items():
        if repositorio.configuracion(clave) is None:
            repositorio.poner_configuracion(clave, valor)


def construir_fuente(
    origen: OrigenRegistro, repositorio: Repositorio, *, tamano_maximo: int
) -> Fuente:
    """El mapeo tipo → conector real (criterio 6 de B23): el único sitio que ata `catalogo`
    (vía el propio ``Repositorio``, que satisface ``PuertoRutasExtraccion``) a `fuentes`.

    Recibe siempre el ``Repositorio`` de quien la llama (nunca uno propio guardado en un
    cierre): así el despachador puede darle la conexión de su propia tarea y el
    programador la suya persistente, sin que ninguna cruce de hilo.
    """
    if origen.tipo == "json_api":
        return FuenteJsonApi(catalogo=repositorio)
    if origen.tipo == "ckan":
        return FuenteCkan(tamano_maximo_fuente=tamano_maximo, catalogo=repositorio)
    if origen.tipo in ("archivo_csv", "archivo_excel"):
        return FuenteArchivo(tamano_maximo_fuente=tamano_maximo, catalogo=repositorio)
    if origen.tipo == "tabla_html":
        return FuenteTablaHtml(
            tamano_maximo_fuente=tamano_maximo,
            user_agent=USER_AGENT_TABLA_HTML,
            catalogo=repositorio,
        )
    raise NotImplementedError(f"Sin conector compuesto para el tipo {origen.tipo!r}")


def construir_app(ruta_bd: Path) -> FastAPI:
    """Ensambla repositorio, despachador y programador reales, y monta la app sobre ellos.

    El cierre ordenado (criterio 9 de B23) libera despachador, programador y repositorio,
    en ese orden: primero se deja de aceptar ingestas nuevas y se espera a que terminen
    las que ya estaban en marcha, luego se apaga el scheduler y por último se cierra la
    conexión principal.
    """
    ruta_bd.parent.mkdir(parents=True, exist_ok=True)
    repositorio = Repositorio(ruta_bd)
    _sembrar_configuracion(repositorio)
    tamano_maximo = int(repositorio.configuracion(CLAVE_TAMANO_MAXIMO_FUENTE))

    despachador = Despachador(
        repositorio_fabrica=lambda: Repositorio(ruta_bd),
        factoria_fuentes=lambda origen, repo: construir_fuente(
            origen, repo, tamano_maximo=tamano_maximo
        ),
    )

    scheduler = BackgroundScheduler(
        jobstores={"default": AlmacenTrabajosSQLite(ruta_bd)}, timezone=UTC
    )
    trabajos = TrabajosApscheduler(
        scheduler,
        CLAVE_DEPENDENCIAS,
        misfire_gracia=int(repositorio.configuracion(CLAVE_MISFIRE_GRACIA)),
    )
    programador = Programador(
        repositorio=repositorio,
        factoria_fuentes=lambda origen: construir_fuente(
            origen, repositorio, tamano_maximo=tamano_maximo
        ),
        trabajos=trabajos,
        clave_dependencias=CLAVE_DEPENDENCIAS,
    )

    return crear_app(
        origenes=RepositorioOrigenes(lambda: Repositorio(ruta_bd)),
        despachador=despachador,
        al_iniciar=programador.iniciar,
        al_apagar=lambda: (despachador.cerrar(), programador.cerrar(), repositorio.close()),
    )


app = construir_app(ruta_bd_por_defecto())
