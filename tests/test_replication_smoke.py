"""Run the replication command on the shared deterministic Stata fixture."""

import os
import subprocess
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

PROJECT_DIR = Path(__file__).resolve().parents[1]
FIGURES = {
    "Figure_1_Importance_WBL_overall.pdf": "WBL overall score",
    "Figure_2_Importance_WBL_subcomponents.pdf": "WBL assets indicator score",
}


def test_make_replicate_writes_table_and_figures(tmp_path, synthetic_stata_path):
    input_path = synthetic_stata_path.rename(tmp_path / 'synthetic input "$panel".dta')
    output_dir = tmp_path / "replication output"
    environment = os.environ.copy()
    for variable in ("DISPLAY", "WAYLAND_DISPLAY", "MPLBACKEND"):
        environment.pop(variable, None)
    environment["MPLCONFIGDIR"] = str(tmp_path / "matplotlib")
    environment["LOKY_MAX_CPU_COUNT"] = "1"

    result = subprocess.run(
        ["make", "replicate", f"INPUT={input_path}", f"OUTPUT_DIR={output_dir}"],
        cwd=PROJECT_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    table = "Table_1_OLS_FE.xlsx"
    assert {path.name for path in output_dir.iterdir()} == {table, *FIGURES}
    workbook = load_workbook(output_dir / table, read_only=True, data_only=True)
    try:
        assert workbook.sheetnames == ["Sheet1"]
        header, *rows = workbook["Sheet1"].values
    finally:
        workbook.close()
    assert header == (
        "VARIABLES",
        "(1) OLS Set 1",
        "(2) OLS Set 2",
        "(3) FE Set 1",
        "(4) FE Set 2",
    )
    assert rows[-3] == ("Observations", 95, 95, 95, 95)
    assert rows[-2][0] == "R-squared"
    assert rows[-1] == ("N_clust", 24, 24, 24, 24)
    assert any(
        label.startswith("Pension coverage") and all(cells)
        for label, *cells in rows[:-3]
    )

    for figure, wbl_label in FIGURES.items():
        reader = PdfReader(output_dir / figure, strict=True)
        assert len(reader.pages) == 1
        text = reader.pages[0].extract_text()
        assert "Variable importance (normalized)" in text
        assert wbl_label in text
