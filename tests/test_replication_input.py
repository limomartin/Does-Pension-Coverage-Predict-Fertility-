"""Exercise the Stata input contract with a synthetic panel."""

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from linearmodels.panel import PanelOLS
from sklearn.ensemble import RandomForestRegressor

from replication_input import (
    FEATURES_OVERALL,
    FEATURES_SUBINDICATORS,
    load_replication_data,
    validate_replication_data,
)


def test_stata_round_trip(synthetic_panel, synthetic_stata_path):
    actual = load_replication_data(synthetic_stata_path)

    pd.testing.assert_frame_equal(actual, synthetic_panel)


def test_stata_labelled_keys_preserve_codes(tmp_path, synthetic_panel):
    path = tmp_path / "labelled.dta"
    synthetic_panel["id"] = pd.factorize(synthetic_panel["id"])[0].astype("int32")
    synthetic_panel.to_stata(
        path, write_index=False, value_labels={"id": {0: "first", 1: "second"}}
    )

    pd.testing.assert_frame_equal(load_replication_data(path), synthetic_panel)


@pytest.mark.parametrize(
    "column", ["id", "year", "tfr_c", "i_blaw_wdi", "i_blaw_pay_wdi"]
)
def test_missing_required_column(synthetic_panel, column):
    with pytest.raises(ValueError, match=column):
        validate_replication_data(synthetic_panel.drop(columns=column))


def test_duplicate_panel_key(synthetic_panel):
    panel = pd.concat([synthetic_panel, synthetic_panel.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="Duplicate.*id.*year"):
        validate_replication_data(panel)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("id", ""),
        ("id", None),
        ("year", "2000"),
        ("year", 2000.5),
        ("year", np.nan),
        ("tfr_c", "2.0"),
        ("i_blaw_wdi", np.inf),
        ("i_blaw_assets_wdi", True),
    ],
)
def test_unusable_types_and_values(synthetic_panel, column, value):
    synthetic_panel[column] = value
    with pytest.raises(ValueError, match=column):
        validate_replication_data(synthetic_panel)


def test_fixture_samples_can_estimate_both_specifications(synthetic_stata_path):
    panel = load_replication_data(synthetic_stata_path)
    panel = panel.loc[panel["year"].between(2000, 2023)]
    both_specifications = list(dict.fromkeys(FEATURES_OVERALL + FEATURES_SUBINDICATORS))
    forest_sample = panel.dropna(subset=["tfr_c", *both_specifications])
    assert len(panel) == 96
    assert len(forest_sample) == 94

    for features in (FEATURES_OVERALL, FEATURES_SUBINDICATORS):
        regression_sample = panel.dropna(subset=["tfr_c", *features])
        assert len(regression_sample) == 95
        regressors = sm.add_constant(regression_sample[features])
        assert np.linalg.matrix_rank(regressors) == regressors.shape[1]
        ols = sm.OLS(regression_sample["tfr_c"], regressors).fit(
            cov_type="cluster", cov_kwds={"groups": regression_sample["id"]}
        )
        indexed = regression_sample.set_index(["id", "year"])
        fixed_effects = PanelOLS(
            indexed["tfr_c"], indexed[features], entity_effects=True
        ).fit(cov_type="clustered", cluster_entity=True)
        for result in (ols, fixed_effects):
            assert result.nobs == 95
            assert np.isfinite(result.params).all()

        forest = RandomForestRegressor(n_estimators=5, random_state=4950)
        forest.fit(forest_sample[features], forest_sample["tfr_c"])
        assert np.isfinite(forest.predict(forest_sample[features])).all()
