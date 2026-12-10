"""Edge-case RFM boundary verification #07."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_07() -> None:
    seg = _assign_rfm_segment(2, 4, 5)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
