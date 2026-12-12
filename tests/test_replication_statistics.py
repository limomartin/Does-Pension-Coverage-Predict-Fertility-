import json

from replication_statistics import input_metadata


def test_input_metadata_requires_matching_checksum(tmp_path):
    summary = tmp_path / "summary.json"
    summary.write_text(
        json.dumps(
            {
                "sha256": "actual",
                "substitutes": ["ilo", "wdi"],
                "pins": {
                    "ilo": "ilo-version",
                    "wdi": "wdi-version",
                    "wbl": "wbl-version",
                },
            }
        )
    )
    panel_copy = tmp_path / "copy.dta"

    assert input_metadata(panel_copy, "actual", summary, authors=False) == {
        "kind": "substitutes",
        "path": str(panel_copy),
        "sha256": "actual",
        "substitutes": {"ilo": "ilo-version", "wdi": "wdi-version"},
    }
    assert input_metadata(panel_copy, "different", summary, authors=False)["kind"] == (
        "unclassified"
    )
    assert (
        input_metadata(panel_copy, "actual", summary, authors=True)["kind"] == "authors"
    )
    summary.unlink()
    assert input_metadata(panel_copy, "actual", summary, authors=False)["kind"] == (
        "unclassified"
    )
