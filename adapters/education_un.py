"""Read the pinned UN demographic and schooling inputs in their source units."""

from collections.abc import Callable
from pathlib import Path

import pandas as pd

WPP_COLUMNS = [
    "LocID",
    "ISO3_code",
    "Location",
    "LocTypeName",
    "Variant",
    "Time",
    "SRB",
    "LEx",
    "Q5",
]
HDR_COLUMNS = ["iso3", "country", *(f"mys_{year}" for year in range(1990, 2024))]
BARRO_LEE_COLUMNS = [
    "BLcode",
    "WBcode",
    "country",
    "year",
    "sex",
    "agefrom",
    "ageto",
    "yr_sch",
]


def _bounded_numeric(
    frame: pd.DataFrame, column: str, minimum: float, maximum: float
) -> None:
    try:
        values = pd.to_numeric(frame[column].mask(frame[column].eq("")))
    except (TypeError, ValueError) as error:
        raise ValueError(f"{column}: expected numeric values or blanks") from error
    if not values.dropna().between(minimum, maximum).all():
        raise ValueError(
            f"{column}: expected source units within [{minimum}, {maximum}]"
        )
    frame[column] = values


def read_wpp(path: Path) -> pd.DataFrame:
    """Return Medium country/area rows with the published demographic measures."""
    data = pd.read_csv(
        path,
        compression="gzip",
        encoding="utf-8-sig",
        usecols=WPP_COLUMNS,
        keep_default_na=False,
        dtype={"ISO3_code": "string", "LocID": "Int64", "Time": "Int64"},
    )
    selected = data.loc[
        data["LocTypeName"].eq("Country/Area") & data["Variant"].eq("Medium"),
        WPP_COLUMNS,
    ].reset_index(drop=True)
    if selected.empty:
        raise ValueError("WPP: expected Medium country/area rows")
    if (
        not selected["ISO3_code"].str.fullmatch("[A-Z]{3}").all()
        or selected[["LocID", "Time"]].isna().any().any()
    ):
        raise ValueError(
            "WPP: expected ISO3_code, LocID and Time for country/area rows"
        )
    _bounded_numeric(selected, "SRB", 50, 150)
    _bounded_numeric(selected, "LEx", 0, 120)
    _bounded_numeric(selected, "Q5", 0, 1000)
    return selected


def read_hdr(path: Path) -> pd.DataFrame:
    """Return the both-sexes mean years of schooling series in wide form."""
    data = pd.read_csv(
        path,
        encoding="latin-1",
        usecols=HDR_COLUMNS,
        keep_default_na=False,
        dtype={"iso3": "string"},
    )[HDR_COLUMNS]
    if data.empty or data["iso3"].eq("").any():
        raise ValueError("HDR: expected rows with source iso3 codes")
    for column in HDR_COLUMNS[2:]:
        _bounded_numeric(data, column, 0, 50)
    return data


def read_barro_lee(path: Path) -> pd.DataFrame:
    """Return observations for both sexes aged 25 and over."""
    data = pd.read_stata(path, columns=BARRO_LEE_COLUMNS, convert_categoricals=False)
    selected = data.loc[
        data["sex"].eq("MF") & data["agefrom"].eq(25) & data["ageto"].eq(999),
        BARRO_LEE_COLUMNS,
    ].reset_index(drop=True)
    if selected.empty:
        raise ValueError("Barro–Lee: expected sex=MF, agefrom=25 and ageto=999 rows")
    if selected[["BLcode", "year"]].isna().any().any():
        raise ValueError("Barro–Lee: expected BLcode and year for selected rows")
    _bounded_numeric(selected, "yr_sch", 0, 50)
    return selected


READERS: dict[str, Callable[[Path], pd.DataFrame]] = {
    "wpp-2024": read_wpp,
    "hdr-2025": read_hdr,
    "barro-lee-v2.2": read_barro_lee,
}
