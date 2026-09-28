# English catalog of visible texts (NFR2). Any new key must also be added to `es.py`:
# `tests/unit/test_i18n.py` compares both catalogs and fails if they differ.

TEXTOS: dict[str, str] = {
    "app_titulo": "Open data ingestion",
    "nav_origenes": "Sources",
    # -- source listing
    "origenes_titulo": "Sources",
    "origenes_vacio": "No sources registered yet.",
    "origenes_columna_nombre": "Name",
    "origenes_columna_tipo": "Type",
    "origenes_columna_destino": "Destination",
    "origenes_columna_estado": "Status",
    "origenes_boton_nuevo": "Register source",
    "estado_nunca_ejecutado": "Never run",
    "estado_ok": "OK",
    "estado_ok_con_cambios": "OK (with changes)",
    "estado_error": "Error",
    "estado_pausado": "Paused",
    "destino_sqlite_interna": "Internal SQLite",
    "destino_csv": "CSV",
    # -- manual sign-up
    "alta_titulo": "Register a source",
    "alta_campo_nombre": "Name",
    "alta_campo_descripcion": "Description (optional)",
    "alta_campo_tipo": "Connector type",
    "alta_campo_url": "URL",
    "alta_campo_configuracion": "Extraction configuration (JSON)",
    "alta_ayuda_configuracion": "JSON object with the parameters of the chosen connector.",
    "alta_campo_clave": "Row key (comma-separated field names)",
    "alta_ayuda_clave": "Leave it empty to identify each row by its content (hash).",
    "alta_campo_politica_versiones": "Version policy",
    "alta_politica_solo_ultima": "Latest version only",
    "alta_politica_historico": "Version history",
    "alta_campo_destino": "Data destination",
    "alta_campo_destino_carpeta": "Local folder of the CSV destination",
    "alta_boton_guardar": "Save and launch the first ingestion",
    "alta_error_generico": "The source could not be registered",
    # -- sign-up validation: these message templates receive the {tipo}, {destino},
    #    {detalle}, {nombre} and {existente} parameters from ErrorAltaOrigen
    "alta_error_nombre_obligatorio": "The name is required.",
    "alta_error_tipo_obligatorio": "The connector type is required.",
    "alta_error_url_obligatoria": "The URL is required.",
    "alta_error_tipo_desconocido": "Unknown connector type: “{tipo}”.",
    "alta_error_configuracion_json_invalido": (
        "The extraction configuration is not valid JSON ({detalle})."
    ),
    "alta_error_configuracion_no_objeto": (
        "The extraction configuration must be a JSON object (key/value)."
    ),
    "alta_error_destino_no_soportado": "Unsupported destination type: “{destino}”.",
    "alta_error_destino_csv_sin_carpeta": "The CSV destination needs a local folder.",
    "alta_error_nombre_colisiona": (
        "The name “{nombre}” collides with the already registered source “{existente}”."
    ),
    "alta_error_nombre_no_normalizable": (
        "The name “{nombre}” cannot be used to derive its data table; try letters or digits."
    ),
    "alta_error_interno": "An unexpected error occurred while registering the source.",
    "tipo_json_api": "JSON API",
    "tipo_ckan": "CKAN portal",
    "tipo_archivo_csv": "CSV file",
    "tipo_archivo_excel": "Excel file",
    "tipo_tabla_html": "HTML table",
}
