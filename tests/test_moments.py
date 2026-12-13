import pandas as pd
import pytest

from diagnostics.moments import compatible, implied_rmse, moments


def test_unbalanced_with_singleton():
    x = pd.Series([1.0, 3.0, 8.0])
    overall = moments(x, pd.Series(["a", "a", "b"]))
    assert overall == pytest.approx([4, 13**0.5, 1, 8, 18**0.5, 2, 8, 1, 3, 5])


def test_addition_bounds():
    x = pd.Series([1.0, 3.0])
    ids = pd.Series(["a", "a"])
    target = "4.00 3.61 1.00 8.00 4.24 2.00 8.00 1.00 3.00 5.00"
    assert compatible(x, ids, 3, target)
    assert not compatible(x, ids, 3, target.replace("4.00", "5.00"))
    assert not compatible(x, ids, 3, target.replace("1.00 3.00", "0.99 3.00"))
    assert not compatible(x, ids, 3, target.replace("3.61", "3.00"))


def test_implied_rmse():
    low, high = implied_rmse(738, 1.41, 0.825)
    assert 0.58 < low < high < 0.60
