# B28 — Realojar el escaneo de secretos (gitleaks) tras retirar pre-commit en B19

ESTADO: Listo
TIPO: tecnica
FASE: F01
PRIORIDAD: 9
CUBRE: NFR5
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-23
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

- **Objetivo:** Restaurar un único escaneo efectivo y reproducible de secretos con gitleaks en el
  bucle local y en GitHub Actions, sin reinstalar pre-commit ni competir con los ganchos del kit.
- **Contexto:** depende de B19, terminada · hallazgos H3/H4 de su revisión · seguridad estática de
  `docs/proyecto/plan-pruebas.md` §2 · NFR5 y checklist de seguridad · el kit fija
  `core.hooksPath=ganchos` y sus ficheros son gestionados: el proyecto integra el escaneo mediante
  un objetivo propio de Make y el workflow del proyecto, no editando `ganchos/`, `scripts/` ni
  `kit.mk` · no afecta APIs ni contratos de ejecución del producto.
- **Ficheros:** `Makefile`, un instalador mínimo propiedad del proyecto fuera de `scripts/` (por
  ejemplo `tools/gitleaks.py`) si hace falta obtener el binario multiplataforma fijado y verificar
  su checksum, `.gitleaks.toml` solo si hacen falta reglas propias, retirada de la
  `.pre-commit-config.yaml` inerte, prueba/canario generado en un repositorio temporal bajo
  `tests/`, `docs/proyecto/plan-pruebas.md` y documentación operativa afectada. El workflow
  `.github/workflows/verificar.yml` es del kit: se comprueba, no se edita.
- **Criterios de aceptación:**
  1. Existe `make secretos`, documentado en `make help`, que ejecuta gitleaks en modo `detect`
     sobre el repositorio Git completo (no solo el diff o el árbol vigente), redacta el valor del
     secreto en la salida y devuelve código distinto de cero ante un hallazgo. El comando fija la
     versión soportada de gitleaks y da un error accionable si el binario no está disponible.
  2. `make verificar` continúa siendo propiedad del kit y no se modifica. `make test` depende de
     `secretos` antes de pytest, por lo que el `pre-push` nativo (`make verificar test`) y el bucle
     local bloquean un secreto sin instalar un segundo gancho.
  3. El job obligatorio `verificar` de `.github/workflows/verificar.yml` sigue sin cambios: ya usa
     `fetch-depth: 0` y ejecuta `make test`, que ahora incluye gitleaks. Así cada `pull_request` y
     `push` a `main` escanea el historial completo y un hallazgo falla el mismo check obligatorio,
     sin subir resultados ni secretos.
  4. Se elimina `.pre-commit-config.yaml`: reapareció en `main`, pero es inerte porque B19 retiró
     `pre-commit` y `make setup` activa exclusivamente los ganchos nativos del kit. No se reinstala
     `pre-commit` ni se cambia `core.hooksPath`.
  5. Si existe `.gitleaks.toml`, parte de la configuración por defecto y solo añade exclusiones
     estrechas, comentadas y ancladas a ruta/regla o huella; queda prohibida una allowlist global
     por palabra, entropía, extensión o directorio amplio. Los secretos reales nunca se versionan.
  6. Una prueba automatizada crea un repositorio Git temporal con una credencial ficticia canaria,
     demuestra que se detecta y que una excepción deliberada, si existe, solo excluye su ruta
     exacta. La prueba no versiona la canaria en este repositorio, no imprime el valor completo y no
     necesita red. Si el proyecto descarga el binario la primera vez, fija versión, plataforma y
     SHA-256, guarda solo el ejecutable en una ruta ignorada y reutiliza la caché; un fallo de red o
     checksum falla cerrado con instrucciones accionables.
  7. `docs/proyecto/plan-pruebas.md` refleja los comandos y lugares reales: gitleaks en
     `make secretos` y en CI. Markdownlint, retirado junto a pre-commit en B19, queda expresamente
     fuera de B28 y no se presenta como protección vigente.
  8. `make setup`, `make lint`, `make verificar`, `make test` y `make secretos` quedan verdes; no
     se modifican archivos gestionados por el kit ni se introduce una segunda infraestructura de
     hooks.
- **No-objetivos:** no recuperar pre-commit ni editar ganchos/scripts/kit; no escanear el equipo,
  variables del entorno, bases locales o remotos ajenos al repositorio; no rotar credenciales ni
  reescribir/purgar el historial (si aparece un secreto real, se abre defecto y el PO coordina la
  respuesta); no añadir auditoría de dependencias, SAST general, SBOM o markdownlint; no implementar
  el cifrado de credenciales de B25.
- **Cómo probar:** `make verificar test secretos`; comprobar que el objetivo usa el historial del
  clon y `--redact`; ejecutar la prueba canaria aislada; revisar que el workflow conserva
  `fetch-depth: 0`, dispara en PR/main y llama a `make test`; `rg -n 'pre-commit' Makefile pyproject.toml
  .github .pre-commit-config.yaml` debe confirmar que no queda mecanismo paralelo (la última ruta
  debe no existir). La prueba automática nunca hace red; CI es responsable de disponer del binario.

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
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · DoR completado y B19 confirmado: pre-commit y su dependencia se retiraron para no
  chocar con `core.hooksPath=ganchos`; hoy ni los ganchos, ni `make verificar`, ni el workflow
  ejecutan gitleaks. La `.pre-commit-config.yaml` volvió a `main`, pero no se instala ni se ejecuta:
  B28 debe retirarla. Pasa a Listo con prioridad 9 propuesta por ser un hueco activo de seguridad;
  queda pendiente la ratificación del PO. Markdownlint queda descartado expresamente de esta tarjeta.
  ⏱ proceso: 12 min · 📖 leídos: ESTADO, B28, B19 rondas 2/3, plan de pruebas, lineamientos,
  Makefile, kit.mk, ganchos nativos, workflow verificar, pyproject y configuración pre-commit
  reaparecida · ⚠️ fricción: la configuración retirada por B19 reapareció en main y puede dar una
  falsa sensación de cobertura aunque no exista el ejecutable ni ningún invocador
