"""Unit tests for shared.common utilities."""

import json
import pytest

from shared.common.logging_utils import format_audit_event
from shared.common.models import HealthStatus, Money
from shared.common.validation import (
    ValidationError,
    validate_currency_code,
    validate_non_empty_string,
    validate_positive_amount,
    validate_positive_int,
    validate_sku,
)


def test_validate_positive_amount() -> None:
    assert validate_positive_amount(19.995) == 20.0
    with pytest.raises(ValidationError):
        validate_positive_amount(0)
    with pytest.raises(ValidationError):
        validate_positive_amount(-5.0)


def test_validate_positive_int() -> None:
    assert validate_positive_int(3) == 3
    with pytest.raises(ValidationError):
        validate_positive_int(0)
    with pytest.raises(ValidationError):
        validate_positive_int(True)  # type: ignore[arg-type]


def test_validate_currency_code() -> None:
    assert validate_currency_code("cad") == "CAD"
    with pytest.raises(ValidationError):
        validate_currency_code("XYZ")


def test_validate_sku() -> None:
    assert validate_sku("widget-001") == "WIDGET-001"
    with pytest.raises(ValidationError):
        validate_sku("bad sku!")


def test_validate_non_empty_string() -> None:
    assert validate_non_empty_string("  abc ", "field") == "abc"
    with pytest.raises(ValidationError):
        validate_non_empty_string("   ", "field")


def test_models_and_audit_event() -> None:
    money = Money(amount=12.5, currency="USD")
    health = HealthStatus(service="order")
    assert money.currency == "USD"
    assert health.status == "healthy"

    raw = format_audit_event("order", "created", "ord-1", {"total": 12.5})
    parsed = json.loads(raw)
    assert parsed["service"] == "order"
    assert parsed["action"] == "created"
    assert parsed["entity_id"] == "ord-1"
