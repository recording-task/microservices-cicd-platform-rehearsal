"""Core domain logic for the Order Service."""

import uuid
from datetime import datetime, timezone
from typing import Any

from shared.business_rules.order_rules import (
    determine_fulfillment_priority,
    validate_order_eligibility,
)
from shared.business_rules.pricing import calculate_order_totals
from shared.common.logging_utils import format_audit_event, get_logger
from shared.common.validation import (
    ValidationError,
    validate_currency_code,
    validate_non_empty_string,
    validate_positive_amount,
    validate_positive_int,
    validate_sku,
)

logger = get_logger("order-service")


class OrderNotFoundError(KeyError):
    """Raised when an order ID does not exist."""


class OrderStateError(ValueError):
    """Raised when an invalid state transition is requested."""


class OrderService:
    """In-memory order management service."""

    def __init__(self) -> None:
        self._orders: dict[str, dict[str, Any]] = {}

    def create_order(
        self,
        customer_id: str,
        items: list[dict[str, Any]],
        region: str = "DEFAULT",
        customer_tier: str = "standard",
        currency: str = "USD",
        express_shipping: bool = False,
    ) -> dict[str, Any]:
        """Validate, price, and persist a new customer order."""
        customer = validate_non_empty_string(customer_id, "customer_id")
        normalized_currency = validate_currency_code(currency)

        if not items:
            raise ValidationError("Order must contain at least one line item")

        validated_items: list[dict[str, Any]] = []
        pricing_pairs: list[tuple[int, float]] = []

        for item in items:
            sku = validate_sku(item.get("sku", ""))
            quantity = validate_positive_int(item.get("quantity", 0), "quantity")
            unit_price = validate_positive_amount(item.get("unit_price", 0), "unit_price")
            validated_items.append(
                {
                    "sku": sku,
                    "quantity": quantity,
                    "unit_price": unit_price,
                }
            )
            pricing_pairs.append((quantity, unit_price))

        totals = calculate_order_totals(
            pricing_pairs,
            region=region,
            customer_tier=customer_tier,
        )

        eligible, reason = validate_order_eligibility(
            item_count=len(validated_items),
            total_amount=totals["total"],
            currency=normalized_currency,
        )
        if not eligible:
            raise ValidationError(reason)

        priority = determine_fulfillment_priority(
            total_amount=totals["total"],
            currency=normalized_currency,
            express_requested=express_shipping,
        )

        order_id = f"ord-{uuid.uuid4().hex[:10]}"
        order_record = {
            "order_id": order_id,
            "customer_id": customer,
            "items": validated_items,
            "currency": normalized_currency,
            "region": region.upper(),
            "customer_tier": customer_tier.lower(),
            "priority": priority,
            "status": "created",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            **totals,
        }
        self._orders[order_id] = order_record
        logger.info(format_audit_event("order", "order_created", order_id, {"total": totals["total"]}))
        return order_record

    def get_order(self, order_id: str) -> dict[str, Any]:
        """Retrieve an order by its identifier."""
        if order_id not in self._orders:
            raise OrderNotFoundError(f"Order '{order_id}' not found")
        return self._orders[order_id]

    def list_orders(self) -> list[dict[str, Any]]:
        """List all orders."""
        return list(self._orders.values())

    def cancel_order(self, order_id: str) -> dict[str, Any]:
        """Cancel an existing order if not already cancelled."""
        order = self.get_order(order_id)
        if order["status"] == "cancelled":
            raise OrderStateError(f"Order '{order_id}' is already cancelled")
        order["status"] = "cancelled"
        logger.info(format_audit_event("order", "order_cancelled", order_id))
        return order
