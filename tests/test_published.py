"""Cross-check published evidence without requiring a local paper or model run."""

import json
import re
from decimal import Decimal
from pathlib import Path

from replication_input import FEATURES_OVERALL, FEATURES_SUBINDICATORS, MODEL_COLUMNS

REFERENCE = Path(__file__).resolve().parents[1] / "reference"


def published():
    return json.loads((REFERENCE / "published.json").read_text())


def test_table_one():
    counts = json.loads((REFERENCE / "table_a3.json").read_text())
    models = published()["table_1"]
    assert set(models) == {"ols1", "ols2", "fe1", "fe2"}
    for name, r2, pension in zip(
        ("ols1", "ols2", "fe1", "fe2"),
        ("0.825", "0.846", "0.648", "0.665"),
        ("-0.004***", "-0.003**", "-0.003**", "-0.002**"),
        strict=True,
    ):
        model = models[name]
        features = FEATURES_OVERALL if name.endswith("1") else FEATURES_SUBINDICATORS
        assert set(model["terms"]) == set(features) | (
            {"const"} if name.startswith("ols") else set()
        )
        assert model["economies"] == len(counts) == 183
        assert model["observations"] == sum(counts.values()) == 738
        assert model["t_bar"] == "4.0"
        assert model["r_squared"] == r2
        term = model["terms"]["t_covpen_ilo"]
        assert term["coefficient"] + term["stars"] == pension
        for term in model["terms"].values():
            assert re.fullmatch(r"-?\d+\.\d{3}", term["coefficient"])
            assert re.fullmatch(r"\d+\.\d{3}", term["standard_error"])
            assert term["stars"] in ("", "*", "**", "***")
    assert [models[k].get("rmse") for k in ("ols1", "ols2", "fe1", "fe2")] == [
        "0.54",
        "0.51",
        None,
        None,
    ]


def test_figures_against_section_3_2():
    for name, features in (("rf1", FEATURES_OVERALL), ("rf2", FEATURES_SUBINDICATORS)):
        forest = published()["figures"][name]
        assert forest["approximate_rmse"] == "0.12"
        for measure in ("impurity", "permutation"):
            groups = forest[measure]
            flat = [feature for group in groups for feature in group]
            assert all(groups) and sorted(flat) == sorted(features)
            assert groups[:5] == [
                [key]
                for key in (
                    "t_mort5_un",
                    "t_lifexp_c",
                    "log_gdppc_2015_wdi",
                    "t_meanys_c",
                    "t_covpen_ilo",
                )
            ]
            assert groups[5 if (measure == "impurity") == (name == "rf1") else 6] == [
                "sexratio_c"
            ]
            assert groups[5 if name == "rf1" and measure == "permutation" else 7] == [
                "pols_wdi"
            ]


def test_appendix():
    appendix = published()["appendix"]
    assert set(appendix["a1"]) == set(appendix["a2"]) == set(MODEL_COLUMNS)
    for row in appendix["a2"].values():
        for key, width in (("overall", 4), ("between", 3), ("within", 3)):
            assert len(row[key]) == width
            sd, low, high = map(Decimal, row[key][-3:])
            assert sd >= 0 and low <= high
        assert (
            Decimal(row["overall"][2])
            <= Decimal(row["overall"][0])
            <= Decimal(row["overall"][3])
        )
    assert appendix["a2"]["tfr_c"]["overall"] == ["2.63", "1.41", "0.75", "7.83"]
