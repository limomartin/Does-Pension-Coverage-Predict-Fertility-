import numpy as np
import pandas as pd
import pytest

from diagnostics.missing import restore_density, scenarios
from replication_input import MODEL_COLUMNS


def panel():
    frame = pd.DataFrame(1.0, index=range(6), columns=MODEL_COLUMNS)
    frame["id"] = ["AAA", "AAA", "AAA", "AAA", "BBB", "CCC"]
    frame["year"] = [2002, 2000, 2001, 2003, 2001, 2001]
    frame["log_pop_wdi"] = np.log([800, 200, 300, 400, 500, 600])
    frame["log_popdens_c"] = np.log([80, 10, np.nan, np.nan, np.nan, np.nan])
    frame.loc[3, "t_covpen_ilo"] = np.nan
    return frame


def test_density_uses_original_same_economy_area_and_earlier_tie():
    source = panel()
    restored = restore_density(source)
    expected = panel()
    expected.loc[2, "log_popdens_c"] = np.log(15)
    pd.testing.assert_frame_equal(restored, expected)
    pd.testing.assert_frame_equal(source, panel())


def test_prior_only_avoids_backcasting():
    source = panel().drop(index=1)
    assert np.isnan(restore_density(source, prior_only=True).loc[2, "log_popdens_c"])
    assert restore_density(source).loc[2, "log_popdens_c"] == pytest.approx(np.log(30))


def test_scenarios_restore_only_deficits_and_vary_all_mrt_omissions():
    source = panel()
    source.loc[[4, 5], "id"] = "MRT"
    source.loc[5, "year"] = 2002
    source.loc[[4, 5], "log_popdens_c"] = 1
    samples = dict(scenarios(source, {"AAA": 2, "MRT": 1}))
    assert len(samples["density"].dropna()) == 5
    assert len(samples["deficits"].dropna()) == 4
    assert 2 not in samples["deficits"].dropna().index
    assert set(samples["omit-MRT-2001"].index) == set(source.index) - {4}
    assert set(samples["omit-MRT-2002"].index) == set(source.index) - {5}
