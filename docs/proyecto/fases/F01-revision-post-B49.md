# Revisión de cierre de F01 tras B49

> **Fecha:** 2026-10-03 · **Estado:** propuesta para decisión del PO · **Rol:** Coordinador

## Resultado ejecutivo

Los ocho casos pendientes revisados tienen prueba automatizada existente y pasan sobre el commit
`750c350` de la preparación de B49. La ejecución focalizada reunió 244 pruebas y terminó en verde;
`make test` reunió 827 pruebas, terminó en verde, no encontró secretos y dio 98 % de cobertura
total (todos los módulos de `nucleo`, `almacenamiento` y `fuentes` superan el 80 % exigido).

Por tanto, P01, P05, P07, P08, P09, P10, P12 y P13 son candidatos a `pasa` sin trabajo nuevo de
producto ni de pruebas. Falta una ratificación documental: conservar esta ejecución como evidencia,
actualizar sus ocho estados en `plan-pruebas.md` y ejecutar de nuevo el portero sobre el commit que
contenga esa actualización. Esto no resuelve por sí solo la salvedad de aceptación de P11.

## Matriz de evidencia

| Caso | Prueba y evidencia existentes | Qué falta para `pasa` | Trabajo nuevo |
|---|---|---|---|
| P01 | `tests/e2e/test_cambio_detectado.py`: 9 pruebas; el caso principal publica 3 filas nuevas y después exactamente 1 nueva, 1 cambiada y 1 eliminada, termina `ok_con_cambios`, y una repetición termina `ok_sin_cambios`. Verde en la ejecución focalizada y en `make test` | Registrar commit, fecha y comando; cambiar solo el estado de P01 en el plan | Ninguno para el P01 definido. Si el PO exige observar un cambio **real programado** para cerrar CE2, hace falta aceptación nueva porque B37 no lo observó |
| P05 | `tests/unit/test_i18n.py`: 133 pruebas; igualdad y contenido no vacío de catálogos es/en, claves literales/dinámicas de todas las plantillas y ausencia de texto visible en duro. Verde | Registrar evidencia y cambiar P05 a `pasa` | Ninguno para NFR2/P05 actuales |
| P07 | `tests/integracion/test_transaccion.py`: 3 pruebas; corte en SQLite conserva versión/estado, corte en CSV conserva `vigente.csv` y limpia temporales, y el fallo de un origen no altera otro. Verde | Registrar evidencia y cambiar P07 a `pasa` | Ninguno |
| P08 | `tests/integracion/test_seguridad.py`: 50 pruebas, más la regresión de bundle; cifrado autenticado, ausencia de texto claro, errores cerrados, cerco de red, ingesta solo contra la URL configurada e inventario de dependencias sin telemetría. Verde; B25 está aprobado | Registrar evidencia y cambiar P08 a `pasa` | Ninguno |
| P09 | `tests/unit/test_configuracion.py`: 26 pruebas; extremos y cambios de frecuencias, tamaño máximo que mueve el corte real de `FuenteArchivo` y lectura de gracia de *misfire*. `test_repositorio.py`, `test_programador.py` y `test_programador_persistente.py` respaldan `versiones_max` y consumo de la configuración. Verde; B22 está aprobado | Registrar el conjunto de ficheros, no solo `test_configuracion.py`, y cambiar P09 a `pasa` | Ninguno para los límites implementados en F01; reintentos y topes de licencia no existen aún y no deben simularse como cobertura |
| P10 | `tests/e2e/test_historial.py`: 1 recorrido E2E con repositorio y web reales; consulta ejecuciones en curso, con cambios, sin cambios y con error, orden, filtro, aislamiento por origen, inicio/fin, conteos y error legible en es/en. Verde; B24 está aprobado | Registrar evidencia y cambiar P10 a `pasa` | Ninguno |
| P12 | `tests/unit/test_hash.py`: 10 pruebas, incluidas propiedades Hypothesis; mismo contenido, orden de filas irrelevante, cambio de celda detectable, clave declarada, duplicados y entradas no serializables. Verde | Registrar evidencia y cambiar P12 a `pasa` | Ninguno |
| P13 | `test_cambio_detectado.py::test_los_mismos_conteos_con_sqlite_interna_y_csv` comprueba paridad de conteos; `tests/integracion/test_destinos.py` (12 pruebas) y `test_transaccion.py` comprueban equivalencia y corte atómico de CSV. Verde; B20/B21 están aprobadas | En el plan, citar también `test_cambio_detectado.py`, porque `test_destinos.py` solo no contiene la aserción de conteos; cambiar P13 a `pasa` | Ninguno |

