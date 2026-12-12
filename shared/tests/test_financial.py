"""Unit tests for shared.financial utilities."""

import pytest

from shared.financial.currency import convert_currency, round_currency
from shared.financial.tax import calculate_processing_fee, calculate_tax


def test_round_currency_half_up() -> None:
    assert round_currency(10.005) == 10.01
    assert round_currency(10.004) == 10.00


def test_convert_currency() -> None:
    assert convert_currency(100.0, "USD", "USD") == 100.0
    cad_to_usd = convert_currency(100.0, "CAD", "USD")
    assert cad_to_usd == 74.0
    with pytest.raises(ValueError):
        convert_currency(10.0, "ZZZ", "USD")


def test_calculate_tax() -> None:
    assert calculate_tax(100.0, "CA-ON") == 13.0
    assert calculate_tax(100.0, "US-OR") == 0.0
    assert calculate_tax(100.0, "UNKNOWN") == 7.0


def test_calculate_processing_fee() -> None:
    assert calculate_processing_fee(100.0, "card") == 3.20
    assert calculate_processing_fee(100.0, "bank_transfer") == 0.80
    with pytest.raises(ValueError):
        calculate_processing_fee(100.0, "crypto")
