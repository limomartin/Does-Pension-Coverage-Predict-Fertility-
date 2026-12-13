"""Read-only checks against Tables A2, A3 and 1 of IZA DP 19082."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.panel import PanelOLS
from scipy.stats import t

from replication_input import FEATURES_OVERALL, FEATURES_SUBINDICATORS, MODEL_COLUMNS


def moments(x, ids):
    groups = x.groupby(ids)
    within = x - groups.transform("mean") + x.mean()
    return [
        x.mean(),
        *[v for s in (x, groups.mean(), within) for v in (s.std(), s.min(), s.max())],
    ]


def intervals(target):
    fields = target.split()
    tol = np.array([0.5 * 10 ** -len(f.partition(".")[2]) for f in fields])
    values = np.array(fields, float)
    return values - tol, values + tol


def compatible(x, ids, n, target):
    """Necessary conditions for completing retained x to n rows."""
    low, high = intervals(target)
    a, b = low[2], high[3]
    m = n - len(x)
    mean_low = max(a, (n * low[0] - x.sum()) / m)
    mean_high = min(b, (n * high[0] - x.sum()) / m)
    if x.min() < a or x.max() > b or mean_low > mean_high:
        return False
    # Overall centered SS equals retained SS + new SS + mean separation.
    retained = (len(x) - 1) * x.var()
    gap = np.array([mean_low, mean_high]) - x.mean()
    scale = len(x) * m / n
    minimum = retained + scale * max(0, gap[0], -gap[1]) ** 2
    # New SS <= m (b - mean)(mean - a) for bounded observations.
    maximum = retained + scale * max(gap**2) + m * (b - mean_low) * (mean_high - a)
    within = x - x.groupby(ids).transform("mean")
    return (
        minimum <= (n - 1) * high[1] ** 2
        and maximum >= (n - 1) * low[1] ** 2
        and within.dot(within) <= (n - 1) * high[7] ** 2
    )


def implied_rmse(n, sd, r2):
    return [
        (sd + s * 0.005) * np.sqrt((1 - r2 + s * 0.0005) * (n - 1) / n) for s in (-1, 1)
    ]


def audit(d):
    published = json.loads(Path("reference/published.json").read_text())
    a2 = published["appendix"]["a2"]
    counts = pd.Series(json.loads(Path("reference/table_a3.json").read_text()))
    excess = d.groupby("id").size().sub(counts, fill_value=0)
    if excess[excess > 0].to_dict() != {"MRT": 1}:
        raise ValueError("Revisit minimum turnover scenarios for this panel")
    retained = [d.drop(i) for i in d.index[d.id == "MRT"]]
    n = counts.sum()
    print(
        "Rows, economies, economies with varying coverage:",
        len(d),
        d.id.nunique(),
        (d.groupby("id").t_covpen_ilo.nunique() > 1).sum(),
    )
    print(
        "Minimum log density",
        d.loc[d.log_popdens_c.idxmin(), ["id", "year", "log_popdens_c"]].to_dict(),
    )
    total = 0
    for name, row in a2.items():
        target = " ".join(row["overall"] + row["between"] + row["within"])
        values = np.array(moments(d[name], d.id))
        low, high = intervals(target)
        total += sum((low <= values) & (values <= high))
        passed = sum(compatible(r[name], r.id, n, target) for r in retained)
        print(
            name,
            values.round(4),
            "matches",
            sum((low <= values) & (values <= high)),
            "removals passing bounds",
            passed,
        )
    print("A2 matches", total)
    panel = d.set_index(["id", "year"]).sort_index()
    for i, features in enumerate((FEATURES_OVERALL, FEATURES_SUBINDICATORS), 1):
        for kind, sd in [
            ("ols", float(a2["tfr_c"]["overall"][1])),
            ("fe", float(a2["tfr_c"]["within"][0])),
        ]:
            model = f"{kind}{i}"
            ref = published["table_1"][model]
            print(
                model,
                "implied RMSE",
                np.round(implied_rmse(n, sd, float(ref["r_squared"])), 6),
            )

        def fit(frame, features=features):
            return sm.OLS(frame.tfr_c, sm.add_constant(frame[features])).fit()

        for label, frames in [("add only", [d]), ("minimum turnover", retained)]:
            print(label, "OLS RMSE floor", np.sqrt(min(fit(r).ssr for r in frames) / n))
        model = PanelOLS(panel.tfr_c, panel[features], entity_effects=True)
        for label, opts in [
            ("canonical", {}),
            ("uncorrected", {"debiased": False}),
            ("group", {"group_debias": True}),
            ("count effects", {"auto_df": False, "count_effects": True}),
        ]:
            result = model.fit(cov_type="clustered", cluster_entity=True, **opts)
            key = "t_covpen_ilo"
            print(
                label,
                "beta, SE, p(default), p(G-1)",
                np.round(
                    [
                        result.params[key],
                        result.std_errors[key],
                        result.pvalues[key],
                        2 * t.sf(abs(result.tstats[key]), d.id.nunique() - 1),
                    ],
                    7,
                ),
            )


if __name__ == "__main__":
    data = pd.read_stata("data/processed/replicationdata.dta")
    data = data.loc[data.year.between(2000, 2023), ["id", "year", *MODEL_COLUMNS]]
    sample = data.dropna().copy()
    if any(
        len(data.dropna(subset=["tfr_c", *features])) != len(sample)
        for features in [FEATURES_OVERALL, FEATURES_SUBINDICATORS]
    ):
        raise ValueError("Model samples differ")
    audit(sample.astype(dict.fromkeys(MODEL_COLUMNS, float)))
