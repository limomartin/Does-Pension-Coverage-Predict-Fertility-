# Does-Pension-Coverage-Predict-Fertility-
Data Sources and Python Code for the Discussion Paper Ewald/Puhani "Does Pension Coverage Predict Fertility? International Evidence from OLS, Fixed Effects and Machine Learning Random Forests"
[IZA Discussion Paper 19082 (PDF)](https://docs.iza.org/dp19082.pdf)

See [Verification](docs/verification.md) for the locked Python environment and checks.

See the [Stata input contract](docs/stata-input.md) for required fields and estimation samples.

## Run from the repository root

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and
GNU Make. `make all` sets up the locked Python environment, attempts the
historical data build, and runs replication if that build succeeds. The
historical ILOSTAT and WDI releases are currently unavailable, so the
default workflow exits with both missing releases identified.

To opt in to the pinned research substitutes, run

```sh
make all-with-substitutes
```

This sets up the environment, downloads or reuses the seven checksum-verified
source files, builds the panel, and writes the replication outputs under
`results/`. Run `make verify` separately to compare those outputs with the
paper.

If you already have a compatible local Stata panel, supply it explicitly to
skip acquisition and panel construction. This also applies when you
explicitly pass the path that Make uses by default,
`data/processed/replicationdata.dta`.

```sh
make all INPUT="path/to/my panel.dta" OUTPUT_DIR="path/to/my results"
```

After setup, `make clean` removes the named generated files in the default
results locations. `make distclean` also removes source cache files whose
checksums match the manifests and the project-managed `.venv`. The built
Stata panel and its audit files stay together under `data/processed/`.
Both commands preserve symlinked cache, result and environment paths,
unrecognized files in the data and results trees, and custom results or
environment directories.

## Acquire the raw inputs

Run `make setup`, then `make download` to acquire the available pinned
paper releases and validate their schemas. The command exits with an error
for the unavailable historical ILOSTAT and WDI inputs.

Run `make download-with-substitutes` to explicitly select the 12 December
2026 ILOSTAT snapshot and the 2 July 2025 WDI archive alongside the five
available inputs. These are research substitutes for the unavailable paper
inputs. Both commands keep their caches under `data/` and reuse files with
matching checksums. They acquire and validate source files. Building the
Stata panel is a separate step.

See the [source manifest guide](sources/README.md) for offline validation
and [data provenance](docs/data-sources.md) for release and use details.

## Build the panel

After `make setup`, `make data` reports the two unavailable historical
releases and stops before writing any output. To accept the ILOSTAT and
WDI substitutes above, run

```sh
make data-with-substitutes
```

This downloads or reuses the seven pinned files, checks them and builds
`data/processed/replicationdata.dta`. It preserves any different panel
already at that path and stops until you move it. See the
[sample audit](docs/alignment.md#estimation-samples) for exclusions,
provenance and differences from the published sample.

## Run the replication

After setup, use the built panel or place a prepared Stata panel at
`data/processed/replicationdata.dta`. From the repository root, run

```sh
make replicate
```

The script creates `results/` and writes `Table_1_OLS_FE.xlsx`,
`Figure_1_Importance_WBL_overall.pdf`,
`Figure_2_Importance_WBL_subcomponents.pdf`, and `statistics.json`. It runs
without a display. See the [statistics export contract](docs/published.md#statistics-export).

To use a different local input or output directory, pass either path to Make.
Quote paths that contain spaces.

```sh
make replicate INPUT="path/to/my panel.dta" OUTPUT_DIR="path/to/my results"
```

Run `make verify` after replication to compare the saved statistics with
Table 1 and Figures 1 and 2. Set `OUTPUT_DIR` to the replication output
directory if it differs from `results`. For authors’ output in the default
location, run `make verify OUTPUT_DIR=results/authors`. A comparison with
required mismatches or missing evidence exits nonzero and writes
`verification.json` alongside `statistics.json`. See the
[published comparison rules](docs/published.md#verification-report).

Run `make check` to verify the workflow with synthetic data.

To run from another working directory, use the repository's Python environment
and the absolute script path. Both default paths are relative to the repository.
Relative paths you pass explicitly are interpreted from your working directory.

```sh
/path/to/repo/.venv/bin/python \
  /path/to/repo/Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py \
  --input /path/to/replicationdata.dta --output-dir /path/to/results
```

## Replicate from the authors’ panel

If you have the authors’ Stata panel locally, supply the file explicitly.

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

Use `make replicate` to generate the standard results and `make verify` for
the published comparison report.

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
