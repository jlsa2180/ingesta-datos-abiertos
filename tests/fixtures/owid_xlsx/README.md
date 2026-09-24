<!--
Fixture XLSX mínima del conector archivo (B13): cubre la selección de hoja (la primera
hoja «Notas» es un señuelo y los datos están en «Datos») y la cabecera desplazada
(fila_cabecera=1: la fila 1 de «Datos» es un título).
-->

# Fixture: owid_xlsx (`archivo_excel`, XLSX)

- **Fuente:** equivalente Excel de la muestra de [Our World in Data — owid-co2-data.csv](https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv)
  (la versión CSV está en [../owid_csv/muestra.csv](../owid_csv/muestra.csv); ambos deben
  producir los mismos registros).
- **Estado:** sintética, generada con openpyxl y versionada (las pruebas nunca llaman a la red).
- **Contenido:** hoja «Notas» (señuelo) y hoja «Datos» con un título en la fila 1, la cabecera
  en la fila 2 (`fila_cabecera=1`) y las mismas 4 filas × 6 columnas que el CSV. Las celdas
  van como texto —sin coercionar tipos— y las vacías en blanco (= nulo), para que CSV y XLSX
  sean intercambiables.
- **Regeneración:** con `uv run python`, un `Workbook` con `create_sheet("Datos")`,
  `datos.append(...)` por fila y `wb.save("tests/fixtures/owid_xlsx/muestra.xlsx")`
  (celdas de texto; la celda nula es `None`). Cualquier cambio se versiona en el commit.
