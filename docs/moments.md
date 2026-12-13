# Can missing observations explain the gaps?

Run from the root after building the substitute panel (ILO 2026-12-12, WDI
2025-07-02). The diagnostic reads the local Stata file and prints to stdout.

```sh
uv run --offline --no-sync python -m diagnostics.moments
uv run --offline --no-sync pytest -q tests/test_moments.py
uv run --offline --no-sync ruff check diagnostics/moments.py tests/test_moments.py
uv run --offline --no-sync ruff format --check diagnostics/moments.py tests/test_moments.py
```

## Published fit statistics

**The two pooled RMSEs in the paper's prose cannot both describe the
corresponding Table 1 fits under the supplied script's definitions.** In
fact each fails separately. With an intercept and unweighted least squares,
RMSE = SD × √[(1 − R²)(N − 1)/N]. Use Table A2's sample fertility SD
(1.41 overall, 0.35 within), N = 738, and allow ±0.005 on SD and ±0.0005
on R². For economy effects use demeaned outcomes and within R².

| Specification | Table 1 R² | Implied RMSE range | Prose RMSE |
|---|---:|---:|---:|
| OLS overall WBL | .825 | .58652–.59238 | .54 |
| OLS components | .846 | .55009–.55581 | .51 |
| FE overall WBL | .648 | .20440–.21063 | — |
| FE components | .665 | .19940–.20549 | — |

Even allowing ±0.005 on the prose values leaves disjoint intervals.
Dividing by residual degrees of freedom would increase RMSE. A different
sample, metric or reporting error could explain this. The figures alone
cannot identify which.

## How much can adding rows change?

All four reconstructed samples coincide at 721 rows and 182 economies.
Adding 17 arbitrary observations leaves pooled RMSE at least .57704 and
.54193 respectively (rounded). Table A3 actually requires at least one
removal from Mauritania and 18 additions. Refitting on each of the five
possible retained samples gives lower bounds of .57588 and .54124. For
any coefficients the retained rows contribute at least their minimized
sum of squared errors, and new squared errors are nonnegative. Divide the
smallest retained sum by 738 and take the square root. These bounds rule
out the prose values independently of A2. They allow the ranges implied
by Table 1.

The diagnostic reads Table A2 from `reference/published.json` and prints mean, then SD/min/max for
overall observations, equally weighted economy means, and observations
minus their economy mean plus the grand mean. All SDs use sample denominators.
93 of 200 cells fall within half a printed unit, including many shared
extrema. Selected values below show reconstruction / paper.

| Measure | Mean | Overall SD | Between SD | Within SD |
|---|---:|---:|---:|---:|
| Fertility | 2.634 / 2.63 | 1.408 / 1.41 | 1.422 / 1.44 | .352 / .35 |
| Coverage | 61.326 / 61.63 | 38.257 / 38.25 | 37.128 / 37.30 | 11.315 / 11.25 |
| Log density | 4.282 / 4.30 | 1.414 / 1.42 | 1.406 / 1.41 | .125 / .12 |

For each removal, the diagnostic bounds the added rows' mean using the
published overall mean and range, and bounds overall variance by splitting
the centered sum of squares into retained, added and mean separation terms.
Within-economy squared deviations cannot decrease when rows are added.
Only log density fails these necessary checks. Mongolia in 2000 already
has .43398, below the published minimum's lower limit of .455. Thus even
minimum turnover requires a value change or a reporting discrepancy.
Additional year substitutions within economies could also matter. Passing
the bounds does not establish feasibility across years, variables or
between-economy statistics. The aggregates cannot isolate source revisions.

## Pension inference

159 economies show changing coverage. FE uses within-economy variation,
with coverage SD about 30% of its overall SD. Economy-clustered PanelOLS
gives FE1 −.0031184 (SE .0013049, p = .01721) and FE2 −.0022009
(SE .0011235, p = .05063). FE2 rounds to the printed coefficient and
SE, but earns one star versus two. Changing only the reference distribution
to t with 181 degrees of freedom gives p = .05164. Adding the cluster
count correction gives .05111 with residual degrees of freedom. Counting
absorbed effects in the covariance adjustment gives .09229. Disabling
debiasing gives .04725 with normal inference and .04877 with t(181).
These sensitivity checks retain the same coefficients and economy clusters.
They show how close FE2 is to the cutoff without establishing that the
authors used another convention. The supplied script remains the baseline.
