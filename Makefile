.PHONY: setup check download replicate replicate-authors

INPUT ?= data/processed/replicationdata.dta
OUTPUT_DIR ?= results
AUTHORS_OUTPUT_DIR ?= results/authors
# Pass paths through the environment as literal values.
override INPUT := $(value INPUT)
override OUTPUT_DIR := $(value OUTPUT_DIR)
override AUTHORS_INPUT := $(value AUTHORS_INPUT)
override AUTHORS_OUTPUT_DIR := $(value AUTHORS_OUTPUT_DIR)
export INPUT OUTPUT_DIR AUTHORS_INPUT AUTHORS_OUTPUT_DIR

setup:
	uv sync --locked

download:
	uv run --offline --no-sync python download_inputs.py

replicate:
	uv run --offline --no-sync python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py --input="$$INPUT" --output-dir="$$OUTPUT_DIR"

replicate-authors:
	@test -n "$$AUTHORS_INPUT" || { echo 'Set AUTHORS_INPUT to the local authors’ Stata file.' >&2; exit 2; }
	uv run --offline --no-sync python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py --authors-input="$$AUTHORS_INPUT" --output-dir="$$AUTHORS_OUTPUT_DIR"

check:
	uv run --offline --no-sync pytest -q
	uv run --offline --no-sync ruff check tests replication_input.py download_inputs.py
	uv run --offline --no-sync ruff format --check tests replication_input.py download_inputs.py
