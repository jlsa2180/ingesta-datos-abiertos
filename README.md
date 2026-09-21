# Ingesta de datos abiertos

Plataforma local (local-first) para registrar fuentes de datos abiertos —APIs, ficheros publicados y tablas web— y mantenerlas sincronizadas, consolidadas y explicadas sin escribir código.

## Estado

Fase actual y versión: ver [docs/proyecto/README.md](docs/proyecto/README.md).

## Requisitos

- Python 3.12+ y [`uv`](https://docs.astral.sh/uv/)
- `make`

## Puesta en marcha

```bash
cp .env.example .env
make setup
make run
```

## Desarrollo

| Comando | Qué hace |
|---|---|
| `make lint` | Linter + formato |
| `make test-rapido` | Tests unitarios |
| `make test` | Lo mismo que el CI |
| `make run` | Arranca en local |
| `make verificar` | Seguimiento + atlas + formato de commits |
| `make estado` | Qué toca ahora, bloqueos y avisos |
| `make inicio-dia` / `make fin-dia` | Daily de inicio y de cierre |
| `make help` | Todos los comandos |

## Cómo contribuir

1. Mira qué toca en `make estado` → [docs/proyecto/ESTADO.md](docs/proyecto/ESTADO.md).
2. Crea una rama `feat/BXX-slug` y pon la tarjeta *En curso*.
3. Commits `tipo(BXX): …` (obligatorio; el hook `commit-msg` lo exige).
4. `make verificar test` en verde → tarjeta *En revisión*.

El proceso completo está en [docs/proceso/](docs/proceso/). Para orientarte en el código, empieza por [AGENTS.md](AGENTS.md) y [docs/atlas/INDEX.md](docs/atlas/INDEX.md).

## Licencia

Por definir (ver `docs/proyecto/adr/0004-modelo-de-comercializacion.md`).
