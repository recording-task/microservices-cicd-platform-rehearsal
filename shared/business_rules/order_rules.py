"""Order eligibility and fulfillment priority rules."""

from shared.financial.currency import convert_currency

MIN_ORDER_TOTAL_USD = 5.0
MAX_ORDER_TOTAL_USD = 25000.0
EXPRESS_THRESHOLD_USD = 250.0


def validate_order_eligibility(
    item_count: int,
    total_amount: float,
    currency: str = "USD",
) -> tuple[bool, str]:
    """Check whether an order meets platform minimum and maximum thresholds."""
    if item_count <= 0:
        return False, "Order must contain at least one item"

    total_usd = convert_currency(total_amount, currency, "USD")
    if total_usd < MIN_ORDER_TOTAL_USD:
        return False, f"Order total (${total_usd:.2f} USD) is below minimum (${MIN_ORDER_TOTAL_USD:.2f} USD)"
    if total_usd > MAX_ORDER_TOTAL_USD:
        return False, f"Order total (${total_usd:.2f} USD) exceeds maximum (${MAX_ORDER_TOTAL_USD:.2f} USD)"
    return True, "Eligible"


def determine_fulfillment_priority(
    total_amount: float,
    currency: str = "USD",
    express_requested: bool = False,
) -> str:
    """Assign fulfillment priority based on order value and shipping selection."""
    total_usd = convert_currency(total_amount, currency, "USD")
    if express_requested or total_usd >= EXPRESS_THRESHOLD_USD:
        return "high"
    return "normal"
