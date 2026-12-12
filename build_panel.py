"""Build the reconstructed Stata panel and compare estimation samples."""

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from adapters.alignment import KEY, SUBSTITUTE_BUILD, YEARS, load_with_substitutes
from adapters.transform import transform
from download_inputs import ROOT, AcquisitionError, load_source
from replication_input import (
    FEATURES_OVERALL,
    FEATURES_SUBINDICATORS,
    load_replication_data,
)


def compare(actual, published):
    return {
        "actual": int(actual),
        "published": published,
        "delta": int(actual) - published,
    }


def sample_audit(panel, benchmark):
    """OLS and FE share cases within specification. Forests share the union filter."""
    rows = panel[KEY].copy()
    summaries = {}
    for model, features in {
        "overall": FEATURES_OVERALL,
        "subindicators": FEATURES_SUBINDICATORS,
        "forests": list(dict.fromkeys(FEATURES_OVERALL + FEATURES_SUBINDICATORS)),
    }.items():
        missing = panel[["tfr_c", *features]].isna()
        rows[model] = panel.year.isin(YEARS) & ~missing.any(axis=1)
        rows[model + "_reasons"] = [
            " ".join(missing.columns[mask]) if year in YEARS else "outside_period"
            for year, mask in zip(panel.year, missing.to_numpy(), strict=True)
        ]
        included = panel.loc[rows[model]]
        counts = included.id.value_counts().to_dict()
        summaries[model] = {
            "observations": compare(len(included), sum(benchmark.values())),
            "economies": compare(len(counts), len(benchmark)),
            "2000": compare((included.year == 2000).sum(), 122),
            "2019": compare((included.year == 2019).sum(), 130),
            "by_economy": {
                code: compare(counts.get(code, 0), benchmark.get(code, 0))
                for code in sorted(counts.keys() | benchmark.keys())
            },
        }
    return rows, summaries


def write_outputs(directory, panel, sources, alignment):
    benchmark = json.loads((ROOT / "reference/table_a3.json").read_text())
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as tmp:
        stage = Path(tmp)
        stata = stage / "replicationdata.dta"
        # Fixed timestamp makes repeat builds byte-comparable.
        panel = panel.astype({"year": "int32"})
        panel.to_stata(
            stata,
            write_index=False,
            time_stamp=datetime(2000, 1, 1),
            data_label="Reconstruction with ILO and WDI substitutes",
        )
        restored = load_replication_data(stata)
        pd.testing.assert_frame_equal(panel, restored, check_exact=True)
        rows, summaries = sample_audit(restored, benchmark)
        summary = {
            "pins": SUBSTITUTE_BUILD,
            "substitutes": ["ilo", "wdi"],
            "sha256": hashlib.sha256(stata.read_bytes()).hexdigest(),
            "samples": summaries,
        }
        (stage / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        rows.to_csv(stage / "samples.csv", index=False)
        sources.to_csv(stage / "sources.csv", index=False)
        alignment.to_csv(stage / "alignment.csv", index=False)
        destination = directory / stata.name
        try:
            destination.hardlink_to(stata)
        except FileExistsError:
            if destination.read_bytes() != stata.read_bytes():
                raise FileExistsError(
                    f"Move the existing panel before rebuilding: {destination}"
                ) from None
        for path in stage.iterdir():
            if path != stata:
                path.replace(directory / path.name)
    return summaries


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-substitutes", action="store_true")
    args = parser.parse_args(argv)
    if not args.with_substitutes:
        for name in ("ilo-2025-10-23", "wdi-historical"):
            spec = load_source(ROOT / "sources" / f"{name}.toml")
            print(f"{name}: {spec.blocked}", file=sys.stderr)
        print(
            "To opt in to research substitutes, run make data-with-substitutes.",
            file=sys.stderr,
        )
        return 1
    print(
        "Using research substitutes:",
        SUBSTITUTE_BUILD["ilo"],
        SUBSTITUTE_BUILD["wdi"],
        flush=True,
    )
    try:
        aligned, alignment = load_with_substitutes(offline=False)
        panel, sources = transform(aligned)
        directory = ROOT / "data/processed"
        summaries = write_outputs(directory, panel, sources, alignment)
    except (AcquisitionError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    for model, stats in summaries.items():
        print(
            model,
            ", ".join(
                f"{key} {stats[key]['actual']} ({stats[key]['delta']:+d})"
                for key in ("observations", "economies", "2000", "2019")
            ),
        )
    print(
        f"Differences from published counts in parentheses. See {directory}/summary.json"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
