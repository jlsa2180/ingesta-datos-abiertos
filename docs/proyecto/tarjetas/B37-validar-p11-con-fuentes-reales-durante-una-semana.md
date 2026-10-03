# B37 — Validar P11 con fuentes reales durante una semana

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 13
CUBRE: O1, CE2
PRUEBAS: P11
RESPONSABLE: PO + Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-29
INICIO: 2026-09-29
CIERRE: —
RAMA: test/B37-p11-fuentes-reales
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

- **Objetivo:** Validar P11 manteniendo durante siete días consecutivos al menos una API, un fichero publicado y una tabla web reales en ingesta programada con detección de cambios
- **Contexto:** cierre de F01 y camino crítico por duración · depende de B09, B13, B12 y B22 (Hecho) y usa el historial consultable de B24 · SUB-fuentes, SUB-nucleo y SUB-almacenamiento · API-nucleo-programador, API-nucleo-ejecutar-ingesta y API-catalogo-ejecuciones · CONTRACT-programacion-persistente y CONTRACT-cambios-por-hash · `plan-pruebas.md` P11 y §6 paso 1 · fuentes MVP del inventario: World Bank (API), OWID (CSV) y Wikipedia (tabla HTML), con HDX CKAN opcional. P04/P08 siguen en B26/B25; B18 no bloquea esta aceptación
- **Ficheros:** nuevo `docs/proyecto/aceptacion/P11.md`; `docs/proyecto/plan-pruebas.md` para cambiar P11 a `pasa` o registrar `no pasa` solo al concluir; tarjeta B37; si la ejecución descubre un defecto, una tarjeta separada y la evidencia correspondiente, sin mezclar su arreglo en B37
- **Criterios de aceptación:**
  1. antes de iniciar la ventana, una instalación de aceptación sobre una versión identificada pasa `make verificar test secretos`; se registran sistema operativo, versión/commit, zona horaria, fecha de inicio y responsable, sin secretos ni datos personales
  2. se registran al menos tres orígenes públicos reales y reproducibles que cubren exactamente las tres vías exigidas: World Bank o equivalente como API, OWID o equivalente como fichero y Wikipedia o equivalente como tabla HTML; cada fila de evidencia conserva id del origen, tipo, URL pública, frecuencia, destino y motivo de cualquier sustitución
  3. los tres orígenes quedan con `programacion_activa=true` y una frecuencia válida; una consulta inicial demuestra exactamente un trabajo persistido por origen, y reiniciar una vez la aplicación durante la ventana no duplica trabajos ni ejecuciones
  4. la ventana dura siete días consecutivos por origen desde su primera ejecución programada correcta; pausar, reprogramar, corregir manualmente la configuración o sustituir una fuente reinicia la ventana de ese origen y queda registrado
  5. durante la ventana cada origen deja ejecuciones `programada` consultables con inicio, fin, resultado y conteos; la primera publicación crea su versión y las siguientes distinguen `ok_sin_cambios`/`ok_con_cambios`. Si la fuente cambia, los conteos y la versión reflejan el cambio; si no cambia, no se exige fabricar uno
  6. una caída o respuesta inválida queda como `error` sin publicación parcial y las programaciones de los otros orígenes continúan; cualquier intervención humana necesaria para recuperar un origen invalida su ventana y obliga a reiniciarla
  7. `docs/proyecto/aceptacion/P11.md` contiene prerrequisitos, pasos reproducibles, fuentes, consultas/comandos usados, tabla diaria de evidencias, incidencias, reinicios de ventana y veredicto final `CUMPLE`/`NO CUMPLE`; conserva metadatos y conteos, no copias completas de los datos ingeridos
  8. P11 cambia de `pendiente` a `pasa` solo cuando los tres tipos completan sus siete días y los criterios 1–7 se cumplen; un resultado negativo se registra como `no pasa`, abre defectos separados y no se maquilla como avance parcial
- **No-objetivos:** no implementar conectores, scheduler, historial, UI ni correcciones descubiertas; no simular o acelerar los siete días; no usar solo fixtures o fuentes locales; no modificar fuentes de terceros ni evadir `robots.txt`, rate limits o términos; no grabar nuevas fixtures sin permiso del PO; no incluir credenciales, cuerpos completos o datos personales en la evidencia; no cerrar P04, P08 ni la fase F01 en esta tarjeta
- **Cómo probar:** ejecutar el guion de `docs/proyecto/aceptacion/P11.md` en una instalación aislada con red autorizada: preflight del portero, alta/programación de los tres orígenes, comprobación diaria del historial durante siete días y consulta final de trabajos, ejecuciones, versiones y conteos; finalizar con `make verificar test secretos` y actualizar P11 con el veredicto respaldado por la tabla de evidencia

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

