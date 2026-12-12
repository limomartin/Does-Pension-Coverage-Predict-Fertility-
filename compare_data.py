"""Compare the reconstructed and authors' Stata panels on shared keys."""

import argparse
import json
import math
from pathlib import Path
from struct import error as StructError
from tempfile import NamedTemporaryFile

import pandas as pd
from pandas.api.types import is_numeric_dtype

from replication_input import MODEL_COLUMNS, PANEL_KEY, load_replication_data


def compare_panels(reconstructed: pd.DataFrame, authors: pd.DataFrame) -> dict:
    if (
        len(reconstructed)
        and len(authors)
        and is_numeric_dtype(reconstructed["id"]) != is_numeric_dtype(authors["id"])
    ):
        raise ValueError(
            "Panels must use the same identifier scheme. Supply a panel with "
            "compatible economy identifiers using a verified crosswalk."
        )

    left = reconstructed.set_index(PANEL_KEY).sort_index()
    right = authors.set_index(PANEL_KEY).sort_index()
    shared = left.index.intersection(right.index)
    coverage = {
        "shared_rows": len(shared),
        "reconstructed_only": left.index.difference(right.index)
        .to_frame(index=False)
        .to_dict("records"),
        "authors_only": right.index.difference(left.index)
        .to_frame(index=False)
        .to_dict("records"),
    }
    fields = {}
    differences = []
    for field in MODEL_COLUMNS:
        left_values = left.loc[shared, field]
        right_values = right.loc[shared, field]
        left_present = left_values.notna()
        right_present = right_values.notna()
        both_present = left_present & right_present
        numeric_differences = both_present & left_values.ne(right_values)
        fields[field] = {
            "both_missing": int((~left_present & ~right_present).sum()),
            "both_present": int(both_present.sum()),
            "reconstructed_only": int((left_present & ~right_present).sum()),
            "authors_only": int((~left_present & right_present).sum()),
            "numeric_differences": int(numeric_differences.sum()),
        }
        changed = left_present.ne(right_present) | numeric_differences
        pairs = zip(left_values[changed].items(), right_values[changed], strict=True)
        for ((economy, year), left_value), right_value in pairs:
            delta = float(left_value) - float(right_value)
            differences.append(
                {
                    "id": economy,
                    "year": int(year),
                    "field": field,
                    "reconstructed": None if pd.isna(left_value) else float(left_value),
                    "authors": None if pd.isna(right_value) else float(right_value),
                    "difference": delta if math.isfinite(delta) else None,
                }
            )
    return {"coverage": coverage, "fields": fields, "differences": differences}


def read_panel(path: Path) -> pd.DataFrame:
    try:
        return load_replication_data(path)
    except (OSError, ValueError, EOFError, StructError) as error:
        raise ValueError(f"Could not read Stata panel {path}: {error}") from error


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--authors-input", default="")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    if not args.authors_input:
        parser.error("Authors’ reference panel unavailable. Set AUTHORS_INPUT.")
    authors_path = Path(args.authors_input)
    if not authors_path.is_file():
        parser.error(f"Authors’ reference panel unavailable at {authors_path}.")

    output = args.output_dir / "comparison.json"
    try:
        report = compare_panels(read_panel(args.input), read_panel(authors_path))
        report["inputs"] = {
            "reconstructed": str(args.input.resolve()),
            "authors": str(authors_path.resolve()),
        }
        args.output_dir.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=args.output_dir, delete=False
        ) as staged:
            temp_path = Path(staged.name)
            try:
                json.dump(report, staged, indent=2, allow_nan=False)
                staged.write("\n")
                staged.close()
                temp_path.replace(output)
            finally:
                temp_path.unlink(missing_ok=True)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Compared {report['coverage']['shared_rows']} shared economy-years.")
    print(f"Report written to {output}")


if __name__ == "__main__":
    main()
