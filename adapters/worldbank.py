"""Extract observations from pinned World Bank files in their published units."""

import math
import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from openpyxl import load_workbook

WDI_UNITS = {
    "SP.DYN.TFRT.IN": "Births per woman",
    "SP.POP.BRTH.MF": "Male births per female births",
    "SP.DYN.LE00.IN": "Years",
    "SP.POP.TOTL": "Unit",
    "EN.POP.DNST": "people per square kilometer of land area",
    "SP.URB.TOTL.IN.ZS": "Percentage",
    "NY.GDP.PCAP.KD": "constant 2015 US$",
    "SM.POP.NETM": "Unit",
}
WDI_ID_COLUMNS = ("Country Name", "Country Code", "Indicator Name", "Indicator Code")
WDI_YEARS = tuple(str(year) for year in range(1960, 2025))
WBL_COLUMNS = (
    "Economy",
    "Economy Code",
    "ISO Code",
    "Report Year",
    "WBL INDEX",
    "ASSETS",
    "ENTREPRENEURSHIP",
    "MARRIAGE",
    "MOBILITY",
    "PARENTHOOD",
    "PAY",
    "WORKPLACE",
)
WGI_COLUMNS = ["code", "year", "countryname", "indicator", "estimate"]


def _column_positions(header, columns, sheet):
    positions = []
    for column in columns:
        if header.count(column) != 1:
            raise ValueError(f"{sheet} needs exactly one {column!r} column")
        positions.append(header.index(column))
    return positions


def _validate_wdi_series(sheet):
    rows = sheet.values
    columns = ("Series Code", "Indicator Name", "Unit of measure", "Periodicity")
    positions = _column_positions(next(rows, ()), columns, sheet.title)
    names = {}
    for row in rows:
        code, name, unit, period = (row[position] for position in positions)
        if code not in WDI_UNITS:
            continue
        if code in names:
            raise ValueError(f"WDI Series contains duplicate metadata for {code}")
        expected = WDI_UNITS[code]
        if unit != expected or period != "Annual":
            raise ValueError(f"WDI {code} must be annual with units {expected!r}")
        names[code] = name
    missing = WDI_UNITS.keys() - names.keys()
    if missing:
        raise ValueError(f"WDI Series metadata is missing {', '.join(sorted(missing))}")
    return names


def _observations(values, field):
    for value in values:
        if value is None or value == "..":
            yield None
        elif type(value) in (int, float) and math.isfinite(value):
            yield value
        else:
            raise ValueError(f"{field} contains a nonnumeric observation {value!r}")


def read_wdi(path: Path) -> pd.DataFrame:
    """Read the eight target series across the workbook's full calendar span."""
    # Materialize the nested workbook on disk so seeking in it stays cheap.
    with ZipFile(path) as archive, tempfile.TemporaryFile() as xlsx:
        with archive.open("WDIEXCEL.xlsx") as member:
            shutil.copyfileobj(member, xlsx)
        xlsx.seek(0)
        workbook = load_workbook(xlsx, read_only=True, data_only=True)
        try:
            if not {"Series", "Data"} <= set(workbook.sheetnames):
                raise ValueError("WDI workbook requires the Series and Data sheets")
            names = _validate_wdi_series(workbook["Series"])
            rows = workbook["Data"].values
            columns = (*WDI_ID_COLUMNS, *WDI_YEARS)
            if next(rows, ()) != columns:
                raise ValueError("WDI Data header differs from the pinned workbook")
            selected = []
            for row in rows:
                code = row[3]
                if code in WDI_UNITS:
                    if row[2] != names[code]:
                        raise ValueError(
                            f"WDI Data and Series indicator names differ for {code}"
                        )
                    selected.append((*row[:4], *_observations(row[4:], f"WDI {code}")))
        finally:
            workbook.close()
    data = pd.DataFrame.from_records(selected, columns=columns)
    missing = WDI_UNITS.keys() - set(data["Indicator Code"])
    if missing:
        raise ValueError(f"WDI Data is missing {', '.join(sorted(missing))}")
    return data


def read_wbl(path: Path) -> pd.DataFrame:
    """Read published WBL 1.0 overall and non-pension scores by report year."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if "WBL Panel 2024" not in workbook.sheetnames:
            raise ValueError("WBL workbook requires the WBL Panel 2024 sheet")
        sheet = workbook["WBL Panel 2024"]
        rows = sheet.values
        positions = _column_positions(next(rows, ()), WBL_COLUMNS, sheet.title)
        records = []
        for row in rows:
            if any(value is not None for value in row):
                fields = tuple(row[position] for position in positions)
                scores = _observations(fields[4:], "WBL scores")
                records.append((*fields[:4], *scores))
        data = pd.DataFrame.from_records(records, columns=WBL_COLUMNS)
    finally:
        workbook.close()
    if data.empty:
        raise ValueError("WBL Panel 2024 contains no observations")
    years = pd.to_numeric(data["Report Year"], errors="coerce")
    if not (years.between(1971, 2024) & years.mod(1).eq(0)).all():
        raise ValueError("WBL Report Year must be a whole year in 1971–2024")
    data["Report Year"] = years.astype("int64")
    for field in WBL_COLUMNS[4:]:
        scores = data[field]
        if not (scores.isna() | scores.between(0, 100)).all():
            raise ValueError(f"WBL {field} scores must be on the 0–100 scale")
    return data


def read_wgi(path: Path) -> pd.DataFrame:
    """Read the original WGI PV.EST estimates, including missing estimates."""
    with pd.read_stata(
        path, iterator=True, columns=WGI_COLUMNS, convert_categoricals=False
    ) as reader:
        if (
            reader.variable_labels().get("estimate")
            != "Estimate of Governance (approx. -2.5 to 2.5)"
        ):
            raise ValueError(
                "WGI estimate must be the original standardized governance estimate"
            )
        data = reader.read()
    data = data.loc[data["indicator"].eq("pv"), WGI_COLUMNS].reset_index(drop=True)
    if data.empty:
        raise ValueError("WGI contains no pv observations")
    if (
        not pd.api.types.is_integer_dtype(data["year"])
        or not data["year"].between(1996, 2023).all()
    ):
        raise ValueError("WGI year must be a whole year in 1996–2023")
    if (
        not pd.api.types.is_numeric_dtype(data["estimate"])
        or data["estimate"].isin([math.inf, -math.inf]).any()
    ):
        raise ValueError("WGI estimate must be finite numeric or missing")
    return data


READERS = {
    "wdi-2025-07-02": read_wdi,
    "wbl-2024-v1": read_wbl,
    "wgi-2024": read_wgi,
}
