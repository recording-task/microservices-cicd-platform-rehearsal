"""Core domain logic for the Payment Service."""

import uuid
from datetime import datetime, timezone
from typing import Any

from shared.common.logging_utils import format_audit_event, get_logger
from shared.common.validation import (
    validate_currency_code,
    validate_non_empty_string,
    validate_positive_amount,
)
from shared.financial.currency import convert_currency, round_currency
from shared.financial.tax import calculate_processing_fee

logger = get_logger("payment-service")


class PaymentNotFoundError(KeyError):
    """Raised when a payment ID does not exist."""


class PaymentStateError(ValueError):
    """Raised when an invalid payment state transition is requested."""


class PaymentService:
    """In-memory payment processing and refund service."""

    def __init__(self) -> None:
        self._payments: dict[str, dict[str, Any]] = {}

    def process_payment(
        self,
        order_id: str,
        amount: float,
        currency: str = "USD",
        payment_method: str = "card",
    ) -> dict[str, Any]:
        """Authorize and capture a payment, computing processing fees and USD settlement."""
        validated_order_id = validate_non_empty_string(order_id, "order_id")
        validated_amount = validate_positive_amount(amount, "amount")
        normalized_currency = validate_currency_code(currency)

        fee = calculate_processing_fee(validated_amount, payment_method=payment_method)
        net_amount = round_currency(max(0.0, validated_amount - fee))
        settlement_usd = convert_currency(validated_amount, normalized_currency, "USD")

        payment_id = f"pay-{uuid.uuid4().hex[:10]}"
        record = {
            "payment_id": payment_id,
            "order_id": validated_order_id,
            "amount": validated_amount,
            "currency": normalized_currency,
            "payment_method": payment_method.lower(),
            "processing_fee": fee,
            "net_amount": net_amount,
            "settlement_usd": settlement_usd,
            "status": "captured",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        self._payments[payment_id] = record
        logger.info(
            format_audit_event(
                "payment",
                "payment_captured",
                payment_id,
                {"order_id": validated_order_id, "amount": validated_amount, "currency": normalized_currency},
            )
        )
        return record

    def get_payment(self, payment_id: str) -> dict[str, Any]:
        """Retrieve a payment record by ID."""
        if payment_id not in self._payments:
            raise PaymentNotFoundError(f"Payment '{payment_id}' not found")
        return self._payments[payment_id]

    def list_payments(self) -> list[dict[str, Any]]:
        """List all processed payments."""
        return list(self._payments.values())

    def refund_payment(self, payment_id: str) -> dict[str, Any]:
        """Refund a captured payment."""
        record = self.get_payment(payment_id)
        if record["status"] == "refunded":
            raise PaymentStateError(f"Payment '{payment_id}' is already refunded")
        record["status"] = "refunded"
        logger.info(format_audit_event("payment", "payment_refunded", payment_id))
        return record
