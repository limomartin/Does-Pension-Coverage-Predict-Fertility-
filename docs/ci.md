# Linux continuous integration

The [CI workflow](../.github/workflows/ci.yml) runs on pull requests and
pushes to `main` using GitHub’s Ubuntu 24.04 runner. It installs uv 0.13.13
and uses the repository’s `.python-version` and `uv.lock` to set up the
environment. The setup step can download CPython and Python packages.
The workflow uses a fresh checkout and disables the dependency cache.

Run the same checks from the repository root with uv 0.13.13 and GNU Make.

```sh
export UV_MANAGED_PYTHON=1
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make setup
uv pip check --offline
make check
```

`make setup` checks the lockfile with `uv sync --locked`. The `make check` target
runs pytest and both Ruff checks offline. Its smoke test exercises the two
replication commands with temporary synthetic Stata panels and validates
the workbook, both PDF figures and the statistics JSON. See the
[verification guide](verification.md) for the full check and fixture details.
The tests need no research credentials, private data files or live research
downloads.
