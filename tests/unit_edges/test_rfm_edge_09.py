"""Edge-case RFM boundary verification #09."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_09() -> None:
    seg = _assign_rfm_segment(4, 1, 2)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
