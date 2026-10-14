# B57 — Presentación segura de la salud de orígenes

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 55
CUBRE: CE2, NFR2, NFR7, R1, R8
PRUEBAS: P17, P10
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-13
INICIO: 2026-10-13
CIERRE: 2026-10-14
RAMA: feat/B57-presentacion-salud
BLOQUEO: —
APROBADO: PO · 2026-10-14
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

```text
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa (seguridad: saneado NFR5/NFR2/NFR7/R1/R8)
Commit/rama revisada: d43bd7d · feat/B57-presentacion-salud (git diff main...HEAD)
Verificación: make verificar test → verde (1072 passed, cobertura 98 %, Seguimiento 0 errores /
  5 avisos ajenos, ATLAS OK con el aviso conocido de archivo.py 437 líneas, nota 4 de B56).
  Reproducido además con una sonda pytest desechable (fuera del repo) sobre
  detalle_error_seguro y cadencia_segundos.
Criterios de la tarjeta:
  1. falta: el saneado no elimina la query de toda URL (hallazgo 1). Resto cumplido: la vista
     consume SaludOrigen, seis estados es/en, una abierta no sustituye la completada, «Nunca
     ejecutado» sin inicio ni resultado, evidencia persistida intacta (probado), enlace al
     historial real de B24, textos nuevos solo en es.py/en.py, web solo importa catalogo/config.
  2. cumplido: P17 e2e con reloj controlado y reinicio (app nueva sobre la misma SQLite): fallo
     HTTP con token, estructural por prefijo, entrada vacía no estructural, retraso, recuperación,
     pausa; P10 en verde. Sin red ni sleep en el diff.
  3. cumplido: _DECIMAL=[0-9]+ con fullmatch; «+60», « 60», «6_0», «٦٠» → None en el parametrize
     (y en otro parametrize propio); «60» → 60. Sonda: «60\n», «1e3», «-1», «0» → None.
  4. cumplido: PuertoOrigenes.salud() -> list[SaludOrigen]; INTERFACES §INTF-catalogo-origenes
     la documenta como parte del protocolo; prueba de superficie dir() + isinstance real.
  5. cumplido: «derivabla» y «test_paused» ya no aparecen (rg en tests/src/atlas).
Checklist de lineamientos: ✓ 1-8 salvo seguridad (hallazgo 1). Plantilla con autoescape de
  Starlette (select_autoescape → .html), sin |safe: el detalle no abre XSS.
Hallazgos:
  1. (BLOQUEANTE) El saneado deja escapar la query cuando la URL contiene un carácter que
     _URL_EN_TEXTO usa como fin (' " < >) o un espacio dentro de la query. La comilla simple
     es legal en una query (sub-delim RFC 3986) y httpx no la codifica, así que el mensaje
     real de json_api («…para {respuesta.request.url}») puede traerla: p. ej. una API con
     filtro OData. Reproducido:
       "https://h.es/a?x='y'&token=secreto"  → "https://h.es/a'y'&token=secreto"
       "https://h.es/a?q=a b&token=secreto"  → "https://h.es/a b&token=secreto"
       "https://h.es/a?token=<x>…"           → "https://h.es/a<x>…"
     Incumple «elimina … query/fragmento de toda URL» (criterio 1). Propuesta: al detectar
     ? o # en la URL encontrada, descartar hasta el siguiente blanco ASCII sin parar en las
     comillas (o sea, sanear por la regla «desde ? o # hasta el fin del token»). Añadir esos
     casos al unitario.
  2. (menor) El alcance de «toda URL» queda en http(s) con esquema: no se sanean «ftp://u:p@…»,
     «//h.es/a?token=…», «datos.ejemplo.es/api?token=…» ni un «token=secreto» fuera de URL.
     Hoy los conectores solo piden http(s) con config.url completa, así que no es explotable
     con los mensajes actuales; conviene declarar el alcance en el docstring y en
     INTF-catalogo-origenes, o ampliarlo si se considera barato.
  3. (menor · decisión del PO / nota para B54) La página de detalle de B24
     (ejecucion_detalle.html) sigue mostrando detalle_error tal cual: el token que el listado
     oculta queda a un clic, por el propio enlace al historial. Está documentado como regla de
     B24 en web.md y la tarjeta solo exige el listado, pero B54 dice enlazar «la evidencia
     saneada de B57»: decidir si el detalle debe sanearse también (tarjeta propia o B54).
  4. (menor) Puntuación pegada a una URL con query se pierde: «(https://h.es/a?token=s).» →
     «(https://h.es/a»; «…?token=s, otra» → «…/a otra». Seguro pero menos legible.
  5. (menor) URLs límite: IPv6 pierde corchetes («https://[::1]:8080» → «https://::1:8080»);
     una contraseña con «/» sin codificar (URL ya inválida) deja ver parte de ella
     («https://user:pa/ss@h.es/a» → «https://user/ss@h.es/a»).
  6. (menor) app.py listar_origenes: salud_por_origen[origen.id] lanza KeyError (500) si un
     alta se confirma entre listar() y salud() (dos lecturas separadas). Usar .get y una fila
     sin salud, o una sola lectura.
  7. (menor · pruebas) «la ausencia de ejecuciones nunca se muestra como éxito» se comprueba
     con count("<td>—</td>") >= 2 en todo el HTML, sin atarlo a la fila «Nunca»; y ningún test
     comprueba que el detalle con «<table>» llegue escapado (&lt;table&gt;) al listado.
Veredicto: CAMBIOS (por el hallazgo 1; los menores 2, 4-7 se pueden resolver en la misma
  ronda; el 3 lo decide el PO)
```

