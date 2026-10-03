# B24 — Historial de ejecuciones consultable

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 11
CUBRE: O3, NFR7
PRUEBAS: P10
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-28
CIERRE: 2026-09-28
RAMA: feat/B24-historial-ejecuciones
BLOQUEO: —
APROBADO: PO · 2026-09-28
VERSION: v0.3.0

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: funcionalidad | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Permitir consultar desde la web cada ejecución de un origen, con su duración,
  resultado, conteos de cambios y error legible, sin acudir a los logs.
- **Contexto:** F01 · SUB-web, SUB-catalogo y SUB-almacenamiento · entidad `Ejecucion` de
  `definicion-tecnica.md` §Modelo de datos · CHANGE-MAP de web «Nueva ruta» y de almacenamiento
  «Alta/listado de orígenes» como patrón de puerto · nueva interfaz de catálogo para consultar
  ejecuciones sin exponer SQL ni tipos de `almacenamiento` a `web` ·
  API-almacenamiento-repositorio · API-web-crear-app y API-web-rutas-origenes ·
  CONTRACT-cambios-por-hash · FLOW-web-alta-origen · NFR2 y NFR7 · P10. B20 ya persiste los
  estados finales y los conteos, B23 aporta la web y B36 garantiza el ciclo de vida de la
  composición; por tanto no hay dependencia pendiente. La limitación
  `LIMIT-nucleo-avisos-sin-persistir` queda fuera: `Ejecucion` no conserva esos avisos.
- **Ficheros:** `src/ingesta/catalogo/` (puerto y DTO públicos de consulta); una adaptación en
  `src/ingesta/almacenamiento/` y la fachada `repositorio.py` solo si necesita ampliar su consulta;
  `src/ingesta/web/app.py`; nuevas plantillas bajo `src/ingesta/web/plantillas/` y enlaces mínimos
  desde `origenes_lista.html`; catálogos `src/ingesta/config/i18n/es.py` y `en.py`;
  `src/ingesta/composicion.py` si el nuevo puerto debe conectarse; pruebas de integración de
  catálogo/web y `tests/e2e/test_historial.py`; fichas afectadas de `docs/atlas/` y atlas generado.
- **Criterios de aceptación:**
  1. desde `GET /origenes` se puede navegar al historial de un origen existente; el listado muestra
     todas sus ejecuciones, incluidas las que estén en curso, en orden determinista de más reciente
     a más antigua, con tipo (`manual`/`programada`), inicio, fin o estado en curso, duración y
     resultado; un historial vacío se representa como tal y nunca mezcla ejecuciones de otro origen
  2. el listado acepta un filtro explícito por resultado final (`ok`, `ok_sin_cambios`,
     `ok_con_cambios`, `error`) y una opción para ejecuciones en curso; sin filtro muestra todas;
     un filtro desconocido recibe respuesta 400 legible y no se convierte en SQL libre
  3. cada fila enlaza a un detalle que pertenece al origen de la URL; el detalle presenta inicio,
     fin, duración, tipo, resultado, filas nuevas/cambiadas/eliminadas y `detalle_error`; los valores
     que no aplican se muestran de forma comprensible, y pedir un origen, una ejecución o una
     combinación origen/ejecución inexistente devuelve 404 sin revelar datos de otro origen
  4. `web` consume un puerto definido en `catalogo`; no importa `almacenamiento`, `sqlite3` ni tipos
     privados, y el adaptador real consulta la SQLite parametrizadamente. Los DTO públicos son
     inmutables y no permiten modificar el historial a través de esta interfaz
  5. la consulta conserva exactamente los datos auditables escritos por B20: no recalcula conteos
     ni resultados, no transforma `ok_con_cambios` en `ok`, no inventa fin o duración para una
     ejecución abierta y ordena empates de fecha con un segundo criterio estable
  6. todos los textos visibles, etiquetas, filtros, estados vacíos, errores y enlaces tienen claves
     equivalentes en español e inglés; no se muestran nombres internos sin traducir como texto de UI
  7. P10 se implementa en `tests/e2e/test_historial.py` recorriendo el flujo web con repositorio real:
     un origen con una ejecución con cambios, otra sin cambios y una en error; comprueba filtro,
     aislamiento entre dos orígenes, detalle y sus conteos/error. Las pruebas no usan red real,
     `sleep` ni escriben fuera de temporales
  8. se cubren además por integración los historiales vacío y en curso, los 400/404, el orden
     determinista y la regla de dependencias; `make verificar test secretos` queda verde y el atlas
     documenta la nueva interfaz y las rutas web
- **No-objetivos:** no alertas ni monitor de salud (F02); no paginación, búsqueda, exportación o
  borrado del historial; no edición/borrado de orígenes; no persistir los avisos devueltos por
  `publicar_version`; no barrer ni cerrar automáticamente ejecuciones huérfanas (hallazgo menor de
  B20, requiere una política separada); no cambiar el ejecutor, el scheduler ni el esquema salvo que
  una necesidad demostrada del puerto lo exija; no JavaScript ni SPA.
