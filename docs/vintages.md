# WDI vintage sensitivity

## Observed density additions

Filling only missing July 2025 densities from October 2025 adds 15 complete
cases and one economy. The pension coefficient in the fixed effects model
with legal subindicators (FE2) stays negative and crosses the 5% threshold
by a narrow margin. Within R² falls slightly and in-sample RMSE rises.
These are alternative samples, so the RMSE difference also reflects which
observations are scored.

| Density scenario | Cases | Economies | FE2 coefficient | Clustered SE | p | Within R² | RMSE |
|---|---:|---:|---:|---:|---:|---:|---:|
| July baseline or December 2024 fill | 721 | 182 | −.002201 | .001123 | .05063 | .66692 | .20294 |
| October 2025 fill | 736 | 183 | −.002254 | .001136 | .04771 | .66492 | .20341 |
| April 2026 fill | 736 | 183 | −.002252 | .001136 | .04797 | .66500 | .20338 |

December supplies zero missing densities. October and April each supply
220 across the fixed panel. Both admit exactly the same rows as the
prior-only implied land area calculation in `diagnostics.missing`.

- 2022 — ISR, PSE
- 2023 — AZE, CPV, GBR, HKG, KAZ, MYS, NOR, NZL, SOM, SYC, TJK, USA, WSM

On these 15 rows the largest absolute log density difference from that
calculation is 2.7 × 10⁻¹⁵ in October and .00862 in April. The two
additional rows from allowing future area donors (SDN 2010 and SRB 2000)
remain outside each observed fill. The October result provides direct
evidence for the prior-only sensitivity, while leaving two cases short
of Table 1's 738. Mixing dates is a diagnostic only.

## Replacing all eight WDI series

Each replacement uses the same July economy-year grid and all other
pinned sources. We replace missing as well as observed cells, then reapply
the usual transformations and WPP source priorities. Each row below uses
that vintage's complete cases. R² and pension p-values are ordered
OLS1, OLS2, FE1, FE2. FE uses within R².

| WDI | Cases / economies | R² | Pension p-values |
|---|---|---|---|
| December 2024 | 720 / 181 | .82660, .85040, .66306, .67919 | .00247, .02856, .04759, .10407 |
| July 2025 | 721 / 182 | .82774, .84806, .64802, .66692 | .00348, .03302, .01721, .05063 |
| October 2025 | 735 / 183 | .82512, .84530, .64558, .66391 | .00455, .04175, .01624, .04613 |
| April 2026 | 738 / 185 | .82647, .84660, .66104, .67281 | .00372, .04062, .09428, .17073 |

December loses PLW 2019 (fertility). Both later releases lose YEM 2022
(GDP per capita) and add the 15 cases above. April also adds SMR 2023
and VEN 2012 and 2019 as GDP coverage changes. SMR also requires the new density. Matching 738 cases still
leaves 185 economies versus the published 183. All four pension estimates
remain negative in each vintage.

To separate revisions from composition, compare July and each alternative
on their pairwise intersection of complete economy-years. Each intersection
has 720 rows. Compare each side to its full sample above for the effect
of dropping the rows outside the intersection.

| Alternative | FE2 coefficient, July → alternative | FE2 p | Within R² | RMSE |
|---|---|---|---|---|
| December | −.002201 → −.001756 | .05064 → .10407 | .66692 → .67919 | .20308 → .19440 |
| October | −.002188 → −.002216 | .05209 → .04874 | .66545 → .66589 | .20294 → .20280 |
| April | −.002188 → −.001423 | .05209 → .20388 | .66545 → .67627 | .20294 → .19964 |

Only 17 density values change on October's common rows. Those revisions
alone also move FE2 across 5%. December revises 411 fertility and 509
life expectancy observations. April changes 709 urban shares and 234
GDP values alongside changes in fertility, life expectancy, population,
density and migration. These joint comparisons cannot assign effects
to one series. Counts use absolute and relative tolerances of 10⁻¹².
The exercise neither identifies the authors' vintage nor changes the
published benchmarks or the substitute build.

## Reproduction

Use the repository's locked environment and local substitute inputs
(`make setup`, `make download-with-substitutes`). For local research only,
keep the extra World Bank archives outside Git and do not redistribute them.

```sh
directory=$(mktemp -d)
base=https://databankfiles.worldbank.org/public/ddpext_download/Archive
for date in 2024_12_16 2025_10_08 2026_04_09; do
    curl --fail --location "$base/WDI_excel_$date.zip" -o "$directory/$date.zip"
done
sha256sum "$directory"/*.zip
OPENBLAS_NUM_THREADS=1 uv run --offline --no-sync python -m diagnostics.vintages "$directory"
uv run --offline --no-sync pytest -q tests/test_vintages.py
uv run --offline --no-sync ruff check diagnostics/vintages.py tests/test_vintages.py
uv run --offline --no-sync ruff format --check diagnostics/vintages.py tests/test_vintages.py
```

The diagnostic checks ZIP SHA-256 before reading the Data sheet. July
uses [the pinned manifest](../sources/wdi-2025-07-02.toml). The reviewed
alternatives have matching series codes and indicator names, including
constant 2015 US dollars for GDP per capita. December's unit fields are
blank, so unit comparability rests on those names and codes. Calendar
coverage varies, and only 2000–2023 is used.

| Date | ZIP SHA-256 |
|---|---|
| 2024-12-16 | `6c4bc69d159ca520e70e2c27118a5da3cf03d18c7e25be3148cf1a0e709625b1` |
| 2025-10-08 | `9185df6f3029ca6c990d87674dcec60e4633cf0b344bc4ee6459392f1cfdc173` |
| 2026-04-09 | `40a5cdbc3e39ee0d56decfdb94c4a2d1bff8f0ad0b23e47297c18ef266c7a2e8` |
