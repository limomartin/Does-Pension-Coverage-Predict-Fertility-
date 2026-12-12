"""Verify the locked environment without the replication dataset."""

import ast
from importlib import import_module
from pathlib import Path

import pandas as pd

REPLICATION_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py"
)


def test_replication_imports():
    script = ast.parse(REPLICATION_SCRIPT.read_text(encoding="utf-8"))
    imports = [
        statement
        for statement in script.body
        if isinstance(statement, (ast.Import, ast.ImportFrom))
    ]
    assert imports
    for statement in imports:
        if isinstance(statement, ast.Import):
            for name in statement.names:
                import_module(name.name)
        else:
            assert statement.module is not None
            module = import_module(statement.module)
            for name in statement.names:
                assert hasattr(module, name.name)


def test_excel_round_trip(tmp_path):
    expected = pd.DataFrame(
        {
            "VARIABLES": ["Pension coverage", "Observations", "R-squared"],
            "(1) OLS Set 1": ["0.125** (0.051)", 120, "0.230"],
        }
    )
    workbook = tmp_path / "Table_1_OLS_FE.xlsx"

    expected.to_excel(workbook, index=False)

    actual = pd.read_excel(workbook)
    pd.testing.assert_frame_equal(actual, expected)
