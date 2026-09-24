<!--
Índice de fixtures: una carpeta por cada fuente MVP del inventario (inventario-fuentes.md).
Regla (AGENTS.proyecto.md): las pruebas nunca llaman a la red; se usan solo estas
fixtures versionadas, y regrabarlas exige permiso del PO (make grabar-fixture FUENTE=<id>).
-->

# Fixtures de fuentes MVP

| Carpeta | Fuente (inventario) | Tipo de conector |
|---|---|---|
| [worldbank/](worldbank/) | #1 World Bank Open Data — Indicators API | `json_api` |
| [hdx/](hdx/) | #2 Humanitarian Data Exchange (CKAN) | `ckan` |
| [nyc_socrata/](nyc_socrata/) | #3 NYC Open Data (SODA) | `socrata` |
| [owid_csv/](owid_csv/) | #4 Our World in Data — `owid-co2-data.csv` | `archivo_csv` |
| [owid_xlsx/](owid_xlsx/) | #4 Our World in Data — equivalente XLSX de la muestra | `archivo_excel` |
| [wikipedia_tabla/](wikipedia_tabla/) | #5 Wikipedia — PIB por país (tabla HTML) | `tabla_html` |

Empiezan como **marcador pendiente de grabar**: la captura contra la fuente real
requiere permiso del PO (`make grabar-fixture FUENTE=<carpeta>`). Hasta entonces,
una fixture puede ser **sintética**: redactada a mano con la forma documentada de
la API (así está `worldbank/` desde B09); se regraba cuando el PO lo autorice.
