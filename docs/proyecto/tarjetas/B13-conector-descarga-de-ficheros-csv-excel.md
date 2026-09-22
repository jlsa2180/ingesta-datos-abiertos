# B13 — Conector: descarga de ficheros CSV/Excel

ESTADO: Backlog
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 6
CUBRE: O1
PRUEBAS: P11
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-16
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

- **Objetivo:** Ingerir un CSV o XLSX publicado configurando URL, hoja, fila de cabecera y mapeo de campos sin código
- **Contexto:** depende de B19; para integración extremo a extremo, de B20 · SUB-fuentes · interfaz `Fuente` · entidades `Origen`, `Campo` · D5 · contribuye a P11, que solo puede cerrarse con B09, B12 y B22
- **Ficheros:** src/ingesta/fuentes/archivo.py, tests/integracion/test_archivo.py, tests/fixtures/owid/
- **Criterios de aceptación:**
  1. la configuración declarativa valida URL, formato `csv|xlsx`, hoja (XLSX), índice de fila de cabecera, separador y codificación (CSV), y mapeo de campos; opciones incompatibles fallan antes de hacer HTTP
  2. CSV y XLSX producen los mismos registros canónicos cuando contienen los mismos datos; conserva valores nulos y entrega el esquema al catálogo mediante su interfaz, sin persistir desde `fuentes`
  3. la fixture versionada de OWID cubre CSV; una fixture XLSX mínima cubre selección de hoja y cabecera desplazada; ninguna prueba accede a red
  4. los tests cubren formato válido, hoja inexistente, cabecera inválida, contenido corrupto, estado HTTP no exitoso y timeout
  5. el tamaño se valida contra `Configuracion.tamano_maximo_fuente` antes de procesar cuando `Content-Length` está disponible y durante la descarga cuando no lo está
- **No-objetivos:** no ZIP ni otros comprimidos; no XLS binario, ODS ni SDMX; no persistencia ni web; no declarar P11 completo hasta integrar las demás vías y B22
- **Cómo probar:** `make test` sobre `tests/integracion/test_archivo.py` con fixtures locales CSV/XLSX y HTTP simulado; después de B20, ejecutar el caso e2e local de OWID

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
