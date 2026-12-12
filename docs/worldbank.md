# World Bank source adapters

The [source research](data-sources.md#world-bank) identifies the paper’s three
World Bank inputs. The adapter exposes `adapters.worldbank.READERS` by source
ID. Pass the verified path from `download_inputs.acquire` to a reader. Each
reader returns a pandas DataFrame in source units.

| Source ID | World Bank release | Extracted records |
| --- | --- | --- |
| `wdi-historical` | Historical WDI edition cited as 2024 and accessed by the authors on 5 July 2025 | Blocked because the exact edition and bytes remain unresolved |
| `wdi-2025-07-02` | World Development Indicators, 2 July 2025 archive | Eight series in the source research, with country name and code, indicator name and code, and calendar year columns for 1960–2024 |
| `wbl-2024-v1` | Women, Business and the Law 2024, 1.0 historical panel, 4 March 2024 | Economy, Economy Code, ISO Code, Report Year, the published WBL INDEX, and the seven non-pension scores |
| `wgi-2024` | Worldwide Governance Indicators, resource DR0046190, 7 November 2024 | `code`, `year`, `countryname`, `indicator=pv`, and `estimate` in standard normal units |

The July 2025 WDI archive is a substitute and requires explicit selection.
Its workbook supplies annual series metadata, including constant 2015 US
dollars for GDP per capita, male births per female birth for the sex ratio,
and persons for net migration and population. The workbook labels both
count units as `Unit`. Report Year for WBL is the original release’s year.
The extracts preserve source identifiers and missing observations. Economy
alignment, year alignment, logs and other panel transformations belong to
panel construction.

World Bank releases were retrieved on 12 December 2026. SHA-256 digests and
download URLs are pinned in each manifest. The World Bank's current WDI
series metadata reported `License_Type = CC BY-4.0` for all eight series
on that date. WBL and WGI also list CC BY 4.0 in the World Bank catalog.
Use the datasets locally for research, cite the World Bank and contributing
providers, and keep source files out of Git and other distribution channels.
[Dataset terms](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets) ·
[WDI metadata example](https://api.worldbank.org/v2/sources/2/series/SP.DYN.TFRT.IN/metadata?format=json) ·
[WBL catalog](https://datacatalog.worldbank.org/search/dataset/0038489) ·
[WGI catalog](https://datacatalog.worldbank.org/search/dataset/0038026)

## Verification

Run the fixture tests and verify the checksummed releases as follows.

```sh
make setup
make check
uv run --offline --no-sync python download_inputs.py wbl-2024-v1 wgi-2024
uv run --offline --no-sync python download_inputs.py wdi-2025-07-02
uv run --offline --no-sync python download_inputs.py --offline wbl-2024-v1 wgi-2024 wdi-2025-07-02
```

All three releases passed HTTPS download, SHA-256 verification and schema
validation through the CLI. They also passed offline cache verification.
The WDI ZIP contains the 80,645,843-byte workbook, which the reader stages
on disk. It opens the workbook in read-only mode and retains the rows for
the selected series.

The verified files yielded 2,128 WDI rows across 69 columns, 10,260 WBL
rows across 12 columns, and 5,350 WGI rows across five columns. The
WDI read took about 18 seconds and 154 MiB peak process RSS in a fresh
Python process in the verification sandbox.
