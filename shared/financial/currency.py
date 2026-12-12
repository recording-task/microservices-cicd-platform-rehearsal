"""Currency conversion and rounding helpers."""

from decimal import Decimal, ROUND_HALF_UP

EXCHANGE_RATES_TO_USD = {
    "USD": 1.0,
    "CAD": 0.74,
    "EUR": 1.08,
    "GBP": 1.27,
}


def round_currency(amount: float) -> float:
    """Round a monetary value using standard half-up financial rounding."""
    decimal_amount = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(decimal_amount)


def convert_currency(amount: float, from_currency: str, to_currency: str) -> float:
    """Convert an amount between supported currencies using static reference rates."""
    src = from_currency.upper()
    dst = to_currency.upper()
    if src not in EXCHANGE_RATES_TO_USD:
        raise ValueError(f"Unsupported source currency: {from_currency}")
    if dst not in EXCHANGE_RATES_TO_USD:
        raise ValueError(f"Unsupported target currency: {to_currency}")
    if amount < 0:
        raise ValueError("Amount cannot be negative")
    if src == dst:
        return round_currency(amount)

    usd_value = amount * EXCHANGE_RATES_TO_USD[src]
    converted = usd_value / EXCHANGE_RATES_TO_USD[dst]
    return round_currency(converted)
