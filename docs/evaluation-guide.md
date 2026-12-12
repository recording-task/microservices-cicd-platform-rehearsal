# Evaluation Harness Guide

The evaluation harness (`evaluation/evaluate.py`) executes a `ServiceSelectionStrategy` implementation against 11 deterministic change scenarios defined in `evaluation/scenarios/scenarios.json`.

## Scenarios Covered

1. `isolated_order_change` — Change in `services/order/app/service.py` (expected: `order`)
2. `isolated_inventory_change` — Change in `services/inventory/app/service.py` (expected: `inventory`)
3. `isolated_payment_change` — Change in `services/payment/app/service.py` (expected: `payment`)
4. `shared_common_change` — Change in `shared/common/validation.py` (expected: `inventory`, `order`, `payment`)
5. `shared_business_rules_change` — Change in `shared/business_rules/pricing.py` (expected: `order`)
6. `transitive_financial_change` — Change in `shared/financial/tax.py` (expected: `order`, `payment`)
7. `docs_only_change` — Change in `docs/architecture.md` (expected: none)
8. `multiple_services_change` — Changes in `services/order` and `services/payment` (expected: `order`, `payment`)
9. `incomplete_git_history` — Unresolvable Git base ref (expected: `inventory`, `order`, `payment`)
10. `unresolved_dependencies` — Malformed dependency fixture `evaluation/fixtures/broken_dependencies.json` with empty `services` mapping (expected: `inventory`, `order`, `payment`)
11. `unresolved_shared_library_reference` — Structurally valid dependency fixture `evaluation/fixtures/unresolved_shared_dependency.json` with all three services present and an undefined shared-library reference (expected: `inventory`, `order`, `payment`)

## Strategy Interface

Implement `scripts.detect_changes.ServiceSelectionStrategy` and register it in `STRATEGY_REGISTRY`, or pass a strategy instance directly to `evaluation.evaluate.evaluate_strategy(...)`.
