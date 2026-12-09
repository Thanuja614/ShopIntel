"""Unit test for RFM segment classification: Loyal Customers."""

from analytics.customer_intelligence import _assign_rfm_segment

def test_rfm_segment_02_loyal() -> None:
    assert _assign_rfm_segment(3, 4, 2) == 'Loyal Customers'
