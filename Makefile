PYTHON ?= python3

.PHONY: help setup backend frontend test coverage lint build check clean

help:
	@printf '%s\n' \
		'Available commands:' \
		'  make help      List available commands' \
		'  make setup     Install frontend and backend development dependencies' \
		'  make backend   Start the backend development server' \
		'  make frontend  Start the frontend development server' \
		'  make test      Run frontend and backend tests' \
		'  make coverage  Run tests and generate coverage reports' \
		'  make lint      Lint frontend and backend code' \
		'  make build     Build the frontend for production' \
		'  make check     Run tests, lint, and the frontend build' \
		'  make clean     Remove build, coverage, and tool cache outputs'

setup:
	cd backend && $(PYTHON) -m venv .venv
	cd backend && .venv/bin/python -m pip install -e '.[dev]'
	cd frontend && npm ci

backend:
	cd backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

frontend:
	cd frontend && npm run dev -- --host 127.0.0.1 --port 5173

test:
	cd backend && .venv/bin/python -m pytest -q
	cd frontend && npm test

coverage:
	cd backend && .venv/bin/python -m pytest -q --cov=app --cov-report=term-missing --cov-report=html
	cd frontend && npm run coverage

lint:
	cd backend && .venv/bin/python -m ruff check app tests
	cd frontend && npm run lint

build:
	cd frontend && npm run build

check: test lint build

clean:
	rm -rf frontend/dist frontend/coverage backend/htmlcov backend/.pytest_cache backend/.ruff_cache
	rm -f backend/.coverage
