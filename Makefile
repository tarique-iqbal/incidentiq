.PHONY: install test test-integration lint typecheck check fmt

install:
	uv sync

test:
	uv run pytest

test-integration:
	uv run pytest -m integration

lint:
	uv run ruff check .

fmt:
	uv run ruff format .
	uv run ruff check --fix .

typecheck:
	uv run mypy src

check: lint typecheck test
