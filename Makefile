# Convenience targets for the insights-agent starter.

.PHONY: install dev-install lint test eval run-local deploy update delete smoke

install:
	pip install .

dev-install:
	pip install -e ".[dev]"

lint:
	ruff check insights_agent deployment tests
	ruff format --check insights_agent deployment tests

test:
	pytest -q

eval:
	adk eval insights_agent tests/eval/insights.evalset.json

run-local:
	adk web insights_agent

deploy:
	python -m deployment.deploy create

update:
	@test -n "$(RESOURCE_NAME)" || (echo "Set RESOURCE_NAME=projects/.../reasoningEngines/..."; exit 1)
	python -m deployment.deploy update --resource-name $(RESOURCE_NAME)

delete:
	@test -n "$(RESOURCE_NAME)" || (echo "Set RESOURCE_NAME=projects/.../reasoningEngines/..."; exit 1)
	python -m deployment.deploy delete --resource-name $(RESOURCE_NAME)

smoke:
	python -m deployment.smoke_remote --query "List the datasets I can access in the configured BigQuery project."
