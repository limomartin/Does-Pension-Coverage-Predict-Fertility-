# Data sources for Ewald and Puhani

Section 2, Table A1 and the references define the targets below.
[IZA Discussion Paper 19082 (November 2026, PDF)](https://docs.iza.org/dp19082.pdf)

The authors’ [source list](../Ewald_Puhani_Pension_Coverage_Fertility_Data%20Sources_and_Links.pdf)
specifies the ILO series, WBL method and Barro–Lee file. Match World Bank
references by title because the letter suffixes differ between documents.
Dates below are the authors’ reported access dates. They establish neither
the exact bytes nor the revision downloaded.

## Prepared panel

On 12 December 2026 the publisher and [RePEc](https://ideas.repec.org/p/iza/izadps/dp19082.html)
linked the paper. Footnote 1 points to the [authors’ repository](https://github.com/puhanipa/Does-Pension-Coverage-Predict-Fertility-/tree/51f3cae115a436f62eb628767cfaa2c7fbf4dc23).
Its only branch contained the source list, script and README, with no
[releases](https://github.com/puhanipa/Does-Pension-Coverage-Predict-Fertility-/releases).
[DataCite](https://api.datacite.org/dois?query=titles.title:%22Does%20Pension%20Coverage%20Predict%20Fertility%22)
and [Zenodo](https://zenodo.org/api/records?q=%22Does%20pension%20coverage%20predict%20fertility%22)
returned zero hits for the quoted main title. No verified prepared panel or
license for it was found. A separately authorized file must satisfy the
[Stata contract](stata-input.md). A reconstruction cannot establish the
provenance of an authors’ file.

## Use and verification

Download only for local research where terms permit. Keep data out of Git
and do not redistribute. Cite each producer, dataset, release, URL and actual
access date, link its license, describe changes and avoid implying endorsement.
Retain source identifiers, dates and missing values through extraction.
Keep 2000–2023 for analysis. Table A1 allows supplements only for missing
primary observations in the same economy and year. Follow the
[alignment rules](alignment.md) before applying Table A1.
Do not interpolate, assign aggregates or pick among duplicate keys.
A newer or uncertain substitute requires explicit opt-in and a pinned
checksum. Leave an unavailable historical input blocked.

The historical ILOSTAT extract and the exact WDI edition used in the paper
are blocked. The opt-in acquisition target selects the pinned 12 December
2026 ILOSTAT snapshot and 2 July 2025 WDI archive alongside WBL 1.0,
WGI 2024, WPP 2024, HDR 2025 and Barro–Lee v2.2. The target validates
each file against its checksum and source schema. See the
[source manifest guide](../sources/README.md) for the commands.

## Table A1 panel

`adapters.transform.transform(aligned)` returns the [script input](stata-input.md)
and an identically shaped source record. Both retain every aligned
`id` and `year`. Each observed model value has a source key from
`adapters.alignment.SUBSTITUTE_BUILD`, which identifies the pinned
manifest. Missing values have missing source keys. Conversion precedes
supplementation so the WDI sex ratio stays in its published units.
Nonpositive log inputs and WBL scores outside 0–100 stop the build to
avoid silently changing the estimation sample.

## ILOSTAT

The International Labour Organization’s Labour market-related SDG indicators
(23 October 2025), [annual SDG 1.3.1](https://rshiny.ilo.org/dataexplorer05/?lang=en&segment=indicator&id=SDG_0131_SEX_SOC_RT_A),
supply `t_covpen_ilo`. The [live CSV](https://rplumber.ilo.org/data/indicator/?id=SDG_0131_SEX_SOC_RT_A)
has `indicator=SDG_0131_SEX_SOC_RT`, `sex=SEX_T`,
`classif1=SOC_CONTIG_PENSION`. Use `obs_value` in percent of people above
legal retirement age receiving an old-age pension. Preserve `ref_area`,
`time`, source and flags. No dated October extract was verified.
The live series can change retrospectively.
[ILO terms](https://www.ilo.org/rights-and-permissions#data) cover datasets
and metadata published from 3 May 2023 under CC BY 4.0, with exceptions
including restricted microdata.

## World Bank

All three datasets were accessed 5 July 2025. The linked catalog entries
list CC BY 4.0. [Dataset terms](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets)
include additional conditions on disputes and third-party rights.
Credit contributing providers and check series-specific exceptions before use.

### World Development Indicators

The [WDI catalog](https://datacatalog.worldbank.org/search/dataset/0037712)
is updated over time. The [archive](https://datatopics.worldbank.org/world-development-indicators/wdi-archives.html)
lists several 2024 editions and [2 July 2025](https://databank.worldbank.org/data/download/Archive/WDI_excel_2025_07_02.zip)
as the closest prior release. Treat the latter as a candidate because the
bibliography says 2024 without specifying the extract. Use economy code and
calendar year. Natural logs are inferred from Table A2 and require positive inputs.

| WDI series | Source units and panel field |
| --- | --- |
| SP.DYN.TFRT.IN | Births per woman → `tfr_c` |
| SP.POP.BRTH.MF | Male births per female birth → supplement `sexratio_c` |
| SP.DYN.LE00.IN | Life expectancy at birth in years, both sexes → `t_lifexp_c` |
| SP.POP.TOTL | Persons → natural log for `log_pop_wdi` |
| EN.POP.DNST | People per km² of land → natural log for `log_popdens_c` |
| SP.URB.TOTL.IN.ZS | Urban residents as percent of total → `pop_urb_wdi` |
| NY.GDP.PCAP.KD | Per capita constant 2015 US dollars → natural log for `log_gdppc_2015_wdi` |
| SM.POP.NETM | Annual net migrants in persons → divide by 1,000,000 for `netmig_wdi` |

### Women, Business and the Law

Use the [WBL](https://datacatalog.worldbank.org/search/dataset/0038489)
[1.0 historical panel](https://wbl.worldbank.org/content/dam/sites/wbl/documents/2024/WBL2024-1-0-Historical-Panel-Data.xlsx),
file dated 4 March 2024, sheet `WBL Panel 2024`, 1971–2024.
Keep Economy Code, ISO Code and Report Year. Use the preceding calendar
year for the legal framework as documented
in the alignment rules. The authors’ actual merge remains unverified.
Use the supplied WBL INDEX for
`i_blaw_wdi`. Assets, Entrepreneurship, Marriage, Mobility, Parenthood,
Pay and Workplace map respectively to `i_blaw_{assets,entre,marri,mobil,parent,pay,work}_wdi`.
All scores run from 0 to 100. Exclude Pension from the component model
and preserve the published overall index.

### Worldwide Governance Indicators

[WGI catalog](https://datacatalog.worldbank.org/search/dataset/0038026)
resource [DR0046190](https://datacatalogfiles.worldbank.org/ddh-published/0038026/DR0046190/wgidataset.dta)
dated 7 November 2024 covers 1996–2023. For each `code` and `year` select
`indicator=pv`, field `estimate` (PV.EST), for `pols_wdi`. Political
Stability and Absence of Violence/Terrorism is in standard normal units.
Percentile ranks and updated historical calculations differ. Observe the
[WGI research guidance](https://www.worldbank.org/en/publication/worldwide-governance-indicators/usage-advisory).

## UN World Population Prospects

UN DESA Population Division, World Population Prospects 2024, Online Edition
(7 April 2026). The [download index](https://population.un.org/wpp/assets/downloads.json)
specifies CC BY 3.0 IGO. In the [medium CSV](https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/CSV_FILES/WPP2024_Demographic_Indicators_Medium.csv.gz)
retain economy rows using `LocID`, `ISO3_code`, `Time`, `Variant=Medium`.
Historical observations through 2023 carry this variant too. Divide `SRB`
(males per 100 female births) by 100 for `sexratio_c` before filling gaps from
WDI. Use `LEx` in years, both sexes, only to supplement WDI life expectancy.
Use `Q5` per 1,000 live births for `t_mort5_un`. `Under5Deaths` is a count.

## UNDP Human Development Report

UNDP, Human Development Report 2025 (20 June 2025).
The [2025 codebook](https://hdr.undp.org/sites/default/files/2025_HDR/HDR25_Composite_indices_metadata.xlsx)
identifies mean years of schooling in the [complete time series](https://hdr.undp.org/sites/default/files/2025_HDR/HDR25_Composite_indices_complete_time_series.csv).
Use `iso3` and `mys_YYYY` (1990–2023), both sexes aged 25 and over,
in years for `t_meanys_c`. [HDR terms](https://hdr.undp.org/copyright-and-terms-use)
specify CC BY 3.0 IGO.

## Barro and Lee

Barro and Lee (2013), [doi:10.1016/j.jdeveco.2012.10.001](https://doi.org/10.1016/j.jdeveco.2012.10.001).
The authors’ [v2.2 file](https://github.com/barrolee/BarroLeeDataSet/blob/ee575b42f659bad7445dfc26d19816ede8000e47/BLData/BL2013_MF2599_v2.2.dta)
has `sex=MF`, `agefrom=25`, `ageto=999`. Use `yr_sch` in years to fill
missing UNDP values, retaining `BLcode`, `WBcode` and `year`.
Only 2000, 2005 and 2010 overlap the panel. No access date is given.
The [download page](https://github.com/barrolee/BarroLeeDataSet/blob/master/Data.md)
offers the file and the README requests citation. The [MIT license](https://github.com/barrolee/BarroLeeDataSet/blob/master/LICENSE)
names software and documentation. Its application to the data is unclear.
Limit use to the offered local research download with citation.
