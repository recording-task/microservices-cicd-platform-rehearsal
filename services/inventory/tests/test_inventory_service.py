"""Tests for the Inventory Service API and domain logic."""

import json
import os
from fastapi.testclient import TestClient

from services.inventory.app.main import app

client = TestClient(app)


def _should_fail_validation(service_name: str) -> bool:
    env_target = os.environ.get("SIMULATE_VALIDATION_FAILURE", "").strip().lower()
    if env_target in {service_name, "all"}:
        return True
    config_path = os.environ.get("VALIDATION_FAILURE_CONFIG", "").strip()
    if config_path and os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return service_name in data.get("fail_services", [])
    return False


def test_inventory_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "inventory"


def test_inventory_reserve_release_and_restock() -> None:
    initial = client.get("/inventory/WIDGET-001")
    assert initial.status_code == 200
    start_available = initial.json()["available"]

    reserve = client.post("/inventory/WIDGET-001/reserve", json={"quantity": 5})
    assert reserve.status_code == 200
    assert reserve.json()["available"] == start_available - 5
    assert reserve.json()["reserved"] >= 5

    release = client.post("/inventory/WIDGET-001/release", json={"quantity": 5})
    assert release.status_code == 200
    assert release.json()["available"] == start_available

    restock = client.post(
        "/inventory/NEW-SKU-999/restock",
        json={"quantity": 25, "name": "Test Component"},
    )
    assert restock.status_code == 200
    assert restock.json()["available"] == 25


def test_inventory_insufficient_stock_and_missing_sku() -> None:
    missing = client.get("/inventory/UNKNOWN-SKU-1")
    assert missing.status_code == 404

    excessive = client.post("/inventory/GADGET-002/reserve", json={"quantity": 999999})
    assert excessive.status_code == 409


def test_controlled_validation_gate() -> None:
    """Controlled validation gate for demonstrating deployment-blocking behavior."""
    assert not _should_fail_validation("inventory"), (
        "Controlled validation failure triggered for 'inventory' service"
    )
