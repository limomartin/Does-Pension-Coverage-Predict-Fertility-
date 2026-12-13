"""One-factor forest sensitivities on the rebuilt panel, printed to stdout."""

import argparse
import hashlib
import json
import platform
from math import isqrt
from pathlib import Path

import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import root_mean_squared_error

from replication_input import (
    FEATURES_OVERALL,
    FEATURES_SUBINDICATORS,
    MODEL_COLUMNS,
    load_replication_data,
)
from verify_statistics import REFERENCE, ranking_comparisons


def cases(panel):
    return panel.loc[panel.year.between(2000, 2023)].dropna(subset=MODEL_COLUMNS)


def summarize(scores, groups, measure):
    counts = ranking_comparisons(scores, groups, measure)["counts"]
    pension = scores["t_covpen_ilo"]
    rank = 1 + sum(value > pension for value in scores.values())
    return counts["mismatch"], rank, pension


def fit(sample, features, seed):
    x = sample[features].astype(float)
    y = sample["tfr_c"].astype(float)
    model = RandomForestRegressor(
        n_estimators=400,
        max_features=isqrt(len(features)),
        oob_score=True,
        random_state=seed,
        n_jobs=1,
    ).fit(x, y)
    permutation = permutation_importance(
        model,
        x,
        y,
        scoring="neg_root_mean_squared_error",
        n_repeats=30,
        random_state=seed,
        n_jobs=1,
    ).importances_mean
    result = {
        "rmse": root_mean_squared_error(y, model.predict(x)),
        "oob_rmse": root_mean_squared_error(y, model.oob_prediction_),
    }
    for name, values in (
        ("impurity", model.feature_importances_),
        ("permutation", permutation),
    ):
        maximum = values.max()
        normalized = (
            (values / maximum).tolist() if maximum > 0 else [0.0] * len(features)
        )
        result[name] = dict(zip(features, normalized, strict=True))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=["baseline", "reverse", "seed", "density"])
    scenario = parser.parse_args().scenario
    path = Path("data/processed/replicationdata.dta")
    panel = load_replication_data(path)
    if scenario == "density":
        from diagnostics.missing import restore_density

        panel = restore_density(panel)
    sample = cases(panel)
    if scenario == "reverse":
        sample = sample.iloc[::-1]
    seed = 4951 if scenario == "seed" else 4950
    print(
        scenario,
        platform.python_version(),
        sklearn.__version__,
        hashlib.sha256(path.read_bytes()).hexdigest(),
        len(sample),
        seed,
        flush=True,
    )
    reference = json.loads(REFERENCE.read_text())["figures"]
    for name, features in (("rf1", FEATURES_OVERALL), ("rf2", FEATURES_SUBINDICATORS)):
        result = fit(sample, features, seed)
        print(name, json.dumps(result), flush=True)
        for measure in ("impurity", "permutation"):
            print(
                measure,
                *summarize(result[measure], reference[name][measure], measure),
                flush=True,
            )


if __name__ == "__main__":
    main()
