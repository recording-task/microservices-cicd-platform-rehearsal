# Microservices & Shared Library Architecture

## Services

- **Order Service (`services/order`)**: FastAPI service managing order creation, pricing, discounts, tax calculation, fulfillment priority, and cancellation.
  - Direct dependencies: `shared/common`, `shared/business_rules`
  - Transitive dependencies: `shared/financial` (via `shared/business_rules`)
- **Inventory Service (`services/inventory`)**: FastAPI service managing SKU stock catalog, restocking, stock reservations, and releases.
  - Direct dependencies: `shared/common`
- **Payment Service (`services/payment`)**: FastAPI service managing payment capture, processing fees, multi-currency USD settlement, and refunds.
  - Direct dependencies: `shared/common`, `shared/financial`

## Shared Libraries

- **`shared/common`**: Input validation, Pydantic models (`Money`, `HealthStatus`), and structured JSON audit logging.
- **`shared/financial`**: Currency rounding, currency conversion, regional sales tax, and payment processing fee calculations.
- **`shared/business_rules`**: Tier-based discounts, order total calculation, eligibility checks, and fulfillment priority rules. Depends on `shared/financial`.

## Machine-Readable Dependency Definition

All service and shared-library relationships are declared in `config/dependencies.json`.
