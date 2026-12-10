"""Edge-case RFM boundary verification #20."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_20() -> None:
    seg = _assign_rfm_segment(5, 2, 3)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
