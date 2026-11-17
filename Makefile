# Evals del agente de finanzas. Todo con datos inventados (var/).
#   make test        tests (SDK simulado; sin red ni API)
#   make ci          lo que corre la CI: lint + tests + correctores deterministas (sin API)
#   make data        (re)crea las bases sintéticas «base» y «v2»
#   make references  regenera las soluciones de referencia (necesita Personal OS)
#   make eval        evals reales con la sesión de Claude Code (cupo de la suscripción, 0 € extra)
#                    MODEL=haiku|sonnet  SUITE=regression|capability  LABEL=…  TRIALS=1
#   make eval-passk  pass@3 / pass^3 en el subconjunto pequeño
#   make report      repuntúa ejecuciones guardadas sin llamar al modelo (LABEL=…)

MODEL ?= haiku
SUITE ?= capability
TRIALS ?= 1
LABEL ?= $(SUITE)-$(MODEL)

.PHONY: test lint ci data references eval eval-passk report

test:
	uv run pytest -q

lint:
	uv run ruff check . && uv run ruff format --check .

ci: lint test

data:
	uv run fa-data --all

references:
	uv run python -m finance_agent.evaluation.references

eval:
	@test -z "$$ANTHROPIC_API_KEY" || (echo "ANTHROPIC_API_KEY está definida: no se ejecuta (coste)"; exit 1)
	uv run fa-eval --suite $(SUITE) --model $(MODEL) --trials $(TRIALS) --label $(LABEL) --resume

eval-passk:
	@test -z "$$ANTHROPIC_API_KEY" || (echo "ANTHROPIC_API_KEY está definida: no se ejecuta (coste)"; exit 1)
	uv run fa-eval --suite capability --subset passk --trials 3 --model $(MODEL) --label passk-$(MODEL) --resume

report:
	uv run fa-eval --label $(LABEL) --report-only
