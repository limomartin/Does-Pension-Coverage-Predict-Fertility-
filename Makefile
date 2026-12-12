.PHONY: setup check download replicate

INPUT ?= data/processed/replicationdata.dta
OUTPUT_DIR ?= results
# Pass paths through the environment as literal values.
override INPUT := $(value INPUT)
override OUTPUT_DIR := $(value OUTPUT_DIR)
export INPUT OUTPUT_DIR

setup:
	uv sync --locked

download:
	uv run --offline --no-sync python download_inputs.py

replicate:
	uv run --offline --no-sync python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py --input="$$INPUT" --output-dir="$$OUTPUT_DIR"

check:
	uv run --offline --no-sync pytest -q
	uv run --offline --no-sync ruff check tests replication_input.py download_inputs.py
	uv run --offline --no-sync ruff format --check tests replication_input.py download_inputs.py
