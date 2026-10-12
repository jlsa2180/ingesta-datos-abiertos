# Comandos del KIT (gestionado: `make actualizar-kit` lo sobrescribe; no lo edites aquí).
PY ?= python3
SEG = $(PY) scripts/seguimiento.py
.PHONY: panel despachar ramas verificar tablero estado metricas ids tarjeta adr inicio-dia fin-dia release fe-erratas cierre-fase \
        respaldo probar-restauracion atlas atlas-check atlas-cambios ganchos ganchos-estado \
        actualizar-kit registrar-kit version-kit github-activar github-configurar github-estado

# --- Seguimiento ---
panel: ## Panel del PO: qué te toca decidir hoy y con qué comando se ejecuta
	$(SEG) panel

verificar: ## Todo lo que bloquea una entrega: seguimiento + atlas + formato de commits
	$(SEG) verificar
	$(PY) scripts/atlas.py --check

tablero: ## Regenera docs/proyecto/backlog.md desde las tarjetas
	$(SEG) tablero

estado: ## Regenera ESTADO.md (qué toca ahora) y METRICAS.md (indicadores)
	$(SEG) estado

metricas: ## Regenera METRICAS.md: avance/retraso, flujo, bloqueos, calidad, IA, riesgos
	$(SEG) metricas

ids: ## Siguientes IDs libres (B, ADR, D, O, CE, NFR, R, P)
	$(SEG) ids

tarjeta: ## Nueva tarjeta: make tarjeta T="Título"  (T="bug: …" crea un defecto)
	$(SEG) nueva-tarjeta "$(T)"

adr: ## Nuevo ADR: make adr T="Título"
	$(SEG) nuevo-adr "$(T)"

# --- Daily ---
inicio-dia: ## Daily de inicio: foto, cambios desde el último cierre, indicadores y plan del día
	$(SEG) inicio-dia

fin-dia: ## Daily de cierre: movimientos, commits, plan vs realizado y mañana
	$(SEG) fin-dia

registrar-dia: ## Registra y respalda el diario: make registrar-dia M=inicio|fin
	$(SEG) commit-diario $(M)

aprobar: ## Solo el PO: cierra una tarjeta aprobada: make aprobar B=B02 [FUSIONAR=1] [SUBIR=1]
	$(SEG) aprobar $(B) $(if $(FUSIONAR),--fusionar) $(if $(SUBIR),--subir)

# --- Entregas ---
release: ## Publica: make release V=0.1.0 (CHANGELOG desde tarjetas Hecho)
	$(SEG) release $(V)

fe-erratas: ## Corrige las notas de una versión ya etiquetada: make fe-erratas V=0.4.0 (bloque idempotente)
	$(SEG) fe-erratas $(V)

cierre-fase: ## Cierra fase: make cierre-fase F=F01 (histórico, mapa de cambios, métricas, borrador de acta)
	$(SEG) cierre-fase $(F)

# --- Ramas ---
ramas: ## Ramas vivas frente a integradas: make ramas [LIMPIAR=1] (solo borra las integradas, en local)
	$(SEG) ramas $(if $(LIMPIAR),--limpiar)

# --- Respaldo ---
respaldo: ## Empuja todas las ramas y tags a los remotos de respaldo
	$(SEG) respaldo

probar-restauracion: ## Clona desde el respaldo, comprueba que funciona y lo registra
	$(SEG) probar-restauracion

# --- Atlas de código ---
atlas: ## Regenera el inventario del atlas (docs/atlas/generado/)
	$(PY) scripts/atlas.py

atlas-check: ## Comprobaciones del atlas (incluidas en verificar)
	$(PY) scripts/atlas.py --check

atlas-cambios: ## Rutas cambiadas respecto a main, agrupadas por subsistema
	$(PY) scripts/atlas.py --cambios $(or $(REF),origin/main)

# --- Despacho a los otros roles de IA ---
despachar: ## Envía un mensaje a un rol: make despachar R=rol P=fichero MODELO=... [MODO=completa|grande] [SIMULAR=1]
	$(PY) scripts/despachar.py $(R) $(P) $(if $(MODO),--modo "$(MODO)") \
	  $(if $(SIMULAR),--simular) $(if $(MODELO),--modelo "$(MODELO)")

# --- Ganchos de git (valen para cualquier agente o editor) ---
ganchos: ## Activa los ganchos de git de este clon (commit-msg, pre-commit, pre-push)
	$(SEG) ganchos

ganchos-estado: ## Dice si los ganchos están activos en este clon
	$(SEG) ganchos estado

# --- Kit ---
actualizar-kit: ## Trae la última versión del kit (ORIGEN=ruta/url opcional)
	$(PY) scripts/kit.py actualizar $(ORIGEN)

registrar-kit: ## Registra la actualización del kit (commit de los ficheros gestionados)
	$(PY) scripts/kit.py registrar

version-kit: ## Versión del kit instalada
	$(PY) scripts/kit.py version

# --- GitHub (opcional) ---
github-activar: ## Copia CI, plantilla de PR, CODEOWNERS y Dependabot a .github/
	$(PY) scripts/github.py activar

github-configurar: ## Crea/conecta el repo y protege main: make github-configurar REPO=usuario/nombre [PUBLICO=1] [SIMULAR=1]
	$(PY) scripts/github.py configurar $(REPO) $(if $(PUBLICO),--publico) $(if $(SIMULAR),--simular)

github-estado: ## Remoto, reglas de main y últimas ejecuciones del CI
	$(PY) scripts/github.py estado
