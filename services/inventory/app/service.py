"""Core domain logic for the Inventory Service."""

from typing import Any

from shared.common.logging_utils import format_audit_event, get_logger
from shared.common.validation import (
    validate_non_empty_string,
    validate_positive_int,
    validate_sku,
)

logger = get_logger("inventory-service")


class SkuNotFoundError(KeyError):
    """Raised when a requested SKU does not exist in inventory."""


class InsufficientStockError(ValueError):
    """Raised when stock is insufficient for a reservation."""


class InventoryService:
    """In-memory warehouse stock and reservation service."""

    def __init__(self) -> None:
        self._catalog: dict[str, dict[str, Any]] = {
            "WIDGET-001": {"sku": "WIDGET-001", "name": "Precision Widget", "available": 100, "reserved": 0},
            "GADGET-002": {"sku": "GADGET-002", "name": "Sensor Gadget", "available": 50, "reserved": 0},
            "CABLE-003": {"sku": "CABLE-003", "name": "Shielded Cable", "available": 250, "reserved": 0},
        }

    def list_inventory(self) -> list[dict[str, Any]]:
        """Return all SKU stock records."""
        return list(self._catalog.values())

    def get_stock(self, sku: str) -> dict[str, Any]:
        """Return stock levels for a given SKU."""
        normalized_sku = validate_sku(sku)
        if normalized_sku not in self._catalog:
            raise SkuNotFoundError(f"SKU '{normalized_sku}' not found")
        return self._catalog[normalized_sku]

    def restock(self, sku: str, quantity: int, name: str | None = None) -> dict[str, Any]:
        """Add stock for an existing or new SKU."""
        normalized_sku = validate_sku(sku)
        qty = validate_positive_int(quantity, "quantity")
        if normalized_sku not in self._catalog:
            item_name = validate_non_empty_string(name or normalized_sku, "name")
            self._catalog[normalized_sku] = {
                "sku": normalized_sku,
                "name": item_name,
                "available": qty,
                "reserved": 0,
            }
        else:
            self._catalog[normalized_sku]["available"] += qty

        logger.info(format_audit_event("inventory", "restocked", normalized_sku, {"quantity": qty}))
        return self._catalog[normalized_sku]

    def reserve_stock(self, sku: str, quantity: int) -> dict[str, Any]:
        """Reserve available stock for an order."""
        record = self.get_stock(sku)
        qty = validate_positive_int(quantity, "quantity")
        if record["available"] < qty:
            raise InsufficientStockError(
                f"Insufficient stock for '{record['sku']}': available={record['available']}, requested={qty}"
            )
        record["available"] -= qty
        record["reserved"] += qty
        logger.info(format_audit_event("inventory", "reserved", record["sku"], {"quantity": qty}))
        return record

    def release_stock(self, sku: str, quantity: int) -> dict[str, Any]:
        """Release previously reserved stock back to available inventory."""
        record = self.get_stock(sku)
        qty = validate_positive_int(quantity, "quantity")
        if record["reserved"] < qty:
            raise InsufficientStockError(
                f"Cannot release {qty} units of '{record['sku']}': reserved={record['reserved']}"
            )
        record["reserved"] -= qty
        record["available"] += qty
        logger.info(format_audit_event("inventory", "released", record["sku"], {"quantity": qty}))
        return record