```text
Ronda 2 · Revisor: Validador · Claude Opus 5.5   Modo: completa (seguridad)
Commit/rama revisada: 622b3fb sobre ea87217 · feat/B57-presentacion-salud (git show 622b3fb),
  contra los hallazgos 1, 2, 3, 6 y 7 de la ronda 1 (4 y 5 quedan como notas, decisión del PO).
Verificación: make verificar test → verde (1081 passed, cobertura 98 %, Seguimiento 0 errores /
  5 avisos ajenos, ATLAS OK con el aviso conocido de archivo.py). Sonda desechable fuera del
  repo (27 mensajes + rendimiento + codificación real de httpx.Request).
Criterios de la tarjeta:
  1. falta: el saneado sigue dejando la query entera a la vista si la RUTA (antes del «?»)
     lleva una comilla, un ángulo o una comilla doble (hallazgo 8). Resto sin regresión: la
     vista consume SaludOrigen, seis estados es/en, «Nunca» sin éxito, enlace al historial,
     evidencia persistida intacta, web solo importa catalogo/config/nucleo.
  2-5. cumplidos, sin regresión (P17 y P10 en verde dentro de las 1081).
Comprobación de los hallazgos de la ronda 1:
  1. resuelto para lo reproducido: comilla simple, espacio y <x> en la query, varias URLs,
     esquema en mayúsculas, puerto, URL tras la query y query partida → sin token ni secreto.
     Casos nuevos también limpios: «?token=secreto seguido de otra frase» (la frase se
     conserva), «#f?token=…», query con \n o \t, NBSP, URL pegada a otra URL, mensaje de
     httpx.raise_for_status («for url '…?token=…'\nFor more information…») y mensajes de
     ~10 000 palabras. Rendimiento lineal: 1 MB en ≤0,1 s; el peor caso («http://'» × 10⁶,
     8 MB) 0,9 s, sin retroceso catastrófico.
     Sobre-saneado de _CONTINUACION_DE_QUERY: se come las palabras con «=» o «&» que sigan
     a la query («…?x=1 estado=500 tras 3 intentos» → «… tras 3 intentos»; «&& reintento=3»
     desaparece; «(HTTP 500)» y la prosa normal se conservan). Aceptable: pierde a lo sumo
     un dato contiguo con forma de parámetro, nunca vuelve ilegible la causa y se equivoca
     del lado seguro. Una «HTTPS://…?u=2» en mayúsculas tras la query se la come entera
     (el lookahead no es IGNORECASE): seguro, solo pierde esa URL.
  2. resuelto: alcance («toda URL http(s) CON ESQUEMA», fuera ftp://, //h, sin esquema y
     parámetro suelto) en el docstring y en INTF-catalogo-origenes.
  3. resuelto: ejecucion_detalle.html renderiza `detalle_error` saneado por
     catalogo.detalle_error_seguro desde app.py (web sigue importando solo catalogo);
     web.md (dos reglas) e INTERFACES API-web-rutas-ejecuciones actualizados;
     test_el_detalle_de_ejecucion_tambien_presenta_el_error_saneado demuestra que ni token,
     ni secreto, ni credenciales salen en el HTML del detalle y que lo persistido (detalle()
     y salud()) queda intacto.
  6. resuelto: salud_por_origen.get(...) y fila sin evidencia con el estado del resumen;
     test_un_origen_sin_fila_de_salud_se_presenta_sin_evidencia_y_sin_500 (puerto cuyo
     salud() omite al recién dado de alta) responde 200 sin éxito inventado.
  7. resuelto: la aserción de «Nunca» va atada a su fila (es/en, cinco «—», sin «OK») y
     test_el_detalle_error_con_html_llega_escapado_al_listado comprueba «&lt;table&gt;».
Checklist de lineamientos: ✓ 1-8 salvo seguridad (hallazgo 8). Atlas cuadra (RUTA de
  INTF/API movidas a las líneas nuevas, generado regenerado, ATLAS OK).
Hallazgos:
  8. (BLOQUEANTE) La primera alternativa de _URL_EN_TEXTO exige `[^\s<>"']*` ANTES del
     «?»/«#»: si la ruta trae ' " < >, esa alternativa falla, la segunda corta la URL en
     ese carácter y TODA la query queda intacta. Es la misma clase de fallo que el
     hallazgo 1, trasladada de la query a la ruta. Reproducido:
       «…500 para https://h.es/odata/Productos('abc')?$filter=x&token=secreto»
         → sin cambios (token y secreto visibles)
       «https://h.es/a'b?token=secreto» · «https://h.es/a"b?token=secreto» ·
       «https://h.es/a<b>?token=secreto» → sin cambios
     Es realista con el propio caso del criterio 1: httpx.Request NO codifica la comilla
     simple en la ruta («…/Productos('abc')?…&token=secreto» sale tal cual en
     respuesta.request.url, json_api.py:173), y la clave entre comillas en la ruta es la
     sintaxis estándar de OData. Además archivo.py, tabla_html.py y json_api.py:168-170
     interpolan `config.url` CRUDA, sin pasar por httpx, así que «"» y «<>» también llegan.
     Mismo origen, credenciales: «https://us:pa'ss@h.es/a» → «https://us'ss@h.es/a» (parte
     de la contraseña visible; httpx conserva la comilla en userinfo).
     Propuesta: tomar como URL todo hasta el siguiente blanco (`https?://\S+`) y, solo si
     no hay «?»/«#»/«@», devolver al texto la puntuación final (' " ) . , ; : >); o bien
     permitir ' " < > antes del «?» en la primera alternativa y quitar userinfo hasta el
     último «@» de la autoridad. Añadir al parametrize los cinco casos de arriba.
  9. (menor) Un valor de query con un blanco sin codificar y cuya segunda parte no tiene
     «=» ni «&» deja ver esa parte: «?token=sec reto fin» → «https://h.es/a reto fin».
     Solo con `config.url` cruda (httpx codifica el blanco); documentar el límite en el
     docstring basta.
  10. (menor · doc) El comentario y el docstring hablan de «blanco ASCII», pero `\s`/`\S`
     son Unicode (NBSP corta igual); ajustar la redacción.
  Notas 4 y 5 de la ronda 1: siguen como estaban, por decisión del PO.
