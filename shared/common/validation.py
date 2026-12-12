"""Shared input validation utilities."""

import re

SUPPORTED_CURRENCIES = {"USD", "CAD", "EUR", "GBP"}
SKU_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9\-]{1,31}$")


class ValidationError(ValueError):
    """Raised when domain or request validation fails."""


def validate_non_empty_string(value: str, field_name: str) -> str:
    """Ensure a string value is non-empty after stripping whitespace."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} must be a non-empty string")
    return value.strip()


def validate_positive_amount(amount: float, field_name: str = "amount") -> float:
    """Ensure a numeric monetary amount is strictly positive."""
    if not isinstance(amount, (int, float)) or isinstance(amount, bool):
        raise ValidationError(f"{field_name} must be a number")
    if amount <= 0:
        raise ValidationError(f"{field_name} must be greater than zero")
    return round(float(amount), 2)


def validate_positive_int(value: int, field_name: str = "quantity") -> int:
    """Ensure an integer value is strictly positive."""
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValidationError(f"{field_name} must be a positive integer")
    return value


def validate_currency_code(currency: str) -> str:
    """Validate an ISO currency code against supported platform currencies."""
    code = validate_non_empty_string(currency, "currency").upper()
    if code not in SUPPORTED_CURRENCIES:
        raise ValidationError(
            f"Unsupported currency '{code}'. Supported: {sorted(SUPPORTED_CURRENCIES)}"
        )
    return code


def validate_sku(sku: str) -> str:
    """Validate a product SKU identifier."""
    normalized = validate_non_empty_string(sku, "sku").upper()
    if not SKU_PATTERN.match(normalized):
        raise ValidationError(
            f"Invalid SKU '{sku}'. Must be 2-32 uppercase alphanumeric or hyphen characters."
        )
    return normalized
