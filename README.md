# Does-Pension-Coverage-Predict-Fertility-
Data Sources and Python Code for the Discussion Paper Ewald/Puhani "Does Pension Coverage Predict Fertility? International Evidence from OLS, Fixed Effects and Machine Learning Random Forests"

See [Verification](docs/verification.md) for the locked Python environment and checks.

See the [Stata input contract](docs/stata-input.md) for required fields and estimation samples.

## Run the replication

Run `make setup` from the repository root, then place the prepared Stata panel
at `data/processed/replicationdata.dta`. From the repository root, run

```sh
uv run --offline --no-sync python Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py
```

The script creates `results/` and writes `Table_1_OLS_FE.xlsx`,
`Figure_1_Importance_WBL_overall.pdf`, and
`Figure_2_Importance_WBL_subcomponents.pdf`. It runs without a display.

To run from another working directory, use the repository's Python environment
and the absolute script path. Both default paths are relative to the repository.
Relative paths you pass explicitly are interpreted from your working directory.

```sh
/path/to/repo/.venv/bin/python \
  /path/to/repo/Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py \
  --input /path/to/replicationdata.dta --output-dir /path/to/results
```
