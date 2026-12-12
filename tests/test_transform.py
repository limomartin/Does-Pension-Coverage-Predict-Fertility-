import math

import pandas as pd
import pytest

from adapters.transform import transform
from replication_input import validate_replication_data


@pytest.fixture
def aligned():
    return pd.DataFrame(
        {
            "id": "AAA",
            "year": [2000, 2005, 2006],
            "SP.DYN.TFRT.IN": 2.4,
            "obs_value": 84,
            "WBL INDEX": 62.5,
            "ASSETS": 100,
            "ENTREPRENEURSHIP": 75,
            "MARRIAGE": 60,
            "MOBILITY": 50,
            "PARENTHOOD": 0,
            "PAY": 25,
            "WORKPLACE": 80,
            "SRB": [105, None, None],
            "SP.POP.BRTH.MF": [1.01, 1.02, None],
            "SP.DYN.LE00.IN": [70, None, None],
            "LEx": [74, 75, None],
            "Q5": 35,
            "mys": [10, None, None],
            "yr_sch": [8, 9, None],
            "SP.POP.TOTL": 100000,
            "EN.POP.DNST": 200,
            "NY.GDP.PCAP.KD": 3500,
            "SP.URB.TOTL.IN.ZS": 55,
            "estimate": -0.5,
            "SM.POP.NETM": -125000,
        }
    )


def test_units_and_provenance(aligned):
    panel, sources = transform(aligned)
    validate_replication_data(panel)
    assert panel.isna().equals(sources.isna())
    pd.testing.assert_frame_equal(panel[["id", "year"]], sources[["id", "year"]])
    for column, source, expected in [
        ("tfr_c", "wdi", 2.4),
        ("t_covpen_ilo", "ilo", 84),
        ("t_mort5_un", "wpp", 35),
        ("pols_wdi", "wgi", -0.5),
        ("netmig_wdi", "wdi", -0.125),
        ("pop_urb_wdi", "wdi", 55),
        ("log_pop_wdi", "wdi", math.log(100000)),
        ("log_popdens_c", "wdi", math.log(200)),
        ("log_gdppc_2015_wdi", "wdi", math.log(3500)),
        ("i_blaw_wdi", "wbl", 62.5),
        ("i_blaw_assets_wdi", "wbl", 100),
        ("i_blaw_entre_wdi", "wbl", 75),
        ("i_blaw_marri_wdi", "wbl", 60),
        ("i_blaw_mobil_wdi", "wbl", 50),
        ("i_blaw_parent_wdi", "wbl", 0),
        ("i_blaw_pay_wdi", "wbl", 25),
        ("i_blaw_work_wdi", "wbl", 80),
    ]:
        assert panel.loc[0, column] == pytest.approx(expected)
        assert sources.loc[0, column] == source


def test_only_same_row_fallback(aligned):
    panel, sources = transform(aligned)
    for column, values, names in [
        ("sexratio_c", [1.05, 1.02], ["wpp", "wdi"]),
        ("t_lifexp_c", [70, 75], ["wdi", "wpp"]),
        ("t_meanys_c", [10, 9], ["hdr", "barro"]),
    ]:
        assert panel[column].tolist()[:2] == pytest.approx(values)
        assert sources[column].tolist()[:2] == names
        assert pd.isna(panel.loc[2, column])


@pytest.mark.parametrize(
    "column,value",
    [
        ("WBL INDEX", 101),
        ("PAY", -1),
        ("SP.POP.TOTL", 0),
        ("EN.POP.DNST", -2),
        ("NY.GDP.PCAP.KD", 0),
    ],
)
def test_invalid_scale(aligned, column, value):
    aligned.loc[0, column] = value
    with pytest.raises(ValueError, match=column):
        transform(aligned)
