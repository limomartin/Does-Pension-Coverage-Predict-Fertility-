import json

import pandas as pd
import pytest

import build_panel
from replication_input import load_replication_data


def test_samples_and_benchmarks(synthetic_panel):
    rows, summaries = build_panel.sample_audit(
        synthetic_panel, {"economy_00": 4, "absent": 3}
    )
    assert rows.loc[0, "forests_reasons"] == "outside_period"
    assert rows.loc[1, "overall_reasons"] == "i_blaw_wdi"
    assert rows.loc[1, "subindicators"]
    assert rows.loc[2, "overall"]
    assert rows.loc[2, "forests_reasons"] == "i_blaw_assets_wdi"
    assert not rows.loc[1:2, "forests"].any()
    assert summaries["overall"]["observations"]["actual"] == 95
    forests = summaries["forests"]
    assert forests["observations"] == {"actual": 94, "published": 7, "delta": 87}
    assert forests["2000"]["delta"] == 23 - 122
    assert forests["2019"]["delta"] == -130
    assert forests["by_economy"]["absent"]["delta"] == -3
    assert forests["by_economy"]["economy_00"]["delta"] == -2
    assert forests["by_economy"]["economy_01"]["delta"] == 4


def test_strict_build_fails_before_download(capsys):
    assert build_panel.main([]) == 1
    error = capsys.readouterr().err
    assert "wdi-historical" in error and "ilo-2025-10-23" in error


def test_write_and_protect_panel(tmp_path, synthetic_panel):
    panel = synthetic_panel
    sources = panel.copy()
    for col in sources.columns[2:]:
        sources[col] = "wdi"
    audit = pd.DataFrame({"source": ["wdi"]})
    path = tmp_path / "replicationdata.dta"
    for _ in range(2):
        build_panel.write_outputs(tmp_path, panel, sources, audit)
    pd.testing.assert_frame_equal(load_replication_data(path), panel, check_exact=True)
    assert (
        json.loads((tmp_path / "summary.json").read_text())["pins"]["ilo"]
        == "ilo-2026-12-12"
    )
    assert pd.read_csv(tmp_path / "sources.csv").loc[0, "tfr_c"] == "wdi"
    assert not pd.read_csv(tmp_path / "samples.csv").loc[1, "overall"]
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "alignment.csv"), audit)
    path.write_bytes(b"supplied")
    with pytest.raises(FileExistsError):
        build_panel.write_outputs(tmp_path, panel, sources, audit)
    assert path.read_bytes() == b"supplied"
