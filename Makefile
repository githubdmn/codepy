VENV   := .venv
PY     := $(VENV)/bin/python
PIP    := $(VENV)/bin/pip
RUFF   := $(VENV)/bin/ruff
MYPY   := $(VENV)/bin/mypy
PYTEST := $(VENV)/bin/pytest
MDFORMAT := $(VENV)/bin/mdformat

.PHONY: help setup lint lint-md format format-md test run clean dev-fastapi

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-14s %s\n", $$1, $$2}'

setup: ## Create venv and install deps (editable, with dev extras)
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"
	$(PIP) install -e "./03-web/fastapi/fastapi-fundamentals[dev]"

lint: lint-md ## Run ruff + mypy + mdformat check
	$(RUFF) check .
	@if find . -name '*.py' -not -path './$(VENV)/*' -not -path './.git/*' | grep -q .; then \
		$(MYPY) .; \
	else \
		echo "mypy: no Python files yet, skipping"; \
	fi

lint-md: ## Check Markdown formatting in docs/ (except docs/readme.md)
	$(MDFORMAT) --check docs/notes docs/history

format: ## Format with ruff
	$(RUFF) format .

format-md: ## Format Markdown in docs/ (except docs/readme.md)
	$(MDFORMAT) docs/notes docs/history

test: ## Run pytest (ignore exit code 5 = "no tests collected")
	$(PYTEST) || [ $$? -eq 5 ]

run: ## List the targets configured in run.py
	$(PY) run.py

clean: ## Remove caches
	rm -rf .ruff_cache .mypy_cache .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +

dev-fastapi: ## Run the fastapi-fundamentals dev server
	$(VENV)/bin/fastapi dev ./03-web/fastapi/fastapi-fundamentals/src/fastapi_fundamentals/main.py
