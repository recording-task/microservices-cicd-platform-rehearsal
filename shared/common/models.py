"""Shared Pydantic data models for platform services."""

from typing import Optional
from pydantic import BaseModel, Field


class Money(BaseModel):
    """Represents a monetary amount with an ISO 4217 currency code."""

    amount: float = Field(..., ge=0.0, description="Monetary value rounded to 2 decimal places")
    currency: str = Field(default="USD", min_length=3, max_length=3)


class HealthStatus(BaseModel):
    """Standardized service health response."""

    service: str
    status: str = "healthy"
    version: str = "1.0.0"
    details: Optional[str] = None


class ServiceMetadata(BaseModel):
    """Metadata describing a running microservice instance."""

    name: str
    version: str
    dependencies: list[str]
