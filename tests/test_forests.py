import pandas as pd

from diagnostics.forests import cases, summarize
from replication_input import MODEL_COLUMNS


def test_joint_sample_keeps_file_order_and_year_window():
    data = pd.DataFrame(1.0, index=range(5), columns=MODEL_COLUMNS)
    data["year"] = [1999, 2023, 2001, 2000, 2024]
    data.loc[2, "i_blaw_pay_wdi"] = None
    assert cases(data).index.tolist() == [1, 3]


def test_summary_respects_unresolved_groups_and_reports_pension_rank():
    scores = {"a": 0.9, "b": 1.0, "t_covpen_ilo": 0.95}
    groups = [["a", "b"], ["t_covpen_ilo"]]
    assert summarize(scores, groups, "impurity") == (1, 2, 0.95)


def test_constant_outcome_keeps_zero_importances():
    from diagnostics.forests import fit

    data = pd.DataFrame({"tfr_c": [2.0] * 8, "t_covpen_ilo": range(8)})
    result = fit(data, ["t_covpen_ilo"], 4950)
    assert result["impurity"] == result["permutation"] == {"t_covpen_ilo": 0.0}
