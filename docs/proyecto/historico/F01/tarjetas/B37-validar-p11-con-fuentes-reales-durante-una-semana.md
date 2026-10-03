# B37 — Validar P11 con fuentes reales durante una semana

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 13
CUBRE: O1, CE2
PRUEBAS: P11
RESPONSABLE: PO + Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-29
INICIO: 2026-09-29
CIERRE: 2026-10-03
RAMA: test/B37-p11-fuentes-reales
BLOQUEO: —
APROBADO: PO · 2026-10-03
VERSION: v0.4.0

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

- **Objetivo:** Validar P11 con una API, un fichero publicado y una tabla web reales en ingesta programada. El objetivo inicial exigía siete días; el PO redujo la observación al corte del 2026-10-02 a las 12:00 Lima y exige registrar el resultado como `pasa con observaciones`, sin afirmar que se cumplieron 168 horas
- **Contexto:** cierre de F01 y camino crítico por duración · depende de B09, B13, B12 y B22 (Hecho) y usa el historial consultable de B24 · SUB-fuentes, SUB-nucleo y SUB-almacenamiento · API-nucleo-programador, API-nucleo-ejecutar-ingesta y API-catalogo-ejecuciones · CONTRACT-programacion-persistente y CONTRACT-cambios-por-hash · `plan-pruebas.md` P11 y §6 paso 1 · fuentes MVP del inventario: World Bank (API), OWID (CSV) y Wikipedia (tabla HTML), con HDX CKAN opcional. P04/P08 siguen en B26/B25; B18 no bloquea esta aceptación
- **Ficheros:** nuevo `docs/proyecto/aceptacion/P11.md`; `docs/proyecto/plan-pruebas.md` para cambiar P11 a `pasa` o registrar `no pasa` solo al concluir; tarjeta B37; si la ejecución descubre un defecto, una tarjeta separada y la evidencia correspondiente, sin mezclar su arreglo en B37
- **Criterios de aceptación:**
  1. antes de iniciar la ventana, una instalación de aceptación sobre una versión identificada pasa `make verificar test secretos`; se registran sistema operativo, versión/commit, zona horaria, fecha de inicio y responsable, sin secretos ni datos personales
  2. se registran al menos tres orígenes públicos reales y reproducibles que cubren exactamente las tres vías exigidas: World Bank o equivalente como API, OWID o equivalente como fichero y Wikipedia o equivalente como tabla HTML; cada fila de evidencia conserva id del origen, tipo, URL pública, frecuencia, destino y motivo de cualquier sustitución
  3. los tres orígenes quedan con `programacion_activa=true` y una frecuencia válida; una consulta inicial demuestra exactamente un trabajo persistido por origen, y reiniciar una vez la aplicación durante la ventana no duplica trabajos ni ejecuciones
  4. criterio revisado por el PO el 2026-10-02: se acepta la observación desde la primera ejecución programada correcta del 29/09 a las 17:33:55 UTC hasta el corte del 02/10 a las 17:00 UTC (<72 h); se registran explícitamente la reducción frente a 168 h, los intervalos saltados y que esta evidencia no demuestra continuidad semanal. Pausar, reprogramar, corregir manualmente la configuración o sustituir una fuente antes del corte invalida la observación de ese origen
  5. durante la ventana cada origen deja ejecuciones `programada` consultables con inicio, fin, resultado y conteos; la primera publicación crea su versión y las siguientes distinguen `ok_sin_cambios`/`ok_con_cambios`. Si la fuente cambia, los conteos y la versión reflejan el cambio; si no cambia, no se exige fabricar uno
  6. una caída o respuesta inválida queda como `error` sin publicación parcial y las programaciones de los otros orígenes continúan; cualquier intervención humana necesaria para recuperar un origen invalida su ventana y obliga a reiniciarla
  7. `docs/proyecto/aceptacion/P11.md` contiene prerrequisitos, pasos reproducibles, fuentes, consultas/comandos usados, tabla diaria de evidencias, incidencias, reinicios de ventana y doble veredicto (criterio original `NO CUMPLE`; criterio abreviado del PO `PASA CON OBSERVACIONES`); conserva metadatos y conteos, no copias completas de los datos ingeridos
  8. bajo el criterio revisado, P11 puede figurar `pasa con observaciones` solo si los tres tipos tienen ejecuciones correctas y versiones, se conserva la evidencia del corte y se describen sin ocultarlos la duración menor de 72 h, los saltos por sueño y la falta de demostración semanal; no se interpreta como cumplimiento del criterio original
