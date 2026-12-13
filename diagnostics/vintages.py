"""Read-only WDI archive sensitivity on the substitute panel."""

import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from adapters.alignment import KEY, YEARS, load_with_substitutes
from adapters.transform import transform
from adapters.worldbank import WDI_UNITS, _observations
from diagnostics.missing import DENSITY, complete, regressions, restore_density

ARCHIVES = {
    "2024_12_16": "6c4bc69d159ca520e70e2c27118a5da3cf03d18c7e25be3148cf1a0e709625b1",
    "2025_10_08": "9185df6f3029ca6c990d87674dcec60e4633cf0b344bc4ee6459392f1cfdc173",
    "2026_04_09": "40a5cdbc3e39ee0d56decfdb94c4a2d1bff8f0ad0b23e47297c18ef266c7a2e8",
}


def read_archive(path, digest):
    """Only accept reviewed archives. Year spans and unit metadata vary."""
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"{path}: unexpected SHA-256")
        with ZipFile(stream) as archive:
            xlsx = io.BytesIO(archive.read("WDIEXCEL.xlsx"))
    book = load_workbook(xlsx, read_only=True, data_only=True)
    try:
        rows = book["Data"].values
        header = next(rows)
        years = [str(year) for year in YEARS]
        positions = [header.index(year) for year in years]
        records = [
            (row[1], row[3], *_observations((row[i] for i in positions), row[3]))
            for row in rows
            if row[3] in WDI_UNITS
        ]
    finally:
        book.close()
    return pd.DataFrame(records, columns=["Country Code", "Indicator Code", *years])


def replace_wdi(aligned, archive):
    """Replace even when missing, keeping all baseline keys in order."""
    long = archive.melt(
        id_vars=["Country Code", "Indicator Code"],
        value_vars=[str(year) for year in YEARS if str(year) in archive],
        var_name="year",
    )
    long["year"] = long.year.astype(int)
    wide = long.pivot(
        index=["Country Code", "year"], columns="Indicator Code", values="value"
    )
    result = aligned.copy()
    result[wide.columns] = wide.reindex(
        pd.MultiIndex.from_frame(aligned[KEY])
    ).to_numpy()
    return result


def fill_density(base, alternative):
    return base.assign(**{DENSITY: base[DENSITY].fillna(alternative[DENSITY])})


def report(label, panel):
    print(label)
    sample = complete(panel)
    for model, result in regressions(panel).items():
        if result["observations"] != len(sample):
            raise ValueError("Specifications have different complete cases")
        pension = result["terms"]["t_covpen_ilo"]
        print(
            model,
            len(sample),
            sample.id.nunique(),
            *(
                f"{x:.8g}"
                for x in [result["r_squared"], result["rmse"], *pension.values()]
            ),
        )


def compare(aligned, archive):
    base = transform(aligned)[0]
    updated = replace_wdi(aligned, archive)
    alternative = transform(updated)[0]
    filled = fill_density(base, alternative)
    original = complete(base).index
    revised = complete(alternative).index
    added = complete(filled).index.difference(original)
    prior = restore_density(base, prior_only=True)
    prior_added = complete(prior).index.difference(original)
    print("added cases identical to prior-only", added.equals(prior_added))
    print(
        "density-only additions",
        list(filled.loc[added, KEY].itertuples(index=False, name=None)),
    )
    diff = filled.loc[added, DENSITY] - prior.loc[added, DENSITY]
    print(
        "density fills, added cases, comparable, max absolute log difference",
        filled[DENSITY].count() - base[DENSITY].count(),
        len(added),
        diff.count(),
        diff.abs().max(),
    )
    common = original.intersection(revised)
    print(
        "full swap added, lost",
        len(revised.difference(original)),
        len(original.difference(revised)),
    )
    for label, frame, keys in [
        ("added", base, revised.difference(original)),
        ("lost", alternative, original.difference(revised)),
    ]:
        for i in keys:
            row = frame.loc[i]
            print(label, row["id"], row["year"], *row.index[row.isna()])
    print("changed source values on common cases")
    for code in WDI_UNITS:
        print(
            code,
            (
                ~np.isclose(
                    aligned.loc[common, code],
                    updated.loc[common, code],
                    atol=1e-12,
                    rtol=1e-12,
                    equal_nan=True,
                )
            ).sum(),
        )
    report("fill only", filled)
    report("baseline common", base.loc[common])
    report("replacement common", alternative.loc[common])
    report("replacement", alternative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    aligned = load_with_substitutes()[0]
    print("model N economies R² RMSE pension-coefficient clustered-SE p-value")
    report("2025_07_02", transform(aligned)[0])
    for date, digest in ARCHIVES.items():
        print(date)
        compare(aligned, read_archive(args.directory / f"{date}.zip", digest))


if __name__ == "__main__":
    main()
