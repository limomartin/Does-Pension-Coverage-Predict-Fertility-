import numpy as np
import pandas as pd
import pytest

from diagnostics.density import comparisons
from diagnostics.missing import DENSITY
from replication_input import MODEL_COLUMNS


def test_density_changes_only_requested_values_on_matched_keys():
    panel = pd.DataFrame(1.0, index=[8, 3, 5], columns=MODEL_COLUMNS)
    panel["id"] = "AAA"
    panel["year"] = [2001, 2000, 2002]
    panel.loc[3, DENSITY] = np.nan
    panel.loc[5, "tfr_c"] = np.nan
    original = panel.copy()
    wpp = pd.Series(
        [20, 10], index=pd.MultiIndex.from_tuples([("AAA", 2000), ("AAA", 2001)])
    )
    samples = comparisons(panel, wpp)
    pd.testing.assert_frame_equal(panel, original)
    pd.testing.assert_frame_equal(samples["baseline"], original.loc[[8]])
    assert samples["area"][DENSITY].tolist() == [1, 1]
    assert samples["fill"][DENSITY].tolist() == pytest.approx([1, np.log(20)])
    assert samples["fixed"][DENSITY].tolist() == pytest.approx([np.log(10)])
    assert samples["expanded"][DENSITY].tolist() == pytest.approx(np.log([10, 20]))
    for invalid in [wpp.iloc[:1], wpp * 0, wpp * np.inf]:
        with pytest.raises(ValueError, match="density"):
            comparisons(panel, invalid)
