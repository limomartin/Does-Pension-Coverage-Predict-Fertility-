# Does the density source change the fixed-effects result?

The FE2 pension estimate stays near −0.0022. **The 5% significance
classification changes even on the same 721 observations.** The paper
specifies WDI for density. These exploratory checks use the pinned UN WPP
2024 Medium country/area series and leave the replication files unchanged.

After building the substitute panel with the WPP cache present, run

```sh
OPENBLAS_NUM_THREADS=1 uv run --frozen python -m diagnostics.density
uv run --frozen pytest -q tests/test_density.py tests/test_missing.py
uv run --frozen ruff check diagnostics/density.py tests/test_density.py
uv run --frozen ruff format --check diagnostics/density.py tests/test_density.py
```

The diagnostic checks the cached SHA-256 offline and matches natural-log
PopDensity by ISO3 and year. The area scenario adds 17 rows using the
nearest same-economy implied land area (earlier year wins ties). Fill uses
WPP only on those 17 rows. Fixed and expanded use WPP on all baseline and
all area keys respectively. Every scenario keeps WDI population.

| FE2 sample | N | Pension | Clustered SE | p | Log population | Log density | Sum | Within correlation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 721 | −.002201 | .001123 | .05063 | −5.3254 | 4.0809 | −1.2445 | .999488 |
| Area | 738 | −.002256 | .001136 | .04754 | −5.3428 | 4.0803 | −1.2625 | .999491 |
| Fill | 738 | −.002286 | .001128 | .04332 | −1.0863 | −.1941 | −1.2805 | .997038 |
| Fixed | 721 | −.002223 | .001114 | .04657 | .3459 | −1.6124 | −1.2664 | .997355 |
| Expanded | 738 | −.002266 | .001124 | .04431 | .1022 | −1.3954 | −1.2932 | .997066 |

At constant area, a population increase raises log population and log
density equally when both use the same population series. Their coefficient
sum gives the fitted response per unit of that joint log change, holding
other regressors fixed. With mixed sources this is a hypothetical joint
change. After subtracting economy means the two regressors correlate above
.997 throughout. Little independent variation separates their slopes, so
even switching 17 density values can shift them sharply in opposite
directions. The sum stays closer to the published .085 − 1.380 = −1.295.

The minimum remains Mongolia in 2000. Baseline, area and fill give .43398.
Both full WPP runs give .45514, rounding to Table A2's .46. But expanded
within-economy SD and recentered range are .12523 and 3.79892–4.67242
versus published .12 and 3.80–4.68. Area gives .12481 and 3.79409–4.66760.
Matching a few rounded statistics cannot identify the original source
vintage, area definition or sample. Mixing series can also introduce
artificial changes within economies.
