# Resumen del inventario (GENERADO — no editar)

> Regenerar con `make atlas`. El CI falla si este directorio no coincide con el código.

## Ficheros por subsistema

| Subsistema | Código | Pruebas |
|---|---|---|
| almacenamiento | 19 | 0 |
| catalogo | 9 | 0 |
| config | 6 | 0 |
| fuentes | 15 | 0 |
| nucleo | 6 | 0 |
| paquete | 2 | 0 |
| pruebas | 0 | 68 |
| web | 12 | 0 |

Símbolos públicos: 227 · Dependencias internas: 2 · Relaciones prueba→código: 17

## Dependencias entre subsistemas

| Origen | Destino | Nº imports | Permitida |
|---|---|---|---|
| almacenamiento | catalogo | 1 | sí |
| catalogo | almacenamiento | 1 | sí |

## Pendientes de higiene

- Ficheros sin subsistema asignado: 0
- Ficheros de código sin comentario de responsabilidad en la 1.ª línea: 0
- Ficheros de más de 400 líneas (partir: cuestan más a personas e IAs): 2
  - `src/ingesta/catalogo/origenes.py` (430)
  - `src/ingesta/fuentes/archivo.py` (437)
