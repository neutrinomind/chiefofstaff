.PHONY: help setup install-hooks dev dev-down test test-unit test-watch test-cov lint format type-check clean

CYAN := \033[36m
GREEN := \033[32m
RESET := \033[0m

help:
	@echo "$(CYAN)Financial Operations Platform - Development$(RESET)"
	@echo ""
	@echo "  Setup & Install:"
	@echo "    make setup          Install dependencies and tools"
	@echo "    make install-hooks  Set up git hooks"
	@echo ""
	@echo "  Development:"
	@echo "    make dev            Start local environment"
	@echo "    make dev-down       Stop local environment"
	@echo ""
	@echo "  Testing:"
	@echo "    make test           Run all tests"
	@echo "    make test-unit      Run unit tests only"
	@echo "    make test-watch     Watch tests (requires pytest-watch)"
	@echo "    make test-cov       Run tests with coverage report"
	@echo ""
	@echo "  Code Quality:"
	@echo "    make lint           Check code quality"
	@echo "    make format         Auto-format code"
	@echo "    make type-check     Run type checking"
	@echo ""
	@echo "  Cleanup:"
	@echo "    make clean          Remove Python cache files"
	@echo ""

# ==================== SETUP ====================

setup:
	@echo "$(CYAN)Setting up development environment...$(RESET)"
	@PY_BIN="$$(command -v python3.11 2>/dev/null || command -v python3)"; \
	$$PY_BIN -c "import sys; sys.exit(0 if sys.version_info[:2]>=(3,11) else 1)" || { echo "Python 3.11+ required (install python3.11 or use python3 >= 3.11)"; exit 1; }; \
	echo "Using $$PY_BIN for venv"; \
	$$PY_BIN -m venv .venv
	@echo "$(GREEN)✓ Virtual environment created$(RESET)"
	. .venv/bin/activate && pip install --upgrade pip
	. .venv/bin/activate && pip install poetry
	. .venv/bin/activate && poetry install
	@echo "$(GREEN)✓ Dependencies installed$(RESET)"
	@echo ""
	@echo "$(CYAN)Next steps:$(RESET)"
	@echo "  source .venv/bin/activate"
	@echo "  make install-hooks"
	@echo "  make test"

install-hooks:
	@echo "$(CYAN)Installing git hooks...$(RESET)"
	. .venv/bin/activate && pre-commit install
	@echo "$(GREEN)✓ Git hooks installed$(RESET)"

# ==================== DEVELOPMENT ====================

dev:
	@echo "$(CYAN)Starting local development environment...$(RESET)"
	docker-compose -f docker-compose.yml up -d
	@echo "$(GREEN)✓ Environment ready$(RESET)"
	@echo "  Services available at:"
	@echo "    - API: http://localhost:8000"
	@echo "    - Postgres: localhost:5432"
	@echo "    - Redis: localhost:6379"

dev-down:
	docker-compose -f docker-compose.yml down

# ==================== TESTING ====================

test:
	@echo "$(CYAN)Running all tests...$(RESET)"
	. .venv/bin/activate && pytest

test-unit:
	@echo "$(CYAN)Running unit tests...$(RESET)"
	. .venv/bin/activate && pytest -m unit

test-watch:
	@echo "$(CYAN)Watching tests for changes...$(RESET)"
	. .venv/bin/activate && ptw

test-cov:
	@echo "$(CYAN)Running tests with coverage...$(RESET)"
	. .venv/bin/activate && pytest --cov=libs --cov=services --cov=api --cov-report=html
	@echo "$(GREEN)✓ Coverage report: htmlcov/index.html$(RESET)"

# ==================== CODE QUALITY ====================

lint:
	@echo "$(CYAN)Checking code quality...$(RESET)"
	. .venv/bin/activate && flake8 libs services api
	@echo "$(GREEN)✓ Flake8 passed$(RESET)"
	. .venv/bin/activate && black --check libs services api
	@echo "$(GREEN)✓ Black check passed$(RESET)"
	. .venv/bin/activate && isort --check-only libs services api
	@echo "$(GREEN)✓ isort check passed$(RESET)"

format:
	@echo "$(CYAN)Formatting code...$(RESET)"
	. .venv/bin/activate && black libs services api
	. .venv/bin/activate && isort libs services api
	@echo "$(GREEN)✓ Code formatted$(RESET)"

type-check:
	@echo "$(CYAN)Running type checking...$(RESET)"
	. .venv/bin/activate && mypy libs/domain --ignore-missing-imports
	@echo "$(GREEN)✓ Type checking passed$(RESET)"

# ==================== CLEANUP ====================

clean:
	@echo "$(CYAN)Cleaning...$(RESET)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf htmlcov coverage.xml .coverage
	@echo "$(GREEN)✓ Clean complete$(RESET)"
