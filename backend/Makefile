.PHONY: help install dev test lint format clean docker-up docker-down migrate

# Default target
help:
	@echo "Available commands:"
	@echo "  make install       - Install all dependencies"
	@echo "  make dev           - Run development server"
	@echo "  make test          - Run test suite"
	@echo "  make test-cov      - Run tests with coverage report"
	@echo "  make lint          - Run code linters"
	@echo "  make format        - Format code with black and isort"
	@echo "  make clean         - Clean up generated files"
	@echo "  make docker-up     - Start Docker containers"
	@echo "  make docker-down   - Stop Docker containers"
	@echo "  make migrate       - Run database migrations"

# Install dependencies
install:
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

# Run development server
dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
test:
	pytest

# Run tests with coverage
test-cov:
	pytest -v --cov=app --cov-report=html --cov-report=term-missing

# Run specific test file
test-file:
	pytest $(FILE) -v

# Run linters
lint:
	@echo "Running flake8..."
	flake8 app tests
	@echo "Running mypy..."
	mypy app
	@echo "Running pylint..."
	pylint app

# Format code
format:
	@echo "Running isort..."
	isort app tests
	@echo "Running black..."
	black app tests

# Check formatting without making changes
check-format:
	isort --check-only app tests
	black --check app tests

# Clean up
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf .mypy_cache
	rm -f test.db

# Docker commands
docker-up:
	cd .. && docker-compose up -d

docker-down:
	cd .. && docker-compose down

docker-build:
	cd .. && docker-compose build

docker-logs:
	cd .. && docker-compose logs -f backend

# Database migrations
migrate:
	alembic upgrade head

migrate-create:
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

migrate-down:
	alembic downgrade -1

# Development tools
shell:
	ipython

db-shell:
	psql postgresql://postgres:postgres@localhost:5432/pricecompare
