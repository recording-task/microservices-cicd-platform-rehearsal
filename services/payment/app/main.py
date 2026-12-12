"""FastAPI entrypoint for the Payment Service."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services.payment.app.service import (
    PaymentNotFoundError,
    PaymentService,
    PaymentStateError,
)
from shared.common.models import HealthStatus
from shared.common.validation import ValidationError

app = FastAPI(title="Payment Service", version="1.0.0")
payment_service = PaymentService()


class CreatePaymentRequest(BaseModel):
    order_id: str
    amount: float = Field(..., gt=0)
    currency: str = "USD"
    payment_method: str = "card"


@app.get("/health", response_model=HealthStatus)
def health() -> HealthStatus:
    return HealthStatus(service="payment", status="healthy", version="1.0.0")


@app.post("/payments", status_code=201)
def create_payment(request: CreatePaymentRequest) -> dict:
    try:
        return payment_service.process_payment(
            order_id=request.order_id,
            amount=request.amount,
            currency=request.currency,
            payment_method=request.payment_method,
        )
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/payments")
def list_payments() -> list[dict]:
    return payment_service.list_payments()


@app.get("/payments/{payment_id}")
def get_payment(payment_id: str) -> dict:
    try:
        return payment_service.get_payment(payment_id)
    except PaymentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/payments/{payment_id}/refund")
def refund_payment(payment_id: str) -> dict:
    try:
        return payment_service.refund_payment(payment_id)
    except PaymentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PaymentStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
