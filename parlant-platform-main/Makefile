# Makefile
.PHONY: help install sync lint format clean

# Colors
GREEN  := \033[0;32m
YELLOW := \033[0;33m
RED    := \033[0;31m
NC     := \033[0m

help:
	@echo "$(GREEN)Parlant Platform - Development Commands$(NC)"
	@echo ""
	@echo "$(YELLOW)Setup:$(NC)"
	@echo "  make install        - Install dependencies with UV"
	@echo "  make sync           - Sync workspace after changes"
	@echo ""
	@echo "$(YELLOW)Development:$(NC)"
	@echo "  make lint           - Run linters"
	@echo "  make format         - Format code"
	@echo ""
	@echo "$(YELLOW)Utilities:$(NC)"
	@echo "  make clean          - Clean build artifacts"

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

crm:
	@echo "$(YELLOW)🔍 Running CRM service...$(NC)"
	docker compose up -d crm-service -d --build
	@echo "$(GREEN)✓ CRM service running$(NC) at http://localhost:8003"
