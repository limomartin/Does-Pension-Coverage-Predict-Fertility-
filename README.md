# Does Pension Coverage Predict Fertility?

Data sources and Python code for Ewald and Puhani’s discussion paper,
*Does Pension Coverage Predict Fertility? International Evidence from OLS,
Fixed Effects and Machine Learning Random Forests*.
[IZA Discussion Paper 19082 (PDF)](https://docs.iza.org/dp19082.pdf)

## Quick start

On Windows, the PowerShell steps use a portable `uv.exe` and usually
require no administrator privileges. [Windows guide](docs/windows.md)

On Linux or macOS, install GNU Make and uv. On macOS, the system GNU
Make 3.81 works, and Homebrew users can install uv with `brew install uv`.
Use a writable checkout on a filesystem that supports hard links. The first
run needs internet access to obtain CPython 3.13, the locked dependencies
and the pinned source files as needed. [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

From the repository root, run

```sh
make all-with-substitutes
```

This sets up the environment, downloads or reuses seven checksum-verified
source files, builds `data/processed/replicationdata.dta` and its audit files,
and runs the analysis without a display. It writes these files under `results/`.

- `Table_1_OLS_FE.xlsx`
- `Figure_1_Importance_WBL_overall.pdf`
- `Figure_2_Importance_WBL_subcomponents.pdf`
- `statistics.json`

[Statistics export contract](docs/published.md#statistics-export)

Compare the results with the paper in a separate step.

```sh
make verify
```

The comparison writes `results/verification.json` and is expected to exit
nonzero for this panel. The recorded run found 86 mismatches, including
721 observations in 182 economies in each regression versus the paper’s
738 observations in 183 economies. The strict `make all` workflow stops
before building the panel or running the analysis because the two historical
releases are unavailable. [Recorded run](docs/replication-run.md) ·
[Comparison rules](docs/published.md#verification-report)

The recorded Linux run took about 83 seconds with source downloads and
57 seconds with a warm cache. It started with Python and the uv cache
available and used about 603 MB across the environment, data and results.
Allow additional time and disk space for the interpreter, package cache and
temporary files. [Run conditions and measurements](docs/replication-run.md#run-conditions)

## Sources and terms of use

The reconstruction uses WBL 1.0, WGI 2024, WPP 2024, HDR 2025 and
Barro–Lee v2.2, plus two explicitly selected research substitutes for the
unavailable historical data, the 12 December 2026 ILOSTAT snapshot and
the 2 July 2025 WDI archive. Check the provider terms before local research
use, cite each dataset and its release, and keep the downloaded data out
of Git and other distribution channels. Barro–Lee’s data license is unclear.
[Data provenance and provider terms](docs/data-sources.md)

## Run individual steps or use a local panel

After `make setup`, use `make download-with-substitutes` to acquire and
validate the seven inputs or `make data-with-substitutes` to also build
the panel. The strict `make download` target validates the five available
inputs and reports both unavailable historical releases. The strict
`make data` target stops without writing panel outputs.
[Source manifests and offline validation](sources/README.md) ·
[Estimation sample audit](docs/alignment.md#estimation-samples)

After setup, `make replicate` reruns the analysis from
`data/processed/replicationdata.dta`. To start from a compatible local Stata
file and skip acquisition and panel construction, supply `INPUT` explicitly,
even if it points to the default path. Quote paths containing spaces.
[Stata input contract](docs/stata-input.md)

```sh
make all INPUT="path/to/my panel.dta" OUTPUT_DIR="path/to/my results"
make verify OUTPUT_DIR="path/to/my results"
```

After setup, `make replicate` also accepts these path overrides.
To run from another working directory, use the repository’s Python
environment and the absolute script path. Both default paths are relative
to the repository. Explicit relative paths are resolved from your working
directory.

```sh
/path/to/repo/.venv/bin/python \
  /path/to/repo/Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py \
  --input /path/to/replicationdata.dta --output-dir /path/to/results
```

## Troubleshooting

- If setup fails, check that GNU Make and uv are available and that uv can
  install the locked environment. After setup, `make check` runs offline
  checks with synthetic data. [Verification commands](docs/verification.md) ·
  [Continuous integration](docs/ci.md)
- If a provider download fails or a checksum differs, check the reported
  source. The live ILOSTAT endpoint can change. Restore a verified copy of
  the pinned file if available, or use a compatible local Stata panel.
  [Cache paths and checksums](sources/README.md)
- If a different panel already exists at the default output path, supply
  it explicitly or move it to a safe location before rebuilding.
- If verification exits nonzero, inspect `verification.json` for required
  mismatches or missing evidence. With a custom results directory, pass
  the same `OUTPUT_DIR` to `make verify`.
  [Verification report](docs/published.md#verification-report)

After setup, `make clean` removes the named generated files in the default
results locations. `make distclean` also removes source cache files whose
checksums match the manifests and the project-managed `.venv`. The built
Stata panel and its audit files stay together under `data/processed/`.
Both commands preserve symlinked cache, result and environment paths,
unrecognized files in the data and results trees, and custom results or
environment directories.

## Replicate from the authors’ panel

If you have the authors’ Stata panel locally, run `make setup` if needed,
then supply the file explicitly.

```sh
make replicate-authors AUTHORS_INPUT="path/to/authors panel.dta"
```

This runs the analysis directly from the supplied file. It validates the
[Stata input contract](docs/stata-input.md) and writes the workbook, figures,
and `input-provenance.json` under `results/authors/`. The JSON records the
input kind, resolved local path, and SHA-256 digest. The file is read in place
and the reconstructed panel stays at `data/processed/replicationdata.dta`.
Use `AUTHORS_OUTPUT_DIR` to choose another output directory or pass
`--authors-input` to the Python script with an optional `--output-dir`.
Run `make verify OUTPUT_DIR=results/authors` to compare the default authors’
results with the paper.
If a directory already contains `input-provenance.json`, standard replication
stops before writing outputs. Choose a separate directory with `OUTPUT_DIR`
for Make or `--output-dir` for the Python script.
An authorized remote URL for the authors’ panel has yet to be verified.

## Investigate differences from the paper

The substitute panel yields 721 observations across 182 economies in each
regression. The paper reports 738 observations across 183 economies.
Inferring 17 missing log densities from nearby years recovers those totals
and moves the second fixed-effects pension p-value below .05. Economy counts
still differ from Table A3. Later WDI releases supply 15 of those 17 missing
densities. Filling just those gaps with the October 2025 WDI values gives
a p-value of .04771 for the same pension term. Under the supplied regression
definitions, the published pooled RMSEs are incompatible with the reported
R² and fertility SD. Forest importance ranks vary across the scenarios tested.

After `make setup`, `make data-with-substitutes` and `make replicate`,
run these read-only diagnostics from the repository root. They use the
local substitute panel and print their results to stdout.

```sh
OPENBLAS_NUM_THREADS=1 uv run --offline --no-sync python -m diagnostics.missing
OPENBLAS_NUM_THREADS=1 uv run --offline --no-sync python -m diagnostics.moments
uv run --offline --no-sync python -m diagnostics.forests baseline
OPENBLAS_NUM_THREADS=1 uv run --offline --no-sync python -m diagnostics.density
```

- Sample composition and sensitivity to restoring missing density values [Missing rows](docs/missing.md)
- Published moments, bounds on pooled RMSE and clustered inference [Moments and inference](docs/moments.md)
- Runtime, row order, seed and sample sensitivity [Random forests](docs/forests.md)
- WPP measures of population density and fixed-effects sensitivity [Density](docs/density.md)
- Offline comparisons using alternate WDI releases [WDI vintages](docs/vintages.md)

## Compare the panels

With a local copy of the authors’ panel, run

```sh
make compare-data AUTHORS_INPUT="path/to/authors panel.dta"
```

The command compares the Stata files at `INPUT` (default
`data/processed/replicationdata.dta`) and `AUTHORS_INPUT`. It writes
`results/comparison/comparison.json`. Set `COMPARE_OUTPUT_DIR` to choose
another directory.

The report lists economy-years unique to each panel and summarizes
field coverage and numeric differences across shared economy-years. The
detailed records list each field with one-sided missingness or unequal
numeric values, giving both inputs and the signed reconstruction-minus-authors
difference. Numeric comparisons use the exact values read from Stata, so
storage precision can affect these counts. JSON uses `null` for missing
cells and for differences that are unavailable or outside the floating-point
range.

The comparison uses exact `(id, year)` keys. The reconstructed panel uses
aligned text economy codes. Confirm that the authors’ codes represent the
same economies before interpreting any match counts. If the authors use a
different scheme, prepare a local copy using a verified crosswalk before
comparing. The command rejects mixed text and numeric identifier types
when both inputs have rows. An unspecified or missing authors’ file
returns an unavailable-reference error and leaves any existing report in
place. The comparison has been verified with synthetic data.
