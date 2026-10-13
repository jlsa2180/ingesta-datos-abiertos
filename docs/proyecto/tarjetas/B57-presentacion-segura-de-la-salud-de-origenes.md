# B57 — Presentación segura de la salud de orígenes

ESTADO: Listo
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 55
CUBRE: CE2, NFR2, NFR7, R1, R8
PRUEBAS: P17, P10
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-13
INICIO: —
CIERRE: —
RAMA: —
BLOQUEO: —
APROBADO: —
VERSION: —

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: funcionalidad | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Presentar de forma segura y bilingüe la salud persistente calculada por B53, con acceso al historial real y evidencia e2e reproducible tras reiniciar.
- **Contexto:** depende de B53, ya Hecha. SUB-catalogo §puertos de orígenes y ejecuciones; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente», «Historial o detalle de ejecuciones» y «Texto visible nuevo o cambiado»; INTF-catalogo-origenes, INTF-catalogo-ejecuciones, API-web-rutas-origenes, API-web-rutas-ejecuciones, CONTRACT-programacion-persistente y CONTRACT-error-estructura. B53 entrega `SaludOrigen`, `calcular_salud`, `RepositorioOrigenes.salud()`, `umbral_retraso_segundos` y el prefijo contractual `ErrorEstructura:` desde evidencia persistida; esta tarjeta corrige su validación canónica, completa el puerto y sanea solo al presentar, sin alterar lo guardado. `definicion-tecnica.md` §Modelo de datos (`estado_salud`, `ultimo_error`), NFR2 y NFR7 exigen una explicación comprensible en es/en y una interfaz local utilizable. El historial de B24 ya proporciona la ruta real que debe enlazarse.
- **Ficheros:** `src/ingesta/catalogo/{origenes,ejecuciones,__init__}.py` o una ayuda de catálogo contigua para el saneado; `src/ingesta/almacenamiento/puerto_origenes.py` solo para mantener conforme la implementación del protocolo; `src/ingesta/web/{app.py,plantillas/origenes_lista.html}`; `src/ingesta/config/i18n/{es,en}.py`; `src/ingesta/composicion.py`; pruebas `tests/unit/{test_catalogo_origenes,test_i18n}.py`, `tests/integracion/{test_web,test_puerto_ejecuciones}.py` y `tests/e2e/test_historial.py`; atlas afectado, en particular `INTERFACES.md` §INTF-catalogo-origenes.
- **Criterios de aceptación:**
  1. La vista de orígenes consume el DTO de B53 e indica inicio y resultado de la última ejecución completada, último error seguro, frecuencia configurada y cadencia esperada. Presenta `nunca_ejecutado`, `ok`, `ok_con_cambios`, `error`, `pausado` y `retrasado`; una ejecución abierta no sustituye ni completa la última evidencia y la ausencia de ejecuciones nunca se muestra como éxito. Antes de presentar `detalle_error`, la capa de catálogo elimina usuario/contraseña y query/fragmento de toda URL, incluida una URL incrustada en el mensaje, sin modificar la evidencia persistida. Una prueba usa un error realista de `json_api` con `?token=secreto` y demuestra que ni `token` ni `secreto` aparecen en HTML, mientras se conserva una causa legible en español e inglés y el enlace al historial real de B24. Todos los textos visibles nuevos usan los catálogos i18n es/en; la composición inyecta las dependencias de B53 sin introducir SQL, HTTP ni estado de salud en memoria dentro de `web`.
  2. P17 cubre fallo HTTP, fallo estructural reconocido solo por `detalle_error.startswith("ErrorEstructura:")`, entrada vacía no estructural, retraso/misfire, recuperación, pausa y reinicio con reloj controlado; P10 sigue en verde.
  3. `cadencia_segundos` acepta únicamente la misma forma decimal canónica que el programador (`entero_positivo`/`_DECIMAL`): además de ausentes, no positivas y texto arbitrario, devuelve `None` para `+60`, ` 60`, `6_0` y dígitos Unicode como `٦٠`. Esos cuatro casos se añaden explícitamente al `parametrize` de `tests/unit/test_catalogo_origenes.py`, mientras `60` sigue derivando 60 segundos.
  4. `PuertoOrigenes` declara `salud()` con retorno de lista de `SaludOrigen`, que ya implementa `RepositorioOrigenes`; `docs/atlas/INTERFACES.md` §INTF-catalogo-origenes documenta la firma exacta como parte del protocolo y deja de describirla como externa a él. Una prueba estructural o de conformidad evita que la implementación y el protocolo vuelvan a divergir.
  5. En `tests/unit/test_catalogo_origenes.py`, `test_sin_cadencia_derivabla_no_hay_retraso_ni_estado_retrasado` se renombra con «derivable» y `test_paused_gana_al_retraso_y_no_deriva_retraso` usa «pausado», conforme al vocabulario del glosario; no quedan esos nombres antiguos.
- **No-objetivos:** no recalcular ni persistir la salud fuera del núcleo de B53; no guardar una columna de categoría ni modificar el detalle histórico persistido; no publicar ni enviar alertas (B54); no resolver D2/D3 ni las preguntas 1-3 y 5-6 de B14; no reprogramar automáticamente un origen fallido; no convertir la web básica en el panel avanzado de F04.
- **Cómo probar:** `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_i18n.py tests/integracion/test_web.py tests/integracion/test_puerto_ejecuciones.py tests/e2e/test_historial.py`; comprobar en P17 el reinicio y reloj controlado, el token realista de `json_api`, ambos idiomas y el enlace al historial; `make verificar test`.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente | VISTO BUENO | CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-13 · Creada por decisión del PO al aceptar el corte de B53. Permanece en Backlog y pasará a Listo cuando B53 esté Hecha.
- 2026-10-13 · DoR revisada contra B53 fusionada: dependencia satisfecha y código, pruebas e interfaces localizados. Incorporados los hallazgos 2–4 de la revisión de B53. El alcance sigue cabiendo, con margen ajustado, en una sesión de GLM 5.3 Flash de hasta 45 min: las tres correcciones son locales (`origenes.py`, protocolo/atlas y nombres/parametrize) y se ejecutan junto a la presentación ya acotada. Pasa a Listo; B54 permanece en Backlog.
