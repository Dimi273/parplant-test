# Makefile
.PHONY: help install sync lint format clean setup dev verify test test-unit test-integration migrate db-reset

# Colors
GREEN  := \033[0;32m
YELLOW := \033[0;33m
RED    := \033[0;31m
BLUE   := \033[0;34m
NC     := \033[0m

help:
	@echo "$(GREEN)Parlant Platform - Development Commands$(NC)"
	@echo ""
	@echo "$(YELLOW)Setup:$(NC)"
	@echo "  make setup          - Run automated setup script"
	@echo "  make install        - Install dependencies with UV"
	@echo "  make sync           - Sync workspace after changes"
	@echo "  make verify         - Verify setup is correct"
	@echo ""
	@echo "$(YELLOW)Development:$(NC)"
	@echo "  make dev            - Start development services (postgres, redis)"
	@echo "  make test           - Run all tests"
	@echo "  make test-unit      - Run unit tests only"
	@echo "  make test-integration - Run integration tests only"
	@echo "  make lint           - Run linters"
	@echo "  make format         - Format code"
	@echo ""
	@echo "$(YELLOW)Database:$(NC)"
	@echo "  make migrate        - Run database migrations"
	@echo "  make db-reset       - Reset database (⚠️  DELETES DATA!)"
	@echo ""
	@echo "$(YELLOW)Services:$(NC)"
	@echo "  make crm            - Start CRM service"
	@echo "  make agent          - Start Agent service"
	@echo "  make up             - Start all services"
	@echo "  make down           - Stop all services"
	@echo "  make logs           - View service logs"
	@echo ""
	@echo "$(YELLOW)Utilities:$(NC)"
	@echo "  make clean          - Clean build artifacts"
	@echo ""
	@echo "$(BLUE)Documentation:$(NC)"
	@echo "  - Setup Guide:    docs/setup/README.md"
	@echo "  - Quick Start:    docs/setup/QUICKSTART.md"
	@echo "  - Troubleshooting: docs/setup/TROUBLESHOOTING.md"

install:
	@echo "$(YELLOW)📦 Installing dependencies with UV...$(NC)"
	@if ! command -v uv &> /dev/null; then \
		echo "$(RED)UV not found. Installing...$(NC)"; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	fi
	uv sync --all-packages
	@echo "$(GREEN)✓ Dependencies installed$(NC)"
	uv run pre-commit install --install-hooks
	uv run pre-commit install --hook-type commit-msg
	@echo "$(GREEN)✓ Pre-commit hooks installed$(NC)"

sync:
	@echo "$(YELLOW)🔄 Syncing workspace...$(NC)"
	uv sync --all-packages
	@echo "$(GREEN)✓ Workspace synced$(NC)"

lint:
	@echo "$(YELLOW)🔍 Running linters...$(NC)"
	uv run pylint packages/ services/
	@echo "$(GREEN)✓ Linting completed$(NC)"

format:
	@echo "$(YELLOW)✨ Formatting code...$(NC)"
	uv run black packages/ services/
	uv run isort packages/ services/
	@echo "$(GREEN)✓ Code formatted$(NC)"
clean:
	@echo "$(YELLOW)🧹 Cleaning workspace...$(NC)"
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .coverage htmlcov/ dist/ build/
	@echo "$(GREEN)✓ Workspace cleaned$(NC)"

setup:
	@echo "$(YELLOW)🚀 Running automated setup...$(NC)"
	@if [ -f scripts/setup/setup.sh ]; then \
		bash scripts/setup/setup.sh; \
	else \
		echo "$(RED)Setup script not found!$(NC)"; \
		exit 1; \
	fi

dev:
	@echo "$(YELLOW)🔧 Starting development services...$(NC)"
	bash scripts/dev/start-services.sh || docker-compose up -d postgres redis
	@echo "$(GREEN)✓ Development services started$(NC)"
	@echo "$(BLUE)PostgreSQL: localhost:5432$(NC)"
	@echo "$(BLUE)Redis:      localhost:6379$(NC)"

verify:
	@echo "$(YELLOW)✅ Verifying setup...$(NC)"
	@if [ -f scripts/setup/verify.sh ]; then \
		bash scripts/setup/verify.sh; \
	else \
		echo "$(YELLOW)Verification script not found, skipping$(NC)"; \
	fi

test:
	@echo "$(YELLOW)🧪 Running all tests...$(NC)"
	uv run pytest
	@echo "$(GREEN)✓ Tests completed$(NC)"

test-unit:
	@echo "$(YELLOW)🧪 Running unit tests...$(NC)"
	uv run pytest -m unit
	@echo "$(GREEN)✓ Unit tests completed$(NC)"

test-integration:
	@echo "$(YELLOW)🧪 Running integration tests...$(NC)"
	uv run pytest -m integration
	@echo "$(GREEN)✓ Integration tests completed$(NC)"

migrate:
	@echo "$(YELLOW)📊 Running database migrations...$(NC)"
	python -m alembic upgrade head
	@echo "$(GREEN)✓ Migrations completed$(NC)"

db-reset:
	@echo "$(RED)⚠️  WARNING: This will DELETE all data!$(NC)"
	@read -p "Are you sure? (yes/no): " confirm; \
	if [ "$$confirm" = "yes" ]; then \
		echo "$(YELLOW)Resetting database...$(NC)"; \
		docker-compose down -v; \
		docker-compose up -d postgres redis; \
		sleep 10; \
		python -m alembic upgrade head; \
		echo "$(GREEN)✓ Database reset completed$(NC)"; \
	else \
		echo "$(BLUE)Database reset cancelled$(NC)"; \
	fi

up:
	@echo "$(YELLOW)🚀 Starting all services...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)✓ All services started$(NC)"

down:
	@echo "$(YELLOW)⏹  Stopping all services...$(NC)"
	docker-compose down
	@echo "$(GREEN)✓ All services stopped$(NC)"

logs:
	@echo "$(YELLOW)📋 Service logs (Ctrl+C to exit)...$(NC)"
	docker-compose logs -f

agent:
	@echo "$(YELLOW)🤖 Starting Agent service...$(NC)"
	docker-compose up -d agent-service --build
	@echo "$(GREEN)✓ Agent service running$(NC) at http://localhost:8002"

crm:
	@echo "$(YELLOW)👥 Starting CRM service...$(NC)"
	docker-compose up -d crm-service --build
	@echo "$(GREEN)✓ CRM service running$(NC) at http://localhost:8003"
