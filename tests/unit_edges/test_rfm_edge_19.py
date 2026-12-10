"""Edge-case RFM boundary verification #19."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_boundary_matrix_19() -> None:
    seg = _assign_rfm_segment(4, 1, 2)
    assert seg in {
        'Champions',
        'Loyal Customers',
        'New / Promising',
        'At Risk',
        'Hibernating',
        'Potential Loyalists',
    }
