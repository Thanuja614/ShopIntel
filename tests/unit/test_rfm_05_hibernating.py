"""Unit test for RFM segment classification: Hibernating."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_segment_05_hibernating() -> None:
    assert _assign_rfm_segment(1, 1, 1) == 'Hibernating'