- **Cómo probar:** ejecutar primero las pruebas dirigidas del nuevo puerto y rutas web; después
  `pytest tests/e2e/test_historial.py`, `pytest tests/integracion/test_web.py` y finalmente
  `make verificar test secretos` (P10). Confirmar en ambos idiomas el listado vacío, filtros,
  detalle, error y 404, y que `web` mantiene sus imports permitidos.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa   Commit/rama revisada: ddb70ed · feat/B24-historial-ejecuciones
Verificación: make verificar test secretos → verde (617 aprobadas, cobertura 98 %, sin secretos;
  único aviso no bloqueante: diario 2026-09-27 abierto). pytest tests/e2e/test_historial.py y
  tests/integracion/test_web.py → verdes de forma independiente.
Criterios de la tarjeta: cumplidos 1-8. Verificado en código y con pruebas dirigidas:
  navegación desde GET /origenes al historial; listado con en-curso incluidas, orden reciente→
  antigua con desempate estable por rowid; historial vacío representado; nunca mezcla orígenes
  (test_puerto_ejecuciones + test_historial); filtro cerrado con 400 legible y sin SQL libre
  (probado con cadenas hostiles, incluida inyección SQL, en
  test_un_filtro_fuera_del_conjunto_cerrado_no_llega_a_sql); 404 uniforme para origen,
  ejecución o combinación inexistente sin revelar datos ajenos; detalle conserva exactamente lo
  escrito por B20 (conteos, resultado, detalle_error) sin recalcular ni inventar fin/duración en
  ejecución abierta; web solo importa catalogo/nucleo/config (test_ningun_modulo_de_web_...);
  consulta SQLite parametrizada (repositorio.py `ejecuciones_de`); DTO `EjecucionConsulta`
  congelado (FrozenInstanceError probado); textos es/en completos (test_i18n con paridad de
  claves); crear_app actualizado en composicion.py y en todos los tests consumidores, sin
  regresiones.
Checklist de lineamientos: ✓ 1-8.
Hallazgos: Ninguno bloqueante. Nota para BXX (no bloquea B24): docs/atlas/INTERFACES.md alcanza
  336 líneas, por encima del umbral de ~250 que marca su propio encabezado; el Desarrollador ya
  lo señaló y propone partirlo por subsistema en una tarjeta de atlas propia — deuda de
  mantenimiento independiente de esta entrega.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: historial de ejecuciones consultable desde la web: `GET
  /origenes/{id}/ejecuciones` lista todas las ejecuciones del origen (en curso incluidas),
  de la más reciente a la más antigua, con tipo, inicio, fin, duración y resultado, con
  filtro cerrado por resultado (`ok`, `ok_sin_cambios`, `ok_con_cambios`, `error`) y por
  en curso; `GET /origenes/{id}/ejecuciones/{ejecucion_id}` muestra el detalle con inicio,
  fin, duración, tipo, resultado, filas nuevas/cambiadas/eliminadas y el error tal como lo
  escribió la ejecución. El listado de orígenes enlaza al historial; todo en español e
  inglés.
- Impacto en comportamiento: filtro desconocido responde 400 legible; origen, ejecución o
  combinación origen/ejecución inexistente responde 404 sin revelar ejecuciones de otro
  origen; la consulta es de solo lectura (DTO inmutables vía el nuevo puerto
  `PuertoEjecuciones` de `catalogo`, implementado por `RepositorioEjecuciones` de
  `almacenamiento` con consulta SQLite parametrizada). `crear_app` exige ahora el
  parámetro `ejecuciones` (actualizados todos los llamadores). P10 implementado en
  `tests/e2e/test_historial.py` con repositorio real.
- Atlas actualizado: generado · subsistemas/catalogo.md, subsistemas/almacenamiento.md,
  subsistemas/web.md · INTERFACES API-web-rutas-ejecuciones, INTF-catalogo-ejecuciones,
  API-web-crear-app, API-almacenamiento-repositorio, API-web-rutas-origenes · ninguno
  (CONTRATOS sin cambios: la consulta no añade invariantes de persistencia)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-28 · Coordinador · brief completado tras B23/B36; dependencias satisfechas y tarjeta en
  Listo como siguiente prioridad de F01. Se mantiene fuera la recuperación de ejecuciones huérfanas
  anotada en B20, porque exige decidir una política distinta de la consulta P10.
- 2026-09-28 · Desarrollador (GLM 5.3 Flash) · puerto, adaptador, rutas web y P10 completados;
  `make verificar test secretos` en verde. Nota para el Coordinador: `docs/atlas/INTERFACES.md`
  superaba ya las ~250 líneas antes de B24 (293); ahora 358. Propongo partirlo por subsistema
  (`interfaces/<subsistema>.md`) en una tarjeta de atlas propia, como prevé su encabezado.
