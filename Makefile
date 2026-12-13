.PHONY: all all-with-substitutes setup check download download-with-substitutes replicate replicate-authors data data-with-substitutes compare-data verify clean distclean

AVAILABLE_SOURCES := barro-lee-v2.2 hdr-2025 wbl-2024-v1 wgi-2024 wpp-2024
SUBSTITUTE_SOURCES := ilo-2026-12-12 wdi-2025-07-02
CHECK_PATHS := tests adapters diagnostics replication_input.py download_inputs.py build_panel.py compare_data.py replication_statistics.py verify_statistics.py cleanup.py

INPUT_ORIGIN := $(origin INPUT)
INPUT ?= data/processed/replicationdata.dta
OUTPUT_DIR ?= results
AUTHORS_OUTPUT_DIR ?= results/authors
COMPARE_OUTPUT_DIR ?= results/comparison
# Pass paths through the environment as literal values.
override INPUT := $(value INPUT)
override OUTPUT_DIR := $(value OUTPUT_DIR)
override AUTHORS_INPUT := $(value AUTHORS_INPUT)
override AUTHORS_OUTPUT_DIR := $(value AUTHORS_OUTPUT_DIR)
override COMPARE_OUTPUT_DIR := $(value COMPARE_OUTPUT_DIR)
export INPUT OUTPUT_DIR AUTHORS_INPUT AUTHORS_OUTPUT_DIR COMPARE_OUTPUT_DIR

all all-with-substitutes: replicate

# Standalone steps remain separately callable. The complete workflows add
# dependency edges so parallel Make cannot start the next step early.
WORKFLOW := $(filter all all-with-substitutes,$(MAKECMDGOALS))
ifeq ($(MAKECMDGOALS),)
WORKFLOW := all
endif
ifneq ($(WORKFLOW),)
ifneq ($(words $(WORKFLOW)),1)
$(error Choose either all or all-with-substitutes)
endif
replicate: setup
ifeq ($(INPUT_ORIGIN),undefined)
ifeq ($(WORKFLOW),all-with-substitutes)
replicate: data-with-substitutes
data-with-substitutes: setup
else
replicate: data
data: setup
endif
endif
endif

setup:
	uv sync --locked

download:
	uv run --offline --no-sync python download_inputs.py

download-with-substitutes:
	uv run --offline --no-sync python download_inputs.py $(AVAILABLE_SOURCES) $(SUBSTITUTE_SOURCES)

replicate:
	uv run --offline --no-sync python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py --input="$$INPUT" --output-dir="$$OUTPUT_DIR"

replicate-authors:
	@test -n "$$AUTHORS_INPUT" || { echo 'Set AUTHORS_INPUT to the local authors’ Stata file.' >&2; exit 2; }
	uv run --offline --no-sync python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py --authors-input="$$AUTHORS_INPUT" --output-dir="$$AUTHORS_OUTPUT_DIR"

check:
	uv run --offline --no-sync pytest -q
	uv run --offline --no-sync ruff check $(CHECK_PATHS)
	uv run --offline --no-sync ruff format --check $(CHECK_PATHS)

data:
	uv run --offline --no-sync python build_panel.py

data-with-substitutes:
	uv run --offline --no-sync python build_panel.py --with-substitutes

compare-data:
	uv run --offline --no-sync python compare_data.py --input="$$INPUT" --authors-input="$$AUTHORS_INPUT" --output-dir="$$COMPARE_OUTPUT_DIR"

verify:
	uv run --offline --no-sync python verify_statistics.py --output-dir="$$OUTPUT_DIR"

clean distclean:
	@python_path=$$(uv python find --offline --system --no-python-downloads) && "$$python_path" -B cleanup.py $@
