# Economy and year alignment

The [source contracts](data-sources.md) identify the seven inputs. The
offline `load_with_substitutes` function explicitly selects the pinned
July 2025 WDI and December 2026 ILO releases, verifies all files and calls
`align_sources`. It returns a panel in source units and a code audit.
The latter counts in-period economy-year rows by source, original code,
mapped ID and status, including rows with missing values.

## Keys and exclusions

WDI supplies fertility and WPP supplies child mortality. Both are required
without fallback. Keep WDI codes also found among WPP country/area codes,
including separate territories such as Hong Kong. The pinned files give
216 economies and 5,184 unique rows for 2000–2023. Join other series to
those keys without dropping incomplete rows. Reject duplicate keys after
recoding, including repeated WDI economy-indicator-years before pivoting.

The audit separates 50 WDI groups (including the combined Channel Islands),
85 ILO groups (`X` plus two digits and `XA1`) and 11 HDR groups (`ZZ` prefix).
Keep unmatched codes in the audit only. For example, Taiwan lacks a WDI
row, and WGI's former Netherlands Antilles cannot be assigned to successor
territories. Preserve each provider's retrospective coverage without
splitting or pooling past observations across borders.

The crosswalk uses the pinned files' labels and codes.

* WGI country names identify ADO as AND, ROM as ROU, TMP as TLS,
  WBG as PSE and ZAR as COD. WBL supplies the latter four directly in
  ISO Code, so use that column instead of Economy Code.
* Kosovo is KSV in WBL and WGI, KOS in ILO and XKX in WPP and WDI.
* In Barro–Lee, BLcode 326 is labelled Republic of Moldova with WBcode
  ROM, mapped to MDA. Romania is separately coded 153, ROU. BLcode 329
  identifies Serbia, SER, mapped to SRB.

## Calendar years

Use annual labels as supplied except for WBL. Its About sheet states
“The data for each report year is current as of the previous calendar year.”
Use Report Year minus one, including report 2024 for calendar 2023. This
reconstructs the legal reference year. The authors' implementation remains
unverified. Do not interpolate absent years, including WGI 2001 and gaps
between five-year Barro–Lee observations.

A diagnostic applying the Table A1 supplements and requiring all model
inputs on these pins yielded 721 complete rows. On those keys the mean
WBL index was 74.91 using the stated reference year and 74.29 joining
directly on Report Year. Table A2 reports 74.96 on a different sample.

All 183 Table A3 economies appear on the aligned grid. Somalia alone
drops out of the preliminary complete sample. Its 2021 pension observation
lacks schooling, and its 2023 observation lacks population density.
The substitute WDI lacks 2023 density for all economies. These findings
cannot establish the exact cause of differences from the authors' sample.

## Verification

Run the following after caching the seven pins with
`make download-with-substitutes`. The automated tests cover code collisions,
aggregates, unmatched territories, duplicates and date boundaries.

```sh
make check
uv run --offline --no-sync python - <<'PY'
from adapters.alignment import load_with_substitutes

panel, audit = load_with_substitutes()
assert len(panel) == 5184 and not panel.duplicated(["id", "year"]).any()
print(audit.groupby(["source", "status"]).rows.agg(["size", "sum"]))
print(panel.loc[panel.id == "SOM", ["year", "obs_value", "mys", "yr_sch", "EN.POP.DNST"]])
PY
```

## Estimation samples

The opt-in build retains incomplete rows in the Stata panel. It reads
the file back through the replication loader and compares every key,
value and missing entry before computing the following local reports in
`data/processed/`. Repeated builds refresh the reports.

* `alignment.csv` records the code audit described above.
* `sources.csv` has the same keys and columns as the panel. Each nonmissing
  model value has its provider key, including supplements.
* `samples.csv` records inclusion by economy and year for `overall` and
  `subindicators` (each shared by OLS and fixed effects) and `forests`
  (complete for the union of both specifications). The corresponding
  `_reasons` columns list all missing required fields separated by spaces.
* `summary.json` maps provider keys to manifest IDs, labels the substitutes,
  gives the panel SHA-256 and compares each sample with [published
  counts](table-a3.md). Each delta is reconstructed minus published.
  Economy counts use the union of sampled and benchmark codes, counting
  absence as zero.

On these pins all three filters select the same 721 observations from
182 economies, short of the published totals by 17 observations and one
economy. The sample has 121 observations in 2000 (one fewer) and 130 in
2019 (equal). Of 183 Table A3 totals, 164 agree, 18 are short one and
Mauritania has five observations against four published.

Even before requiring controls, Timor-Leste and South Africa each have
one fewer pension observation than their Table A3 totals. Across benchmark
economies, 31 rows with pensions fail the complete-case filter, including
17 missing only density. Those 17 exclusions cannot be equated to the net
shortfall of 17. Published totals do not identify which years the authors
used for each economy. The build neither adjusts values nor selects rows
to match the benchmarks.
