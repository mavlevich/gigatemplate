.DEFAULT_GOAL := help
.PHONY: help setup check lint test-template test-gates test-image fix lock upgrade audit secrets

help: ## Show the commands
	@awk -F ':.*## ' '/^[a-z-]+:.*## / { printf "%-14s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

setup: ## Install dependencies and Git hooks
	uv sync --locked
	uv run --locked pre-commit install --install-hooks

check: lint test-template test-gates ## Run lint, types and all tests

lint: ## Check the code of the template itself
	uv lock --check
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	uv run --locked ty check
	uv run --locked vulture
	@uv run --locked vulture --verbose | grep '^Scanning: ' >/dev/null || { echo "vulture has read no files" >&2; exit 1; }

test-template: ## Create projects, check and update them
	uv run --locked pytest -m "not gates and not image"

test-gates: ## Break projects on purpose and expect failures
	uv run --locked pytest -m gates

test-image: ## Build and run the Docker image of a new API, needs Docker
	uv run --locked pytest -m image

fix: ## Format the code and apply safe lint fixes
	uv run --locked ruff check --fix .
	uv run --locked ruff format .

lock: ## Update both lock files after a change of dependencies
	uv lock
	uv run --locked python scripts/create_project.py

upgrade: ## Upgrade all dependencies
	uv lock --upgrade
	uv run --locked python scripts/create_project.py --upgrade

audit: ## Check packages of the template and of the tested projects
	uv run --locked python template/scripts/audit.py uv.lock tests/example-projects/*/uv.lock

secrets: ## Search the whole Git history for secrets
	uv run --locked pre-commit run gitleaks-history --hook-stage manual --all-files
