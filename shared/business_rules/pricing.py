"""Order pricing, discount tiers, and total calculation rules."""

from typing import Iterable
from shared.financial.currency import round_currency
from shared.financial.tax import calculate_tax

TIER_DISCOUNTS = {
    "standard": 0.0,
    "silver": 0.05,
    "gold": 0.10,
    "platinum": 0.15,
}


def calculate_discount(subtotal: float, customer_tier: str = "standard") -> float:
    """Calculate tier-based discount amount."""
    if subtotal < 0:
        raise ValueError("Subtotal cannot be negative")
    tier = customer_tier.lower()
    if tier not in TIER_DISCOUNTS:
        raise ValueError(f"Unknown customer tier: {customer_tier}")
    return round_currency(subtotal * TIER_DISCOUNTS[tier])


def calculate_order_totals(
    line_items: Iterable[tuple[int, float]],
    region: str = "DEFAULT",
    customer_tier: str = "standard",
) -> dict[str, float]:
    """Compute subtotal, discount, tax, and grand total for an order."""
    subtotal = 0.0
    for quantity, unit_price in line_items:
        if quantity <= 0:
            raise ValueError("Line item quantity must be positive")
        if unit_price < 0:
            raise ValueError("Line item unit price cannot be negative")
        subtotal += quantity * unit_price

    subtotal = round_currency(subtotal)
    discount = calculate_discount(subtotal, customer_tier)
    taxable_amount = round_currency(max(0.0, subtotal - discount))
    tax = calculate_tax(taxable_amount, region)
    total = round_currency(taxable_amount + tax)

    return {
        "subtotal": subtotal,
        "discount": discount,
        "taxable_amount": taxable_amount,
        "tax": tax,
        "total": total,
    }
