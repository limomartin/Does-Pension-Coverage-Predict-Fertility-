import pandas as pd
import pytest

from adapters.alignment import align_sources
from adapters.worldbank import WBL_COLUMNS


@pytest.fixture
def sources():
    ids = ["ROU", "MDA", "XKX", "HKG", "PSE"]
    return {
        "wdi": pd.DataFrame(
            {
                "Country Code": [*ids, "WLD", "CHI", "ZZZ"],
                "Country Name": [*ids, "World", "Channel Islands", "Unknown"],
                "Indicator Code": "SP.DYN.TFRT.IN",
                "2000": 1,
                "2023": 3,
                "2024": 4,
            }
        ),
        "wpp": pd.DataFrame(
            {"ISO3_code": [*ids, "TWN"], "Time": 2000, "SRB": 104, "LEx": 71, "Q5": 5}
        ),
        "wgi": pd.DataFrame(
            {"code": ["ROM", "WBG", "ANT"], "year": 2000, "estimate": [1, 2, 3]}
        ),
        "wbl": pd.DataFrame(
            {
                "ISO Code": ["KSV", "ROU", "ROU"],
                "Report Year": [2024, 2000, 2001],
                **{col: [50, 60, 70] for col in WBL_COLUMNS[4:]},
            }
        ),
        "ilo": pd.DataFrame(
            {
                "ref_area": ["KOS", "X01", "HKG"],
                "time": [2023, 2000, 2024],
                "obs_value": 80,
            }
        ),
        "hdr": pd.DataFrame({"iso3": ["HKG", "ZZK.WORLD"], "mys_2000": 8}),
        "barro": pd.DataFrame(
            {"WBcode": ["ROM", "ROU"], "year": 2000.0, "yr_sch": [9, 10]}
        ),
    }


def test_alignment(sources):
    panel, audit = align_sources(sources)
    assert set(panel.id) == {"ROU", "MDA", "XKX", "HKG", "PSE"}
    assert set(panel.year) == {2000, 2023}
    rows = panel.set_index(["id", "year"], verify_integrity=True)
    assert rows.loc[("XKX", 2023), ["WBL INDEX", "obs_value"]].tolist() == [50, 80]
    assert rows.loc[("ROU", 2000), ["estimate", "yr_sch", "WBL INDEX"]].tolist() == [
        1,
        10,
        70,
    ]
    assert rows.loc[("MDA", 2000), "yr_sch"] == 9
    assert rows.loc[("HKG", 2000), "mys"] == 8
    assert pd.isna(rows.loc[("HKG", 2023), "mys"])
    assert rows.loc[("PSE", 2000), "estimate"] == 2
    assert set(audit.loc[audit.status == "aggregate", "source_code"]) == {
        "WLD",
        "CHI",
        "ZZK.WORLD",
        "X01",
    }
    assert set(audit.loc[audit.status == "unmatched", "source_code"]) == {
        "ZZZ",
        "ANT",
        "TWN",
    }


@pytest.mark.parametrize("source", ["wgi", "wdi", "wpp", "wbl", "hdr", "barro", "ilo"])
def test_duplicate_keys(sources, source):
    frame = sources[source]
    extra = frame.iloc[:1].copy()
    if source == "wgi":
        extra["code"] = "ROU"
    sources[source] = pd.concat([frame, extra], ignore_index=True)
    with pytest.raises(ValueError, match=source):
        align_sources(sources)


def test_fractional_year(sources):
    sources["barro"]["year"] = 2000.5
    with pytest.raises(ValueError, match="year"):
        align_sources(sources)
