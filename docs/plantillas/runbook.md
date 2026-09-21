# Runbook — [Nombre del proyecto]

> **Fecha:** AAAA-MM-DD · **Estado:** borrador / aprobado · **Ámbito:** proyecto

<!-- Copiar a proyecto/runbook.md. Obligatorio antes del primer despliegue. -->

## Entornos

| Entorno | URL / host | Cómo se despliega | Quién tiene acceso |
|---|---|---|---|
| local | — | `make run` | equipo |
| producción |  |  |  |

## Release

1. `make verificar test` en verde en `main`.
2. `make release V=X.Y.Z` (CHANGELOG desde las tarjetas Hecho y `VERSION:` en cada una).
3. `git commit -am "chore(vX.Y.Z): release" && git tag -a vX.Y.Z -m "vX.Y.Z"` y push de la rama y los tags.
4. Despliegue: …
5. Verificación post-despliegue: health check + humo.

## Rollback

Pasos exactos para volver a la versión anterior (y a los datos, si hubo migraciones).

## Monitorización

| Qué se vigila | Umbral (NFR) | Dónde se ve | Alerta a |
|---|---|---|---|

## Backups

| Qué | Frecuencia | Dónde | Última restauración probada |
|---|---|---|---|

## Incidencias frecuentes

| Síntoma | Causa probable | Acción |
|---|---|---|

## Registro de incidentes

| Fecha | Impacto | Causa raíz | Acción / tarjeta |
|---|---|---|---|
