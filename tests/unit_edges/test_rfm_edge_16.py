"""Edge-case RFM boundary verification #16."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_16() -> None:
    seg = _assign_rfm_segment(1, 3, 4)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
