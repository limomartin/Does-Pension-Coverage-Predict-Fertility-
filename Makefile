.PHONY: setup check

setup:
	uv sync --locked

check:
	uv run --offline --no-sync pytest -q
	uv run --offline --no-sync ruff check tests
	uv run --offline --no-sync ruff format --check tests
