"""Tests for the Payment Service API and domain logic."""

import json
import os
from fastapi.testclient import TestClient

from services.payment.app.main import app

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


def test_payment_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "payment"


def test_process_get_and_refund_payment() -> None:
    create_resp = client.post(
        "/payments",
        json={
            "order_id": "ord-555",
            "amount": 100.0,
            "currency": "CAD",
            "payment_method": "card",
        },
    )
    assert create_resp.status_code == 201
    payment = create_resp.json()
    payment_id = payment["payment_id"]
    assert payment["processing_fee"] == 3.2
    assert payment["net_amount"] == 96.8
    assert payment["settlement_usd"] == 74.0
    assert payment["status"] == "captured"

    get_resp = client.get(f"/payments/{payment_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["payment_id"] == payment_id

    refund_resp = client.post(f"/payments/{payment_id}/refund")
    assert refund_resp.status_code == 200
    assert refund_resp.json()["status"] == "refunded"

    second_refund = client.post(f"/payments/{payment_id}/refund")
    assert second_refund.status_code == 409


def test_reject_invalid_payment_currency() -> None:
    resp = client.post(
        "/payments",
        json={
            "order_id": "ord-556",
            "amount": 50.0,
            "currency": "ZZZ",
            "payment_method": "card",
        },
    )
    assert resp.status_code == 400


def test_controlled_validation_gate() -> None:
    """Controlled validation gate for demonstrating deployment-blocking behavior."""
    assert not _should_fail_validation("payment"), (
        "Controlled validation failure triggered for 'payment' service"
    )
