# Replication run, 13 December 2026

**The substitute panel does not reproduce the paper.** All four pension
coefficients and their clustered standard errors round to the published
values, but the sample differs and the second fixed effects estimate misses
the paper’s 5% significance threshold. Refactoring remains deferred until the
paper results match. Beads issue `pension-c1g` records the evidence needed.

## Run conditions

A clean checkout of `4ca8c140c2eec053294b6816b5536b58a72f149c` started
without a project environment, data or results. The machine already had a
uv cache and Python. The first build downloaded the seven
[pinned inputs](data-sources.md). The second rebuilt the panel and refit the
models in the same directory with networking isolated by Linux namespaces.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=2
time make all-with-substitutes
time make verify
du -sb .venv data/* results
sha256sum data/raw/*/*/* data/substitute/*/*/* data/processed/*.dta uv.lock reference/published.json
# Save the first results outside the checkout before the repeat.
cp -r results ../first-results
time unshare -Urn make all-with-substitutes
time unshare -Urn make verify
```

Run the commands individually. Both verification steps intentionally return
a nonzero status on discrepancies. The environment used Linux aarch64,
GNU Make 4.4.1, uv 0.13.13, Python 3.13.18, NumPy 2.5.5, pandas 2.3.3,
SciPy 1.18.1, statsmodels 0.15.0, linearmodels 7.1 and scikit-learn 1.10.0.

The builds took 82.594 and 56.835 seconds respectively, plus 0.026 seconds
per verification. These are single wall-clock observations on a shared
machine. After the first run, apparent sizes in decimal MB were 486.07 for
`.venv`, 31.46 for raw data, 83.06 for substitutes, 1.93 for processed data
and 0.31 for results. These exclude the interpreter, shared caches and
temporary storage and do not measure peak space.

Every file under `data/` had the same SHA-256 on both runs. Comparing
`results/statistics.json` field by field, only 21 normalized permutation
scores changed, by at most 1.12 × 10⁻¹⁶. The verification summaries were
identical. The two PDFs, workbook and both JSON files differed in bytes.

## Results against the paper

The [published checks](published.md) gave **557 passes, 86 mismatches and
zero unverifiable required checks** on each run. Each regression used 721
complete observations from 182 economies against 738 from 183. Of 62 terms,
25 coefficients, 36 standard errors and 59 significance ratings agreed.
The table shows reconstructed / published values for pension coverage and
model fit. Set 1 uses overall WBL and set 2 uses its components.

| Model | Coefficient | Clustered SE | Reconstructed p | R² |
|---|---:|---:|---:|---:|
| OLS 1 | −.004408 / −.004 | .001489 / .001 | .00348 | .82774 / .825 |
| OLS 2 | −.003264 / −.003 | .001519 / .002 | .03302 | .84806 / .846 |
| FE 1 | −.003118 / −.003 | .001305 / .001 | .01721 | .64802 / .648 |
| FE 2 | −.002201 / −.002 | .001123 / .001 | .05063 | .66692 / .665 |

Both estimators cluster by economy. Pooled OLS uses t inference. PanelOLS
absorbs economy effects and reports within R² here. FE 2 earns one star
against two. [Covariance and fit checks](moments.md) show that disabling
debiasing with normal inference moves its p-value to .04725. The published
inference settings remain uncertain. Pooled RMSE was .58380 and .54828
against .54 and .51 in the prose. Even the published SDs and R² imply
higher errors under the script’s formula.

[Sample comparisons](missing.md) require at least one removal and 18
additions to match Table A3. [October WDI density fills](vintages.md) add
15 cases and move FE 2 to p = .04771. [Area estimates](density.md) can
restore the total count while leaving four economy counts wrong. Neither
identifies the authors’ rows or the historical ILO extract.

Forests had one impurity and six permutation ordering discrepancies.
Pension coverage ranked fifth by impurity in both sets and fourth then
fifth by permutation, against fifth throughout. In-sample RMSE was .14979
and .14506 against roughly .12. [Forest sensitivity tests](forests.md)
show that the paper’s reported Python and scikit-learn versions leave six
ordering discrepancies on these rows. Changing seed or order also changes
rankings. Author data and ordering remain unknown.

## SHA-256 evidence

Each source ID maps to one file in the [manifest directory](../sources/README.md).

| Input | SHA-256 |
|---|---|
| `replicationdata.dta` | `0b400670db1d2611ae0740fa99e87c6e0ea7581f31996da019e4d20638025537` |
| `barro-lee-v2.2` | `c7ca4be341825f077e611cbf93280d112a31952a4f28f0a176768f46fa5debd3` |
| `hdr-2025` | `61ed82e5b66c88dfca8ff9fac775c63981ecab6a254862af97acacc41c143117` |
| `wbl-2024-v1` | `60d5504d47adacbe9ab46a83397e91bf1326b42a556923d0c4e6bf0d18c653e5` |
| `wgi-2024` | `9452974e7998b022925fbad34739cfa57d0d13d75944139daa51b49cbfd6bad4` |
| `wpp-2024` | `286ac36bb1415e2e1ade03acfef0a29f0e4c087e2f78e38c48f50c5df89082bc` |
| `ilo-2026-12-12` | `10bb9fbb16fade32cfc66162cf1ce28ed4466c9436a7e95c7cb767b31b450054` |
| `wdi-2025-07-02` | `b33fef211eeebaa43f668f822e7825ea737d7ffada1787d495ee042b4821eaf3` |
| `uv.lock` | `944e878225fc0696374cebe980d334f06719dc7eeac3e4c47ddb166988c38094` |
| `reference/published.json` | `41c9f8ff3f9c3e3183456080f0cb54abeb8f323377292bf57031d33c1f53727c` |
