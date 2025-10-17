# Define directories that should have virtual environments
VENV_DIRS := apps/api apps/ui packages/llm-chat-core

.PHONY: help clean venv-create venv-clean venv-recreate

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

venv-create: ## Create virtual environments in all target directories
	@echo "Creating virtual environments..."
	@for dir in $(VENV_DIRS); do \
		echo "Creating venv in $$dir..."; \
		cd $$dir && python -m venv .venv --upgrade-deps && cd - > /dev/null; \
	done
	@echo "Virtual environments created successfully!"

venv-clean: ## Remove virtual environments from all target directories
	@echo "Cleaning virtual environments..."
	@for dir in $(VENV_DIRS); do \
		if [ -d "$$dir/.venv" ]; then \
			echo "Removing venv in $$dir..."; \
			rm -rf "$$dir/.venv"; \
		fi; \
	done
	@echo "Virtual environments cleaned!"

venv-recreate: venv-clean venv-create ## Recreate all virtual environments (clean + create)

clean: ## Clean up build artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
