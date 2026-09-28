# Comandos del PROYECTO (este fichero es tuyo: el kit no lo toca al actualizar).
# Stack: uv + ruff + pytest (definicion-tecnica.md §Stack). Los comandos del kit
# (seguimiento, atlas, daily, métricas…) viven en kit.mk.
.PHONY: help setup lint format test-rapido test secretos run grabar-fixture carga

help: ## Lista los comandos
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

setup: ## Instala dependencias (uv sync) y activa los ganchos de git del kit (make ganchos)
	uv sync
	$(MAKE) ganchos

lint: ## Linter + formatter en modo comprobación
	uv run ruff check .
	uv run ruff format --check .

format: ## Aplica el formato
	uv run ruff format .

test-rapido: ## Solo tests unitarios (< 30 s)
	uv run pytest tests/unit -q

test: secretos ## Todas las pruebas automáticas (escaneo de secretos + cobertura)
	uv run pytest --cov=src/ingesta --cov-report=term-missing

secretos: ## Escanea el historial Git completo en busca de secretos (gitleaks v8.21.2, redactado)
	uv run python tools/gitleaks.py detectar

run: ## Arranca la aplicación en local
	uv run uvicorn ingesta.composicion:app --reload

grabar-fixture: ## Graba una respuesta real: make grabar-fixture FUENTE=worldbank
	uv run python -m ingesta.herramientas.grabar_fixture $(FUENTE)

carga: ## Prueba de carga manual (F03, P06)
	@echo "Se implementa en F03 (P06)"

include kit.mk
