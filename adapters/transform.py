"""Convert aligned source observations to Table A1 units."""

import numpy as np
import pandas as pd

from adapters.alignment import KEY
from replication_input import validate_replication_data

WBL_FIELDS = {
    "WBL INDEX": "i_blaw_wdi",
    "ASSETS": "i_blaw_assets_wdi",
    "ENTREPRENEURSHIP": "i_blaw_entre_wdi",
    "MARRIAGE": "i_blaw_marri_wdi",
    "MOBILITY": "i_blaw_mobil_wdi",
    "PARENTHOOD": "i_blaw_parent_wdi",
    "PAY": "i_blaw_pay_wdi",
    "WORKPLACE": "i_blaw_work_wdi",
}
LOG_FIELDS = {
    "SP.POP.TOTL": "log_pop_wdi",
    "EN.POP.DNST": "log_popdens_c",
    "NY.GDP.PCAP.KD": "log_gdppc_2015_wdi",
}


def transform(aligned: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return a validated panel and matching per-cell source keys."""
    panel = aligned[KEY].copy()
    sources = aligned[KEY].copy()

    def add(field, source, values):
        panel[field] = values.astype("float64")
        sources[field] = pd.Series(source, index=aligned.index, dtype="string").where(
            panel[field].notna()
        )

    def supplement(field, source, values):
        use = panel[field].isna() & values.notna()
        panel.loc[use, field] = values[use].astype("float64")
        sources.loc[use, field] = source

    add("tfr_c", "wdi", aligned["SP.DYN.TFRT.IN"])
    add("t_covpen_ilo", "ilo", aligned["obs_value"])
    for column, field in WBL_FIELDS.items():
        scores = aligned[column]
        if (~scores.dropna().between(0, 100)).any():
            raise ValueError(f"{column} outside WBL scale 0–100")
        add(field, "wbl", scores)

    add("sexratio_c", "wpp", aligned["SRB"] / 100)
    supplement("sexratio_c", "wdi", aligned["SP.POP.BRTH.MF"])
    add("t_lifexp_c", "wdi", aligned["SP.DYN.LE00.IN"])
    supplement("t_lifexp_c", "wpp", aligned["LEx"])
    add("t_mort5_un", "wpp", aligned["Q5"])
    add("t_meanys_c", "hdr", aligned["mys"])
    supplement("t_meanys_c", "barro", aligned["yr_sch"])

    for column, field in LOG_FIELDS.items():
        values = aligned[column]
        if values.le(0).any():
            raise ValueError(f"{column} must be positive before taking logarithms")
        add(field, "wdi", np.log(values))
    add("pop_urb_wdi", "wdi", aligned["SP.URB.TOTL.IN.ZS"])
    add("pols_wdi", "wgi", aligned["estimate"])
    add("netmig_wdi", "wdi", aligned["SM.POP.NETM"] / 1_000_000)

    validate_replication_data(panel)
    return panel, sources
