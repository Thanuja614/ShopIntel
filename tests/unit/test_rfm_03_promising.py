"""Unit test for RFM segment classification: New / Promising."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_segment_03_promising() -> None:
    assert _assign_rfm_segment(5, 1, 3) == 'New / Promising'
