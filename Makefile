# Define directories that should have virtual environments
VENV_DIRS := apps/api apps/ui packages/llm-chat-core

.PHONY: help clean venv-create venv-clean venv-recreate deps-install compile-requirements

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

venv-create: ## Create virtual environments in all target directories
	@echo "Creating virtual environments..."
	@for dir in $(VENV_DIRS); do \
		echo "Creating venv in $$dir..."; \
		( cd $$dir && python -m venv .venv --upgrade-deps ; ) \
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

install: venv-create ## Install dependencies in all target directories
	@echo "Installing dependencies..."
	@for dir in $(VENV_DIRS); do \
		echo "Installing dependencies in $$dir..."; \
		( cd $$dir && \
		if [ -f .venv/bin/python ]; then \
			.venv/bin/python -m pip install -r dev-requirements.txt; \
		else \
			echo "Warning: No virtual environment found in $$dir. Run 'make venv-create' first."; \
		fi; ) \
	done
	@echo "Dependencies installed successfully!"

compile-requirements: ## Compile requirements.txt and dev-requirements.txt for all apps
	@echo "Compiling requirements files..."
	@for dir in $(VENV_DIRS); do \
		if [ -f "$$dir/pyproject.toml" ]; then \
			echo "Compiling requirements for $$dir..."; \
			echo "  - Production requirements..."; \
			uv pip compile $$dir/pyproject.toml -o $$dir/requirements.txt; \
			echo "  - Development requirements..."; \
			uv pip compile $$dir/pyproject.toml -o $$dir/dev-requirements.txt --extra=dev; \
		else \
			echo "Skipping $$dir (no pyproject.toml found)"; \
		fi; \
	done
	@echo "Requirements compilation completed!"

clean: ## Clean up build artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