Veredicto: CAMBIOS (por el hallazgo 8; 9 y 10 pueden ir en la misma ronda)
```

```text
Ronda 3 · Revisor: Validador · Claude Opus 5.5   Modo: completa (seguridad)
Commit/rama revisada: 6b0621d sobre 398302c · feat/B57-presentacion-salud (git show 6b0621d),
  contra los hallazgos 8, 9 y 10 de la ronda 2 (4 y 5 de la ronda 1 siguen como notas del PO).
Verificación: make verificar test → verde (1088 passed, cobertura 98 %, Seguimiento 0 errores /
  5 avisos ajenos, ATLAS OK con el aviso conocido de archivo.py). Sonda desechable fuera del
  repo (58 mensajes + 7 de rendimiento) y comparación lado a lado con el saneador de 398302c.
Criterios de la tarjeta:
  1. falta: el saneado ya no deja escapar la query, pero el fallback nuevo deja a la vista la
     contraseña entera en URLs cuyo userinfo trae / ? # o un «＠» de ancho completo
     (hallazgo 11). Resto sin regresión: vista con SaludOrigen, seis estados es/en, «Nunca»
     sin éxito, enlace al historial, evidencia persistida intacta; app.py y la página de
     detalle no cambian en este commit y siguen pasando por catalogo.detalle_error_seguro.
  2-5. cumplidos, sin regresión (P17 y P10 en verde dentro de las 1088).
