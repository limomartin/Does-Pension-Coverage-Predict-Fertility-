.PHONY: setup check

setup:
	uv sync --locked

check:
	uv run --offline --no-sync pytest -q
	uv run --offline --no-sync ruff check tests replication_input.py
	uv run --offline --no-sync ruff format --check tests replication_input.py
