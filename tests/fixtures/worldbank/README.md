<!--
Fixture versionada de la fuente MVP #1 (World Bank Indicators API).
Responsabilidad: respuestas para las pruebas del conector json_api.
Estado: sintética (B09): redactada a mano con la forma documentada de la API,
sin capturar la fuente real; regrabarla contra la API exige permiso del PO
(make grabar-fixture FUENTE=worldbank). Las pruebas nunca llaman a la red.
-->

# Fixture: worldbank (`json_api`)

- **Fuente:** [World Bank Open Data — Indicators API](https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL?format=json)
- **Uso previsto:** paginación, series temporales y tipos del conector `json_api`.
- **Estado:** sintética (B09), pendiente de regrabar contra la fuente real con permiso del PO.
  Las pruebas nunca llaman a la red: `respx` sirve estos ficheros.

| Fichero | Qué representa |
|---|---|
| `pagina_1.json` | Primera página: meta + 2 registros de población (2023) con tipos variados |
| `pagina_2.json` | Segunda (y última con datos): 1 registro con `value` nulo y `decimal` como texto |
| `pagina_vacia.json` | Página sin registros: así termina el recorrido de páginas |
| `malformado.json` | Respuesta truncada, no parseable como JSON |
