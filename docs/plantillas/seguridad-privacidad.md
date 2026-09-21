# Seguridad y privacidad — [Nombre del proyecto]

> **Fecha:** AAAA-MM-DD · **Estado:** borrador / aprobado · **Ámbito:** proyecto

<!-- Copiar a proyecto/seguridad-privacidad.md. Obligatorio si hay datos personales o exposición a internet. -->

## Activos y datos

| Dato / activo | Clasificación | Personal (sí/no) | Dónde vive | Retención |
|---|---|---|---|---|
|  | público / interno / confidencial |  |  |  |

## Modelo de amenazas ligero (STRIDE)

| Amenaza | Dónde aplica | Mitigación | Tarjeta / NFR |
|---|---|---|---|
| Suplantación (Spoofing) |  |  |  |
| Manipulación (Tampering) |  |  |  |
| Repudio |  |  |  |
| Fuga de información |  |  |  |
| Denegación de servicio |  |  |  |
| Elevación de privilegios |  |  |  |

## Privacidad (si hay datos personales)

| Aspecto | Respuesta |
|---|---|
| Base legal del tratamiento |  |
| Minimización (qué NO se recoge) |  |
| Derechos del usuario (acceso, borrado) | cómo se ejercen |
| Encargados / terceros que reciben datos |  |
| Transferencias fuera de la UE |  |

## Controles

- [ ] Secretos en variables de entorno o gestor de secretos; escaneo en CI
- [ ] Autenticación y autorización definidas (quién puede qué)
- [ ] Cifrado en tránsito (TLS) y en reposo si hay datos sensibles
- [ ] Dependencias con escaneo de vulnerabilidades
- [ ] Logs sin datos personales ni secretos
- [ ] Backups probados (ver `runbook.md`)
