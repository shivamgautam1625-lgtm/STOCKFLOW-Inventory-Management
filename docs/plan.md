# Plan

## Session plan
1. Inspect the brief and map each of the ten goals to a model, route and screen.
2. Build authentication, roles, locations, categories and item catalog.
3. Implement ledger calculations, receipts/issues/transfers/adjustments and validations.
4. Add server-side filters, CSV imports/exports and audit timeline.
5. Add dashboard, alerts, demo data, deployment configuration and tests.
6. Review the user flows, complete documentation and publish incremental commits.

## Build order
Authentication and the data model come first because every later operation depends on identity, permissions and relationships. The ledger comes before dashboard totals so the dashboard can use the same source of truth.

## Estimate versus actual
This file is a planning record, not a claim that all sessions have already happened. Update estimated and actual hours after completing each session.

## Scope cuts
Stretch features are deferred until the ten required goals are verified. If time runs short, prioritize ledger correctness, authorization, imports and the audit trail over visual extras.
