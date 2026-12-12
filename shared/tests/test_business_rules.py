"""Unit tests for shared.business_rules utilities."""

import pytest

from shared.business_rules.order_rules import (
    determine_fulfillment_priority,
    validate_order_eligibility,
)
from shared.business_rules.pricing import calculate_discount, calculate_order_totals


def test_calculate_discount() -> None:
    assert calculate_discount(200.0, "gold") == 20.0
    assert calculate_discount(200.0, "standard") == 0.0
    with pytest.raises(ValueError):
        calculate_discount(200.0, "vip")


def test_calculate_order_totals() -> None:
    totals = calculate_order_totals(
        [(2, 50.0), (1, 100.0)],
        region="CA-ON",
        customer_tier="gold",
    )
    assert totals["subtotal"] == 200.0
    assert totals["discount"] == 20.0
    assert totals["taxable_amount"] == 180.0
    assert totals["tax"] == 23.4
    assert totals["total"] == 203.4


def test_order_eligibility_and_priority() -> None:
    eligible, _ = validate_order_eligibility(1, 50.0, "USD")
    assert eligible is True

    too_small, msg = validate_order_eligibility(1, 2.0, "USD")
    assert too_small is False
    assert "below minimum" in msg

    assert determine_fulfillment_priority(300.0, "USD", False) == "high"
    assert determine_fulfillment_priority(50.0, "USD", True) == "high"
    assert determine_fulfillment_priority(50.0, "USD", False) == "normal"
