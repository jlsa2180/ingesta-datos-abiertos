<!--
Fixture versionada de la fuente MVP #4 (Our World in Data, fichero CSV publicado).
Responsabilidad: muestra sintética del CSV para las pruebas del conector archivo.
Estado: sintética (redactada a mano con la forma del fichero real: las celdas de un
CSV son texto y las celdas vacías son nulos). Capturar la real exige permiso del PO
(make grabar-fixture FUENTE=owid_csv).
-->

# Fixture: owid_csv (`archivo_csv`, CSV)

- **Fuente:** [Our World in Data — owid-co2-data.csv](https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv)
- **Uso previsto:** volúmenes reales del conector `archivo`; aquí solo una muestra recortada y versionada.
- **Estado:** sintética, redactada a mano (las pruebas nunca llaman a la red). El equivalente
  XLSX de este contenido está en [../owid_xlsx/muestra.xlsx](../owid_xlsx/muestra.xlsx): ambos
  deben producir los mismos registros.
- **Contenido:** 4 filas (España, Francia, Alemania, Europa) × 6 columnas; `Alemania` lleva
  `co2_per_capita` vacío y `Europa` lleva `iso_code` y `co2` vacíos, para los nulos.
