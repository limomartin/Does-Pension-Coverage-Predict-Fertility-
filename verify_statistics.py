"""Compare saved replication statistics with the paper's published evidence."""

import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations, product
from pathlib import Path

REFERENCE = Path(__file__).with_name("reference") / "published.json"
STATUSES = ("pass", "mismatch", "unverifiable")


def object_or_empty(value):
    return value if isinstance(value, dict) else {}


def number(value):
    if type(value) not in (int, float, Decimal):
        return None
    value = Decimal(str(value))
    return value if value.is_finite() else None


def decimal_interval(actual, expected):
    value = number(actual)
    if value is None:
        return "unverifiable"
    center = Decimal(expected)
    half_unit = Decimal("0.5").scaleb(center.as_tuple().exponent)
    return "pass" if center - half_unit <= value <= center + half_unit else "mismatch"


def significance(value):
    p_value = number(value)
    if p_value is None or not 0 <= p_value <= 1:
        return None
    return "".join(
        "*" for cutoff in ("0.10", "0.05", "0.01") if p_value < Decimal(cutoff)
    )


def count_statuses(items):
    counts = Counter(item["status"] for item in items)
    return {status: counts[status] for status in STATUSES}


def overall_status(counts):
    for status in ("mismatch", "unverifiable"):
        if counts[status]:
            return status
    return "pass"


def result(actual, expected, status, reason=None):
    if status == "unverifiable" and reason is None:
        reason = "missing_or_invalid_actual"
    return {"actual": actual, "expected": expected, "status": status, "reason": reason}


def sample_comparisons(actual, expected):
    comparisons = {}
    for metric in ("economies", "observations"):
        value = actual.get(metric)
        target = expected[metric]
        status = "unverifiable"
        if type(value) is int and value > 0:
            status = "pass" if value == target else "mismatch"
        comparisons[metric] = result(value, target, status)

    value = actual.get("t_bar")
    economies = actual.get("economies")
    observations = actual.get("observations")
    target = expected["t_bar"]
    comparison = result(value, target, "unverifiable")
    if all(item["status"] != "unverifiable" for item in comparisons.values()):
        ratio = Decimal(observations) / Decimal(economies)
        comparison["calculated"] = ratio
        if number(value) is not None and float(value) == float(ratio):
            comparison = result(value, target, decimal_interval(ratio, target))
            comparison["calculated"] = ratio
        elif number(value) is not None:
            comparison["reason"] = "inconsistent_with_counts"
    comparisons["t_bar"] = comparison
    return comparisons


def regression_comparisons(actual, expected, metrics):
    report = sample_comparisons(actual, expected)
    for metric in ("r_squared", "rmse"):
        value = actual.get(metric)
        if metric in expected:
            target = expected[metric]
            valid = metric != "rmse" or (
                number(value) is not None and number(value) >= 0
            )
            status = decimal_interval(value, target) if valid else "unverifiable"
            report[metric] = result(value, target, status)
        else:
            report[metric] = result(value, None, "unverifiable", "no_published_target")
    for metric, item in report.items():
        if metric in expected:
            metrics[metric].append(item)

    actual_terms = object_or_empty(actual.get("terms"))
    report["terms"] = {}
    for feature, expected_term in expected["terms"].items():
        actual_term = object_or_empty(actual_terms.get(feature))
        term = {}
        for metric in ("coefficient", "standard_error"):
            value = actual_term.get(metric)
            target = expected_term[metric]
            valid = metric != "standard_error" or (
                number(value) is not None and number(value) >= 0
            )
            status = decimal_interval(value, target) if valid else "unverifiable"
            term[metric] = result(value, target, status)
        p_value = actual_term.get("p_value")
        stars = significance(p_value)
        target = expected_term["stars"]
        status = (
            "unverifiable"
            if stars is None
            else ("pass" if stars == target else "mismatch")
        )
        term["stars"] = {**result(stars, target, status), "p_value": p_value}
        for metric, item in term.items():
            metrics[metric].append(item)
        report["terms"][feature] = term
    unexpected = sorted(actual_terms.keys() - expected["terms"].keys())
    if unexpected:
        item = result(unexpected, [], "mismatch", "unexpected_terms")
        report["unexpected_terms"] = item
        metrics["regression_terms"].append(item)
    return report


def ranking_comparisons(actual, groups, measure):
    comparisons = []
    by_group = defaultdict(list)
    features = {feature for group in groups for feature in group}
    scores = {}
    for feature in features:
        score = number(actual.get(feature))
        if score is not None and (score > 1 or (measure == "impurity" and score < 0)):
            score = None
        scores[feature] = score

    for (higher, higher_group), (lower, lower_group) in combinations(
        enumerate(groups, 1), 2
    ):
        for first, second in product(higher_group, lower_group):
            first_score, second_score = scores[first], scores[second]
            if first_score is None or second_score is None:
                status, reason = "unverifiable", "missing_or_invalid_score"
            elif first_score > second_score:
                status, reason = "pass", None
            else:
                status = "mismatch"
                reason = (
                    "tie_across_groups"
                    if first_score == second_score
                    else "reversed_order"
                )
            item = result(
                [actual.get(first), actual.get(second)],
                "strictly_decreasing",
                status,
                reason,
            )
            item.update(features=[first, second], groups=[higher, lower])
            comparisons.append(item)
            by_group[higher].append(item)
            by_group[lower].append(item)

    unexpected = sorted(actual.keys() - features)
    return {
        "expected_groups": groups,
        "actual_scores": actual,
        "counts": count_statuses(comparisons),
        "group_counts": [
            {
                "group": index,
                "features": group,
                "counts": count_statuses(by_group[index]),
            }
            for index, group in enumerate(groups, 1)
        ],
        "comparisons": comparisons,
        "unresolved_groups": [
            {
                **result(
                    {feature: actual.get(feature) for feature in group},
                    None,
                    "unverifiable",
                    "no_published_within_group_order",
                ),
                "group": index,
            }
            for index, group in enumerate(groups, 1)
            if len(group) > 1
        ],
        "unexpected_features": result(
            unexpected,
            [],
            "mismatch" if unexpected else "pass",
            "unexpected_features" if unexpected else None,
        ),
        "magnitude": result(
            actual, None, "unverifiable", "no_published_numeric_importance"
        ),
    }


