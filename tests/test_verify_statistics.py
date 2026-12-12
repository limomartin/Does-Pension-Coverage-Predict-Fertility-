import json
import subprocess
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

from verify_statistics import compare_statistics, decimal_interval, significance

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = json.loads((ROOT / "reference/published.json").read_text())


@pytest.fixture
def actual():
    regressions = {}
    for model, column in REFERENCE["table_1"].items():
        observations = column["observations"]
        economies = column["economies"]
        regressions[model] = {
            "observations": observations,
            "economies": economies,
            "t_bar": observations / economies,
            "r_squared": Decimal(column["r_squared"]),
            "rmse": Decimal(column.get("rmse", "0.5")),
            "terms": {
                feature: {
                    "coefficient": Decimal(term["coefficient"]),
                    "standard_error": Decimal(term["standard_error"]),
                    "p_value": {
                        "***": Decimal("0.001"),
                        "**": Decimal("0.01"),
                        "*": Decimal("0.05"),
                        "": Decimal("0.10"),
                    }[term["stars"]],
                }
                for feature, term in column["terms"].items()
            },
        }
    figures = {
        model: {
            measure: {
                feature: Decimal(2) ** -index
                for index, group in enumerate(figure[measure])
                for feature in group
            }
            for measure in ("impurity", "permutation")
        }
        for model, figure in REFERENCE["figures"].items()
    }
    return {"table_1": regressions, "figures": figures}


@pytest.mark.parametrize(
    ("value", "status"),
    [
        (Decimal("-0.0045"), "pass"),
        (Decimal("-0.0035"), "pass"),
        (Decimal("-0.00450001"), "mismatch"),
        (Decimal("-0.00349999"), "mismatch"),
        (Decimal("NaN"), "unverifiable"),
        (True, "unverifiable"),
        ("-0.004", "unverifiable"),
    ],
)
def test_closed_decimal_interval(value, status):
    assert decimal_interval(value, "-0.004") == status


@pytest.mark.parametrize(
    ("p_value", "stars"),
    [("0.00999", "***"), ("0.01", "**"), ("0.05", "*"), ("0.10", ""), ("1.1", None)],
)
def test_significance_uses_unrounded_p_values(p_value, stars):
    assert significance(Decimal(p_value)) == stars


def test_matching_required_evidence_passes(actual):
    report = compare_statistics(actual, REFERENCE)
    assert report["status"] == "pass"
    const = report["table_1"]["ols1"]["terms"]["const"]
    assert const["coefficient"]["status"] == "pass"
    assert const["stars"]["p_value"] == Decimal("0.001")
    assert report["figures"]["rf1"]["rmse"]["status"] == "unverifiable"


def test_wrong_samples_and_inconsistent_t_bar(actual):
    column = actual["table_1"]["ols1"]
    column.update(observations=column["observations"] - 1, economies=True)
    report = compare_statistics(actual, REFERENCE)
    sample = report["table_1"]["ols1"]
    assert report["status"] == "mismatch"
    assert sample["observations"]["status"] == "mismatch"
    assert sample["economies"]["status"] == "unverifiable"
    assert sample["t_bar"]["status"] == "unverifiable"

    column.update(economies=183, t_bar=Decimal("4.1"))
    sample = compare_statistics(actual, REFERENCE)["table_1"]["ols1"]
    assert sample["t_bar"]["status"] == "unverifiable"


def test_missing_results_do_not_pass(actual):
    del actual["table_1"]["ols2"]["terms"]["const"]
    actual["figures"]["rf2"]["permutation"]["sexratio_c"] = None
    report = compare_statistics(actual, REFERENCE)
    assert report["status"] == "unverifiable"
    assert (
        report["table_1"]["ols2"]["terms"]["const"]["stars"]["status"] == "unverifiable"
    )
    pairs = report["figures"]["rf2"]["permutation"]["comparisons"]
    missing_pairs = [pair for pair in pairs if "sexratio_c" in pair["features"]]
    assert missing_pairs
    assert {pair["status"] for pair in missing_pairs} == {"unverifiable"}


def test_rank_pairs_preserve_group_rules(actual):
    reference = REFERENCE["figures"]["rf2"]["impurity"]
    scores = actual["figures"]["rf2"]["impurity"]
    expected_higher, expected_lower = reference[:2]
    scores[expected_higher[0]] = scores[expected_lower[0]]
    unresolved = next(group for group in reference if len(group) > 1)
    report = compare_statistics(actual, REFERENCE)
    ranking = report["figures"]["rf2"]["impurity"]
    pairs = ranking["comparisons"]
    assert report["status"] == "mismatch"
    assert Counter(ranking["counts"]) == Counter(pair["status"] for pair in pairs)
    assert not any(set(pair["features"]) <= set(unresolved) for pair in pairs)
    assert set(ranking["unresolved_groups"][0]["actual"]) == set(unresolved)
    assert ranking["unresolved_groups"][0]["status"] == "unverifiable"
    tied = next(
        pair for pair in pairs if pair["features"] == expected_higher + expected_lower
    )
    assert tied["status"] == "mismatch"
    assert tied["reason"] == "tie_across_groups"

    scores[expected_higher[0]] = Decimal("0.44")
    ranking = compare_statistics(actual, REFERENCE)["figures"]["rf2"]["impurity"]
    assert any(pair["reason"] == "reversed_order" for pair in ranking["comparisons"])


@pytest.mark.parametrize("contents", [None, "{", "[]"])
def test_verify_missing_or_invalid_file(tmp_path, contents):
    out = tmp_path / "with spaces"
    if contents is not None:
        out.mkdir()
        (out / "statistics.json").write_text(contents)
    run = subprocess.run(
        ["make", "verify", f"OUTPUT_DIR={out}"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert run.returncode != 0
    assert "unverifiable" in run.stdout
    report = json.loads((out / "verification.json").read_text())
    assert report["status"] == "unverifiable"
    assert report["statistics_error"]


def test_verify_matching_file_returns_zero(tmp_path, actual):
    (tmp_path / "statistics.json").write_text(json.dumps(actual, default=float))
    run = subprocess.run(
        ["make", "verify", f"OUTPUT_DIR={tmp_path}"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert run.returncode == 0, run.stderr
    report = json.loads((tmp_path / "verification.json").read_text())
    assert report["status"] == "pass"
    assert (
        report["table_1"]["ols1"]["terms"]["const"]["coefficient"]["actual"] == "11.754"
    )


def test_invalid_rank_score_and_unexpected_feature(actual):
    ranking = actual["figures"]["rf1"]["impurity"]
    ranking["t_mort5_un"] = Decimal("1.1")
    ranking["unexpected"] = Decimal("0.1")
    report = compare_statistics(actual, REFERENCE)
    checked = report["figures"]["rf1"]["impurity"]
    assert checked["unexpected_features"]["status"] == "mismatch"
    assert checked["counts"]["unverifiable"] == len(ranking) - 2
