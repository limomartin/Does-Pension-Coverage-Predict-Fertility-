"""Run the replication command on the shared deterministic Stata fixture."""

import ast
import hashlib
import json
import os
import subprocess
from pathlib import Path
from platform import python_version

import pytest
import sklearn
from openpyxl import load_workbook
from pypdf import PdfReader

PROJECT_DIR = Path(__file__).resolve().parents[1]
REPLICATION_SCRIPT = (
    PROJECT_DIR / "Ewald_Puhani_Pension_Coverage_Fertility_Replicate_Main_Results.py"
)
FIGURES = {
    "Figure_1_Importance_WBL_overall.pdf": "WBL overall score",
    "Figure_2_Importance_WBL_subcomponents.pdf": "WBL assets indicator score",
}


@pytest.mark.parametrize(
    ("target", "input_variable", "output_variable"),
    [
        ("replicate", "INPUT", "OUTPUT_DIR"),
        ("replicate-authors", "AUTHORS_INPUT", "AUTHORS_OUTPUT_DIR"),
    ],
)
def test_make_replicate_writes_table_and_figures(
    tmp_path, synthetic_stata_path, target, input_variable, output_variable
):
    input_path = synthetic_stata_path.rename(tmp_path / 'synthetic input "$panel".dta')
    reconstructed_path = tmp_path / "reconstructed.dta"
    reconstructed_path.write_bytes(b"separate reconstructed input")
    input_bytes = input_path.read_bytes()
    output_dir = tmp_path / "replication output"
    environment = os.environ.copy()
    for variable in ("DISPLAY", "WAYLAND_DISPLAY", "MPLBACKEND"):
        environment.pop(variable, None)
    environment["MPLCONFIGDIR"] = str(tmp_path / "matplotlib")
    environment["LOKY_MAX_CPU_COUNT"] = "1"

    result = subprocess.run(
        [
            "make",
            target,
            f"{input_variable}={input_path}",
            f"{output_variable}={output_dir}",
            *([f"INPUT={reconstructed_path}"] if target == "replicate-authors" else []),
        ],
        cwd=PROJECT_DIR,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    table = "Table_1_OLS_FE.xlsx"
    expected_outputs = {table, "statistics.json", *FIGURES}
    statistics = json.loads((output_dir / "statistics.json").read_text())
    assert statistics["input"] == {
        "kind": "authors" if target == "replicate-authors" else "unclassified",
        "path": str(input_path.resolve()),
        "sha256": hashlib.sha256(input_bytes).hexdigest(),
        "substitutes": {},
    }
    assert statistics["versions"] == {
        "python": python_version(),
        "scikit_learn": sklearn.__version__,
    }
    if target == "replicate-authors":
        provenance = "input-provenance.json"
        expected_outputs.add(provenance)
        assert json.loads((output_dir / provenance).read_text()) == {
            "kind": "authors",
            "path": str(input_path.resolve()),
            "sha256": hashlib.sha256(input_bytes).hexdigest(),
        }
        assert input_path.read_bytes() == input_bytes
        assert reconstructed_path.read_bytes() == b"separate reconstructed input"
    assert {path.name for path in output_dir.iterdir()} == expected_outputs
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

    published = json.loads((PROJECT_DIR / "reference/published.json").read_text())
    # Read the script's display labels without importing and running its analysis.
    script = ast.parse(REPLICATION_SCRIPT.read_text())
    labels = next(
        ast.literal_eval(statement.value)
        for statement in script.body
        if isinstance(statement, ast.Assign)
        and any(
            isinstance(name, ast.Name) and name.id == "var_labels"
            for name in statement.targets
        )
    )
    for col, model in enumerate(("ols1", "ols2", "fe1", "fe2"), start=1):
        estimates = statistics["table_1"][model]
        assert estimates["economies"] == rows[-1][col]
        assert estimates["observations"] == rows[-3][col]
        assert estimates["t_bar"] == 95 / 24
        assert f"{estimates['r_squared']:.3f}" == rows[-2][col]
        assert estimates["rmse"] > 0
        assert estimates["terms"].keys() == published["table_1"][model]["terms"].keys()
        cells = {}
        for feature, term in estimates["terms"].items():
            p = term["p_value"]
            assert 0 <= p <= 1
            if feature != "const":
                stars = "*" * sum(p < cutoff for cutoff in (0.01, 0.05, 0.10))
                cells[labels[feature]] = (
                    f"{term['coefficient']:.3f}{stars} ({term['standard_error']:.3f})"
                )
        assert cells == {row[0]: row[col] for row in rows[:-3] if row[col]}

    for number, (figure, wbl_label) in enumerate(FIGURES.items(), start=1):
        reader = PdfReader(output_dir / figure, strict=True)
        assert len(reader.pages) == 1
        text = reader.pages[0].extract_text()
        assert "Variable importance (normalized)" in text
        assert wbl_label in text

        model = f"rf{number}"
        forest = statistics["figures"][model]
        assert forest["observations"] == 94
        assert forest["economies"] == 24
        assert forest["t_bar"] == 94 / 24
        assert forest["rmse"] > 0
        assert forest["oob_rmse"] > 0
        for series in ("impurity", "permutation"):
            assert forest[series].keys() == {
                feature
                for group in published["figures"][model][series]
                for feature in group
            }
        assert_forest_bars(reader.pages[0], forest, labels, text)


def assert_forest_bars(page, forest, labels, text):
    # Matplotlib writes both series as closed filled rectangles, then the legend keys.
    operations = page.get_contents().operations
    widths = []
    for index in range(len(operations) - 5):
        path = operations[index : index + 6]
        if [operator for _, operator in path] == [b"m", b"l", b"l", b"l", b"h", b"B"]:
            widths.append(float(path[1][0][0]) - float(path[0][0][0]))
    bars = widths[:-2]
    feature_order = sorted(
        forest["permutation"], key=forest["permutation"].get, reverse=True
    )
    expected_labels = [labels[feature] for feature in feature_order]
    assert [
        line for line in text.splitlines() if line in expected_labels
    ] == expected_labels
    expected = [
        forest[series][feature]
        for series in ("impurity", "permutation")
        for feature in feature_order
    ]
    assert max(expected) == 1
    assert [bar / max(bars) for bar in bars] == pytest.approx(expected, abs=1e-7)
