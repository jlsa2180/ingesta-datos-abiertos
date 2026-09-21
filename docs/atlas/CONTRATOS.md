# Contratos e invariantes

> **Fecha:** AAAA-MM-DD · **Estado:** vivo · **Ámbito:** código del proyecto

Reglas que el código debe cumplir siempre: formatos de datos, idempotencia, orden, seguridad, compatibilidad de esquemas. Romper un contrato es un hallazgo **BLOQUEANTE** en revisión.

## Catálogo

| ID | Contrato | Dónde se hace cumplir | Probado por | Riesgo |
|---|---|---|---|---|
| CONTRACT-[nombre] |  | `ruta:línea` | tests/… | alto |

## CONTRACT-[nombre]

- ID: CONTRACT-[nombre]
- RUTA: src/…
- ENUNCIADO: la regla en una frase verificable
- POR-QUE: ADR-… / NFR… / requisito legal
- SE-HACE-CUMPLIR-EN: validación, tipo, restricción de BD… (`ruta:línea`)
- PROBADO-POR: tests/…
- SI-SE-ROMPE: consecuencia
- VERIFICADO: AAAA-MM-DD
