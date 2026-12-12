# UN demographic and schooling inputs

The three source files were retrieved on 12 December 2026. Each manifest
records the provider URL, release and SHA-256 of the acquired bytes. Parsed
row counts below reflect the full source dates. See the [source contracts](data-sources.md)
for the paper’s access dates, variable mappings and supplement rules.

| Source and manifest | Selected rows | Coverage and units |
| --- | ---: | --- |
| UN DESA Population Division, World Population Prospects 2024, Medium demographic indicators ([wpp-2024](../sources/wpp-2024.toml)) | 36,024 | Medium country/area rows, 1950–2101. The selected measures are blank in 2101. `SRB` is male births per 100 female births, `LEx` is years at birth for both sexes, and `Q5` is deaths before age five per 1,000 live births. |
| UNDP Human Development Report 2025, Composite indices complete time series ([hdr-2025](../sources/hdr-2025.toml)) | 206 | Wide `mys_1990` through `mys_2023`, in years for both sexes aged 25 and over. Includes the source’s aggregate codes for downstream review. |
| Barro and Lee (2013), Educational Attainment Dataset v2.2 ([barro-lee-v2.2](../sources/barro-lee-v2.2.toml)) | 1,898 | `MF`, ages 25–999, at five-year intervals from 1950 to 2010. `yr_sch` is years of schooling. |

The WPP and HDR datasets use CC BY 3.0 IGO. Follow the [WPP download index](https://population.un.org/wpp/assets/downloads.json)
and [HDR terms](https://hdr.undp.org/copyright-and-terms-use). Cite Barro and
Lee ([DOI](https://doi.org/10.1016/j.jdeveco.2012.10.001)) and use the offered
[download](https://github.com/barrolee/BarroLeeDataSet/blob/ee575b42f659bad7445dfc26d19816ede8000e47/BLData/BL2013_MF2599_v2.2.dta)
for local research. The license for redistribution of its data remains
unclear. Keep all source files out of Git and credit the providers with the
actual retrieval date and any processing.

`adapters.education_un.READERS` maps each manifest ID to a reader that takes a
verified local path and returns a DataFrame. Readers retain source codes,
names, dates, and missing measurements, use source column names, and prefer
the combined-sex measures. The HDR CSV uses a Latin-1-compatible encoding.
The WPP reader selects the probability column `Q5`. It omits the separate
`Under5Deaths` count. Numeric checks reject text in measurement fields and
values outside broad plausibility ranges for these releases, including
`SRB` outside 50–150, `Q5` outside 0–1,000, life expectancy outside 0–120
years, and schooling outside 0–50 years. These checks complement the byte
checksums and provider metadata. Panel alignment handles year limits,
economy recoding, gap filling, and division of `SRB` by 100.

## Verification

Run the offline project checks and adapter lint.

```sh
make setup
make check
uv run --offline --no-sync ruff check adapters/education_un.py
uv run --offline --no-sync ruff format --check adapters/education_un.py
```

To acquire and verify only these releases, run the following from the
repository root.

```sh
uv run --offline --no-sync python download_inputs.py wpp-2024 hdr-2025 barro-lee-v2.2
uv run --offline --no-sync python download_inputs.py --offline wpp-2024 hdr-2025 barro-lee-v2.2
```

The WPP and Barro–Lee URLs passed live downloader verification. The HDR
URL returned HTTP 200 with `curl` and matched the pinned digest. Python
urllib’s default User-Agent received HTTP 403 with provider error 1010.
All three files passed offline cache verification and parsed to the row
counts above. To reproduce the parse check after caching the files, run

```sh
uv run --offline --no-sync python - <<'PY'
from pathlib import Path
from adapters.education_un import READERS
from download_inputs import acquire, load_source

for source_id, read in READERS.items():
    source = load_source(Path("sources") / f"{source_id}.toml")
    print(source_id, read(acquire(source, Path("data"), offline=True)).shape)
PY
```
