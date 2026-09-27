# B23 — Web local mínima: registrar y listar orígenes

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 10
CUBRE: O2, NFR2
PRUEBAS: P05
RESPONSABLE: Desarrollador
MODELO: Claude Sonnet 5
CREADA: 2026-09-21
INICIO: 2026-09-27
CIERRE: —
RAMA: feat/B23-web-local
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
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Ofrecer la primera web local operativa para dar de alta manualmente un origen,
  lanzar su primera ingesta sin bloquear la interfaz y listar los orígenes con su destino y estado,
  en español e inglés.
- **Contexto:** depende de B19, B20, B21, B22, B29 y de los conectores B09/B10/B12/B13,
  todos terminados · SUB-web (crear su ficha) y SUB-config · fila CHANGE-MAP «nuevo puerto o tipo
  público» de SUB-catalogo y «alta/consulta de catálogo» de SUB-almacenamiento · D4 y D11 ·
  API-nucleo-ejecutar-ingesta, API-almacenamiento-repositorio como implementación interna,
  INTF-nucleo-fuente y los contratos declarativos de los conectores · regla de arquitectura:
  `web` importa únicamente de `nucleo` y `catalogo`; la composición puede conectar esos puertos
  con `almacenamiento` y `fuentes`, pero no introduce SQL ni HTTP en `web`.
- **Ficheros:** `src/ingesta/web/` (factoría de aplicación, rutas, formularios y plantillas),
  `src/ingesta/config/i18n/` (catálogos `es`/`en` y cargador), `src/ingesta/catalogo/`
  (DTO/puerto de alta y listado), `src/ingesta/nucleo/` (puerto/servicio de despacho no
  bloqueante), implementación del nuevo puerto en `src/ingesta/almacenamiento/`, raíz de
  composición de la aplicación si hace falta, `tests/unit/test_i18n.py`,
  `tests/integracion/test_web.py`, `tests/e2e/test_web_origenes.py`, atlas y contratos afectados.
- **Criterios de aceptación:**
  1. `GET /origenes` devuelve HTML y lista todos los orígenes ordenados de forma estable con
     nombre, tipo, destino y estado derivado de su última ejecución: `nunca_ejecutado`,
     `ok`, `ok_con_cambios`, `error` o `pausado`; un catálogo vacío se representa sin error.
  2. `GET /origenes/nuevo` y `POST /origenes` permiten el alta manual básica de nombre,
     descripción opcional, tipo, URL, configuración de extracción como JSON, clave de fila como
     lista de nombres y política de versiones. Los errores de formulario conservan los valores,
     no crean registros parciales y se muestran en el mismo idioma.
  3. El destino por defecto es el `sqlite_interna` ya registrado. Como alternativa, el usuario
     puede elegir `csv` e indicar una carpeta local; la composición crea/reutiliza un destino CSV
     válido sin exponer rutas SQL ni objetos de almacenamiento a la web. `bd_externa` no aparece.
  4. El alta usa un puerto público de `catalogo`, con DTO inmutable y resultados aptos para la
     presentación; `almacenamiento` lo implementa sobre `Repositorio`. Ningún módulo bajo
     `src/ingesta/web/` importa `almacenamiento`, `fuentes`, `sqlite3` ni `httpx`; el ensamblado de
     conectores y persistencia queda en una raíz de composición separada.
  5. Tras un alta válida, la primera ingesta se entrega a un despachador de `nucleo` y la respuesta
     HTTP redirige sin esperar a que la extracción termine. El despachador limita a una ejecución
     simultánea por origen, captura el fallo dentro de la ejecución auditable y ofrece cierre
     ordenado al apagar la aplicación; no crea una cola distribuida ni cambia B22.
  6. El tipo de origen selecciona exclusivamente uno de los conectores existentes y entrega su
     configuración declarativa intacta después de validarla; un tipo desconocido o JSON inválido
     falla antes del alta y antes de cualquier HTTP. Las pruebas usan dobles/fixtures, nunca red.
  7. La elección de clave se persiste en `Origen.clave` y admite lista vacía (hash de fila). El
     listado vuelve a leer el catálogo persistido: no depende de estado en memoria de la sesión.
  8. Todos los textos visibles —títulos, etiquetas, opciones, botones, vacíos, validaciones y
     mensajes— son claves de catálogos `es` y `en`; ambos tienen exactamente las mismas claves y
     las plantillas no contienen textos visibles en duro (P05). El idioma se elige por parámetro o
     configuración con una regla determinista y fallback documentado.
  9. La factoría de FastAPI recibe los puertos/servicios inyectados; importar el módulo no abre la
     base, no arranca hilos ni hace HTTP. `make run` crea la composición local y el cierre libera
     despachador, programador y repositorio.
  10. El atlas documenta SUB-web, el nuevo puerto de catálogo, el despacho no bloqueante y el flujo
      `formulario → catálogo → despacho → listado`; `make atlas-check` conserva la dirección de
      dependencias acordada.
- **No-objetivos:** no wizard, descubrimiento guiado ni mapeo visual (F04); no carpetas ni
  subcarpetas (B16); no historial/detalle de ejecuciones (B24); no edición o borrado de orígenes;
  no credenciales (B25), autenticación, usuarios ni permisos; no JavaScript, SPA ni build de
  frontend; no medir todavía los umbrales de carga de P06/B33; no cambiar conectores, scheduler,
  esquema de configuración exportable ni contratos de publicación.
- **Cómo probar:** `make verificar test`; `tests/unit/test_i18n.py` compara claves `es/en` y
  referencias de las plantillas (P05); `tests/integracion/test_web.py` usa `TestClient`, SQLite y
  despachador/conectores falsos para altas válidas e inválidas, ambos destinos, idioma y regla de
  imports; `tests/e2e/test_web_origenes.py` registra un origen con fixture local, comprueba que la
  petición no espera al doble bloqueado, libera la ejecución y verifica el estado persistido en el
  listado. Sonda adicional: importar `ingesta.web` no crea ficheros, hilos ni tráfico.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-27 · DoR completado. Dependencias terminadas; la brecha de acceso se resuelve con un
  puerto nuevo en `catalogo` implementado por `almacenamiento`, sin romper `web → nucleo/catalogo`.
  Pasa a Listo con prioridad 10 propuesta. Orden recomendado por el Coordinador: B28 primero por
  el hueco activo de seguridad y B23 después; queda pendiente la ratificación del PO.
  ⏱ proceso: 18 min · 📖 leídos: ESTADO, B23, roadmap F01/F04, charter, P05/P06, D4/D11,
  SUB-nucleo/catalogo/almacenamiento/config, interfaces, contratos y APIs actuales · ⚠️ fricción:
  el modelo de catálogo vive aún en almacenamiento y exigía explicitar un puerto para que la web
  no incumpla su regla de dependencias
