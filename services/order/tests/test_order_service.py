"""Tests for the Order Service API and domain logic."""

import json
import os
from fastapi.testclient import TestClient

from services.order.app.main import app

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


def test_order_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "order"
    assert payload["status"] == "healthy"


def test_create_get_and_cancel_order() -> None:
    create_resp = client.post(
        "/orders",
        json={
            "customer_id": "cust-101",
            "items": [{"sku": "WIDGET-001", "quantity": 2, "unit_price": 50.0}],
            "region": "CA-ON",
            "customer_tier": "gold",
            "currency": "USD",
            "express_shipping": False,
        },
    )
    assert create_resp.status_code == 201
    order = create_resp.json()
    order_id = order["order_id"]
    assert order["subtotal"] == 100.0
    assert order["discount"] == 10.0
    assert order["tax"] == 11.7
    assert order["total"] == 101.7
    assert order["status"] == "created"

    get_resp = client.get(f"/orders/{order_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["order_id"] == order_id

    cancel_resp = client.post(f"/orders/{order_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    second_cancel = client.post(f"/orders/{order_id}/cancel")
    assert second_cancel.status_code == 409


def test_reject_invalid_order() -> None:
    resp = client.post(
        "/orders",
        json={
            "customer_id": "cust-102",
            "items": [{"sku": "WIDGET-001", "quantity": 1, "unit_price": 1.0}],
            "region": "US-OR",
            "currency": "USD",
        },
    )
    assert resp.status_code == 400


def test_controlled_validation_gate() -> None:
    """Controlled validation gate for demonstrating deployment-blocking behavior."""
    assert not _should_fail_validation("order"), (
        "Controlled validation failure triggered for 'order' service"
    )
