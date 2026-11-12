# Catálogo de textos visibles en español (NFR2). Toda clave nueva debe añadirse también
# en `en.py`: `tests/unit/test_i18n.py` compara ambos catálogos y falla si difieren.

TEXTOS: dict[str, str] = {
    "app_titulo": "Ingesta de datos abiertos",
    "nav_origenes": "Orígenes",
    "nav_avisos": "Avisos",
    # -- listado de orígenes
    "origenes_titulo": "Orígenes",
    "origenes_vacio": "Todavía no hay orígenes registrados.",
    "origenes_columna_nombre": "Nombre",
    "origenes_columna_tipo": "Tipo",
    "origenes_columna_destino": "Destino",
    "origenes_columna_estado": "Estado",
    "origenes_columna_ultima_ejecucion": "Última ejecución",
    "origenes_columna_resultado": "Resultado",
    "origenes_columna_ultimo_error": "Último error",
    "origenes_columna_frecuencia": "Frecuencia",
    "origenes_columna_cadencia": "Cadencia esperada",
    "origenes_columna_historial": "Ejecuciones",
    "origenes_enlace_historial": "Ver ejecuciones",
    "origenes_boton_nuevo": "Registrar origen",
    "estado_nunca_ejecutado": "Nunca ejecutado",
    "estado_ok": "OK",
    "estado_ok_sin_cambios": "OK (sin cambios)",
    "estado_ok_con_cambios": "OK (con cambios)",
    "estado_error": "Error",
    "estado_pausado": "Pausado",
    "estado_retrasado": "Retrasado",
    "estado_en_curso": "En curso",
    "destino_sqlite_interna": "SQLite interna",
    "destino_csv": "CSV",
    # -- alta manual
    "alta_titulo": "Registrar un origen",
    "alta_campo_nombre": "Nombre",
    "alta_campo_descripcion": "Descripción (opcional)",
    "alta_campo_tipo": "Tipo de conector",
    "alta_campo_url": "URL",
    "alta_campo_configuracion": "Configuración de extracción (JSON)",
    "alta_ayuda_configuracion": "Objeto JSON con los parámetros propios del conector elegido.",
    "alta_campo_clave": "Clave de fila (nombres separados por comas)",
    "alta_ayuda_clave": "Déjalo vacío para identificar cada fila por su contenido (hash).",
    "alta_campo_politica_versiones": "Política de versiones",
    "alta_politica_solo_ultima": "Solo la última versión",
    "alta_politica_historico": "Histórico de versiones",
    "alta_campo_destino": "Destino de los datos",
    "alta_campo_destino_carpeta": "Carpeta local del destino CSV",
    "alta_boton_guardar": "Guardar y lanzar la primera ingesta",
    "alta_error_generico": "No se pudo registrar el origen",
    # -- validación del alta: las plantillas de estos mensajes reciben los parámetros
    #    {tipo}, {destino}, {detalle}, {nombre} y {existente} desde ErrorAltaOrigen
    "alta_error_nombre_obligatorio": "El nombre es obligatorio.",
    "alta_error_tipo_obligatorio": "El tipo de conector es obligatorio.",
    "alta_error_url_obligatoria": "La URL es obligatoria.",
    "alta_error_tipo_desconocido": "Tipo de conector desconocido: «{tipo}».",
    "alta_error_configuracion_json_invalido": (
        "La configuración de extracción no es JSON válido ({detalle})."
    ),
    "alta_error_configuracion_no_objeto": (
        "La configuración de extracción debe ser un objeto JSON (clave/valor)."
    ),
    "alta_error_destino_no_soportado": "Tipo de destino no soportado: «{destino}».",
    "alta_error_destino_csv_sin_carpeta": "El destino CSV necesita una carpeta local.",
    "alta_error_nombre_colisiona": (
        "El nombre «{nombre}» colisiona con el origen ya registrado «{existente}»."
    ),
    "alta_error_nombre_no_normalizable": (
        "El nombre «{nombre}» no sirve para derivar su tabla de datos; prueba con letras o números."
    ),
    "alta_error_interno": "Se produjo un error inesperado al registrar el origen.",
    "tipo_json_api": "API JSON",
    "tipo_ckan": "Portal CKAN",
    "tipo_archivo_csv": "Fichero CSV",
    "tipo_archivo_excel": "Fichero Excel",
    "tipo_tabla_html": "Tabla HTML",
    "tipo_manual": "Manual",
    "tipo_programada": "Programada",
    # -- historial de ejecuciones (B24)
    "ejecuciones_titulo": "Historial de ejecuciones",
    "ejecuciones_de_origen": "Ejecuciones del origen «{nombre}»",
    "ejecuciones_vacio": "Este origen todavía no tiene ejecuciones.",
    "ejecuciones_filtro_etiqueta": "Filtrar:",
    "ejecuciones_filtro_todas": "Todas",
    "ejecuciones_columna_tipo": "Tipo",
    "ejecuciones_columna_inicio": "Inicio",
    "ejecuciones_columna_fin": "Fin",
    "ejecuciones_columna_duracion": "Duración",
    "ejecuciones_columna_resultado": "Resultado",
    "ejecuciones_columna_detalle": "Detalle",
    "ejecuciones_enlace_detalle": "Detalle",
    "ejecucion_titulo": "Detalle de la ejecución",
    "ejecucion_filas_nuevas": "Filas nuevas",
    "ejecucion_filas_cambiadas": "Filas cambiadas",
    "ejecucion_filas_eliminadas": "Filas eliminadas",
    "ejecucion_detalle_error": "Detalle del error",
    "ejecucion_volver_historial": "Volver al historial",
    # -- el mensaje de este error recibe el parámetro {filtro} desde ErrorFiltroEjecucion
    "ejecuciones_error_filtro": "Filtro desconocido: «{filtro}».",
    "error_titulo": "No se pudo mostrar esta página",
    "error_no_encontrado": "Lo que buscas no existe o pertenece a otro origen.",
    "valor_no_aplica": "—",
    "unidad_milisegundos": "ms",
    "unidad_segundos": "s",
    # -- carpetas y subcarpetas (B16): árbol, formularios y confirmación de eliminación
    "carpetas_titulo": "Carpetas",
    "carpetas_raiz": "Raíz",
    "carpetas_subcarpetas": "Subcarpetas",
    "carpetas_vacias": "Sin subcarpetas.",
    "carpetas_origenes_carpeta": "Orígenes en esta carpeta",
    "carpetas_origenes_raiz": "Orígenes en la raíz",
    "carpetas_crear_campo_nombre": "Nombre de la carpeta nueva",
    "carpetas_boton_crear": "Crear carpeta",
    "carpetas_accion_abrir": "Abrir",
    "carpetas_accion_renombrar": "Renombrar",
    "carpetas_accion_mover": "Mover",
    "carpetas_accion_eliminar": "Eliminar",
    "carpetas_mover_hacia": "Mover a:",
    "carpetas_opcion_raiz": "Raíz (sin carpeta)",
    "carpetas_origenes_mover_boton": "Mover origen",
    "carpetas_confirmar_titulo": "Eliminar la carpeta «{nombre}»",
    "carpetas_confirmar_aviso": (
        "No se eliminará ningún origen: sus orígenes directos y sus subcarpetas pasarán "
        "a la carpeta padre con todo su contenido."
    ),
    "carpetas_confirmar_afectados": (
        "Orígenes directos afectados: {origenes} · Subcarpetas afectadas: {subcarpetas}"
    ),
    "carpetas_confirmar_pregunta": "¿Confirmas la eliminación y la reubicación?",
    "carpetas_confirmar_boton": "Sí, eliminar",
    "carpetas_confirmar_cancelar": "Cancelar",
    # -- los mensajes de estos errores reciben parámetros desde ErrorCarpeta
    "carpetas_error_nombre_vacio": "El nombre de la carpeta es obligatorio.",
    "carpetas_error_nombre_colisiona": (
        "Ya existe una carpeta llamada «{existente}» en ese mismo lugar: el nombre "
        "«{nombre}» coincide si se ignoran mayúsculas y espacios."
    ),
    "carpetas_error_movimiento_invalido": (
        "No se puede mover «{nombre}» dentro de sí misma ni de una de sus subcarpetas."
    ),
    "carpetas_error_confirmacion": (
        "Falta la confirmación explícita: marca la casilla para eliminar la carpeta."
    ),
    "carpetas_error_interno": "Se produjo un error inesperado al operar con las carpetas.",
    # -- sección de avisos (B61): abiertos e historial, con sus categorías cerradas.
    #    El estado de entrega no se presenta: el canal silencioso de F02 no es lectura.
    "avisos_titulo": "Avisos",
    "avisos_abiertos": "Avisos abiertos",
    "avisos_abiertos_vacio": "No hay avisos abiertos.",
    "avisos_historial": "Historial de avisos",
    "avisos_historial_vacio": "Todavía no hay avisos registrados.",
    "avisos_columna_origen": "Origen",
    "avisos_columna_categoria": "Categoría",
    "avisos_columna_detalle": "Detalle",
    "avisos_columna_ocurrencias": "Ocurrencias",
    "avisos_columna_primera": "Primera ocurrencia",
    "avisos_columna_ultima": "Última ocurrencia",
    "avisos_columna_cerrado": "Cerrado",
    "avisos_columna_evidencia": "Evidencia",
    "avisos_enlace_evidencia": "Ver ejecución",
    "categoria_fallo": "Fallo",
    "categoria_rotura_estructural": "Rotura estructural",
    "categoria_retraso": "Retraso",
}