def compare_statistics(actual, reference):
    metrics = defaultdict(list)
    table_1 = {
        model: regression_comparisons(
            object_or_empty(object_or_empty(actual.get("table_1")).get(model)),
            expected,
            metrics,
        )
        for model, expected in reference["table_1"].items()
    }
    figures = {}
    for model, expected in reference["figures"].items():
        observed = object_or_empty(object_or_empty(actual.get("figures")).get(model))
        figure = {
            "sample": {
                key: observed.get(key) for key in ("economies", "observations", "t_bar")
            },
            "rmse": result(
                observed.get("rmse"),
                expected["approximate_rmse"],
                "unverifiable",
                "approximate_target",
            ),
            "oob_rmse": result(
                observed.get("oob_rmse"), None, "unverifiable", "no_published_target"
            ),
        }
        for measure in ("impurity", "permutation"):
            ranking = ranking_comparisons(
                object_or_empty(observed.get(measure)), expected[measure], measure
            )
            metrics[f"{measure}_rank"].extend(ranking["comparisons"])
            metrics["forest_features"].append(ranking["unexpected_features"])
            figure[measure] = ranking
        figures[model] = figure

    counts = count_statuses(item for items in metrics.values() for item in items)
    versions = object_or_empty(actual.get("versions"))
    return {
        "status": overall_status(counts),
        "required_counts": counts,
        "metric_counts": {
            metric: count_statuses(items) for metric, items in metrics.items()
        },
        "input": actual.get("input"),
        "versions": {
            name: {
                "actual": versions.get(name),
                "published": reference["source"].get(name),
            }
            for name in ("python", "scikit_learn")
        },
        "source": reference["source"],
        "table_1": table_1,
        "figures": figures,
    }


def print_summary(report, output_path):
    counts = report["required_counts"]
    print(
        f"Published comparison {report['status']} (required checks, {format_counts(counts)})"
    )
    if report["statistics_error"]:
        print(report["statistics_error"])
    metadata = object_or_empty(report["input"])
    print(
        f"Input {metadata.get('kind', 'unknown')}, substitutes {metadata.get('substitutes', {})}"
    )
    for name, versions in report["versions"].items():
        print(f"{name} {versions['actual']} (paper {versions['published']})")
    for metric, label in (
        ("coefficient", "coefficients"),
        ("standard_error", "standard errors"),
        ("stars", "significance stars"),
        ("r_squared", "R²"),
    ):
        print(f"Table 1 {label} ({format_counts(report['metric_counts'][metric])})")
    print("Table 1 samples and pension terms (actual / published)")
    for model, column in report["table_1"].items():
        sample = ", ".join(
            f"{metric} {column[metric]['actual']} / {column[metric]['expected']}"
            for metric in ("observations", "economies")
        )
        pension = column["terms"]["t_covpen_ilo"]
        coefficient, stars = pension["coefficient"], pension["stars"]
        observed = number(coefficient["actual"])
        observed_label = f"{observed:.6f}" if observed is not None else "unavailable"
        actual_stars = stars["actual"] if stars["actual"] != "" else "no stars"
        expected_stars = stars["expected"] or "no stars"
        estimate = f"{observed_label} ({actual_stars}) / {coefficient['expected']} ({expected_stars})"
        print(f"  {model} {sample}, pension {estimate}")
    for model, figure in report["figures"].items():
        for measure in ("impurity", "permutation"):
            ranking = figure[measure]
            print(f"{model} {measure} order ({format_counts(ranking['counts'])})")
            for group in ranking["unresolved_groups"]:
                print(
                    f"  Within-group order unresolved for {', '.join(group['actual'])}"
                )
            for item in ranking["comparisons"]:
                if item["status"] == "mismatch":
                    first, second = item["features"]
                    print(
                        f"  Expected {first} > {second}, {item['reason'].replace('_', ' ')}"
                    )
    print("Forest RMSE and importance magnitudes have no numeric pass threshold.")
    print(f"Details in {output_path}")


def format_counts(counts):
    return ", ".join(f"{count} {status}" for status, count in counts.items())


def load_statistics(path):
    try:
        actual = json.loads(
            path.read_text(encoding="utf-8"),
            parse_float=Decimal,
            parse_constant=Decimal,
        )
        if not isinstance(actual, dict):
            raise TypeError("expected a JSON object")
    except (OSError, TypeError, ValueError) as error:
        return {}, f"Unable to read statistics from {path}: {error}"
    return actual, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    statistics_path = args.output_dir / "statistics.json"
    actual, error = load_statistics(statistics_path)
    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    report = compare_statistics(actual, reference)
    report["statistics_path"] = str(statistics_path)
    report["statistics_error"] = error
    output_path = args.output_dir / "verification.json"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print_summary(report, output_path)
    return int(report["status"] != "pass")


if __name__ == "__main__":
    raise SystemExit(main())
