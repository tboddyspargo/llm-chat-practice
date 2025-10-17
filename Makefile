.PHONY: help install install-dev clean test lint format run-api run-ui run-all docker-build docker-up docker-down

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install all dependencies
	pip install -e packages/llm-chat-core
	pip install -r apps/api/requirements.txt
	pip install -r apps/ui/requirements.txt

install-dev: ## Install development dependencies
	pip install -e "packages/llm-chat-core[dev]"
	pip install -r apps/api/requirements.txt
	pip install -r apps/ui/requirements.txt
	pip install pre-commit
	pre-commit install

clean: ## Clean up build artifacts
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete

test: ## Run tests
	cd packages/llm-chat-core && python -m pytest tests/
	@echo "API and UI tests can be added here"

lint: ## Run linting
	cd packages/llm-chat-core && python -m flake8 src/
	cd packages/llm-chat-core && python -m mypy src/

format: ## Format code
	cd packages/llm-chat-core && python -m black src/ tests/
	cd packages/llm-chat-core && python -m isort src/ tests/
	cd apps/api && python -m black .
	cd apps/api && python -m isort .
	cd apps/ui && python -m black .
	cd apps/ui && python -m isort .

run-api: ## Run the FastAPI server
	cd apps/api && uvicorn main:app --reload --host 0.0.0.0 --port 8000

run-ui: ## Run the Streamlit UI
	cd apps/ui && streamlit run main.py --server.address=0.0.0.0 --server.port=8501

run-all: ## Run both API and UI (in background)
	cd apps/api && uvicorn main:app --host 0.0.0.0 --port 8000 &
	cd apps/ui && streamlit run main.py --server.address=0.0.0.0 --server.port=8501

docker-build: ## Build Docker images
	docker-compose build

docker-up: ## Start services with Docker Compose
	docker-compose up -d

docker-down: ## Stop Docker services
	docker-compose down

docker-logs: ## View Docker logs
	docker-compose logs -f

setup-env: ## Set up environment file
	cp .env.example .env
	@echo "Please edit .env file with your configuration"

dev-setup: setup-env install-dev ## Complete development setup
	@echo "Development environment ready!"
	@echo "1. Edit .env with your OpenAI API key"
	@echo "2. Run 'make run-api' in one terminal"
	@echo "3. Run 'make run-ui' in another terminal"
