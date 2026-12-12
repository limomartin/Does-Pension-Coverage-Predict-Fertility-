from pathlib import Path

import pandas as pd
import pytest

from adapters.ilostat import READERS
from download_inputs import load_source, main

SOURCES = Path(__file__).resolve().parents[1] / "sources"
SUBSTITUTE = "ilo-2026-12-12"
HISTORICAL = "ilo-2025-10-23"
HEADER = "ref_area,source,indicator,sex,classif1,time,obs_value,obs_status,note_classif"
ROW = "ABC,XA:1,SDG_0131_SEX_SOC_RT,SEX_T,SOC_CONTIG_PENSION,2021,83.5,U,C15:45"


def write_fixture(tmp_path, *rows, header=HEADER):
    path = tmp_path / "indicator.csv"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def test_selects_pension_totals_and_preserves_source_fields(tmp_path):
    path = write_fixture(
        tmp_path,
        ROW,
        ROW.replace("SEX_T", "SEX_F"),
        ROW.replace("SEX_T", "SEX_M"),
        ROW.replace("SOC_CONTIG_PENSION", "SOC_CONTIG_TOTAL"),
        ROW.replace("XA:1", "XA:2").replace("83.5,U,C15:45", ",,"),
        ROW.replace("2021,83.5", "2024,100"),
    )
    frame = READERS[SUBSTITUTE](path)
    assert list(frame.columns) == HEADER.split(",")
    assert frame["ref_area"].tolist() == ["ABC"] * 3
    assert frame["source"].tolist() == ["XA:1", "XA:2", "XA:1"]
    assert frame["time"].tolist() == [2021, 2021, 2024]
    assert frame.loc[0, "obs_value"] == 83.5
    assert pd.isna(frame.loc[1, "obs_value"])
    assert frame.loc[2, "obs_value"] == 100
    assert frame.loc[0, "obs_status"] == "U"
    assert frame.loc[0, "note_classif"] == "C15:45"
    assert pd.isna(frame.loc[1, "obs_status"])


@pytest.mark.parametrize(
    ("header", "row", "error"),
    [
        (HEADER.replace("note_classif", "note"), ROW, "columns"),
        (HEADER + ",source", ROW + ",XA:2", "columns"),
        (HEADER, ROW + ",extra", "fields"),
        (HEADER, ROW.replace("SDG_0131_SEX_SOC_RT", "OTHER"), "indicator"),
        (HEADER, ROW.replace("SEX_T", "SEX_F"), "pension totals"),
        (HEADER, ROW.replace("2021", "2021Q1"), "year"),
        (HEADER, ROW.replace("XA:1", ""), "source"),
        (HEADER, ROW.replace("83.5", "83.5%"), "percent"),
        (HEADER, ROW.replace("83.5", "-0.1"), "percent"),
        (HEADER, ROW.replace("83.5", "100.1"), "percent"),
        (HEADER, ROW.replace("83.5", "NaN"), "percent"),
    ],
)
def test_rejects_schema_drift_and_invalid_units(tmp_path, header, row, error):
    with pytest.raises(ValueError, match=error):
        READERS[SUBSTITUTE](write_fixture(tmp_path, row, header=header))


def test_historical_source_is_blocked_and_live_snapshot_requires_selection(
    tmp_path, capsys
):
    for identifier in (HISTORICAL, SUBSTITUTE):
        manifest = SOURCES / f"{identifier}.toml"
        (tmp_path / manifest.name).write_bytes(manifest.read_bytes())
    historical = load_source(tmp_path / f"{HISTORICAL}.toml")
    substitute = load_source(tmp_path / f"{SUBSTITUTE}.toml")
    assert historical.kind == "raw" and historical.blocked
    assert substitute.kind == "substitute" and substitute.payload
    assert set(READERS) == {SUBSTITUTE}
    options = [
        "--manifest-dir",
        str(tmp_path),
        "--data-dir",
        str(tmp_path / "data"),
        "--offline",
    ]
    assert main(options) == 1
    assert f"{HISTORICAL}: blocked" in capsys.readouterr().err
    assert main([SUBSTITUTE, *options]) == 1
    assert (
        f"{SUBSTITUTE} (substitute): cached file is missing" in capsys.readouterr().err
    )
