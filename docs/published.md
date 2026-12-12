# Published statistical benchmarks

[Published evidence](../reference/published.json) comes from Anika Ewald and
Patrick A. Puhani, *Does Pension Coverage Predict Fertility? International
Evidence from OLS, Fixed Effects and Machine Learning Random Forests*,
[IZA Discussion Paper 19082, November 2026](https://docs.iza.org/dp19082.pdf).
The source entry records the SHA-256 of the consulted PDF. Page numbers below
match the PDF. The reference is independent of model output.

## Regression columns and precision

Table 1 (p. 12) reports total fertility regressions in column order
`ols1`, `ols2`, `fe1`, `fe2`. Set 1 uses overall WBL and set 2 uses seven
components jointly, excluding pensions. Only OLS has a published intercept
(`const`). A dash means the term is absent. Standard errors cluster by
economy. Compare `r_squared` to ordinary R² for OLS and within R² for economy
fixed effects. Compare economies and observations exactly, and compute
`t_bar` as observations divided by economies.

Decimal strings preserve trailing zeros. For a displayed value x with d
decimal places, accept the closed interval x ± 0.5 × 10⁻ᵈ in decimal arithmetic.
Both endpoints are compatible because the paper does not specify how ties
are rounded. For example, −0.004 covers [−0.0045, −0.0035]. This rule
measures compatibility with display precision only. Compare stars separately
using unrounded p-values, with three for p < 0.01, two for 0.01 ≤ p < 0.05,
one for 0.05 ≤ p < 0.10 and none otherwise. Exact p-values and unrounded
estimates cannot be recovered.

Section 3.2 (pp. 7–8) adds in-sample OLS RMSE of 0.54 and 0.51. Apply the
two-decimal interval to these. The forest RMSE is described as “about 0.12”
for both sets, so report it as context without a pass threshold. FE RMSE
and out-of-bag RMSE lack targets. The authors report Python 3.12 and
scikit-learn 1.7.2 for their forests.

## Forest rankings

Figures 1 and 2 (p. 13) correspond to `rf1` and `rf2`. Each list orders
groups from highest to lowest importance. Every feature in an earlier group
must strictly outrank every feature in a later group. A tie across groups
cannot confirm the published order. No comparison is supported within a group.

Read dark (impurity) and light (permutation) bar lengths separately. Each
measure is normalized to its own maximum. The figures lack numeric labels,
so raw scores, exact normalized lengths and differences in magnitude cannot
be verified. Section 3.2 confirms the first five ranks and positions of
political stability and sex ratio, resolving close bars in Figure 1.
For the remaining comparisons, inspect the embedded images at native resolution
(1517 × 1154 and 1532 × 1166). Allow one pixel of endpoint uncertainty per
bar and group adjacent endpoints separated by at most two pixels transitively.
This leaves Figure 2 impurity ranks 11–13 unresolved among log population,
parenthood and marriage. The paper does not establish a numeric tie.

## Sample context

Appendix A1 (p. 14) supplies short definitions, units and sources by script
variable. A2 (pp. 15–16) reports unweighted summaries of the unbalanced
2000–2023 sample. Each overall array holds mean, standard deviation, minimum
and maximum. Between and within arrays omit the mean. Retain the printed
precision even where inconsistent within a row. [Table A3](table-a3.md)
(pp. 17–18) supplies economy totals in the linked JSON file. These appendix
checks help diagnose input differences. They cannot establish identical
economy-year keys or reproduce the original microdata.

## Statistics export

Both replication commands write `statistics.json` to the chosen output
directory. `table_1` and `figures` use the model and variable keys from the
reference. Values retain the models’ floating-point precision and use JSON
`null` for undefined statistics.

- Each `table_1` model has `economies`, `observations`, `t_bar`,
  `r_squared`, `rmse`, and `terms`. Each fitted term records its
  `coefficient`, clustered `standard_error`, and `p_value`. OLS includes
  `const` even though the workbook omits that row.
- Each `figures` model has `economies`, `observations`, `t_bar`, `rmse`,
  and `oob_rmse`. The `impurity` and `permutation` objects map feature names
  to the normalized values used to draw the two bar series.
- `input` records the absolute Stata file `path`, its `sha256`, and its
  `kind`. Explicit authors’ input has kind `authors`. Standard input has
  kind `substitutes` when its hash matches `data/processed/summary.json`.
  The `substitutes` object records the matching substitute source pins.
  Other standard inputs have kind `unclassified` and an empty
  `substitutes` object.
- `versions` records the actual `python` and `scikit_learn` versions.

## Verification report

`make verify OUTPUT_DIR=results` compares the saved `statistics.json`
with the published reference without refitting. It writes
`verification.json` in the same directory and prints the sample counts and
each forest order discrepancy. The command succeeds only if all required
checks pass. A disagreement has status `mismatch`. Missing or invalid
evidence has status `unverifiable`. Both make a required check fail, and
the overall status reports `mismatch` when both occur.

The report includes the input provenance, the runtime and paper versions,
required check totals by metric, and the actual and expected values for
each check. JSON number tokens with decimals are read as decimals and
written as strings in the report to preserve precision. For Table 1, the
reported `t_bar` must agree with the saved sample counts at the precision
of the export. The verifier then compares the ratio calculated from those
counts with the printed interval.

Each forest order check names the two features, their scores, and the
indices of their published groups in expected descending order. Group
indices start at one. A pair contributes once to the model and measure
total, and once to each of its two groups’ totals. Pairs within the same
published group are unresolved. Forest sample sizes, RMSE, out-of-bag RMSE,
and importance magnitudes provide context. The unsupported precision in
these statistics does not contribute to the required check totals.
