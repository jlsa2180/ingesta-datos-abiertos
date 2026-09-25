<!--
Fixture versionada de la fuente MVP #2 (HDX, portal CKAN).
Responsabilidad: respuestas para las pruebas del conector ckan (B10) y su
descubrimiento de recursos. Estado: sintética (B10), redactada a mano con la
forma documentada de la API CKAN (sobre success/result, package_search y
package_show), sin capturar la fuente real; regrabarla contra HDX exige permiso
del PO (make grabar-fixture FUENTE=hdx). Las pruebas nunca llaman a la red:
respx sirve estos ficheros.
-->

# Fixture: hdx (`ckan`)

- **Fuente:** [HDX — API CKAN](https://data.humdata.org/api/3/action/package_search?q=health&rows=1)
- **Uso previsto:** descubrimiento de datasets y recursos (CSV/XLSX) y resolución
  por `package_show` del conector `ckan`; los recursos CSV de esta carpeta son
  la descarga que `FuenteArchivo` (B13) consume al delegar.
- **Estado:** sintética (B10), pendiente de regrabar contra la fuente real con
  permiso del PO. Las pruebas nunca llaman a la red.

| Fichero | Qué representa |
|---|---|
| `busqueda.json` | `package_search?q=salud`: 2 datasets con recursos CSV y XLSX (compatibles) y SHP y ZIP (no compatibles); `result.count` 2 |
| `dataset_poblacion.json` | `package_show?id=hdx-poblacion-salud`: recurso CSV con su URL vigente (orden de recursos distinto al de la búsqueda) |
| `dataset_poblacion_url_nueva.json` | El mismo show con la URL del recurso CSV cambiada: la identidad (id) no cambia |
| `dataset_centros.json` | `package_show?id=hdx-centros-salud`: recurso XLSX y recurso ZIP no compatible |
| `recurso_poblacion.csv` | El recurso CSV pequeño que sirve `respx` como descarga (cabecera `Country,Code,Year,Population`, 3 filas, una celda vacía) |
| `fallo.json` | Sobre CKAN con `success=false` y el mensaje de error del portal |
| `malformado.json` | Respuesta truncada, no parseable como JSON |
