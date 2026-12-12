"""FastAPI entrypoint for the Order Service."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services.order.app.service import OrderNotFoundError, OrderService, OrderStateError
from shared.common.models import HealthStatus
from shared.common.validation import ValidationError

app = FastAPI(title="Order Service", version="1.0.0")
order_service = OrderService()


class OrderItemRequest(BaseModel):
    sku: str
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)


class CreateOrderRequest(BaseModel):
    customer_id: str
    items: list[OrderItemRequest]
    region: str = "DEFAULT"
    customer_tier: str = "standard"
    currency: str = "USD"
    express_shipping: bool = False


@app.get("/health", response_model=HealthStatus)
def health() -> HealthStatus:
    return HealthStatus(service="order", status="healthy", version="1.0.0")


@app.post("/orders", status_code=201)
def create_order(request: CreateOrderRequest) -> dict:
    try:
        items_payload = [
            {
                "sku": item.sku,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
            }
            for item in request.items
        ]
        return order_service.create_order(
            customer_id=request.customer_id,
            items=items_payload,
            region=request.region,
            customer_tier=request.customer_tier,
            currency=request.currency,
            express_shipping=request.express_shipping,
        )
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/orders")
def list_orders() -> list[dict]:
    return order_service.list_orders()


@app.get("/orders/{order_id}")
def get_order(order_id: str) -> dict:
    try:
        return order_service.get_order(order_id)
    except OrderNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/orders/{order_id}/cancel")
def cancel_order(order_id: str) -> dict:
    try:
        return order_service.cancel_order(order_id)
    except OrderNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except OrderStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
