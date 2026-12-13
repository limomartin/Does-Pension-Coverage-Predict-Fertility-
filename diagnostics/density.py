"""Read-only WPP density sensitivity on common complete-case keys."""

from pathlib import Path

import numpy as np
import pandas as pd

from diagnostics.missing import (
    DENSITY,
    POPULATION,
    complete,
    regressions,
    restore_density,
)
from diagnostics.moments import moments
from download_inputs import acquire, load_source
from replication_input import PANEL_KEY, load_replication_data


def comparisons(panel, wpp):
    baseline = complete(panel)
    area = complete(restore_density(panel))
    density = wpp.reindex(pd.MultiIndex.from_frame(area[PANEL_KEY])).to_numpy()
    if not (np.isfinite(density) & (density > 0)).all():
        raise ValueError("Expected finite positive WPP density on every expanded key")
    expanded = area.copy()
    expanded[DENSITY] = np.log(density)
    fill = area.copy()
    fill[DENSITY] = panel.loc[area.index, DENSITY].fillna(expanded[DENSITY])
    return {
        "baseline": baseline,
        "area": area,
        "fill": fill,
        "fixed": expanded.loc[baseline.index],
        "expanded": expanded,
    }


def main():
    source = load_source(Path("sources/wpp-2024.toml"))
    raw = pd.read_csv(
        acquire(source, Path("data"), offline=True),
        low_memory=False,
        usecols=["LocTypeName", "Variant", "ISO3_code", "Time", "PopDensity"],
    )
    countries = raw.loc[(raw.LocTypeName == "Country/Area") & (raw.Variant == "Medium")]
    wpp = countries.set_index(["ISO3_code", "Time"], verify_integrity=True).PopDensity
    panel = load_replication_data("data/processed/replicationdata.dta")
    print("sample N minimum-key minimum within-SD within-min within-max")
    print("model pension SE p log-population log-density sum within-correlation")
    for name, sample in comparisons(panel, wpp).items():
        stats = moments(sample[DENSITY], sample.id)
        key = sample.loc[sample[DENSITY].idxmin(), PANEL_KEY]
        print(name, len(sample), *key, stats[2], *stats[7:])
        x = sample[[POPULATION, DENSITY]]
        within = x - x.groupby(sample.id).transform("mean")
        correlation = within[POPULATION].corr(within[DENSITY])
        fits = regressions(sample)
        for model in ("fe1", "fe2"):
            terms = fits[model]["terms"]
            print(
                model,
                *terms["t_covpen_ilo"].values(),
                terms[POPULATION]["coefficient"],
                terms[DENSITY]["coefficient"],
                terms[POPULATION]["coefficient"] + terms[DENSITY]["coefficient"],
                correlation,
            )


if __name__ == "__main__":
    main()
