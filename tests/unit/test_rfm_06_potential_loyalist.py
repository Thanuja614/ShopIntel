"""Unit test for RFM segment classification: Potential Loyalists."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_segment_06_potential_loyalist() -> None:
    assert _assign_rfm_segment(3, 2, 3) == 'Potential Loyalists'
