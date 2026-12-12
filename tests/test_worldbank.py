from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest
from openpyxl import Workbook

from adapters.worldbank import READERS

WDI = "wdi-2025-07-02"
WBL = "wbl-2024-v1"
WGI = "wgi-2024"
WDI_SERIES = [
    ("SP.DYN.TFRT.IN", "Fertility", "Births per woman", 3.2),
    ("SP.POP.BRTH.MF", "Birth ratio", "Male births per female births", 1.05),
    ("SP.DYN.LE00.IN", "Life expectancy", "Years", 71.2),
    ("SP.POP.TOTL", "Population", "Unit", 8765432),
    ("EN.POP.DNST", "Density", "people per square kilometer of land area", 54.2),
    ("SP.URB.TOTL.IN.ZS", "Urban share", "Percentage", 61.2),
    ("NY.GDP.PCAP.KD", "GDP per capita", "constant 2015 US$", 12345.6),
    ("SM.POP.NETM", "Net migration", "Unit", -504321),
]
WBL_SCORES = (
    "WBL INDEX",
    "ASSETS",
    "ENTREPRENEURSHIP",
    "MARRIAGE",
    "MOBILITY",
    "PARENTHOOD",
    "PAY",
    "WORKPLACE",
)


def make_wdi(tmp_path, *, unit="constant 2015 US$", bad_year=False):
    workbook = Workbook()
    data = workbook.active
    data.title = "Data"
    years = [str(year) for year in range(1960, 2025)]
    if bad_year:
        years[40] = "2001"
    data.append(
        ["Country Name", "Country Code", "Indicator Name", "Indicator Code", *years]
    )
    series = workbook.create_sheet("Series")
    series.append(["Series Code", "Indicator Name", "Unit of measure", "Periodicity"])
    data.append(["Example", "EXP", "Unneeded series", "OTHER", 999])
    for code, name, units, value in WDI_SERIES:
        series.append(
            [code, name, unit if code == "NY.GDP.PCAP.KD" else units, "Annual"]
        )
        data.append(["Example", "EXP", name, code, *([None] * 40), value, ".."])
    workbook_path = tmp_path / "WDIEXCEL.xlsx"
    workbook.save(workbook_path)
    archive = tmp_path / "wdi.zip"
    with ZipFile(archive, "w") as zipped:
        zipped.write(workbook_path, arcname=workbook_path.name)
    return archive


def make_wbl(tmp_path, *, score=71.25, year="2024", drop=None):
    workbook = Workbook()
    panel = workbook.active
    panel.title = "WBL Panel 2024"
    fields = [
        "Economy",
        "Economy Code",
        "ISO Code",
        "Report Year",
        *WBL_SCORES,
        "PENSION",
    ]
    values = ["Example", "EXP", "EXX", year, score, 100, 75, None, 25, 0, 75, 100, 0]
    panel.append([field for field in fields if field != drop])
    panel.append(
        [value for field, value in zip(fields, values, strict=True) if field != drop]
    )
    path = tmp_path / "wbl.xlsx"
    workbook.save(path)
    return path


def make_wgi(tmp_path, *, label="Estimate of Governance (approx. -2.5 to 2.5)"):
    path = tmp_path / "wgi.dta"
    pd.DataFrame(
        {
            "code": ["EXP"] * 3,
            "year": [2022, 2023, 2023],
            "countryname": ["Example"] * 3,
            "indicator": ["pv", "pv", "cc"],
            "estimate": [-3.1, np.nan, 0.3],
            "pctrank": [1.0, np.nan, 40.0],
        }
    ).to_stata(path, write_index=False, variable_labels={"estimate": label})
    return path


def test_wdi_preserves_original_units_and_missing_values(tmp_path):
    data = READERS[WDI](make_wdi(tmp_path)).set_index("Indicator Code")
    assert set(data.index) == {series[0] for series in WDI_SERIES}
    for code, _, _, value in WDI_SERIES:
        assert data.loc[code, "2000"] == value
    assert data["2001"].isna().all()
    assert data["Country Code"].eq("EXP").all()


def test_wdi_rejects_changed_units(tmp_path):
    with pytest.raises(ValueError, match=r"NY\.GDP\.PCAP\.KD.*constant 2015 US"):
        READERS[WDI](make_wdi(tmp_path, unit="current US$"))


def test_wdi_rejects_duplicate_year_heading(tmp_path):
    with pytest.raises(ValueError, match="header"):
        READERS[WDI](make_wdi(tmp_path, bad_year=True))


def test_wbl_preserves_overall_score_and_report_year(tmp_path):
    data = READERS[WBL](make_wbl(tmp_path))
    assert data.columns.tolist() == [
        "Economy",
        "Economy Code",
        "ISO Code",
        "Report Year",
        *WBL_SCORES,
    ]
    assert data.loc[0, "ISO Code"] == "EXX"
    assert data.loc[0, "WBL INDEX"] == 71.25
    assert data.loc[0, "Report Year"] == 2024
    assert pd.isna(data.loc[0, "MARRIAGE"])


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"drop": "ASSETS"}, "ASSETS"),
        ({"score": 101}, "0–100"),
        ({"year": "2023.5"}, "Report Year"),
    ],
)
def test_wbl_rejects_schema_drift(tmp_path, kwargs, message):
    with pytest.raises(ValueError, match=message):
        READERS[WBL](make_wbl(tmp_path, **kwargs))


def test_wgi_uses_only_stability_estimates(tmp_path):
    data = READERS[WGI](make_wgi(tmp_path))
    assert data.columns.tolist() == [
        "code",
        "year",
        "countryname",
        "indicator",
        "estimate",
    ]
    assert data["indicator"].tolist() == ["pv", "pv"]
    assert data.loc[0, "estimate"] == -3.1
    assert pd.isna(data.loc[1, "estimate"])


def test_wgi_rejects_percentiles_as_estimates(tmp_path):
    with pytest.raises(ValueError, match="estimate"):
        READERS[WGI](make_wgi(tmp_path, label="Percentile Rank (0-100)"))
