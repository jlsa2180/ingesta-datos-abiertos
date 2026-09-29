# B25 — Seguridad local: credenciales cifradas y sin telemetría

ESTADO: Listo
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 15
CUBRE: NFR5
PRUEBAS: P08
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-21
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
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Guardar y recuperar las credenciales de cada origen mediante cifrado autenticado
  en la instalación local, sin persistir ni revelar el texto claro, y demostrar que la aplicación
  no inicia telemetría ni conexiones salientes ajenas a los conectores de fuentes
- **Contexto:** SUB-config y SUB-almacenamiento · fila «gestión de credenciales de un
  origen» que B25 debe añadir a ambos CHANGE-MAP · nueva API-config-secretos y ampliación de
  API-almacenamiento-repositorio · nuevo CONTRACT-credenciales-locales · entidad
  `Origen.credenciales_ref` ya presente en la migración 1, por lo que no se cambia el esquema
  aplicado · `definicion-tecnica.md` §Modelo de datos y §Configuración · NFR5/P08 ·
  `INGESTA_CLAVE_CIFRADO` obligatoria solo al guardar o leer credenciales · B15 ya excluye
  `credenciales_ref` del bundle y B28/B35 ya cubren el escaneo estático de secretos. B37/P11
  puede continuar en paralelo: B25 no usa su instalación de aceptación, red, fuentes, base,
  procesos, configuración, credenciales ni evidencia. Se mantiene prioridad 15, inmediatamente
  compatible con B37 (13) tras B18 (14, Hecho); la prioridad final corresponde al PO
- **Ficheros:** nuevos `src/ingesta/config/secretos.py` y
  `tests/integracion/test_seguridad.py`; modificar `src/ingesta/config/__init__.py`,
  `src/ingesta/almacenamiento/_catalogo.py`, `src/ingesta/almacenamiento/repositorio.py`,
  `src/ingesta/composicion.py`, `.env.example`, `pyproject.toml`, `uv.lock`,
  `docs/atlas/subsistemas/config.md`, `docs/atlas/subsistemas/almacenamiento.md`,
  `docs/atlas/INTERFACES.md`, `docs/atlas/CONTRATOS.md` y `docs/atlas/DEPENDENCIAS.md`; regenerar
  `docs/atlas/generado/` con `make atlas`. No modificar migraciones ni otros ficheros salvo que
  una prueba revele una dependencia directa imprescindible y quede justificada en la tarjeta
- **Criterios de aceptación:**
  1. `config.secretos` expone un servicio pequeño, sin SQL ni HTTP, que recibe la clave de forma
     explícita (la composición la obtiene de `INGESTA_CLAVE_CIFRADO`) y cifra de forma autenticada
     una credencial serializada canónicamente; el resultado incluye una versión de formato y dos
     cifrados del mismo valor no son iguales. Se usa una dependencia mantenida con licencia
     compatible, fijada en `uv.lock` y documentada en DEPENDENCIAS; no se implementa criptografía
     propia
  2. la API del repositorio para guardar credenciales de un origen exige que el origen exista,
     cifra antes de escribir y persiste exclusivamente el valor opaco en `credenciales_ref`; la
     lectura lo descifra solo a petición. La SQLite temporal, sus volcados de texto y los registros
     capturados no contienen la credencial en claro, sus claves ni una representación completa del
     valor cifrado
  3. una clave ausente o mal formada al intentar usar credenciales, una clave distinta y un valor
     cifrado alterado fallan de forma cerrada con errores estables que no incluyen clave,
     credencial ni token; sin credenciales la aplicación sigue arrancando sin exigir la variable
  4. actualizar una credencial sustituye el cifrado de forma atómica y devuelve el valor nuevo; el
     valor anterior deja de ser accesible. Guardar credenciales vacías elimina la referencia sin
     dejar texto claro ni residuos observables mediante la API
  5. la prueba de regresión del bundle mantiene ausentes `credenciales_ref`, secretos, claves y
     tokens tras exportar e importar un origen con credenciales; ninguna excepción o log del flujo
     contiene esos valores
  6. P08 instala un bloqueo de red real en el proceso de prueba (socket/transporte que falla ante
     cualquier salida no simulada), construye, arranca, usa y apaga la app con SQLite temporal y
     dobles, y verifica cero intentos salientes. Además inventariará los imports y dependencias de
     producción: no hay SDK de telemetría/analítica ni cliente HTTP fuera de SUB-fuentes; una
     regresión que intente telemetría o un dominio ajeno falla la prueba
  7. las peticiones permitidas de cada conector se prueban solo con `respx` o clientes falsos y
     contra la URL del origen configurado (incluido `robots.txt` del mismo origen para
     `tabla_html`); no se llama a fuentes reales, DNS ni servicios de telemetría durante ninguna
     prueba de B25
  8. `make verificar test` y `make secretos` pasan; el atlas documenta la API de secretos, la
     ampliación del repositorio, el contrato de no texto claro/no telemetría y la nueva dependencia,
     y P08 queda respaldado por `tests/integracion/test_seguridad.py`
- **No-objetivos:** no gestión de usuarios, autenticación, roles ni permisos (B17/F06); no UI o
  formulario para introducir credenciales; no rotación o recuperación de una clave perdida; no
  llavero del sistema operativo ni KMS remoto; no cifrar datos ingeridos, URLs públicas,
  configuración general ni toda la SQLite; no credenciales de `Destino.bd_externa` (B27); no
  cambiar el esquema ni reescribir la migración 1; no modificar los conectores o permitir dominios
  adicionales; no tocar, inspeccionar ni reutilizar ningún recurso o evidencia de B37/P11
- **Cómo probar:** `uv run pytest -q tests/integracion/test_seguridad.py
  tests/integracion/test_bundle.py` con directorio temporal, clave y credenciales canarias generadas
  dentro de la prueba, clientes falsos/respx y salida de red bloqueada; después
  `make verificar test` (incluye atlas y P08) y `make secretos`. No usar la instalación, base,
  configuración, procesos programados, fuentes ni credenciales de aceptación de B37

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

- 2026-09-21 · Nueva en la migración: `make verificar` detectó que NFR sin tarjeta tenía caso obligatorio en F01.
- 2026-09-29 · DoR completada: dependencias previas B15/B28/B35 están Hecho; la columna
  `origen.credenciales_ref` ya existe y no requiere migración; WIP tras moverla es Listo 2/5,
  En curso 0/2 y En revisión 0/2. Se propone conservar prioridad 15 y desarrollarla en paralelo
  con la ventana de B37, siempre aislada con temporales, dobles y red bloqueada; decide el PO.
  ⏱ proceso: 25 min · 📖 leídos: ESTADO, B25/B37/B18, rol Coordinador,
  AGENTS.proyecto, NFR5/P08, definición técnica, lineamientos, atlas config/almacenamiento,
  INTERFACES/CONTRATOS/DEPENDENCIAS y código/pruebas de composición, catálogo, bundle y red ·
  ⚠️ fricción: `credenciales_ref` existe pero aún no tiene API ni semántica de cifrado; el
  DoR la fija sin ampliar B25 a credenciales de destinos o a una política de red de producción