- 2026-09-29 · Revisión del 86 % de F01: B18, B25 y B26 existen pero siguen en Backlog; P04, P08 y P11 continúan pendientes. Se propone B37 como siguiente prioridad (13) porque P11 exige siete días naturales y es el camino crítico; después quedarían B18 (14), B25 (15) y B26 (16), salvo que el PO adelante seguridad/portabilidad. La prioridad final la decide el PO.
  ⏱ proceso: 20 min · 📖 leídos: ESTADO, roadmap F01, plan de pruebas P04/P08/P11 y §6, B18/B25/B26, B09/B12/B13/B22/B24, charter NFR1/NFR5/CE2, riesgos y tarjetas de aceptación B32/B34 · ⚠️ fricción: el 86 % no refleja la espera mínima de una semana de P11 ni tenía una tarjeta responsable de ejecutarla
- 2026-09-29 · Sesión 1 de la ventana: preflight en verde (776 pruebas, 0 secretos); instalación aislada en `~/ingesta-aceptacion/p11/` (fuera del repo); tres orígenes reales validados primero con sonda desechable y luego registrados y programados a 3600 s; app de aceptación viva bajo `caffeinate -is`; tres ventanas iniciadas a las 17:33:55 UTC con su primera ejecución programada correcta (`ok_con_cambios`, 264 / 26 509 / 226 filas nuevas, v1 publicada por origen); reinicio controlado verificado (SIGTERM → reconciliación conserva 3 trabajos y su próxima ejecución, sin duplicados; 2ª tanda post-reinicio puntual). Hallazgos de la preparación: la API real necesita `format=json` (la fixture usa `formato`), la tabla PIB del inventario duplica «Congo» y sus cabeceras llevan citas volátiles → sustituciones justificadas en P11 §3; sin defectos de producto. Sigue: comprobación diaria a las 17:34 UTC desde el 2026-09-30, veredicto el 2026-10-06. La tarjeta permanece En curso.
  ⏱ proceso: 170 min · 📖 leídos: ficha del rol, ESTADO, B37, plan-pruebas P11/§6, atlas (nucleo, fuentes, almacenamiento), INTERFACES (API-nucleo-ejecutar-ingesta, API-nucleo-programador, API-catalogo-ejecuciones), CONTRATOS (programacion-persistente, cambios-por-hash) · ⚠️ fricción: el formulario de alta (B23) aún no expone `cortesia`, y las configuraciones de las fixtures e2e no coinciden con los parámetros reales de las APIs públicas
- 2026-10-01 · Sesión 3 de la ventana (evidencia del 30/09 y 01/10): app viva desde el 29/09 · 17:37 UTC sin más reinicios; exactamente 3 trabajos, próxima tanda 15:33:55 UTC. Incidente registrado en P11 §12: el equipo durmió de ~04:33 UTC del 30/09 a ~14:26 UTC del 01/10 pese a `caffeinate -is` y se saltaron 34 tandas por origen (gracia 60 s, 27 avisos «was missed» en el log); 0 `error`, 1 versión vigente por origen, `vigente.csv` intacto. Evidencia del 29/09 (7 tandas) y 30/09 (4 tandas) conciliada desde el historial persistido en solo lectura; fila del 01/10 abierta (1 tanda, día en curso). Las ventanas siguen en curso: sin intervención ni causa de reinicio del criterio 4. Veredicto sigue previsto para el 06/10. Sigue: cerrar la fila del 01/10 en la comprobación de las 17:34 UTC y continuar la diaria con el equipo despierto (tapa abierta).
  ⏱ proceso: 30 min · 📖 leídos: P11.md, tarjeta B37, control.sqlite de aceptación (solo lectura), log de uvicorn, guiones/observar.py · ⚠️ fricción: `caffeinate -is` no impide el sueño por cierre de tapa, así que la cadencia horaria depende de que el equipo permanezca despierto; la web de ejecuciones (B24) usa el UUID interno del origen, no su nombre, en la URL
- 2026-10-02 · Decisión del PO: terminar la observación B37/P11 a las 12:00 America/Lima, sin esperar al 06/10. Se cerró de forma controlada solo la aplicación de aceptación B37 (SIGTERM; apagado completo en el log), conservando base, destinos y log. P11 queda `no pasa` con el criterio vigente porque transcurrieron menos de 72 de las 168 horas exigidas; el VISTO BUENO del PO no puede suplir ese requisito. La evidencia parcial y los saltos por sueño constan en `aceptacion/P11.md`. Se solicita a Claude revisar el cierre documental y al PO decidir si mantiene el criterio original o tramita un cambio de alcance explícito. B37 no se marca Hecho ni APROBADO.
  ⏱ proceso: 5 min · 📖 leídos: ficha del Asistente del PO, tarjeta B37, P11, plan de pruebas, log de Uvicorn y estado de procesos · ⚠️ fricción: el cliente `sqlite3` no abrió la base en modo solo lectura; no se inventó una conciliación final de ejecuciones
