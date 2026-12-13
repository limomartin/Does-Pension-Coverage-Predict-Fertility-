# Forest sensitivity on the substitute panel

Run from the repository root after building the panel. The module reads the
Stata file and prints the input hash, sample size, model results and ranking
summaries. The isolated environments leave the project lock and results alone.

```sh
uv run --frozen pytest -q tests/test_forests.py
uv run --frozen ruff check diagnostics/forests.py tests/test_forests.py
for scenario in baseline reverse seed density; do
  uv run --frozen python -m diagnostics.forests "$scenario"
done
for version in 3.13.18 3.12.16; do
  uv run --no-project --python "$version" --with scikit-learn==1.7.2 \
    --with numpy==2.5.5 --with pandas==2.3.3 --with scipy==1.18.1 \
    python -m diagnostics.forests baseline
done
uv run --no-project --python 3.12.16 --with scikit-learn==1.7.2 \
  --with numpy==2.5.5 --with pandas==2.3.3 --with scipy==1.18.1 \
  --with statsmodels==0.15.0 --with linearmodels==7.1 \
  python -m diagnostics.forests density
```

All fits use 400 bootstrap trees, floor of the square root of the predictor
count per split, 30 permutations scored by in-sample RMSE, and seed 4950 for
both stages unless specified. Serial execution limits nested parallelism.
On input SHA-256
`0b400670db1d2611ae0740fa99e87c6e0ea7581f31996da019e4d20638025537`,
the serial baseline matched both RMSEs and every normalized importance in
`results/statistics.json` within 2 × 10⁻¹⁶.

The locked runtime uses Python 3.13.18 and scikit-learn 1.10.0. Holding
NumPy, pandas, SciPy, joblib (1.6.0) and threadpoolctl (3.8.0) versions fixed,
we changed scikit-learn first and then Python. These tests use platform
wheels for each interpreter. The density helper also imports statsmodels
and linearmodels, pinned to the locked versions in the combined check.
Reversing the 721 complete rows changes which observations the same random indices
select. The seed check changes both stages to 4951. The density check infers
land area from the closest available year for the same economy, bringing
the sample to 738 and changing bootstrap draws along with sample composition.

RMSE pairs give in-sample then out-of-bag errors. Each importance cell gives
the count of disagreements on [published](published.md) ordered pairs, the
rank of pension coverage and its importance relative to the strongest
predictor, in that order. The paper puts pension coverage fifth throughout.

| Condition | Set | RMSE | Impurity | Permutation |
|---|---|---|---|---|
| Locked | 1 | 0.14979 / 0.40607 | 0 / 5 / 0.3473 | 3 / 4 / 0.4167 |
| Locked | 2 | 0.14506 / 0.39377 | 1 / 5 / 0.4075 | 3 / 5 / 0.4142 |
| 1.7.2 on both Python versions | 1 | 0.14951 / 0.40526 | 0 / 5 / 0.3437 | 2 / 5 / 0.4095 |
| 1.7.2 on both Python versions | 2 | 0.14498 / 0.39356 | 1 / 5 / 0.4064 | 3 / 5 / 0.4068 |
| Reverse | 1 | 0.15263 / 0.41526 | 0 / 5 / 0.3345 | 3 / 4 / 0.4277 |
| Reverse | 2 | 0.14547 / 0.39627 | 0 / 5 / 0.4328 | 4 / 4 / 0.4726 |
| Seed 4951 | 1 | 0.14923 / 0.40452 | 0 / 5 / 0.3699 | 2 / 4 / 0.4252 |
| Seed 4951 | 2 | 0.14589 / 0.39553 | 1 / 5 / 0.4390 | 4 / 4 / 0.4507 |
| Density | 1 | 0.14944 / 0.40630 | 1 / 5 / 0.3407 | 2 / 5 / 0.4219 |
| Density | 2 | 0.14263 / 0.38756 | 0 / 5 / 0.4299 | 3 / 4 / 0.4537 |
| Density + 3.12.16 and 1.7.2 | 1 | 0.14960 / 0.40679 | 1 / 5 / 0.3408 | 3 / 5 / 0.4242 |
| Density + 3.12.16 and 1.7.2 | 2 | 0.14320 / 0.38935 | 0 / 5 / 0.4306 | 1 / 4 / 0.4585 |

On the 721-row sample, both Python versions gave identical results with
scikit-learn 1.7.2.
Changing scikit-learn resolves one of seven baseline pair disagreements.
In set 1, pension coverage barely outranks schooling by permutation importance
under the lock (0.4167 versus 0.4163). Under 1.7.2 schooling leads
(0.4213 versus 0.4095). Overall WBL still outranks political stability
and sex ratio against the published order. In set 2, migration still outranks
mobility on both measures, and urbanization outranks political stability
and marriage outranks assets on permutation importance.

Pension coverage stays fifth on impurity and fourth or fifth on permutation.
The density scenario restores its published permutation rank in set 1 but
loses it in set 2 on both runtimes. Combining density with Python 3.12.16
and scikit-learn 1.7.2 leaves five pair disagreements, including pension
coverage ahead of schooling in set 2 by permutation importance. All in-sample errors exceed the paper's approximate 0.12.
The versions tested therefore explain little of that gap on this panel.
One reversal and one alternate seed illustrate sensitivity only. They cannot
recover the authors' row order or quantify uncertainty. The authors' exact
environment and sample remain unknown.
