"""Regional tax and payment processing fee calculations."""

from shared.financial.currency import round_currency

TAX_RATES = {
    "US-CA": 0.0825,
    "US-NY": 0.08875,
    "US-OR": 0.0,
    "CA-ON": 0.13,
    "CA-BC": 0.12,
    "EU": 0.20,
    "DEFAULT": 0.07,
}

PROCESSING_FEE_RATES = {
    "card": (0.029, 0.30),
    "bank_transfer": (0.008, 0.00),
    "wallet": (0.022, 0.15),
}


def calculate_tax(subtotal: float, region: str = "DEFAULT") -> float:
    """Compute regional sales tax for a positive subtotal."""
    if subtotal < 0:
        raise ValueError("Subtotal cannot be negative")
    rate = TAX_RATES.get(region.upper(), TAX_RATES["DEFAULT"])
    return round_currency(subtotal * rate)


def calculate_processing_fee(amount: float, payment_method: str = "card") -> float:
    """Compute payment gateway processing fee for a given method."""
    if amount <= 0:
        raise ValueError("Amount must be positive")
    method = payment_method.lower()
    if method not in PROCESSING_FEE_RATES:
        raise ValueError(f"Unsupported payment method: {payment_method}")
    pct_rate, fixed_fee = PROCESSING_FEE_RATES[method]
    return round_currency((amount * pct_rate) + fixed_fee)
