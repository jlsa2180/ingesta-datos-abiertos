# Inventario de fuentes abiertas — B01

> **Fecha:** 2026-09-18 · **Estado:** aprobado · **Ámbito:** proyecto (documento opcional, migrado del portafolio v1.0)
> Las 5 candidatas MVP (⭐) fueron validadas por el PO el 2026-09-18 (tarjeta B01). Las columnas "por verificar" se confirman en B02 y F01.
> Cobertura: los 3 tipos de ingesta y sus subtipos (API JSON genérica, CKAN, Socrata, fichero CSV/Excel, tabla HTML).
> "Verificado" = respuesta real comprobada el 2026-09-18; el resto se confirma en el PoC (B02) o la Fase 1.

## Tabla de fuentes

| # | Fuente | Ámbito | Tipo de acceso | Formato | Actualización | Volumen | Verificado | MVP |
|---|---|---|---|---|---|---|---|---|
| 1 | [World Bank Open Data — Indicators API](https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json&per_page=1) | Banco Mundial, global | API JSON genérica (sin clave) | JSON | trimestral | grande (17k+ series) | ✅ | ⭐ |
| 2 | [Humanitarian Data Exchange (HDX)](https://data.humdata.org/api/3/action/package_search?q=health&rows=1) | ONU OCHA, global | API CKAN (7.5k+ datasets, recursos CSV/XLSX/SHP) | JSON/CSV/XLSX | continua | grande | ✅ | ⭐ |
| 3 | [NYC Open Data](https://data.cityofnewyork.us) | Ciudad de Nueva York | API Socrata | JSON/CSV | continua | muy grande | ✅ B02 2026-09-22 ([SODA erm2-nwe9](https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=2)) | ⭐ |
| 4 | [Our World in Data (GitHub)](https://github.com/owid) | OWID, global | Ficheros CSV publicados | CSV | continua | grande | ✅ B02 2026-09-22 ([owid-co2-data.csv](https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv)) | ⭐ |
| 5 | [Wikipedia — tablas de listas](https://en.wikipedia.org/wiki/List_of_countries_by_GDP_(nominal)) (p. ej. PIB por país) | Wikimedia, global | Tabla HTML (scraping) | HTML | esporádica | pequeña | ✅ B02 2026-09-22 (2 wikitables en la página enlazada) | ⭐ |
| 6 | [Open-Meteo](https://api.open-meteo.com/v1/forecast?latitude=52.52&longitude=13.41&current=temperature_2m) | Clima, global | API JSON genérica (sin clave) | JSON | horaria | media | ✅ | |
| 7 | [USGS Earthquakes Feed](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson) | Sismología, global | API GeoJSON (sin clave) | GeoJSON | continua | media | ✅ | |
| 8 | [data.gov (catalog.data.gov)](https://catalog.data.gov) | EE. UU. federal | API CKAN | JSON/CSV | continua | muy grande | endpoint respondió 404 en la comprobación — revisar ruta en PoC | |
| 9 | [data.gov.uk](https://data.gov.uk) | Reino Unido | API CKAN | JSON/CSV | continua | grande | por verificar | |
| 10 | [data.europa.eu](https://data.europa.eu) | Unión Europea (agregador) | API propia + SPARQL | JSON/RDF/CSV | continua | muy grande | por verificar | |
| 11 | [datos.gob.es](https://datos.gob.es) | España | API de catálogo | JSON/CSV | continua | grande | por verificar | |
| 12 | World Bank bulk downloads | Banco Mundial, global | Ficheros ZIP/CSV/XLSX | CSV/XLSX | anual | muy grande | por verificar | |
| 13 | [Eurostat bulk](https://ec.europa.eu/eurostat/web/main/data/database) | UE estadística | Ficheros TSV/SDMX | TSV | mensual | muy grande | por verificar | |
| 14 | [Frankfurter (tipos de cambio BCE)](https://frankfurter.dev) | Finanzas, global | API JSON (sin clave) | JSON | diaria | pequeña | por verificar | |
| 15 | [Wikidata SPARQL](https://query.wikidata.org) | Wikimedia, global | API SPARQL | JSON | continua | enorme | por verificar | |
| 16 | [CIA World Factbook](https://www.cia.gov/the-world-factbook/) | EE. UU., global | HTML con datos tabulares (scraping) | HTML | anual | media | por verificar | |
| 17 | [BLS — tablas de estadísticas laborales](https://beta.bls.gov/dataViewer/viewTimeseriesData) | EE. UU. | HTML + API v1 | HTML/JSON | mensual | media | por verificar | |

## Las 5 candidatas MVP (propuesta del Desarrollador)

| Candidata | Por qué |
|---|---|
| #1 World Bank API | API JSON limpia y paginada: valida el conector `json_api` completo (paginación, tipos, series temporales) |
| #2 HDX (CKAN) | CKAN verificado en vivo: valida descubrimiento de datasets/recursos del conector `ckan` |
| #3 NYC Open Data (Socrata) | Segundo subtipo de portal API (SODA): comprueba que la abstracción de portales escala más allá de CKAN |
| #4 Our World in Data (CSV) | Ficheros CSV estables en GitHub: valida el conector `archivo` con volúmenes reales |
| #5 Wikipedia (tabla HTML) | El caso de scraping más clásico y estable: valida el conector `tabla_html` de punta a punta |

**Cobertura resultante**: los 3 tipos de ingesta (2 API, 1 fichero, 1 scraping) y 3 subtipos de API (JSON genérica, CKAN, Socrata) — cumple el criterio de aceptación de B01.

## Pendientes de esta tarjeta

- [ ] PO: validar/ajustar las 5 candidatas MVP
- [ ] Completar columnas "por verificar" durante el PoC B02 y la Fase 1
- [ ] Decidir fuente #8 (data.gov): descartar, buscar ruta de API correcta o sustituir por otro portal CKAN
