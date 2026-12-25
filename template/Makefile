.DEFAULT_GOAL := help
.PHONY: help setup check fix lock upgrade audit secrets

help: ## Show the commands
	@awk -F ':.*## ' '/^[a-z]+:.*## / { printf "%-10s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

setup: ## Install dependencies and Git hooks
	@test -e .git || { echo "Run 'git init' first: the hooks need a Git repository." >&2; exit 1; }
	@if test -f uv.lock; then uv sync --locked; else uv sync; fi
	uv run --locked pre-commit install --install-hooks

check: ## Check the lock file, code, dependencies and tests
	uv lock --check
	uv run --locked ruff format --check .
	uv run --locked ruff check .
	uv run --locked ty check
	uv run --locked vulture
	@uv run --locked vulture --verbose | grep '^Scanning: ' >/dev/null || { echo "vulture has read no files" >&2; exit 1; }
	uv run --locked deptry src
	@uv run --locked deptry src 2>&1 | grep 'Scanning [1-9]' >/dev/null || { echo "deptry has read no files" >&2; exit 1; }
	uv run --locked pytest

fix: ## Format the code and apply safe lint fixes
	uv run --locked ruff check --fix .
	uv run --locked ruff format .

lock: ## Update uv.lock after a change in pyproject.toml
	uv lock

upgrade: ## Upgrade all dependencies
	uv lock --upgrade

audit: ## Check every locked package for known vulnerabilities
	uv run --locked python scripts/audit.py uv.lock

secrets: ## Search the whole Git history for secrets
	uv run --locked pre-commit run gitleaks-history --hook-stage manual --all-files
