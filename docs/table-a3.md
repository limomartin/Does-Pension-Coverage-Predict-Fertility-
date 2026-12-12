# Published estimation sample benchmark

[The Table A3 benchmark](../reference/table_a3.json) maps each economy's
ISO 3166-1 alpha-3 code to its published observation count across
2000–2023. It contains 183 economies and sums to 738 economy-year
observations, matching the sample totals reported in the paper.

The source is Anika Ewald and Patrick A. Puhani (2026), *Does Pension
Coverage Predict Fertility? International Evidence from OLS, Fixed Effects
and Machine Learning Random Forests*, IZA Discussion Paper No. 19082,
Table A3, “Observations by economy in the sample.”
[Discussion paper (PDF)](https://docs.iza.org/dp19082.pdf)

Section 2 separately reports 122 observations in 2000 and 130 in 2019.
Table A3 gives economy totals, so those two annual totals provide
additional benchmarks for the reconstructed panel. Comparing individual
economy-year keys requires row-level reference data.

The transcription was cross-checked against the layout-preserving PDF text
for all four table columns on both pages. Economy codes were checked against
the country metadata in the pinned July 2025 WDI archive. The names Congo,
Rep (`COG`), Cote d'Ivoire (`CIV`), Sao Tome and Principe (`STP`), and
Turkiye (`TUR`) match the metadata after punctuation and accent differences
are accounted for.
The JSON contains only the published counts keyed by economy code.

Run the integrity tests from the repository root after `make setup`:

```sh
uv run --offline --no-sync pytest -q tests/test_table_a3.py
```

The tests check the aggregate totals, code format and uniqueness, integer
count range, and selected economy mappings that could be confused during
transcription.
