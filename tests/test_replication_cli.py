"""Check command-line errors before running the replication models."""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

REPLICATION_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py"
)


def run_replication(tmp_path, *args):
    environment = os.environ.copy()
    environment.pop("DISPLAY", None)
    environment.pop("WAYLAND_DISPLAY", None)
    environment["MPLCONFIGDIR"] = str(tmp_path / "matplotlib")
    return subprocess.run(
        [sys.executable, str(REPLICATION_SCRIPT), *args],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_missing_input_explains_how_to_supply_data(tmp_path):
    result = run_replication(tmp_path, "--input", "missing.dta")

    assert result.returncode != 0
    assert "missing.dta" in result.stderr
    assert "provide" in result.stderr
    assert "--input" in result.stderr
    assert "Traceback" not in result.stderr


def test_invalid_stata_schema_reports_missing_columns(tmp_path):
    pd.DataFrame({"year": [2000]}).to_stata(
        tmp_path / "incomplete.dta", write_index=False
    )
    result = run_replication(tmp_path, "--input", "incomplete.dta")

    assert result.returncode != 0
    assert "incomplete.dta" in result.stderr
    assert "Missing required Stata columns" in result.stderr
    assert "Traceback" not in result.stderr


def test_unreadable_stata_data_reports_input_path(tmp_path):
    (tmp_path / "invalid.dta").write_bytes(b"")
    result = run_replication(tmp_path, "--input", "invalid.dta")

    assert result.returncode != 0
    assert "Could not read Stata input" in result.stderr
    assert "invalid.dta" in result.stderr
    assert "Traceback" not in result.stderr


def test_authors_input_uses_shared_schema_validation(tmp_path):
    author_path = tmp_path / "incomplete authors panel.dta"
    pd.DataFrame({"year": [2000]}).to_stata(author_path, write_index=False)
    output_dir = tmp_path / "author results"
    result = run_replication(
        tmp_path, "--authors-input", str(author_path), "--output-dir", str(output_dir)
    )

    assert result.returncode != 0
    assert author_path.name in result.stderr
    assert "Missing required Stata columns" in result.stderr
    assert not output_dir.exists()


def test_standard_run_preserves_authors_output(tmp_path, synthetic_stata_path):
    output_dir = tmp_path / "authors output"
    output_dir.mkdir()
    existing_files = {
        "input-provenance.json": b'{"kind": "authors"}\n',
        "Table_1_OLS_FE.xlsx": b"authors table",
        "Figure_1_Importance_WBL_overall.pdf": b"authors figure 1",
        "Figure_2_Importance_WBL_subcomponents.pdf": b"authors figure 2",
    }
    for filename, contents in existing_files.items():
        (output_dir / filename).write_bytes(contents)

    result = run_replication(
        tmp_path, "--input", str(synthetic_stata_path), "--output-dir", str(output_dir)
    )

    assert result.returncode != 0
    assert "input-provenance.json" in result.stderr
    assert "--output-dir" in result.stderr
    assert {path.name: path.read_bytes() for path in output_dir.iterdir()} == (
        existing_files
    )
