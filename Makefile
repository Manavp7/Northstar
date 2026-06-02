.DEFAULT_GOAL := help
SHELL := /bin/bash

PYTHON ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
PY := $(VENV)/bin/python
UVICORN := $(VENV)/bin/uvicorn

.PHONY: help
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

$(VENV): ## Create the virtualenv
	$(PYTHON) -m venv $(VENV)

.PHONY: install
install: $(VENV) ## Install the platform (editable) with dev extras
	$(PIP) install -U pip
	$(PIP) install -e ".[dev]"

.PHONY: install-infra
install-infra: $(VENV) ## Install optional infra clients (pg, redis, s3, mlflow, prefect)
	$(PIP) install -e ".[infra]"

.PHONY: infra-up
infra-up: ## Start dev infra (Postgres+pgvector, MinIO, Redis, MLflow)
	docker compose -f platform/docker-compose.yml up -d

.PHONY: infra-down
infra-down: ## Stop dev infra
	docker compose -f platform/docker-compose.yml down

.PHONY: factory
factory: ## Run the Factory (Engine #1) API
	$(UVICORN) factory.api.main:app --reload --port $${FACTORY_PORT:-8001}

.PHONY: brain
brain: ## Run the Brain (Engine #2) API
	$(UVICORN) brain.api.main:app --reload --port $${BRAIN_PORT:-8002}

.PHONY: test
test: ## Run the test suite
	$(VENV)/bin/pytest -q

.PHONY: lint
lint: ## Lint with ruff
	$(VENV)/bin/ruff check .

.PHONY: fmt
fmt: ## Auto-format with ruff
	$(VENV)/bin/ruff format .
	$(VENV)/bin/ruff check --fix .

.PHONY: eval-gate
eval-gate: ## Run the eval-as-gate check (used in CI)
	$(PY) -m eval.run_gate

.PHONY: redteam
redteam: ## Run the prompt-injection / red-team safety harness
	$(PY) -m security.redteam

.PHONY: gpu-smoke
gpu-smoke: ## Validate one real NIM end-to-end (requires NORTHSTAR_MODE=real + a GPU)
	$(PY) -m runbooks.gpu_smoke

.PHONY: golden-path
golden-path: ## Run the weld-QC golden path end-to-end (mock by default)
	$(PY) -m runbooks.golden_path

.PHONY: demo
demo: ## Run the full closed-loop demo (factory -> brain -> feedback)
	$(PY) -m runbooks.closed_loop_demo

.PHONY: distill
distill: ## Run the distillation (Engine #3) demo: teacher -> edge students
	$(PY) -m runbooks.distill_demo

.PHONY: frontend-install
frontend-install: ## Install frontend npm dependencies
	cd frontend && npm install

.PHONY: frontend-dev
frontend-dev: ## Run the frontend Vite dev console
	cd frontend && npm run dev

.PHONY: frontend-build
frontend-build: ## Build the production-ready frontend console
	cd frontend && npm run build

.PHONY: frontend-test
frontend-test: ## Run the frontend unit tests (vitest)
	cd frontend && npm test

