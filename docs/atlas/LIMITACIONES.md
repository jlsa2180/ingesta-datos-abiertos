# Limitaciones y deuda técnica

> **Fecha:** 2026-09-23 · **Estado:** vivo · **Ámbito:** código del proyecto

Lo que el código **no** hace bien hoy, con evidencia. Las correcciones propuestas no se implementan aquí: se convierten en tarjetas `B…`. Los riesgos de proyecto van en `docs/proyecto/riesgos.md`.

| ID | Limitación | Evidencia (`ruta:línea` / prueba) | Impacto | Corrección propuesta | Tarjeta | Estado |
|---|---|---|---|---|---|---|
| LIMIT-almacenamiento-bd-externa | Sin destino `bd_externa`: `abrir_destino` y `publicar_version` lanzan NotImplementedError | `src/ingesta/almacenamiento/destino.py:170`, `publicar.py:56` | medio | implementar el escritor tras la interfaz `Destino` | B27 (F03) | abierta |
| LIMIT-almacenamiento-csv-un-escritor | El destino CSV asume un único proceso escritor (sin bloqueo entre procesos) | `src/ingesta/almacenamiento/destino_csv.py` (renombrado atómico local) | bajo | coordinar escritores si se pasa a multiusuario | F06 | abierta |
