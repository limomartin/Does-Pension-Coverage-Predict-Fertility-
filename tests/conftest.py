"""Shared synthetic input for the replication checks."""

from datetime import datetime

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def synthetic_panel():
    from replication_input import FEATURES_OVERALL, FEATURES_SUBINDICATORS

    rng = np.random.default_rng(4950)
    economies = [f"economy_{number:02d}" for number in range(24)]
    years = [1999, 2000, 2001, 2002, 2023, 2024]
    panel = pd.MultiIndex.from_product(
        [economies, years], names=["id", "year"]
    ).to_frame(index=False)
    panel["year"] = panel["year"].astype("int32")
    for feature in dict.fromkeys(FEATURES_OVERALL + FEATURES_SUBINDICATORS):
        panel[feature] = rng.uniform(1, 10, len(panel))
    panel["tfr_c"] = 2 + 0.1 * panel["t_covpen_ilo"] + rng.normal(0, 0.2, len(panel))
    panel.loc[1, "i_blaw_wdi"] = np.nan
    panel.loc[2, "i_blaw_assets_wdi"] = np.nan
    return panel


@pytest.fixture
def synthetic_stata_path(tmp_path, synthetic_panel):
    path = tmp_path / "synthetic.dta"
    synthetic_panel.to_stata(path, write_index=False, time_stamp=datetime(2000, 1, 1))
    return path
