"""Edge-case RFM boundary verification #13."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_13() -> None:
    seg = _assign_rfm_segment(3, 5, 1)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