Comandos reproducidos en este worktree limpio:

```text
uv run --python 3.12 pytest -q tests/e2e/test_cambio_detectado.py tests/unit/test_i18n.py tests/integracion/test_transaccion.py tests/integracion/test_seguridad.py tests/unit/test_configuracion.py tests/e2e/test_historial.py tests/unit/test_hash.py tests/integracion/test_destinos.py
# 244 passed in 5.47s

make test
# 827 passed in 14.80s; cobertura total 98 %; gitleaks sin secretos
```

## B38, B39 y B48

- **B38 no bloquea materialmente el criterio de salida.** Añade sistema visual, estructura y
  selector visible. NFR2 mide es/en y ausencia de texto en duro, ya cubiertos por P05. La propia
  tarjeta se presenta como deuda/preparación y no cambia comportamiento. Puede diferirse, con
  decisión del PO para cambiarla de fase antes del acta.
- **B39 no bloquea materialmente el criterio de salida.** Sus macros, estados no comunicados solo
  por color y columna visual de cambios mejoran accesibilidad/presentación, pero no forman parte
  del NFR2 medible ni del criterio operativo de F01. Encaja con la interfaz de F04 y puede
  diferirse por decisión del PO.
- **B48 no bloquea el producto ni los casos P.** Es un defecto del aviso de versión del kit en
  worktrees; el proyecto mantiene `avisar_version_kit=false`, y `make verificar test` funciona.
  Sí es deuda de proceso y comparte ciclo de publicación del kit con B49: la opción de menor
  coste es corregir B48 en la misma versión del kit que implemente B49. Si no se hace, el PO puede
  diferirla expresamente fuera de F01 conservando la mitigación.

Las tres continúan en `Backlog`; esta revisión no cambia estado, fase ni prioridad. Aunque no
bloquean materialmente el criterio de salida, siguen asignadas a F01: `make cierre-fase F01` las
enumerará como abiertas y el acta deberá cerrarlas o trasladarlas por decisión del PO.

## Observaciones de P11 que deben conservarse

P11 permanece `pasa con observaciones` bajo el criterio abreviado decidido por el PO, sin elevarlo
a cumplimiento pleno:

- criterio original: **NO CUMPLE**; se observaron 71 h 26 min, no 168 h;
- 21 ejecuciones correctas, 0 errores y 1 versión por origen, con 3 trabajos persistidos;
- faltaron 51 de 72 intervalos horarios por origen por periodos de sueño del equipo;
- no hubo un cambio posterior real en las fuentes: solo la primera publicación fue
  `ok_con_cambios`, por lo que esa detección real no se ejercitó;
- la evidencia no acredita una semana de operación ni continuidad ininterrumpida.

La automatización de P01/P12/P13 demuestra correctamente detección y conteos con fixtures. No
debe reescribirse como si subsanara la observación real que faltó en P11.

## Recomendación priorizada para el PO

1. **Autorizar y completar B49 primero.** Restablece la integridad de las notas de `v0.4.0` y
   habilita una fe de erratas sin tocar commit ni tag. Pedir que la misma publicación del kit
   incluya B48 reduce duplicación; si se mantiene separada, B48 va inmediatamente después.
2. **Ratificar en un único cambio documental P01/P05/P07/P08/P09/P10/P12/P13 como `pasa`.** No
   implementar código nuevo: conservar el resultado de `make test`, corregir la referencia
   compuesta de P13 y actualizar los ocho estados.
3. **Decidir el alcance de CE2/F01 sin borrar P11.** Recomendación: aceptar para F01 la evidencia
   automatizada de cambios (P01/P12/P13) junto con P11 abreviado, manteniendo sus observaciones en
   acta. Si el PO exige evidencia de un cambio posterior en una fuente real, crear una aceptación
   nueva y mantener F01 abierta; no prolongar ni reinterpretar B37.
4. **Diferir B38 y B39 a F04.** No son necesarias para P05 ni para datos fluyendo por las tres
   vías. El PO debe decidir el cambio de `FASE`; esta rama no lo hace.
5. **Cerrar o trasladar B48 antes del acta.** Recomendado: resolverla con la versión del kit de
   B49; alternativa: reubicarla como mantenimiento del kit con la mitigación documentada.
6. Con esas decisiones, ejecutar `make verificar test`, preparar el acta de F01 y conservar en
   ella el doble resultado de P11 y cualquier deuda trasladada.

