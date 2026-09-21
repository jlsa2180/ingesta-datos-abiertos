# Interfaces y APIs

> **Fecha:** AAAA-MM-DD · **Estado:** vivo · **Ámbito:** código del proyecto

Qué expone cada subsistema a los demás o al exterior. Solo se registra lo **confirmado en código** con consumidores reales. Los símbolos sueltos ya están en `generado/SIMBOLOS.tsv`; aquí van los **contratos de uso**.

- `API-…`: se **llama o consume** (función pública, endpoint HTTP, comando CLI, evento publicado, esquema de mensaje o tabla compartida).
- `INTF-…`: se **implementa** (interfaz, clase abstracta, trait o plugin).

Si este fichero supera ~250 líneas, se parte por subsistema en `interfaces/<subsistema>.md` y aquí queda solo el catálogo.

## Catálogo

| ID | Nombre | Tipo | Subsistema | Estabilidad | Ficha |
|---|---|---|---|---|---|
| API-[sub]-[nombre] |  | funcion / endpoint / comando / evento / esquema | | estable / experimental / interna | [↓](#api-sub-nombre) |

## Fichas

### API-[sub]-[nombre]

- ID: API-[sub]-[nombre]
- RUTA: src/…:línea
- ESTADO: produccion
- FIRMA: `crear_pedido(cliente_id: str, lineas: list[Linea]) -> Pedido` · o `POST /pedidos` + esquema
- PROPOSITO: una frase
- ENTRADAS / SALIDAS: tipos, unidades, formatos
- PRECONDICIONES:
- ERRORES: qué devuelve o lanza y cuándo
- EFECTOS: persistencia, red, eventos emitidos
- CONCURRENCIA: segura / no segura / desconocido
- USADO-POR: rutas o subsistemas consumidores
- PROBADO-POR: tests/…
- CONTRATOS: CONTRACT-…
- COMPATIBILIDAD: cómo se versiona; qué cambio la rompe
- NO-DEBE: usos prohibidos
- RIESGO: alto / medio / bajo
- VERIFICADO: AAAA-MM-DD

<!-- Para INTF-: añadir IMPLEMENTACIONES: …, METODOS: …, COMO-EXTENDER: pasos -->
