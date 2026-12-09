"""Unit test for RFM segment classification: At Risk."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_segment_04_at_risk() -> None:
    assert _assign_rfm_segment(2, 4, 3) == 'At Risk'
