.DEFAULT_GOAL := help

.PHONY: help install install-dev test test-cov lint format type-check security build clean pre-commit docs

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	awk 'BEGIN{FS=":.*?## "};{printf "\033[36m%-22s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	uv pip install -e .

install-dev: ## Install all development dependencies and pre-commit hooks
	uv pip install -e ".[dev,docs]" && pre-commit install

test: ## Run tests
	pytest

test-cov: ## Run tests with coverage report
	pytest --cov --cov-report=html --cov-report=term-missing

test-mutation: ## Run mutation testing with mutmut
	mutmut run && mutmut results

test-fuzz: ## Run fuzz testing (60 seconds timeout)
	python tests/fuzzing/run_all.py --timeout 60

lint: ## Run Ruff linter
	ruff check src/ tests/

format: ## Run Ruff formatter
	ruff format src/ tests/

type-check: ## Run mypy type checking
	mypy src/

security: ## Run Bandit security scan
	bandit -r src/ -c pyproject.toml

build: ## Build distribution package
	python -m build

clean: ## Remove build artifacts and cache
	@echo "Cleaning build artifacts..."
	rm -rf dist/ build/ *.egg-info .pytest_cache .mypy_cache htmlcov/ .ruff_cache/
	rm -rf .coverage coverage.xml .nox/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "Clean complete!"

docker-build: ## Build production Docker image
	docker build --target production -t dml-nexus:latest ./docker

docker-dev: ## Build development Docker image
	docker build --target development -t dml-nexus:dev ./docker

docker-minimal: ## Build minimal Alpine Docker image
	docker build --target minimal -t dml-nexus:alpine ./docker

docker-all: ## Build all Docker images
	docker build --target production -t dml-nexus:latest ./docker
	docker build --target development -t dml-nexus:dev ./docker
	docker build --target minimal -t dml-nexus:alpine ./docker

docker-push: ## Push Docker images to registry
	docker push dml-nexus:latest
	docker push dml-nexus:dev
	docker push dml-nexus:alpine

docker-clean: ## Remove all DML Nexus Docker images
	docker images | grep dml-nexus | awk '{print $$3}' | xargs -r docker rmi -f

pre-commit: ## Run pre-commit on all files
	pre-commit run --all-files

docs: ## Serve documentation locally
	mkdocs serve

docs-man: ## Generate man pages (Linux/macOS only)
	@if command -v click-man > /dev/null 2>&1; then \
		click-man dml-nexus --target man/; \
		echo "✅ Man pages generated in man/"; \
	else \
		echo "⚠️  click-man not installed. Install with: pip install click-man"; \
		echo "⚠️  Man pages will be auto-generated in CI/CD"; \
	fi

nox: ## Run full nox test suite
	nox

release-dry: ## Dry run for release build
	python -m build && twine check dist/*

init: ## Initialize DML Nexus development environment
	@echo "Setting up DML Nexus development environment..."
	uv pip install -e ".[dev,docs]"
	pre-commit install
	@echo "Development environment ready!"

# Windows-specific commands (using PowerShell)
install-win: ## Install on Windows
	powershell -Command "uv pip install -e ."

install-dev-win: ## Install dev dependencies on Windows
	powershell -Command "uv pip install -e \".[dev,docs]\" ; pre-commit install"

clean-win: ## Clean on Windows
	powershell -Command "Remove-Item -Recurse -Force dist, build, *.egg-info, .pytest_cache, .mypy_cache, htmlcov -ErrorAction SilentlyContinue"
