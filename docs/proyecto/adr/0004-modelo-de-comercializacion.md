# ADR-0004 — Modelo de comercialización: licencias por escala de uso (personal / empresarial)

- **Fecha:** 2026-09-18
- **Estado:** aceptada (sustituye la orientación open-core registrada inicialmente)

## Contexto

El roadmap contempla comercializar el producto (Fase 6, SaaS opcional). El sector opera mayoritariamente con suscripciones cloud segmentadas por features o por volumen (Browse AI, Octoparse, Fivetran). La apuesta de este producto es local-first con **todas las funciones disponibles para cualquier usuario**, y el PO quiere evitar explícitamente la división de funcionalidades por pago: fragmenta la experiencia y añade impuesto de desarrollo (feature-flags, ediciones, soporte diferenciado). La orientación open-core registrada inicialmente en este ADR queda así sustituida; si el núcleo se publica como open source es una cuestión independiente que no bloquea nada y se decidirá antes de la Fase 6.

## Opciones consideradas

- **A. Open-core con features premium** — estándar del sector (Airbyte, n8n) / contras: divide features por pago; la frontera core/premium es costosa de mantener siendo una sola persona.
- **B. Suscripción cloud pura** — ingreso recurrente / contras: contradice la propuesta local-first.
- **C. Licenciamiento clásico por escala de uso** — un único producto completo; la única frontera es el tamaño del uso.

## Decisión

**Opción C (ampliada el 2026-09-18): licenciamiento clásico por escala de uso.**

- **Uso personal**: monousuario, hasta **20 fuentes** registradas.
- **Uso empresarial**: más de **20 fuentes**, mediante licencia de pago, e incluye **gestión de usuarios, roles y permisos** — funcionalidad de equipo que carece de sentido en uso individual.
- **Sin ediciones capadas**: el motor de ingesta y todas las capacidades del producto son idénticas en ambas; la empresarial *añade* lo que el uso en equipo exige (multiusuario), no recorta nada del personal.
- **Orden de desarrollo**: la versión personal es el desarrollo inicial (Fases 1–5, sin autenticación); la capa de usuarios/roles se construye en la Fase 6.

El precio y los términos concretos de la licencia empresarial se definen cuando haya usuarios reales (Fase 4+).

## Consecuencias

- El límite debe ser **fácil de aplicar y transparente**: contador de orígenes con aviso amistoso al acercarse a 20; sin trucos hostiles de bloqueo.
- **Qué cuenta para el límite (decisión del PO, 2026-09-18)**: todos los orígenes **excepto los eliminados** — los pausados cuentan, porque ocupan la relación de uso aunque no se ingieran.
- El desarrollo evita el patrón de ediciones capadas y feature-flags por licencia; la única diferencia estructural (multiusuario) queda concentrada en la Fase 6, en módulos acotados (autenticación, roles, permisos).
- La arquitectura no debe cerrar la puerta al multiusuario (p. ej., toda escritura pasa por servicios que después puedan llevar contexto de usuario), pero tampoco lo implementa antes de tiempo.
- El modelo de datos ya cuenta orígenes, así que la métrica de "orígenes activos" es trivial de exponer.
- La Fase 6 (SaaS) queda como canal adicional; el licenciamiento por escala aplica igual en local que en la nube.
- Revisar el umbral de 20 fuentes con datos reales de uso, para confirmar que es el punto natural entre uso personal y profesional.
