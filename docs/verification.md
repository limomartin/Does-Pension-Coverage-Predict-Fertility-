# Verification

The project uses CPython 3.13, selected by `.python-version`. The
`uv.lock` file records the resolved packages and their hashes. Runtime
dependencies cover the replication script's scientific and plotting imports,
the OpenPyXL engine for its Excel output, and SciPy for diagnostic inference.
Pandas stays on the 2.x series
to keep the lock on the established API series used by the scientific stack.
Pytest, Ruff, and the pypdf reader are in the development dependency group.

Use GNU Make (including macOS system Make 3.81) and
[uv](https://docs.astral.sh/uv/getting-started/installation/). Run these
commands from the repository root.

```sh
make setup
make check
```

`make setup` runs `uv sync --locked`. It can download CPython 3.13 and
dependencies on first use and can be run again without activating the
virtual environment. `make check` runs the following commands offline.

```sh
uv run --offline --no-sync pytest -q
uv run --offline --no-sync ruff check tests adapters diagnostics \
  replication_input.py download_inputs.py build_panel.py compare_data.py \
  replication_statistics.py verify_statistics.py cleanup.py
uv run --offline --no-sync ruff format --check tests adapters diagnostics \
  replication_input.py download_inputs.py build_panel.py compare_data.py \
  replication_statistics.py verify_statistics.py cleanup.py
```

The replication script has existing lint and formatting findings.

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

The smoke test runs `make replicate` and `make replicate-authors` with a
deterministic synthetic Stata file and an output directory in a temporary
location. It removes display environment variables, limits joblib CPU use,
and exercises quoted path overrides. It opens the XLSX to verify the four model columns and sample
counts, and parses both PDFs to check that each contains one page with the
variable importance label and its specification's WBL variable. The smoke
test runs the production model settings, including 400 trees, 30 permutation
repeats, and seed 4950. The authors’ path also verifies the source path and
SHA-256 in the provenance file and checks that both the supplied and
reconstructed inputs retain their original bytes. The CLI tests check
that an authors’ panel with an invalid schema fails before creating the
output directory. They also check that a standard run directed at an authors’
output directory fails with guidance and leaves the provenance file, workbook,
and figures byte-for-byte intact.

```sh
uv run --offline --no-sync pytest -q tests/test_replication_smoke.py
```

The acquisition tests mock HTTP responses and exercise a temporary local
file. They verify offline reuse, an interrupted transfer, HTML rejection,
SHA-256 mismatches, blocked and unavailable vintages, and explicit reference
and substitute selection. The substitute checks exercise a separate cache,
offline reuse, the substitute label, and checksum enforcement while keeping
the historical manifest blocked. A synthetic ILOSTAT payload verifies that
the CLI invokes the registered reader for fresh and cached bytes, and that
matching checksums still produce an error when the columns do not match the
schema. Empty synthetic Stata inputs also verify that parser errors are
reported as schema failures. The mocked HTTPS request checks the project
User-Agent. To run these tests directly, use

```sh
uv run --offline --no-sync pytest -q tests/test_download_inputs.py
```

See the [source manifest contract](../sources/README.md) for running
acquisition and storing pinned inputs.

The live acquisition check uses the project CLI with the provider URLs.
The strict target should validate five files and report both historical
blocks with a nonzero exit status. The explicit selection should validate
all seven files and exit successfully.

```sh
make download
make download-with-substitutes
uv run --offline --no-sync python download_inputs.py --offline \
  barro-lee-v2.2 hdr-2025 wbl-2024-v1 wgi-2024 wpp-2024 ilo-2026-12-12 wdi-2025-07-02
```

The last command checks the same seven pinned files without contacting a
source. On 12 December 2026 the CLI acquired Barro–Lee, HDR, WPP and the
ILOSTAT substitute from their provider URLs and reused existing verified
WBL, WGI and WDI substitute caches. The WDI substitute also passed a clean
HTTPS acquisition. The ILOSTAT manifest pins bytes from a
live endpoint. A later provider revision can cause a checksum failure when
that cache is missing.

To verify the installed packages and the repository's Beads integration
before committing, run the following commands.

```sh
uv pip check
bd setup codex --check
git diff --cached --check
```

## Table A1 transformations

Synthetic rows check all model fields, invalid log inputs, WBL bounds and
same-row supplementation. With the seven pinned files already cached, the
offline smoke check also compares missing values to the source record.

```sh
uv run --offline --no-sync pytest -q tests/test_transform.py
uv run --offline --no-sync python - <<'PY'
from adapters.alignment import load_with_substitutes
from adapters.transform import transform
aligned, _ = load_with_substitutes()
panel, sources = transform(aligned)
assert panel.isna().equals(sources.isna())
print(panel.shape, panel.dropna().shape)
for field in ("sexratio_c", "t_lifexp_c", "t_meanys_c"):
    print(field, sources[field].value_counts(dropna=False))
PY
```

## Panel and estimation samples

Run `make check` for the offline tests, including divergent sample masks,
benchmark-only and sample-only economies, repeat builds and protection of
existing data. With the locked environment installed, `make data` should
fail with both unavailable releases identified. To exercise the substitute
build and replication, run the following from the repository root. This
uses the network if any pin is absent or fails its checksum.

```sh
make data-with-substitutes
uv run --offline --no-sync python - <<'PY'
from pathlib import Path
import pandas as pd
from replication_input import load_replication_data

out = Path("data/processed")
panel = load_replication_data(out / "replicationdata.dta")
samples = pd.read_csv(out / "samples.csv")
assert panel.isna().equals(pd.read_csv(out / "sources.csv").isna())
assert panel[["id", "year"]].equals(samples[["id", "year"]].astype({"year":"int32"}))
assert samples.overall.equals(samples.subindicators)
assert samples.overall.equals(samples.forests)
assert samples.forests.equals(panel.notna().all(axis=1))
print(samples.loc[samples.forests, "year"].value_counts())
PY
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=2 make replicate OUTPUT_DIR=results/panel-smoke
```

The equality of sample flags is specific to these pins. Compare the
printed counts with the [diagnostic](alignment.md#estimation-samples)
and check for the workbook and both figures in the chosen directory.

## One-command workflow and cleanup

```sh
uv run --offline --no-sync pytest -q tests/test_make_workflow.py
make -j4 all
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=2 make -j4 all-with-substitutes
```

The fixture tests check execution order under parallel Make, the strict
build failure, substitute selection and quoted paths. The two live
commands check the historical error and a successful substitute run.
Successful replication produces the workbook, both PDFs and
`statistics.json`. Published agreement is checked separately by `make verify`.

The fixture tests run `clean` and `distclean` in temporary checkout
directories. They check default result names, pinned cache files,
repeat cleanup, supplied Stata files, symlinks, and custom directories.
Cleanup uses an already installed Python 3.13 interpreter through uv,
independently of the project's virtual environment. Source payloads
are removed only when their checksums match the manifests. The processed
panel and audit files are retained together so the provenance remains
available when reusing the panel. Cleanup leaves empty data and result
directories in place.

## Panel comparison

Run the offline comparison tests using the locked environment.

```sh
uv run --offline --no-sync pytest -q tests/test_compare_data.py
```

The tests run `make compare-data` with synthetic Stata panels and paths
containing spaces. They check matching despite different row orders,
economy-years present in only one panel, missing values on either side,
signed numeric differences, numeric panel keys, mixed ID schemes, and absent
or unreadable references.

## Published evidence

Read the [source locations and comparison rules](published.md). Run
`uv run --offline --no-sync pytest -q tests/test_published.py tests/test_table_a3.py`
to check regression coverage, sample totals, reported ranks and appendix
structure offline. These tests run under `make check` without the PDF.
For a source audit, run `sha256sum paper.pdf` on a separately obtained copy
and compare to `source.sha256` before inspecting the cited pages.

## Statistics export

The [statistics export contract](published.md#statistics-export) describes the
JSON produced by both replication commands. The fixture checks verify the
input checksum and versions, compare rounded regression cells with the
workbook, and compare the normalized series with the signed widths of bars
drawn in both PDFs. The fixture uses 95 regression observations per
specification and 94 forest observations.

```sh
uv run --offline --no-sync pytest -q tests/test_replication_statistics.py tests/test_replication_smoke.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=2 make replicate
```

With the reconstruction in `data/processed`, check that
`results/statistics.json` identifies the same SHA-256 and substitute pins
as `data/processed/summary.json`.

## Published comparison

```sh
uv run --offline --no-sync pytest -q tests/test_verify_statistics.py
make verify OUTPUT_DIR=results
```

The tests cover closed decimal boundaries, significance thresholds,
required fields, exact sample counts, inconsistent sample ratios, forest
ties and inversions, and missing or malformed statistics files. They also
exercise the successful command with synthetic published-compatible data.
The reconstructed panel with the current ILO and WDI substitutes yields
721 observations in 182 economies in each regression, compared with 738
observations in 183 economies in the paper. Its verification is expected to
exit nonzero. Read the report for the individual coefficient, fit, and
ranking discrepancies.
