"""Unit test for RFM segment classification: Champions."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_segment_01_champions() -> None:
    assert _assign_rfm_segment(5, 5, 5) == 'Champions'
