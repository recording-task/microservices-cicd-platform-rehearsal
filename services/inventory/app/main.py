"""FastAPI entrypoint for the Inventory Service."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services.inventory.app.service import (
    InsufficientStockError,
    InventoryService,
    SkuNotFoundError,
)
from shared.common.models import HealthStatus
from shared.common.validation import ValidationError

app = FastAPI(title="Inventory Service", version="1.0.0")
inventory_service = InventoryService()


class StockAdjustmentRequest(BaseModel):
    quantity: int = Field(..., gt=0)
    name: str | None = None


@app.get("/health", response_model=HealthStatus)
def health() -> HealthStatus:
    return HealthStatus(service="inventory", status="healthy", version="1.0.0")


@app.get("/inventory")
def list_inventory() -> list[dict]:
    return inventory_service.list_inventory()


@app.get("/inventory/{sku}")
def get_stock(sku: str) -> dict:
    try:
        return inventory_service.get_stock(sku)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkuNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/inventory/{sku}/restock")
def restock(sku: str, request: StockAdjustmentRequest) -> dict:
    try:
        return inventory_service.restock(sku, request.quantity, name=request.name)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/inventory/{sku}/reserve")
def reserve_stock(sku: str, request: StockAdjustmentRequest) -> dict:
    try:
        return inventory_service.reserve_stock(sku, request.quantity)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkuNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InsufficientStockError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/inventory/{sku}/release")
def release_stock(sku: str, request: StockAdjustmentRequest) -> dict:
    try:
        return inventory_service.release_stock(sku, request.quantity)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SkuNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except InsufficientStockError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