Comprobación de los hallazgos de la ronda 2:
  8. resuelto en lo que se refiere a la QUERY. Los cinco casos reproducidos salen limpios
     (OData «Productos('abc')?$filter=x&token=secreto» → «…/Productos('abc')»; a'b, a"b,
     a<b> → ruta conservada sin query; «us:pa'ss@h.es» → «https://h.es/a»). También limpios:
     «#f?token=», «?#token=», «h.es?token=», «https://?token=», «??token=», «@» en la ruta
     («/users/@juan/x?token=…» conserva la ruta) y en la query («?mail=a@b.es&token=…»),
     varios «@» («a:b@c:d@h.es»), IPv6 con puerto (sigue perdiendo corchetes, nota 5),
     «[::1» sin cerrar, puerto 99999, esquema y host en mayúsculas, URL pegada a otra URL,
     «…?token=secreto,https://b.es/…», puntuación final con y sin query («(https://h.es/a).»
     intacta; con query se pierde «).», nota 4), \n, \t, NBSP, ZWSP, mensaje de
     raise_for_status de httpx (la URL de MDN queda íntegra) y repr «'…?token=…'».
     Prosa legítima legible («…/v1/datos: el servidor tardó.», «ErrorEstructura: …»,
     «a=b & c» sin URL, sin cambios). Rendimiento lineal, sin retroceso: 8 MB de
     «http://'» en 0,02 s; 1 MB de «@», «:», «[», «?» o 50 000 URLs ≤ 0,06 s.
     La propiedad de hypothesis: la estrategia (todo imprimible no blanco) sí incluye
     ' " < > ( ) [ ] { } % ? # @ / e impostores en ruta y userinfo, y la propiedad no es
     tautológica (secreto de la query ausente y prefijo intacto). Pero es INCOMPLETA: genera
     userinfo y no afirma nada sobre él, así que no podía ver el hallazgo 11.
  9. resuelto: límite documentado en el docstring y fijado con
     test_limite_documentado_query_con_blanco_sin_codificar_sin_forma_de_parametro
     (reproducido: «?token=sec reto fin» → «https://h.es/a reto fin»). En la práctica
     _url_de rechaza cualquier isspace() en la URL de configuración, así que no es alcanzable
     hoy por json_api.
  10. resuelto en código, INTERFACES y web.md; queda «blanco ASCII» en la entrada de
     §Cambios de esta tarjeta, que irá al CHANGELOG (hallazgo 12).
Checklist de lineamientos: ✓ 1-8 salvo seguridad (hallazgo 11) y atlas (hallazgo 13).
Hallazgos:
  11. (BLOQUEANTE · regresión de este commit) La rama `except ValueError` de
     _url_presentable devuelve la autoridad CRUDA cuando no hay «@» ASCII en ella, y
     urlsplit lanza ValueError precisamente cuando la contraseña ocupa el lugar del puerto.
     Reproducido, 398302c → 6b0621d:
       «https://usuario:secreto/1@h.es/a» → «https://usuario/1@h.es/a» → SIN CAMBIOS
       «https://usuario:secreto#1@h.es/a» → «https://usuario» → «https://usuario:secreto/»
       «https://usuario:secreto?1@h.es/a» → «https://usuario» → «https://usuario:secreto/»
       «https://u:secreto＠h.es/a» (U+FF20) → 500 por ValueError → SIN CAMBIOS
     El último desmiente la afirmación del docstring y de la nota de la tarjeta («fallback
     … impostores Unicode de '/' o '@': el recorte seguro no depende de poder parsear»):
     el fallback busca «@» ASCII, y urlsplit falló justo porque NFKC(«＠») == «@».
     Contexto: es la familia de la nota 5 (URL inválida por / ? # sin codificar en la
     contraseña), que el PO dejó como nota cuando la fuga era parcial; este commit la
     convierte en fuga TOTAL y la extiende a ? y #. _url_de acepta estas URLs (netloc no
     vacío, sin query). Con contraseña numérica también llega por un mensaje real
     («fallo de red pidiendo https://usuario:1234#x@h.es/a: …» → «https://usuario:1234»,
     igual que en la ronda 2: httpx la toma por puerto y conecta).
     Propuesta: (a) en el fallback no emitir nunca la autoridad cruda: tras quitar hasta el
     último «@» — buscado sobre unicodedata.normalize("NFKC", …) —, quedarse solo con lo
     anterior al primer «:» (lo que hacía hostname en la ronda 2), o presentar solo el
     esquema; (b) decisión del PO para cerrar la nota 5: si la autoridad lleva «:» y hay
     «@» antes del primer ?/#, tratar como userinfo todo hasta ese último «@» (coste: una
     URL con puerto y «@» en la ruta pierde el host, del lado seguro); (c) ampliar la
     propiedad: secreto también en el userinfo (contraseña con / ? # ＠ forzados vía
     st.sampled_from además de st.characters) y afirmar que no sobrevive; añadir los
     cuatro casos de arriba al parametrize.
  12. (menor · doc) §Cambios de la tarjeta (va al CHANGELOG) sigue diciendo «hasta el
     siguiente blanco ASCII — comillas, ángulos y signos incluidos…»: alinearla con la
     regla de la ronda 3 (URL hasta el siguiente blanco Unicode, userinfo hasta el último @).
  13. (menor · atlas) INTERFACES §INTF-catalogo-origenes conserva RUTA origenes.py:154,
     pero el commit añadió 7 líneas encima y `class PuertoOrigenes` está ahora en la 161
     (en 398302c sí estaba en la 154); atlas --check no lo detecta.
  Notas 4 y 5 de la ronda 1: siguen como notas salvo lo que el hallazgo 11 agrava.
Veredicto: CAMBIOS (por el hallazgo 11; 12 y 13 pueden ir en la misma ronda; 11(b) lo
  decide el PO)
```

```text
Ronda 4 · Revisor: Validador · Claude Opus 5.5   Modo: completa (seguridad), acotada por el PO
Commit/rama revisada: ce7974a sobre 3bf2a4b · feat/B57-presentacion-salud (git show ce7974a),
  contra los hallazgos 11 (a y c), 12 y 13 de la ronda 3. 11(b) no se exige: queda como nota
  del PO junto a las notas 4 y 5 de la ronda 1.
Verificación: make verificar test → verde (1092 passed, cobertura 98 %, origenes.py 100 %,
  Seguimiento 0 errores / 5 avisos ajenos, gitleaks sin fugas, ATLAS OK con dos avisos de
  tamaño: archivo.py 437 y, nuevo, origenes.py 404). Sonda desechable fuera del repo (53
  mensajes, 8 de rendimiento y una propiedad propia de 20 000 ejemplos, ver 11c).
