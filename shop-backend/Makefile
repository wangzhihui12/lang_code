.PHONY: install install-dev serve serve-dev lint format test coverage help

install:
	uv pip install -r requirements.txt

install-dev:
	uv pip install -r requirements.txt

serve:
	uv run server.py

serve-dev:
	uv run server.py --reload

lint:
	uv run black --check .

format:
	uv run black .

test:
	uv run pytest tests/

coverage:
	uv run pytest --cov=src tests/ --cov-report=term-missing --cov-report=xml

help:
	uv run server.py --help


