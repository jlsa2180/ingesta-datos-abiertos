# Acta de cierre — F01 MVP núcleo de ingesta

> **Fecha:** 2026-10-03 · **Estado:** borrador, fase aún abierta · **Ámbito:** proyecto
> Periodo: 2026-09-23 → pendiente de cierre · Versión entregada: `v0.4.0` · Relacionado: `roadmap.md` §F01

Este borrador **no cierra F01** ni sustituye `make cierre-fase F=F01`. El PO aceptó CE2 solo parcialmente para F01; falta revisar el acta y completar el checklist antes de decidir el cierre.

## Criterios de salida

| Criterio (del roadmap y plan) | Estado | Evidencia / límite |
|---|---|---|
| Tres vías reales: API, fichero y tabla web programadas | parcial | B37/P11: tres orígenes, 21 ejecuciones correctas por origen en 71 h 26 min; 51 intervalos sin ejecución por origen |
| Detección de cambios funcionando | CE2 parcial aceptado para F01 por el PO el 2026-10-03 | P01/P12/P13 prueban cambios con datos controlados; P11 aporta ingesta real abreviada, pero no observó un cambio posterior real. Esa prueba requiere una aceptación nueva; no se reinterpreta B37 |
| Casos obligatorios de F01 | sí, con reserva P11 | P01/P04/P05/P07/P08/P09/P10/P12/P13 en `pasa`; P11 en `pasa con observaciones` bajo criterio abreviado del PO |
| 0 defectos bloqueantes y cobertura núcleo ≥ 80 % | sí según comprobación actual | `make verificar test`: 0 errores, 827 pruebas en verde, cobertura total 98 %; B48 es tooling y fue reasignada a F02 por decisión del PO |

## Criterios de éxito y NFR

| ID | Resultado medido | Evidencia |
|---|---|---|
| CE2 (parte F01) | **parcial aceptado por el PO el 2026-10-03** | P01/P12/P13 prueban la lógica de cambio y paridad; P11 aporta ingesta real abreviada, pero no prueba un cambio posterior real ni una semana continua. Una aceptación nueva queda pendiente para el cambio posterior real; la alerta corresponde a F02 |
| NFR1 | pasa | P04: macOS, Windows y Linux sobre el mismo commit `9cf37da` (B26) |
| NFR2 | pasa para las pantallas F01 | P05; B38/B39 pasan a F04 por decisión del PO |
| NFR4 | pasa | P07 |
| NFR5 | pasa | P08 |
| NFR6 | pasa | P09 |
| NFR7 | pasa | P10 |

## Casos obligatorios de F01

| Casos | Resultado | Evidencia |
|---|---|---|
| P01, P05, P07, P08, P09, P10, P12, P13 | pasa | Ratificación conjunta del PO del 2026-10-03; 244 pruebas dirigidas en verde en los ocho módulos indicados por `plan-pruebas.md` |
| P04 | pasa | B26, commit de evidencia `9cf37da`, `aceptacion/P04.md` |
| P11 | **pasa con observaciones bajo el criterio abreviado; NO CUMPLE el criterio original** | `aceptacion/P11.md`: 71 h 26 min frente a 168 h, 51 intervalos sin ejecución por origen, sin cambio posterior real |

Defectos bloqueantes abiertos de F01: ninguno identificado. B48 permanece en Backlog, reasignada
a F02 por decisión del PO; su mitigación desactiva solo el aviso remoto de versión del kit en
worktrees y no altera el portero del producto.

## Aceptación manual

| Paso | Resultado esperado | Resultado obtenido |
|---|---|---|
| P11: tres fuentes reales programadas | Evidencia real de las tres vías y cambios cuando ocurran | Tres vías ejercitadas; una versión y 21 ejecuciones correctas por origen. Se aplicó el corte abreviado del PO; no hubo cambio posterior real y se saltaron 51 intervalos por origen |
| P04: instalación en tres sistemas | Misma ingesta portable | Pasa en macOS, Windows y Linux; B26 |

## Tarjetas y trabajo diferido

- B49 está Hecho tras la fe de erratas de `v0.4.0` y la actualización del kit a 1.15.0, pero
  sus commits son posteriores a `599e8cf` y `VERSION: —`: queda expresamente fuera de la etiqueta
  y del contenido entregado en `v0.4.0`.
- B38 y B39 se difieren a F04, sin iniciarse.
- B48 sigue en Backlog y pasa a F02 por decisión del PO, para una próxima versión del kit. No
  cabe incorporarla retroactivamente al kit 1.15.0 ya publicado sin reescribir esa versión; su
  implementación y revisión independientes aún no están autorizadas.
- La aceptación de un cambio posterior real se preparará como trabajo nuevo, separado de B37 y de su evidencia abreviada; no bloquea CE2 parcial de F01 por decisión expresa del PO.
- El mapa de cambios y los indicadores congelados se generarán solo al ejecutar `make cierre-fase F=F01` tras la decisión final del PO.

## Checklist de auditoría

- [x] `make verificar` sin errores; los avisos conocidos son los diarios 27/28.
- [x] Casos obligatorios registrados, con el doble veredicto de P11 preservado.
- [x] PO acepta P01/P12/P13 más P11 abreviado para CE2 **parcial** de F01; una aceptación nueva medirá el cambio posterior real sin reinterpretar B37.
- [x] P04/NFR1 se vincula al commit exacto `9cf37da`; P08/NFR5 consta entre los casos ratificados.
- [x] B48 queda en F02 para una próxima versión del kit; no se altera 1.15.0 y la autorización de implementación queda pendiente.
- [x] `make probar-restauracion`: `origin` restaurado y operativo en `b3d46d1`; registro en `respaldo.md`.
- [x] R1 y R2 revisados: siguen abiertos para F02; P11 no demostró estabilidad prolongada ni cerró el riesgo anti-bot. R8 registra el riesgo materializado de suspensión del host (51/72 intervalos sin ejecución por origen).
- [x] ADR-0001 a ADR-0005 revisados: todos continúan aceptados; no hay ADR propuesta pendiente que bloquee F01.
- [x] Concordancia release: la etiqueta anotada `v0.4.0` (`2eb52bf`) apunta a `599e8cf`; B18, B25, B26 y B37 declaran `VERSION: v0.4.0`. El CHANGELOG contiene la entrada publicada y su fe de erratas generada. B49 tiene `VERSION: —` y es posterior a la etiqueta.
- [ ] `make cierre-fase F=F01`, mapa histórico e indicadores finales generados; acta revisada y aprobada por el PO.

## Indicadores y retrospectiva (borrador)

- F01: 23/23 tarjetas cerradas, avance 100 % y SPI 4.20 al 2026-10-03 tras reasignar B48 a F02;
  los valores congelados se tomarán de `historico/F01/metricas.md` solo cuando corresponda cerrar.
- Aceleró: separar preparación, desarrollo, validación y decisión del PO; pruebas automatizadas y worktrees para trabajo paralelo.
- Frenó: sueño del equipo durante P11, workaround B48 y necesidad de una fe de erratas del kit para notas multilínea.
- Cambio al proceso: mantener explícita la diferencia entre aceptación abreviada y criterio original, sin reinterpretar la evidencia.

## Decisión

**Pendiente de revisión del acta.** F01 permanece abierta. CE2 parcial quedó aceptado para esta fase; B48 queda para una próxima versión del kit. No se ha ejecutado `make cierre-fase F=F01`.

**Aprobado:** —