Criterios de la tarjeta:
  1. cumplido: ninguna URL del alcance deja ver la contraseña por la rama del fallback ni
     lanza excepción (11a); query/fragmento siguen sin sobrevivir. El resto, sin regresión:
     el commit solo toca origenes.py (import y rama except de _url_presentable), el
     unitario, INTERFACES, la tarjeta y el atlas generado; app.py, plantillas, i18n y las
     pruebas de integración/e2e no cambian, y el listado y la página de detalle de B24
     siguen pasando por catalogo.detalle_error_seguro (sus pruebas de saneado en verde).
  2-5. cumplidos, sin regresión (P17 y P10 en verde dentro de las 1092).
Comprobación de los hallazgos de la ronda 3:
  11(a). resuelto. Los cuatro casos, sin secreto y sin excepción:
       «https://usuario:secreto/1@h.es/a» → «https://usuario/1@h.es/a» (el «/1» visible es
         la clase 11(b) pospuesta: el camino según el RFC)
       «https://usuario:secreto#1@h.es/a» y «…secreto?1@h.es/a» → «https://usuario/»
       «https://u:secreto＠h.es/a» (U+FF20) → «https://h.es/a»
     Ataque al fallback, todos sin «secreto» y sin excepción: varios @ y ＠ mezclados
     («u:se＠cr@eto＠h.es», «a@b:secreto＠c＠h.es», «u:secreto@x＠h.es»); userinfo con «:» y
     «/» («u:se:creto/x@h.es» → «https://u/x@h.es/a»); ancho completo de ? # : / en el
     userinfo (？ ＃ ： ／, con y sin @ ASCII; «u：secreto/x» → «https://u/x»); mayúsculas
     («HTTPS://USUARIO:SECRETO#1@H.ES/a» → «https://USUARIO/», «ＳＥＣＲＥＴＯ» de ancho
     completo); corchetes sueltos («se[creto», «se]creto» → host); IPv6 («[::1]:secreto/x@h.es»
     → «https://[/x@h.es», feo pero seguro; con puerto real sigue perdiendo corchetes,
     nota 5); autoridad vacía («https://», «https://@», «https://:secreto@»,
     «https://usuario:secreto@/a», «https://:secreto», «https://#secreto», «https://?secreto»)
     → nunca muestra el secreto; prosa alrededor («pidiendo https://usuario:secreto#x@h.es/a:
     ConnectError» → «…https://usuario/ ConnectError»; «(https://u:secreto＠h.es/a).» conserva
     «).»). La autoridad cruda ya no se emite en ningún caso: la rama except solo devuelve
     lo que queda tras el último @ de la forma NFKC y antes del primer «:». Rendimiento
     lineal: 1 MB de «＠», de «:» o de «u:s» repetidos ≤ 0,02 s.
     Puerto numérico real frente a contraseña numérica: «h.es:8443/a?token=x» conserva el
     puerto (bien); «usuario:1234#x@h.es» y «usuario:1234?x@h.es» → «https://usuario:1234»,
     como en la ronda 3. No es el fallback (urlsplit sí parsea: host «usuario», puerto
     1234) y no se distingue de un puerto real sin la heurística de 11(b): httpx conecta a
     usuario:1234. Queda en la clase pospuesta (nota 15).
  11(c). resuelto, con una limitación menor (hallazgo 16). La propiedad es correcta y no
     tautológica: con credenciales (mitad de los casos) la contraseña está en el mensaje y
     se afirma que no sale, junto con el secreto de la query y el prefijo; los cuatro
     forzados (/ ? # ＠) entran por st.sampled_from. Excluir «/» de la parte aleatoria es
     ACEPTABLE: es exactamente 11(b), lo que sigue a un «/» sin codificar es camino según el
     RFC, y el caso forzado «secreto/1» sí se comprueba entero.
  12. resuelto: §Cambios dice «del esquema al siguiente blanco Unicode», «userinfo hasta el
     último @» y «nunca la cruda» (ronda 4); ya no queda «blanco ASCII» fuera de la nota
     histórica de la ronda 2.
  13. resuelto para INTERFACES: RUTA origenes.py:162 = `class PuertoOrigenes` (verificado);
     FIRMA ampliada con el fallback; generado regenerado y ATLAS OK. Pero la nota de la
     tarjeta afirma que era «la única ruta del atlas que apuntaba al fichero», y no lo es
     (hallazgo 14).
Checklist de lineamientos: ✓ 1-8 salvo atlas (hallazgo 14, menor). Sin dependencias nuevas
  (unicodedata es de la biblioteca estándar); sin red, sin sleep; reglas de arquitectura
  intactas (el cambio vive en catalogo).
Hallazgos:
  14. (menor · atlas) CONTRATOS.md §CONTRACT-error-estructura conserva las líneas de main:
     RUTA «origenes.py:32» y en SE-HACE-CUMPLIR-EN «origenes.py:157/:32» y «:211»; en la
     rama están en 35 (PREFIJO_ERROR_ESTRUCTURA), 220 (es_error_estructural) y 349
     (calcular_salud). Viene de la ronda 1 (se me pasó en las tres anteriores) y atlas
     --check no lo detecta, pero desmiente la afirmación de la nota de la ronda 4 («única
     ruta del atlas que apuntaba al fichero»). No lo trato como BLOQUEANTE porque no es
     una afirmación de prueba ni de seguridad, sino de documentación; conviene corregir
     esas tres cifras antes de fusionar (decisión del PO si en esta rama o en la siguiente).
  15. (nota del PO · amplía 11(b) y la nota 5) Fuera del fallback queda una fuga PARCIAL de
     la misma familia «delimitador sin codificar dentro del userinfo»: si la contraseña lleva
     un «@» sin codificar seguido de «?», «#» o «/», urlsplit toma por host lo que va entre
     ese @ y el delimitador. Reproducido: «https://u:se@ZQX?1@h.es/a» → «https://zqx»;
     «…se@ZQX/1@h.es/a» → «https://zqx/1@h.es/a»; «…se＠ZQX?1@h.es/a» → «https://ZQX/». Con
     contraseña numérica y «#»/«?», el puerto (arriba). No es regresión (la rama try no
     cambia desde la ronda 3) y la URL es inválida (RFC 3986 exige codificar @ / ? # en el
     userinfo); según el RFC eso ES el host al que httpx conectaría. Cerrar la familia
     exige la heurística de 11(b), ampliada a «último @ del token aunque haya ? # / antes»,
     con su coste (una query o ruta con «@» perdería el host, del lado seguro). La sonda
     sin @ en el userinfo (20 000 ejemplos: marcador ANTES de ? # : ＠ ？ ＃ ： ／ ⁄ [ ] %
     ' " < >, mayúsculas, con y sin query) no encuentra ninguna otra fuga.
  16. (menor · pruebas) La propiedad afirma `contrasena not in presentado` sobre la
     contraseña ENTERA, así que no ve fugas parciales: la clase de la nota 15 la genera
     (la parte aleatoria admite «@», «?» y «#») y pasa en verde. Si el PO cierra 11(b),
     usar un marcador fijo dentro de la contraseña (p. ej. «MARCA» antes del delimitador)
     y afirmar que el marcador no sale.
  Tamaño: origenes.py llega a 404 líneas (> 400). No bloquea; recomiendo una tarjeta
  técnica pequeña que saque el saneado (detalle_error_seguro, _url_presentable,
  _URL_EN_TEXTO, _CONTINUACION_DE_QUERY, _PUNTUACION_FINAL, ~110 líneas) a un módulo
  contiguo de catalogo (p. ej. catalogo/_saneado.py, reexportado igual) y que, si el PO
  decide cerrar 11(b)/15, lo haga allí con la propiedad del hallazgo 16. Notas 4 y 5 de la
  ronda 1 y 11(b): siguen como notas del PO.
Veredicto: VISTO BUENO (11a, 11c, 12 y 13 resueltos y reproducidos; 14 y 16 menores; 15 es
  nota para la decisión del PO sobre 11(b). Sin regresión en los criterios 1-5 ni en el
  saneado de la página de detalle. El Validador no aprueba: la decisión es del PO.)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: la vista de orígenes (`GET /origenes`) presenta la salud persistida de B53:
  estado con los seis de `ESTADOS_SALUD` (`retrasado` incluido), inicio y resultado de
  la última ejecución completada — una abierta no sustituye la evidencia y la ausencia
  de ejecuciones nunca se muestra como éxito —, último error, frecuencia configurada,
  cadencia esperada y el enlace al historial real de B24; columnas y `estado_retrasado`
  en los catálogos i18n es/en (`Overdue` en inglés), sin texto en duro (NFR2).
- Añadido: `catalogo.detalle_error_seguro` (criterio 1): saneado de presentación de
  toda URL http(s) con esquema incrustada en `detalle_error` (p. ej. un error realista
  de `json_api` con `?token=secreto`) sin modificar la evidencia persistida; la URL
  abarca del esquema al siguiente blanco Unicode — comillas, ángulos y signos
  incluidos, y una query partida por un blanco sin codificar se arrastra (ronda 2) —,
  elimina usuario/contraseña — el userinfo hasta el último `@` de la autoridad y, si
  la autoridad no se puede parsear, nunca la cruda: se oculta el puerto y lo que no
  se valide (ronda 4) — y descarta query/fragmento desde el primer `?` o `#`; la
  prueba demuestra que ni `token` ni `secreto` aparecen en el HTML de ningún idioma,
  la causa sigue legible y el enlace al historial permanece.
- Cambiado: la página de detalle de una ejecución (B24) presenta el `detalle_error`
  por el mismo saneador del catálogo que el listado (decisión del PO, ronda 2 de B57):
  el secreto que la vista oculta ya no queda a un clic por el enlace al historial; lo
  persistido sigue intacto.
- Corregido: `cadencia_segundos` acepta solo la forma decimal canónica del programador
  (`entero_positivo`/`_DECIMAL`): `+60`, `" 60"`, `6_0` y dígitos Unicode (`٦٠`)
  devuelven `None` (añadidos al `parametrize`) y `60` sigue derivando 60 segundos
  (hallazgo 2 de la revisión de B53).
- Cambiado: `PuertoOrigenes` declara `salud() -> list[SaludOrigen]`, que
  `RepositorioOrigenes` ya implementaba; INTERFACES §INTF-catalogo-origenes la
  documenta como parte del protocolo y una prueba de conformidad estructural (más el
  `isinstance` con la implementación real) evita que vuelvan a divergir (hallazgo 3 de
  la revisión de B53). Nombres de prueba alineados con el glosario: «derivable» y
  «pausado»; no quedan los antiguos (hallazgo 4).
- Impacto en comportamiento: el estado del listado pasa a ser el de salud (un origen
  activo vencido se ve `Retrasado`); las BD necesitan `umbral_retraso_segundos`
  sembrado — la composición lo siembra al arrancar (NFR6) — y sin él la vista falla
  nombrando la clave, como `salud()`. P17 (e2e, reloj controlado y reinicio) cubre
  fallo HTTP, fallo estructural solo por el prefijo exacto, entrada vacía no
  estructural, retraso/misfire, recuperación, pausa y reinicio; P10 sigue en verde.
- Atlas actualizado: generado · subsistemas/catalogo.md, subsistemas/web.md ·
  INTERFACES INTF-catalogo-origenes, API-web-rutas-origenes y API-web-rutas-ejecuciones
  · CONTRATOS ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-13 · Creada por decisión del PO al aceptar el corte de B53. Permanece en Backlog y pasará a Listo cuando B53 esté Hecha.
- 2026-10-13 · DoR revisada contra B53 fusionada: dependencia satisfecha y código, pruebas e interfaces localizados. Incorporados los hallazgos 2–4 de la revisión de B53. El alcance sigue cabiendo, con margen ajustado, en una sesión de GLM 5.3 Flash de hasta 45 min: las tres correcciones son locales (`origenes.py`, protocolo/atlas y nombres/parametrize) y se ejecutan junto a la presentación ya acotada. Pasa a Listo; B54 permanece en Backlog.
- 2026-10-13 · Implementado en `feat/B57-presentacion-salud` (`make verificar test` en
  verde: 1072 pruebas). Decisiones propias del Desarrollador a revisar: (1) el estado
  del listado pasa a ser el de salud (`SaludOrigen.estado`, seis estados) porque el
  criterio 1 exige presentar `retrasado`, que `ResumenOrigen.estado` no puede dar;
  `calcular_estado_origen` queda intacto en catálogo. (2) El saneado vive en
  `catalogo.detalle_error_seguro` y no en `web`: así ningún consumidor presenta un
  secreto; el detalle de la página de ejecución de B24 sigue mostrándose tal cual
  (regla local de B24, no-objetivo de esta tarjeta). (3) El listado llama a `salud()`
  en cada petición y la BD sin la clave falla nombrándola (NFR6): los fixtures que
  renderizan `/origenes` siembran `umbral_retraso_segundos` como hace la composición,
  y `test_salud_sin_la_clave_umbral_falla_nominandola` monta ahora su propia BD sin
  sembrar. (4) `SaludOrigen` se movió encima del Protocol para poder anotar el retorno
  de `salud()` sin `from __future__`. (5) Traducción elegida para `retrasado`:
  «Overdue» (el glosario no fijaba una en inglés). Fricción: el sandbox bloqueó
  `make tablero` y `ruff format` directos; el formato se aplicó a mano según lo que
  pide el formateador y el tablero queda para el Asistente del PO.
- 2026-10-13 · Ronda 2 (CAMBIOS de la ronda 1): corregidos los hallazgos 1, 2, 3, 6 y
  7; el 4 y el 5 quedan como notas, sin tocar. (1) El saneado descarta query/fragmento
  desde el primer `?` o `#` hasta el siguiente blanco ASCII — sin parar en comillas,
  ángulos ni signos — y arrastra una query partida por un blanco sin codificar; los
  tres casos reproducidos y sus variantes (varias URLs, esquema en mayúsculas, puerto)
  están en el parametrize del unitario y en ninguno sobreviven `token` ni `secreto`.
  (2) Alcance declarado («toda URL http(s) con esquema») en el docstring y en
  INTF-catalogo-origenes. (3) La página de detalle de B24 usa el MISMO saneador vía
  catálogo, con prueba de integración (evidencia persistida intacta) y las reglas
  actualizadas en web.md e INTERFACES. (6) `listar_origenes` usa `.get`: un origen sin
  fila de salud sale con el estado del resumen y sin evidencia, no un 500 (prueba con
  un puerto cuyo `salud()` omite al recién dado de alta). (7) La ausencia de
  ejecuciones se comprueba en la FILA de «Nunca» (es/en: cinco `—`, sin éxito) y hay
  prueba del detalle con `<table>` escapado al listado. `make verificar test` en verde
  (1081 pruebas, cobertura 98 %) y `make lint` limpio; `make atlas` regenerado.
  Fricción: el sandbox volvió a bloquear `ruff format` directo y `make format` (el
  formato se aplicó a mano según lo que pedía el formateador) y `git log`; si también
  me impide commitear, lo deja hecho el Asistente del PO.
- 2026-10-13 · Ronda 3 (CAMBIOS de la ronda 2): corregidos SOLO los hallazgos 8, 9 y
  10; el 4 y el 5 de la ronda 1 siguen como notas del PO. (8) La detección deja de
  remendarse carácter a carácter: `_URL_EN_TEXTO` es `https?://\S+` (esquema sin
  distinguir mayúsculas), o sea, la URL ES todo lo que va del esquema al siguiente
  blanco (Unicode: también NBSP, salto o tabulación) y ningún carácter de la ruta o
  del userinfo puede cortarla antes del `?`. El recorte fino lo hace
  `_url_presentable`: descarta todo lo que siga al primer `?`/`#`, quita el userinfo
  hasta el ÚLTIMO `@` de la autoridad (como `urlsplit.hostname`) y solo sin `?`, `#`
  ni `@` recorta del final la puntuación de prosa (`' " ) ] } . , ; : ! >`) y la
  devuelve al texto — evita además que un `:` de prosa rompa el puerto
  (`https://h.es:8443/a: timeout` sigue igual) —; con `@`, esa puntuación viaja en el
  path y el texto presentado también la conserva. Fallback manual si `urlsplit` no
  puede parsear la autoridad (impostores Unicode de `/` o `@`): el recorte seguro no
  depende de poder parsear. La continuación de query pasa a IGNORECASE (una
  `HTTPS://…` tras la query ya no se la come). Los cinco casos reproducidos están en
  el parametrize y una propiedad con hypothesis (ruta y userinfo con cualquier carácter
  imprimible no blanco — comillas, ángulos, llaves, `%`, impostores —, query con
  secreto, fragmento opcional y prosa antes y después: el secreto NUNCA sobrevive y
  el prefijo queda intacto) cierra la clase entera de huecos en vez del remiendo.
  (9) El límite del blanco sin `=` ni `&` queda documentado en el docstring y fijado
  con su prueba de caracterización. (10) «blanco ASCII» corregido a Unicode en
  comentarios, docstrings, INTERFACES §INTF-catalogo-origenes y web.md. `make atlas`
  regenerado (SIMBOLOS/ARCHIVOS). `make verificar test` en verde (1088 pruebas,
  cobertura 98 %) y `make lint` limpio.
- 2026-10-13 · Ronda 4 (CAMBIOS de la ronda 3), alcance acotado por el PO: corregidos
  SOLO los hallazgos 11(a y c), 12 y 13; el 11(b) y las notas 4 y 5 siguen como notas
  del PO. (11a) El fallback de `_url_presentable` ya no emite NUNCA la autoridad
  cruda: cuando `urlsplit` no puede parsear (contraseña donde iría el puerto,
  impostores Unicode que NFKC convierte en `/`, `?`, `:` o `@`), descarta el userinfo
  hasta el ÚLTIMO `@` buscado sobre `unicodedata.normalize("NFKC", …)` de la
  autoridad y se queda solo con lo anterior al primer `:` — el puerto no se muestra
  en el fallback: lo que no se puede validar se oculta —. Los cuatro casos
  reproducidos salen limpios y sin excepción («…:secreto/1@h.es/a» → «…usuario/1@h.es/a»;
  «#1@h.es» y «?1@h.es» → «https://usuario/»; «＠» de ancho completo → «https://h.es/a»).
  (11c) La propiedad de hypothesis afirma ahora que tampoco sobrevive el secreto del
  USERINFO: la contraseña se genera aleatoria (sin `/`, que es exactamente la clase
  nota 5 / 11(b) que el PO pospuso: lo que va tras un `/` sin codificar se trata como
  camino) y además forzada con `/`, `?`, `#` y `＠` vía `st.sampled_from`
  («secreto/1» entero sí se comprueba); sonda desechable confirma que la clase
  pospuesta se comporta como en la ronda 3 (p. ej. «u:80/ss@h.es» visible como
  puerto+camino). (12) §Cambios alineado con la regla vigente: URL hasta el siguiente
  blanco Unicode, userinfo hasta el último `@`, fallback sin autoridad cruda. (13)
  RUTA de INTF-catalogo-origenes corregida a `origenes.py:162` (única ruta del atlas
  que apuntaba al fichero) y FIRMA del saneado ampliada con el fallback; `make atlas`
  regenerado. `make verificar test` en verde (1092 pruebas, cobertura 98 %) y
  `make lint` limpio.
