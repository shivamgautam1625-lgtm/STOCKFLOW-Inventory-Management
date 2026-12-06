# Schema

## Tables
- `user`: id, name, unique email, password hash, role.
- `location`: id, unique name, unique code, active flag.
- `staff_locations`: composite user/location keys for the many-to-many assignment.
- `category`: id and unique name.
- `item`: id, unique SKU, name, description, unit, reorder level, category FK, archived flag, creation timestamp.
- `movement`: item FK, kind, positive quantity, source/location FK, optional destination FK, actor FK, reason, note, timestamp.
- `audit_event`: item/user FKs, event type, optional field/old/new values and note, timestamp.
- `alert_dismissal`: item FK, dismissal timestamp and optional cleared timestamp.

## Relationships
Category-to-item, item-to-movement, item-to-audit-event, user-to-movement and location-to-movement are one-to-many. User-to-location is many-to-many through `staff_locations`. A transfer references two locations.

## Constraints
Unique email, SKU, category name, location name/code and non-null foreign keys are database constraints. Role checks, location authorization, positive quantities, adjustment reasons and sufficient-stock rules are application validations. The transfer is represented by one row so its two sides are interpreted together.

## Denormalisation
No mutable on-hand balance is stored. Stock is derived from ledger entries. Dashboard category/location totals are calculated at request time rather than stored as cached counters.

## At 100x data
The repeated aggregate queries that calculate stock per item/location would become the first bottleneck. A next iteration would add indexed ledger aggregation queries/materialized summaries, database-level append-only protections and background CSV processing while keeping the ledger as source of truth.


## Opening stock

The item table does not store a separate quantity column. When a manager creates an item with an initial quantity greater than zero, the application creates one `Movement` row with `kind="receipt"`, the entered quantity, the selected location, the creating manager as actor, and `reason="opening_stock"`. This keeps the stock ledger as the single source of truth and prevents the opening quantity from being counted twice. An initial quantity of zero creates no movement row.
