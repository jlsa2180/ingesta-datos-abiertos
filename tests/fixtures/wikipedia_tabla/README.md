<!--
Fixture versionada de la fuente MVP #5 (Wikipedia, tabla HTML).
Responsabilidad: HTML para las pruebas del conector tabla_html.
Pendiente de grabar: capturar la tabla real exige permiso del PO
(make grabar-fixture FUENTE=wikipedia_tabla); hasta entonces esta
fixture es sintética y las pruebas nunca llaman a la red.
-->

# Fixture: wikipedia_tabla (`tabla_html`)

- **Fuente:** [Wikipedia — List of countries by GDP (nominal)](https://en.wikipedia.org/wiki/List_of_countries_by_GDP_(nominal)) (solo como referencia de la forma; los datos no proceden de ella)
- **Uso previsto:** scraping clásico y estable de wikitables con el conector `tabla_html`.
- **Estado:** **sintética** (redactada a mano, permitido por el README de fixtures; la validación contra la fuente real queda en el guion manual de P11). Las pruebas nunca llaman a la red.

## Contenido

- `tabla.html` — página con dos `<table class="wikitable">`: la de datos
  (`id="tabla_pib"`, tres filas con cabecera `<th>` de País / PIB (millones USD) /
  Año) y una segunda tabla (`id="tabla_notas"`) para obligar al selector CSS a
  discriminar. Celdas de la tabla de datos pensadas para los casos de prueba:
  - `Espa&#241;a` dentro de un `<span>`: entidad HTML y texto anidado;
  - `<b>Francia</b> <i>(FR)</i>`: varios hijos que se aplanan con blancos colapsados;
  - `  2023 ` con blancos en los bordes: se normaliza;
  - la celda de PIB de Alemania vacía: vale `None`.
