"""Exercise the local panel comparison through Make."""

import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def run_comparison(tmp_path, *variables):
    return subprocess.run(
        [
            "make",
            "compare-data",
            f"COMPARE_OUTPUT_DIR={tmp_path / 'report dir'}",
            *variables,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_comparison_reports_coverage_missingness_and_numeric_differences(
    tmp_path, synthetic_stata_path
):
    reconstruction = pd.read_stata(synthetic_stata_path)
    reconstructed = tmp_path / "reconstructed panel.dta"
    authors = tmp_path / "authors panel.dta"
    panel = reconstruction.iloc[:4].copy()
    reference = panel.iloc[[3, 0, 1]].copy()
    reference["tfr_c"] = [5.0, float("nan"), 2.0]
    panel["tfr_c"] = [1.0, float("nan"), 3.0, 4.0]
    extra = reference.iloc[[0]].assign(year=1900)
    reference = pd.concat([reference, extra], ignore_index=True)
    panel.to_stata(reconstructed, write_index=False)
    reference.to_stata(authors, write_index=False)

    result = run_comparison(
        tmp_path, f"INPUT={reconstructed}", f"AUTHORS_INPUT={authors}"
    )
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path / "report dir" / "comparison.json").read_text())
    assert report["coverage"] == {
        "shared_rows": 3,
        "reconstructed_only": panel.iloc[[2]][["id", "year"]].to_dict("records"),
        "authors_only": extra[["id", "year"]].to_dict("records"),
    }
    assert report["fields"]["tfr_c"] == {
        "both_missing": 0,
        "both_present": 1,
        "reconstructed_only": 1,
        "authors_only": 1,
        "numeric_differences": 1,
    }
    assert [
        (row["year"], row["reconstructed"], row["authors"], row["difference"])
        for row in report["differences"]
        if row["field"] == "tfr_c"
    ] == [
        (panel.iloc[0].year, 1.0, None, None),
        (panel.iloc[1].year, None, 2.0, None),
        (panel.iloc[3].year, 4.0, 5.0, -1.0),
    ]


def test_comparison_explicitly_reports_unavailable_reference(tmp_path):
    for variables in [(), (f"AUTHORS_INPUT={tmp_path / 'absent.dta'}",)]:
        result = run_comparison(tmp_path, *variables)
        assert result.returncode != 0
        assert "Authors’ reference panel unavailable" in result.stderr
        assert not (tmp_path / "report dir").exists()


def test_comparison_rejects_mixed_key_types(tmp_path, synthetic_stata_path):
    authors = tmp_path / "numeric identifiers.dta"
    panel = pd.read_stata(synthetic_stata_path)
    panel["id"] = pd.factorize(panel["id"])[0]
    panel.to_stata(authors, write_index=False)

    result = run_comparison(
        tmp_path, f"INPUT={synthetic_stata_path}", f"AUTHORS_INPUT={authors}"
    )
    assert result.returncode != 0
    assert "same identifier scheme" in result.stderr
    assert not (tmp_path / "report dir").exists()


def test_comparison_serializes_numeric_keys(tmp_path, synthetic_stata_path):
    panel = pd.read_stata(synthetic_stata_path).iloc[:3].copy()
    panel["id"] = [101, 105, 109]
    reference = panel.iloc[[0, 1]].copy()
    reference.loc[0, "tfr_c"] += 1
    reconstructed = tmp_path / "numeric reconstruction.dta"
    authors = tmp_path / "numeric reference.dta"
    panel.to_stata(reconstructed, write_index=False)
    reference.to_stata(authors, write_index=False)

    result = run_comparison(
        tmp_path, f"INPUT={reconstructed}", f"AUTHORS_INPUT={authors}"
    )
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path / "report dir" / "comparison.json").read_text())
    assert report["coverage"]["reconstructed_only"][0]["id"] == 109
    assert report["differences"][0]["id"] == 101


def test_comparison_reports_invalid_reference(tmp_path, synthetic_stata_path):
    authors = tmp_path / "empty reference.dta"
    authors.touch()
    result = run_comparison(
        tmp_path, f"INPUT={synthetic_stata_path}", f"AUTHORS_INPUT={authors}"
    )
    assert result.returncode != 0
    assert "Could not read Stata panel" in result.stderr
    assert authors.name in result.stderr
    assert "Traceback" not in result.stderr
