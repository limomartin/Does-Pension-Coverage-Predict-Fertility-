"""Align source units on the WDI economy and calendar-year keys."""

from pathlib import Path

import pandas as pd

from adapters.worldbank import WBL_COLUMNS
from download_inputs import READERS, ROOT, acquire, load_source

SUBSTITUTE_BUILD = {
    "wdi": "wdi-2025-07-02",
    "wpp": "wpp-2024",
    "wgi": "wgi-2024",
    "wbl": "wbl-2024-v1",
    "ilo": "ilo-2026-12-12",
    "hdr": "hdr-2025",
    "barro": "barro-lee-v2.2",
}
YEARS = range(2000, 2024)
KEY = ["id", "year"]
# Reviewed against Country Name in the pinned WDI workbook, including Channel Islands.
WDI_GROUPS = frozenset(
    [
        "AFE",
        "AFW",
        "ARB",
        "CSS",
        "CEB",
        "EAR",
        "EAS",
        "EAP",
        "TEA",
        "EMU",
        "ECS",
        "ECA",
        "TEC",
        "EUU",
        "FCS",
        "HPC",
        "HIC",
        "IBD",
        "IBT",
        "IDB",
        "IDX",
        "IDA",
        "LTE",
        "LCN",
        "LAC",
        "TLA",
        "LDC",
        "LMY",
        "LIC",
        "LMC",
        "MEA",
        "MNA",
        "TMN",
        "MIC",
        "NAC",
        "INX",
        "OED",
        "OSS",
        "PSS",
        "PST",
        "PRE",
        "SST",
        "SAS",
        "TSA",
        "SSF",
        "SSA",
        "TSS",
        "UMC",
        "WLD",
        "CHI",
    ]
)
ALIASES = {
    "wgi": {
        "ADO": "AND",
        "KSV": "XKX",
        "ROM": "ROU",
        "TMP": "TLS",
        "WBG": "PSE",
        "ZAR": "COD",
    },
    "wbl": {"KSV": "XKX"},
    "ilo": {"KOS": "XKX"},
    "barro": {"ROM": "MDA", "SER": "SRB"},
}


def load_with_substitutes(
    data_dir: Path = ROOT / "data",
    *,
    offline: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Verify local pins, explicitly selecting the substitute ILO and WDI releases."""
    frames = {}
    for source, manifest in SUBSTITUTE_BUILD.items():
        spec = load_source(ROOT / "sources" / f"{manifest}.toml")
        frames[source] = READERS[manifest](acquire(spec, data_dir, offline=offline))
    return align_sources(frames)


def _annual(frames):
    wdi = frames["wdi"]
    long = wdi.melt(
        id_vars=["Country Code", "Country Name", "Indicator Code"],
        value_vars=[str(y) for y in YEARS if str(y) in wdi],
        var_name="year",
        value_name="value",
    )
    if long.duplicated(["Country Code", "Indicator Code", "year"]).any():
        raise ValueError("wdi: duplicate economy-indicator-year")
    wide = long.pivot(
        index=["Country Code", "Country Name", "year"],
        columns="Indicator Code",
        values="value",
    ).reset_index()
    wide.columns.name = None
    yield (
        "wdi",
        wide,
        "Country Code",
        "year",
        ["Country Name", *sorted(wdi["Indicator Code"].unique())],
    )
    yield "wpp", frames["wpp"], "ISO3_code", "Time", ["SRB", "LEx", "Q5"]
    yield "ilo", frames["ilo"], "ref_area", "time", ["obs_value"]
    yield "wgi", frames["wgi"], "code", "year", ["estimate"]
    yield "wbl", frames["wbl"], "ISO Code", "Report Year", list(WBL_COLUMNS[4:])
    hdr = frames["hdr"]
    mys = hdr.melt(
        id_vars="iso3",
        value_vars=[f"mys_{y}" for y in YEARS if f"mys_{y}" in hdr],
        var_name="year",
        value_name="mys",
    )
    mys["year"] = mys["year"].str.removeprefix("mys_")
    yield "hdr", mys, "iso3", "year", ["mys"]
    yield "barro", frames["barro"], "WBcode", "year", ["yr_sch"]


def align_sources(frames: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return a unique panel in source units and an in-period source-code audit."""
    economies = (set(frames["wdi"]["Country Code"]) - WDI_GROUPS) & set(
        frames["wpp"]["ISO3_code"]
    )
    audits = []
    aligned = []
    for source, frame, code, date, values in _annual(frames):
        year = pd.to_numeric(frame[date], errors="coerce")
        if year.isna().any() or not year.mod(1).eq(0).all():
            raise ValueError(f"{source}: expected whole calendar years")
        # WBL About dates the legal framework to the preceding calendar year.
        year = year.astype("int64") - int(source == "wbl")
        data = (
            frame.assign(year=year, source_code=frame[code])
            .loc[year.isin(YEARS)]
            .copy()
        )
        codes = data["source_code"]
        if codes.isna().any() or codes.eq("").any():
            raise ValueError(f"{source}: missing economy code")
        data["id"] = codes.replace(ALIASES.get(source, {}))
        if data.duplicated(KEY).any():
            raise ValueError(f"{source}: duplicate economy-year after mapping")
        data["status"] = "unmatched"
        data.loc[data.id.isin(economies), "status"] = "matched"
        if source == "wdi":
            data.loc[codes.isin(WDI_GROUPS), "status"] = "aggregate"
        elif source == "ilo":
            data.loc[codes.str.fullmatch(r"X(?:[0-9]{2}|A1)"), "status"] = "aggregate"
        elif source == "hdr":
            data.loc[codes.str.startswith("ZZ"), "status"] = "aggregate"
        data["source"] = source
        audits.append(
            data.groupby(["source", "source_code", "id", "status"])
            .size()
            .reset_index(name="rows")
        )
        aligned.append(data.loc[data.status == "matched", KEY + values])
    panel = aligned[0]
    for supplement in aligned[1:]:
        panel = panel.merge(supplement, on=KEY, how="left", validate="one_to_one")
    return panel.sort_values(KEY, ignore_index=True), pd.concat(
        audits, ignore_index=True
    )