- **No-objetivos:** no implementar conectores, scheduler, historial, UI ni correcciones descubiertas; no presentar la observación abreviada como siete días completos; no usar solo fixtures o fuentes locales; no modificar fuentes de terceros ni evadir `robots.txt`, rate limits o términos; no grabar nuevas fixtures sin permiso del PO; no incluir credenciales, cuerpos completos o datos personales en la evidencia; no cerrar P04, P08 ni la fase F01 en esta tarjeta
- **Cómo probar:** consultar el guion y la evidencia conservada en `docs/proyecto/aceptacion/P11.md`: preflight, alta/programación de los tres orígenes, historial hasta el corte, trabajos, ejecuciones, versiones y conteos; finalizar con `make verificar test secretos` y revisar el veredicto abreviado junto a sus observaciones

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 2 · Revisor: Validador · Claude   Modo: completa (solo documental)   Commit/rama revisada: 8b8c51e en test/B37-p11-fuentes-reales
(La ronda 1 dio CAMBIOS sobre el criterio original de 168 h; consta en Notas del 2026-10-02.)
Verificación: make verificar → verde (0 errores, 4 avisos de seguimiento previos); la evidencia numérica se contrastó con control.sqlite en solo lectura
Criterios de la tarjeta: cumplidos bajo el criterio abreviado aprobado por el PO el 2026-10-02 (criterios 4 y 8 revisados); NO cumplidos bajo el criterio original de siete días
Checklist de lineamientos: ✓ 1-8
Hallazgos: Observaciones obligatorias del resultado `pasa con observaciones` (ninguna bloqueante):
  1. Duración observada: 71 h 26 min (29/09 17:33:55 UTC → 02/10 17:00 UTC), no las 168 h del criterio original.
  2. 51 de 72 intervalos horarios por origen sin ejecución (sueño del equipo; 20 + 17 + 14); 21 ejecuciones correctas, 0 errores y 1 versión por origen, 3 trabajos persistidos.
  3. No hubo cambio posterior real en las fuentes: solo la primera publicación fue `ok_con_cambios`; la detección de un cambio posterior no se ejercitó (no se fabricó uno).
  4. (menor) Título y línea «Ficheros» de la tarjeta, y el criterio de salida de F01 del roadmap («detección de cambios funcionando»), conservan redacción previa al cambio; el PO decide si CE2 queda cubierto (P12/P13 siguen pendientes).
  Esta aceptación no acredita una semana de operación ni continuidad ininterrumpida.
Veredicto: VISTO BUENO (para el criterio abreviado decidido por el PO; el Validador no escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Cambiado: P11 queda registrado como pasa con observaciones tras una observación abreviada
  de 71 h 26 min; no acredita las 168 horas del criterio original, hubo 51 intervalos sin
  ejecución por origen y no se observó un cambio posterior de las fuentes reales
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
- 2026-10-02 · Cambio de alcance posterior del PO, tras CAMBIOS: acepta cerrar P11 como `pasa con observaciones` para la observación abreviada, dejando explícito que el criterio original de 168 h **no se cumplió**. La base conservada se concilió finalmente en solo lectura: 21 ejecuciones correctas y 0 errores por origen, 1 versión por origen, 3 trabajos persistidos y 51 intervalos horarios sin ejecución por origen hasta el corte. No hubo cambios posteriores de las fuentes reales, por lo que esa detección no se ejercitó. Se actualizaron roadmap, plan, tarjeta y P11 para la nueva revisión de Claude; B37 sigue sin APROBADO ni fusión mientras no exista VISTO BUENO.
  ⏱ proceso: 15 min · 📖 leídos: roadmap F01, plan P11, tarjeta B37, evidencia P11 y control.sqlite en solo lectura · ⚠️ fricción: el cambio reduce la cobertura temporal y exige distinguir el resultado original del criterio revisado
