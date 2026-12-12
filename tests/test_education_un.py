import pandas as pd
import pytest

from adapters.education_un import READERS


def write_wpp(tmp_path, **override):
    country = {
        "LocID": 1,
        "ISO3_code": "AAA",
        "Location": "Country A",
        "LocTypeName": "Country/Area",
        "Variant": "Medium",
        "Time": 2000,
        "SRB": 105.5,
        "LEx": 73,
        "Q5": 20.25,
        "Under5Deaths": 1500,
    } | override
    aggregate = country | {"ISO3_code": "", "LocTypeName": "World"}
    alternative = country | {"Variant": "High"}
    path = tmp_path / "input.csv.gz"
    pd.DataFrame([country, aggregate, alternative]).to_csv(
        path, encoding="utf-8-sig", index=False
    )
    return path


def test_wpp_medium_country_subset_and_original_units(tmp_path):
    result = READERS["wpp-2024"](write_wpp(tmp_path, LEx=""))
    assert len(result) == 1
    assert result.loc[0, ["LocID", "ISO3_code", "Time"]].tolist() == [1, "AAA", 2000]
    assert result.loc[0, ["SRB", "Q5"]].tolist() == [105.5, 20.25]
    assert pd.isna(result.loc[0, "LEx"])
    assert "Under5Deaths" not in result


@pytest.mark.parametrize(
    ("override", "field"),
    [({"SRB": 1.055}, "SRB"), ({"Q5": 1200}, "Q5"), ({"LEx": "oops"}, "LEx")],
)
def test_wpp_rejects_bad_values(tmp_path, override, field):
    with pytest.raises(ValueError, match=field):
        READERS["wpp-2024"](write_wpp(tmp_path, **override))


def write_hdr(tmp_path, *, omit=None, value=9.5):
    record = {"iso3": "AAA", "country": "Côte A", "mys_f_2023": 5}
    record.update({f"mys_{year}": "" for year in range(1990, 2024)})
    record["mys_2000"] = value
    record.pop(omit, None)
    path = tmp_path / "input.csv"
    pd.DataFrame([record]).to_csv(path, encoding="latin-1", index=False)
    return path


def test_hdr_unsplit_schooling_years_and_missing_values(tmp_path):
    result = READERS["hdr-2025"](write_hdr(tmp_path))
    assert result.loc[0, ["iso3", "country", "mys_2000"]].tolist() == [
        "AAA",
        "Côte A",
        9.5,
    ]
    assert pd.isna(result.loc[0, "mys_2023"])
    assert "mys_f_2023" not in result


def test_hdr_rejects_changed_schema(tmp_path):
    with pytest.raises(ValueError, match="mys_2000"):
        READERS["hdr-2025"](write_hdr(tmp_path, omit="mys_2000"))


def test_hdr_rejects_invalid_schooling_years(tmp_path):
    with pytest.raises(ValueError, match="mys_2000"):
        READERS["hdr-2025"](write_hdr(tmp_path, value=-5))


def write_barro_lee(tmp_path, *, omit=None, schooling=0.0):
    record = {
        "BLcode": 1,
        "WBcode": "AAA",
        "country": "Country A",
        "year": 2005,
        "sex": "MF",
        "agefrom": 25,
        "ageto": 999,
        "yr_sch": schooling,
    }
    record.pop(omit, None)
    path = tmp_path / "input.dta"
    pd.DataFrame([record, record | {"sex": "F"}]).to_stata(path, write_index=False)
    return path


def test_barro_lee_age_sex_and_schooling(tmp_path):
    result = READERS["barro-lee-v2.2"](write_barro_lee(tmp_path))
    assert len(result) == 1
    assert result.loc[0, ["BLcode", "WBcode", "year", "yr_sch"]].tolist() == [
        1,
        "AAA",
        2005,
        0,
    ]


def test_barro_lee_requires_age_selector(tmp_path):
    with pytest.raises(ValueError, match="ageto"):
        READERS["barro-lee-v2.2"](write_barro_lee(tmp_path, omit="ageto"))


def test_barro_lee_rejects_invalid_schooling_years(tmp_path):
    with pytest.raises(ValueError, match="yr_sch"):
        READERS["barro-lee-v2.2"](write_barro_lee(tmp_path, schooling=200.0))
