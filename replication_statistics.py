"""Serialize fitted results and the exact series used for the importance figures."""

import json
from math import isfinite


def input_metadata(path, sha256, summary_path, *, authors):
    metadata = {
        "kind": "authors" if authors else "unclassified",
        "path": str(path.resolve()),
        "sha256": sha256,
        "substitutes": {},
    }
    if authors:
        return metadata

    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return metadata

    if isinstance(summary, dict) and summary.get("sha256") == sha256:
        pins = summary.get("pins", {})
        substitutes = summary.get("substitutes", [])
        if (
            isinstance(pins, dict)
            and isinstance(substitutes, list)
            and substitutes
            and all(
                isinstance(source, str) and source in pins for source in substitutes
            )
        ):
            metadata["kind"] = "substitutes"
            metadata["substitutes"] = {source: pins[source] for source in substitutes}
    return metadata


def _number(value):
    """Use JSON null for undefined estimator statistics."""
    return float(value) if isfinite(value) else None


def _sample(observations, economies):
    return {
        "observations": int(observations),
        "economies": int(economies),
        "t_bar": int(observations) / int(economies),
    }


def regression_statistics(result, standard_errors, r_squared, economies, rmse):
    p_values = result.pvalues
    return {
        **_sample(result.nobs, economies),
        "r_squared": _number(r_squared),
        "rmse": _number(rmse),
        "terms": {
            term: {
                "coefficient": _number(coefficient),
                "standard_error": _number(standard_errors[term]),
                "p_value": _number(p_values[term]),
            }
            for term, coefficient in result.params.items()
        },
    }


def forest_statistics(importance):
    by_feature = importance.set_index("feature")
    return {
        **_sample(importance.attrs["observations"], importance.attrs["economies"]),
        "rmse": _number(importance.attrs["rmse"]),
        "oob_rmse": _number(importance.attrs["oob_rmse"]),
        "impurity": {
            key: _number(value) for key, value in by_feature["norm_imp"].items()
        },
        "permutation": {
            key: _number(value) for key, value in by_feature["perm_norm_imp"].items()
        },
    }
