import pandas as pd
import pytest

from diagnostics.vintages import DENSITY, fill_density, read_archive, replace_wdi


def test_replace_by_key_keeps_panel_and_drops_old_missing_values():
    base = pd.DataFrame(
        {
            "id": ["BBB", "AAA"],
            "year": [2000, 2000],
            "SP.POP.TOTL": [4.0, 5.0],
            "SRB": [100, 101],
        }
    )
    archive = pd.DataFrame(
        {
            "Country Code": ["AAA", "CCC"],
            "Indicator Code": ["SP.POP.TOTL"] * 2,
            "2000": [8.0, 9.0],
        }
    )
    result = replace_wdi(base, archive)
    pd.testing.assert_frame_equal(
        result.drop(columns="SP.POP.TOTL"), base.drop(columns="SP.POP.TOTL")
    )
    assert pd.isna(result.loc[0, "SP.POP.TOTL"])
    assert result.loc[1, "SP.POP.TOTL"] == 8
    assert base.loc[0, "SP.POP.TOTL"] == 4


def test_fill_uses_only_missing_density():
    base = pd.DataFrame({DENSITY: [1.0, None, None], "tfr_c": [2.0, 3.0, 4.0]})
    alternative = pd.DataFrame({DENSITY: [7.0, 8.0, None], "tfr_c": [1.0, 1.0, 1.0]})
    result = fill_density(base, alternative)
    pd.testing.assert_frame_equal(result, base.assign(**{DENSITY: [1.0, 8.0, None]}))
    assert pd.isna(base.loc[1, DENSITY])


def test_reject_unverified_archive(tmp_path):
    path = tmp_path / "test.zip"
    path.write_bytes(b"revised")
    with pytest.raises(ValueError, match="SHA-256"):
        read_archive(path, "0" * 64)
