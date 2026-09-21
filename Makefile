# Comandos del PROYECTO (este fichero es tuyo: el kit no lo toca al actualizar).
# Stack: uv + ruff + pytest (definicion-tecnica.md §Stack). Funcionan tras B19 (pyproject).
# Los comandos del kit (seguimiento, atlas, daily, métricas…) viven en kit.mk.
SIN_PY = echo "Sin pyproject.toml todavía: llega con B19"
.PHONY: help setup lint format test-rapido test run grabar-fixture carga

help: ## Lista los comandos
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

setup: ## Instala dependencias y hooks de git (pre-commit, commit-msg, pre-push)
	uv sync
	pre-commit install --hook-type pre-commit --hook-type commit-msg --hook-type pre-push

lint: ## Linter + formatter en modo comprobación
	@if [ -f pyproject.toml ]; then uv run ruff check . && uv run ruff format --check .; else $(SIN_PY); fi

format: ## Aplica el formato
	uv run ruff format .

test-rapido: ## Solo tests unitarios (< 30 s)
	@if [ -f pyproject.toml ]; then uv run pytest tests/unit -q; else $(SIN_PY); fi

test: ## Todas las pruebas automáticas (con cobertura)
	@if [ -f pyproject.toml ]; then uv run pytest --cov=src/ingesta --cov-report=term-missing; else $(SIN_PY); fi

run: ## Arranca la aplicación en local
	uv run uvicorn ingesta.web.app:app --reload

grabar-fixture: ## Graba una respuesta real: make grabar-fixture FUENTE=worldbank
	uv run python -m ingesta.herramientas.grabar_fixture $(FUENTE)

carga: ## Prueba de carga manual (F03, P06)
	@echo "Se implementa en F03 (P06)"

include kit.mk
