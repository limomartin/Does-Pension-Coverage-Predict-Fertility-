"""Read the annual ILOSTAT SDG 1.3.1 old-age pension coverage series."""

import csv
from collections.abc import Callable
from pathlib import Path

import pandas as pd

COLUMNS = {
    "ref_area",
    "source",
    "indicator",
    "sex",
    "classif1",
    "time",
    "obs_value",
    "obs_status",
    "note_classif",
}
INDICATOR = "SDG_0131_SEX_SOC_RT"


def read_pension_coverage(path: Path) -> pd.DataFrame:
    """Return all-sex old-age pension coverage in source percent units."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            columns = next(reader, [])
            if len(columns) != len(COLUMNS) or set(columns) != COLUMNS:
                raise ValueError(f"Unexpected ILOSTAT columns: {columns}")
            rows = []
            for row in reader:
                if len(row) != len(columns):
                    raise ValueError(
                        f"Unexpected ILOSTAT fields on line {reader.line_num}"
                    )
                rows.append(row)
        except csv.Error as error:
            raise ValueError(
                f"Invalid ILOSTAT CSV on line {reader.line_num}"
            ) from error

    frame = pd.DataFrame(rows, columns=columns, dtype="string")
    if not frame["indicator"].eq(INDICATOR).all():
        raise ValueError(f"Expected ILOSTAT indicator {INDICATOR}")
    coverage = frame.loc[
        frame["sex"].eq("SEX_T") & frame["classif1"].eq("SOC_CONTIG_PENSION")
    ].copy()
    if coverage.empty:
        raise ValueError("ILOSTAT file contains no all-sex old-age pension totals")
    for identifier in ("ref_area", "source"):
        if coverage[identifier].str.strip().eq("").any():
            raise ValueError(f"ILOSTAT pension coverage requires {identifier}")
    if not coverage["time"].str.fullmatch(r"[1-9][0-9]{3}").all():
        raise ValueError("ILOSTAT pension coverage requires a four-digit annual year")
    coverage["time"] = coverage["time"].astype("int64")

    reported = coverage["obs_value"].ne("")
    values = pd.to_numeric(coverage["obs_value"], errors="coerce").astype("Float64")
    if (reported & ~values.between(0, 100).fillna(False)).any():
        raise ValueError("ILOSTAT pension coverage must be a percent from 0 to 100")
    coverage["obs_value"] = values
    for flag in ("obs_status", "note_classif"):
        coverage[flag] = coverage[flag].replace("", pd.NA)
    return coverage.reset_index(drop=True)


READERS: dict[str, Callable[[Path], pd.DataFrame]] = {
    "ilo-2026-12-12": read_pension_coverage,
}
