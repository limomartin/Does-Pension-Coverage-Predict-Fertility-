# Verification

The project uses CPython 3.13, selected by `.python-version`. The
`uv.lock` file records the resolved packages and their hashes. Runtime
dependencies cover the replication script's scientific and plotting imports
and the OpenPyXL engine for its Excel output. Pandas stays on the 2.x series
to keep the lock on the established API series used by the scientific stack.
Pytest and Ruff are in the development dependency group.

From the repository root with uv installed, run the following commands.

```sh
uv python install
uv lock --check
uv sync --frozen
uv pip check
uv run --no-sync pytest -q
uv run --no-sync ruff check tests
uv run --no-sync ruff format --check tests
bd setup codex --check
git diff --cached --check
```

The pytest checks execute the replication script's imports without running
its data loading or analysis. They also write an XLSX workbook with the
script's pandas export call and read it back to check column names and
formatted values. The checks use synthetic data and do not require the
replication dataset.
