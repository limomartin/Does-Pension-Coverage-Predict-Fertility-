# Verification

The project uses CPython 3.13, selected by `.python-version`. The
`uv.lock` file records the resolved packages and their hashes. Runtime
dependencies cover the replication script's scientific and plotting imports
and the OpenPyXL engine for its Excel output. Pandas stays on the 2.x series
to keep the lock on the established API series used by the scientific stack.
Pytest and Ruff are in the development dependency group.

Use GNU Make (including macOS system Make 3.81) and
[uv](https://docs.astral.sh/uv/getting-started/installation/). Run these
commands from the repository root.

```sh
make setup
make check
```

`make setup` runs `uv sync --locked`. It can download CPython 3.13 and
dependencies on first use and can be run again without activating the
virtual environment. `make check` uses that environment offline for
`pytest -q`, `ruff check tests replication_input.py`, and
`ruff format --check tests replication_input.py`. Ruff covers the tests and
the Stata loader. The replication script has existing lint and
formatting findings.

The pytest checks execute the replication script's imports without running
its data loading or analysis. They also write an XLSX workbook with the
script's pandas export call and read it back to check column names and
formatted values. The checks use synthetic data and do not require the
replication dataset.

The Stata input checks generate a deterministic panel in a temporary
directory and verify its pandas round-trip. The panel includes 24 economies
and six years, including both years just outside the analysis window.
Different rows have missing WBL values in each specification. The tests
verify schema errors, fit both regression specifications, and fit both
random forests on the shared complete-case sample. See the
[Stata input contract](stata-input.md) for the required columns and key rules.

The CLI checks run the script from a temporary directory with no X11 display
and verify the diagnostics for missing data, unreadable Stata files, and
schema errors. To run these checks by themselves, use

```sh
uv run --offline --no-sync pytest -q tests/test_replication_cli.py
```

To verify the installed packages and the repository's Beads integration
before committing, run the following commands.

```sh
uv pip check
bd setup codex --check
git diff --cached --check
```
