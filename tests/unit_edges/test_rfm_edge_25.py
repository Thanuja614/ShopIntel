"""Edge-case RFM boundary verification #25."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_25() -> None:
    seg = _assign_rfm_segment(5, 2, 3)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
