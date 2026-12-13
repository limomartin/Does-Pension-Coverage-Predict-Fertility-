# How much can missing rows explain?

Restoring 17 densities on a copy recovers the published totals and moves
the second fixed-effects pension estimate just across the 5% threshold.
**The sample still differs from Table A3.** Over half the coefficients
still miss the printed intervals, and both OLS prediction errors increase.

## Reproduce

From the repository root with the substitute panel built and replicated,
run the following read-only checks. The diagnostic prints each model's
sample, fit and pension term, and counts matches across all reported terms
using the [published comparison rules](published.md).

```sh
uv run --offline --no-sync pytest -q tests/test_missing.py
uv run --offline --no-sync ruff check diagnostics/missing.py tests/test_missing.py
uv run --offline --no-sync ruff format --check diagnostics/missing.py tests/test_missing.py
OPENBLAS_NUM_THREADS=1 uv run --offline --no-sync python -m diagnostics.missing
```

The baseline refit matched all four saved Table 1 model dictionaries in
`results/statistics.json` exactly on the July 2025 WDI and December 2026
ILO substitutes. Each specification uses its own complete cases, clustered
OLS with t inference and economy fixed effects with clustered errors
and singletons retained, as in the replication script. Both feature sets
and the joint sample have identical keys here.

## Which rows?

Among otherwise joint-complete rows, only the following lack log density.

| Year | Economies | Year supplying implied area |
|---|---|---|
| 2000 | SRB | 2006 |
| 2010 | SDN | 2012 |
| 2022 | ISR, PSE | 2021 |
| 2023 | HKG | 2021 |
| 2023 | AZE, CPV, GBR, KAZ, MYS, NOR, NZL, SOM, SYC, TJK, USA, WSM | 2022 |

For each row subtract the nearest same-economy observed log land area
(log population minus log density) from the row's observed log population.
Use the earlier year on ties. This assumes stable area and compatible
population definitions. The prior-only variant avoids projecting later
area across possible boundary changes in Serbia and Sudan.

[Table A3](table-a3.md) shows a one-row deficit in each listed economy
except TJK, plus TLS and ZAF. MRT has one extra row. The 17 additions
bring in Somalia and change 2000/2019 counts from 121/130 to the reported
122/130. Even then MRT and TJK each have one excess and TLS and ZAF
each lack one, so at least two keys would have to be replaced. All excluded
TLS and ZAF years lack pension coverage. Economy totals cannot identify
the missing years or their values. Even in economies with matching counts,
different years could offset one another.

## Regression sensitivity

Entries with arrows give baseline → all 17 additions. Parentheses contain
clustered standard errors. FE R² is within-economy. The paper gives no FE
RMSE target or exact pension p-values.

| Model | Pension coefficient (SE) | Published (SE) | R² | Published R² | RMSE | Published RMSE |
|---|---|---|---|---|---|---|
| OLS1 | −.004408 (.001489) → −.004204 (.001503) | −.004 (.001) | .82774 → .82530 | .825 | .58380 → .58812 | .54 |
| OLS2 | −.003264 (.001519) → −.003065 (.001536) | −.003 (.002) | .84806 → .84610 | .846 | .54828 → .55199 | .51 |
| FE1 | −.003118 (.001305) → −.003197 (.001319) | −.003 (.001) | .64802 → .64689 | .648 | .20862 → .20877 | — |
| FE2 | −.002201 (.001123) → −.002256 (.001136) | −.002 (.001) | .66692 → .66541 | .665 | .20294 → .20322 | — |

The next table counts matches out of 62 terms per column and four R²
targets. The deficit variant excludes TJK from the additions. Starting
there, omit each observed MRT year in turn (2000, 2002, 2016, 2019, 2020).
Ranges span those five runs. Dropping 2000 or 2019 also breaks the
corresponding annual match unless another row compensates.

| Scenario | Rows / economies | Coefficients | SE | Stars | R² | FE2 pension p |
|---|---|---|---|---|---|---|
| Baseline | 721 / 182 | 25 | 36 | 59 | 1 | .050635 |
| All 17 | 738 / 183 | 28 | 43 | 60 | 3 | .047541 |
| Prior only | 736 / 183 | 30 | 41 | 60 | 2 | .047715 |
| Deficits only | 737 / 183 | 28 | 45 | 61 | 3 | .047546 |
| Deficits minus one MRT | 736 / 183 | 28–31 | 44–45 | 59–61 | 0–3 | .047150–.049980 |

The FE2 pension coefficient remains negative and rounds to the printed
−.002 throughout. Its significance category is sensitive to small sample
changes. These ranges describe specific scenarios, with no bound on
the effects of unknown pension observations or revisions to other inputs.
