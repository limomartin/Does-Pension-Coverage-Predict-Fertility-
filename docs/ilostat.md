# ILOSTAT old-age pension coverage

The International Labour Organization’s ILOSTAT dataset *Labour
market-related SDG indicators* supplies annual SDG indicator 1.3.1,
“Proportion of population covered by social protection floors/systems
(%)”, for persons above statutory retirement age receiving a pension.
See the [indicator explorer](https://rshiny.ilo.org/dataexplorer05/?lang=en&segment=indicator&id=SDG_0131_SEX_SOC_RT_A)
and the [paper’s source contract](data-sources.md#ilostat).

The authors accessed the series on 23 October 2025. No extract from that
date could be verified, so `ilo-2025-10-23` is blocked. On 12 December
2026 the [ILO live endpoint](https://rplumber.ilo.org/data/indicator/?id=SDG_0131_SEX_SOC_RT_A)
served a 2,405,075-byte CSV with SHA-256
`10bb9fbb16fade32cfc66162cf1ce28ed4466c9436a7e95c7cb767b31b450054`. The response
reported `x-ilostat-last-update: 04/05/2026 12:49:21`. The
`ilo-2026-12-12` version records the actual retrieval date. The endpoint
can revise historical years and serves the live dataset. The downloader
requires explicit selection of this substitute and rejects changed bytes.
During retrieval, the endpoint returned HTTP 403 (Cloudflare 1010) for
Python’s default HTTP user agent and served the pinned bytes with a
project-specific user agent.

The reader selects `indicator=SDG_0131_SEX_SOC_RT`, `sex=SEX_T` and
`classif1=SOC_CONTIG_PENSION`. `obs_value` is the percent of people above
legal retirement age who receive an old-age pension, retained on its
original 0–100 scale. Blank observations and flags remain missing.
The reader retains `ref_area`, `source`, `time`, `obs_status` and
`note_classif`, including all years and any repeated observations.
The verified snapshot yielded 2,095 selected observations across 302
distinct `ref_area` codes, covering 2000–2025. Economy and aggregate
identification and the analysis-year restriction belong to panel assembly.

Use the locally cached data for research and keep payloads out of Git and
distribution. Credit the International Labour Organization and ILOSTAT,
identify this series, state the access date and selection described above,
and link to the [ILO data terms](https://www.ilo.org/rights-and-permissions#data)
and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license.
Avoid implying ILO endorsement.

```sh
make setup
make check
uv run --offline --no-sync ruff check adapters/ilostat.py
uv run --offline --no-sync ruff format --check adapters/ilostat.py
uv run --offline --no-sync python download_inputs.py ilo-2026-12-12
uv run --offline --no-sync python download_inputs.py --offline ilo-2026-12-12
```
