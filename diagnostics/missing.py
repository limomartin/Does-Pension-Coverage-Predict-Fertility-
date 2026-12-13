"""Read-only sample sensitivity diagnostic for the substitute build."""

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.panel import PanelOLS

from replication_input import (
    FEATURES_OVERALL,
    FEATURES_SUBINDICATORS,
    MODEL_COLUMNS,
    PANEL_KEY,
    load_replication_data,
)
from replication_statistics import regression_statistics
from verify_statistics import regression_comparisons

DENSITY = "log_popdens_c"
POPULATION = "log_pop_wdi"


def restore_density(panel, *, prior_only=False):
    """Use nearest same-economy implied land area, breaking ties toward the past."""
    restored = panel.copy()
    donors = panel.dropna(subset=[DENSITY, POPULATION]).sort_values("year")
    candidates = panel.dropna(subset=[c for c in MODEL_COLUMNS if c != DENSITY])
    for i, row in candidates[candidates[DENSITY].isna()].iterrows():
        available = donors[donors.id == row.id]
        if prior_only:
            available = available[available.year < row.year]
        if not available.empty:
            donor = available.loc[(available.year - row.year).abs().idxmin()]
            restored.at[i, DENSITY] = row[POPULATION] - (
                donor[POPULATION] - donor[DENSITY]
            )
    return restored


def complete(panel):
    return panel.dropna(subset=list(MODEL_COLUMNS))


def gaps(panel, targets):
    delta = pd.Series(targets).subtract(complete(panel).id.value_counts(), fill_value=0)
    return delta[delta != 0].astype(int).to_dict()


def scenarios(panel, targets):
    yield "baseline", panel
    density = restore_density(panel)
    yield "density", density
    yield "prior", restore_density(panel, prior_only=True)
    deficits = density.copy()
    exclude = panel.id.map(gaps(panel, targets)).fillna(0) <= 0
    deficits.loc[exclude, DENSITY] = panel.loc[exclude, DENSITY]
    yield "deficits", deficits
    if gaps(deficits, targets).get("MRT") == -1:
        sample = complete(deficits)
        for i, year in sample.loc[sample.id == "MRT", "year"].items():
            yield f"omit-MRT-{year}", deficits.drop(index=i)


def regressions(panel):
    """Mirror the replication script's run_ols_fe, which executes on import."""
    models = {}
    for k, features in enumerate((FEATURES_OVERALL, FEATURES_SUBINDICATORS), 1):
        sample = panel[[*PANEL_KEY, "tfr_c", *features]].dropna()
        economies = sample.id.nunique()
        ols = sm.OLS(
            sample.tfr_c.astype(float), sm.add_constant(sample[features].astype(float))
        ).fit(cov_type="cluster", cov_kwds={"groups": sample.id}, use_t=True)
        indexed = sample.set_index(PANEL_KEY).sort_index()
        fe = PanelOLS(
            indexed.tfr_c.astype(float),
            indexed[features].astype(float),
            entity_effects=True,
            singletons=True,
        ).fit(cov_type="clustered", cluster_entity=True, debiased=True, auto_df=True)
        models[f"ols{k}"] = regression_statistics(
            ols, ols.bse, ols.rsquared, economies, np.sqrt(np.mean(ols.resid**2))
        )
        models[f"fe{k}"] = regression_statistics(
            fe,
            fe.std_errors,
            fe.rsquared_within,
            economies,
            np.sqrt(np.mean(fe.resids**2)),
        )
    return models


def main():
    panel = load_replication_data("data/processed/replicationdata.dta")
    targets = json.loads(Path("reference/table_a3.json").read_text())
    published = json.loads(Path("reference/published.json").read_text())["table_1"]
    print("model N economies R² RMSE pension-coefficient clustered-SE p-value")
    for name, frame in scenarios(panel, targets):
        sample = complete(frame)
        print(
            name,
            "A3 minus sample",
            gaps(frame, targets),
            "annual",
            sample.year.value_counts().reindex([2000, 2019]).to_dict(),
        )
        if name == "density":
            print(
                "Added",
                list(
                    sample.loc[panel[DENSITY].isna(), PANEL_KEY].itertuples(
                        index=False, name=None
                    )
                ),
            )
        metrics = defaultdict(list)
        for model, result in regressions(frame).items():
            regression_comparisons(result, published[model], metrics)
            pension = result["terms"]["t_covpen_ilo"]
            print(
                model,
                result["observations"],
                result["economies"],
                *(
                    f"{v:.8f}"
                    for v in [result["r_squared"], result["rmse"], *pension.values()]
                ),
            )
        print(
            {
                key: dict(Counter(item["status"] for item in items))
                for key, items in metrics.items()
            }
        )


if __name__ == "__main__":
    main()
