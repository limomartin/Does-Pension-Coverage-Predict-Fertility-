"""Check the published economy-level sample benchmark."""

import json
import re
from pathlib import Path

TABLE_A3 = Path(__file__).resolve().parents[1] / "reference" / "table_a3.json"


def test_table_a3_counts_and_codes():
    payload = TABLE_A3.read_text(encoding="utf-8")
    counts = json.loads(payload)
    assert isinstance(counts, dict)
    pairs = json.loads(payload, object_pairs_hook=list)
    assert len(pairs) == len(counts) == 183
    assert all(re.fullmatch(r"[A-Z]{3}", code) for code in counts)
    assert all(type(count) is int and 1 <= count <= 9 for count in counts.values())
    assert sum(counts.values()) == 738


def test_table_a3_economies_with_similar_names():
    counts = json.loads(TABLE_A3.read_text(encoding="utf-8"))
    assert counts["COD"] == 6
    assert counts["COG"] == 2
    assert counts["CHN"] == 9
    assert counts["HKG"] == 4
    assert counts["DMA"] == counts["DOM"] == 4
    assert counts["FSM"] == counts["PSE"] == 3
