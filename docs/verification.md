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
`pytest -q`, `ruff check tests`, and `ruff format --check tests`. Ruff covers
the test code because the archived replication script has existing lint
and formatting findings.

The pytest checks execute the replication script's imports without running
its data loading or analysis. They also write an XLSX workbook with the
script's pandas export call and read it back to check column names and
formatted values. The checks use synthetic data and do not require the
replication dataset.

To verify the installed packages and the repository's Beads integration
before committing, run the following commands.

```sh
uv pip check
bd setup codex --check
git diff --cached --check
```
