# Does-Pension-Coverage-Predict-Fertility-
Data Sources and Python Code for the Discussion Paper Ewald/Puhani "Does Pension Coverage Predict Fertility? International Evidence from OLS, Fixed Effects and Machine Learning Random Forests"

See [Verification](docs/verification.md) for the locked Python environment and checks.

See the [Stata input contract](docs/stata-input.md) for required fields and estimation samples.

## Run the replication

Run `make setup` from the repository root, then place the prepared Stata panel
at `data/processed/replicationdata.dta`. From the repository root, run

```sh
make replicate
```

The script creates `results/` and writes `Table_1_OLS_FE.xlsx`,
`Figure_1_Importance_WBL_overall.pdf`, and
`Figure_2_Importance_WBL_subcomponents.pdf`. It runs without a display.

To use a different local input or output directory, pass either path to Make.
Quote paths that contain spaces.

```sh
make replicate INPUT="path/to/my panel.dta" OUTPUT_DIR="path/to/my results"
```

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
An authorized remote URL for the authors’ panel has yet to be verified.
