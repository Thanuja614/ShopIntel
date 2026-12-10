"""Unit test #14 for quantile series scoring."""

import pandas as pd
from analytics.customer_intelligence import _score_series

def test_score_series_case_14() -> None:
    s = pd.Series([10 * k for k in range(1, 16)])
    scored = _score_series(s)
    assert len(scored) == len(s)
    assert scored.min() >= 1 and scored.max() <= 5
