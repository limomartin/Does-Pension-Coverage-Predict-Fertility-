"""Input schema shared by the replication specifications."""

from os import PathLike
from typing import BinaryIO

import numpy as np
import pandas as pd
from pandas.api.types import infer_dtype, is_float_dtype, is_integer_dtype

_COMMON_CONTROLS = [
    "sexratio_c",
    "t_lifexp_c",
    "t_mort5_un",
    "t_meanys_c",
    "log_pop_wdi",
    "log_popdens_c",
    "pop_urb_wdi",
    "log_gdppc_2015_wdi",
    "pols_wdi",
    "netmig_wdi",
]
FEATURES_OVERALL = ["t_covpen_ilo", "i_blaw_wdi", *_COMMON_CONTROLS]
FEATURES_SUBINDICATORS = [
    "t_covpen_ilo",
    "i_blaw_assets_wdi",
    "i_blaw_entre_wdi",
    "i_blaw_marri_wdi",
    "i_blaw_mobil_wdi",
    "i_blaw_parent_wdi",
    "i_blaw_pay_wdi",
    "i_blaw_work_wdi",
    *_COMMON_CONTROLS,
]
_MODEL_COLUMNS = tuple(
    dict.fromkeys(["tfr_c", *FEATURES_OVERALL, *FEATURES_SUBINDICATORS])
)
_PANEL_KEY = ["id", "year"]


def _is_real_numeric(values: pd.Series) -> bool:
    return is_integer_dtype(values) or is_float_dtype(values)


def validate_replication_data(panel: pd.DataFrame) -> None:
    """Check the Stata panel schema before the script selects model samples."""
    missing = [
        column for column in [*_PANEL_KEY, *_MODEL_COLUMNS] if column not in panel
    ]
    if missing:
        raise ValueError(f"Missing required Stata columns: {', '.join(missing)}")

    ids = panel["id"]
    if ids.isna().any():
        raise ValueError("Stata column 'id' must have a value for every row")
    if _is_real_numeric(ids):
        valid_ids = np.isfinite(ids).all()
    else:
        valid_ids = infer_dtype(ids) == "string" and ids.str.strip().ne("").all()
    if not valid_ids:
        raise ValueError(
            "Stata column 'id' must contain finite numbers or nonblank text"
        )

    years = panel["year"]
    if not _is_real_numeric(years) or years.isna().any():
        raise ValueError("Stata column 'year' must contain finite whole numbers")
    if not np.isfinite(years).all() or not years.eq(np.floor(years)).all():
        raise ValueError("Stata column 'year' must contain finite whole numbers")

    if panel.duplicated(_PANEL_KEY).any():
        raise ValueError("Duplicate Stata panel keys in columns 'id' and 'year'")

    for column in _MODEL_COLUMNS:
        values = panel[column]
        if not _is_real_numeric(values) or np.isinf(values).any():
            raise ValueError(
                f"Stata column '{column}' must be numeric and finite or missing"
            )


def load_replication_data(path: str | PathLike[str] | BinaryIO) -> pd.DataFrame:
    """Load and validate Stata data, preserving codes and numeric missing values."""
    panel = pd.read_stata(path, convert_categoricals=False)
    validate_replication_data(panel)
    return panel
