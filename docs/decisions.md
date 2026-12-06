# Decisions

> Replace or amend these entries as you make and verify the corresponding implementation decisions. Do not claim a reversal that did not happen.

## Decision 1
- **Chose:** Flask monolith with server-rendered templates.
- **Rejected:** Separate React frontend and REST API for this time-boxed project.
- **Why:** One deployable service reduces setup and integration overhead while still supporting a polished responsive UI.

## Decision 2
- **Chose:** Append-only movement rows as the stock source of truth.
- **Rejected:** A manually editable quantity field on each item.
- **Why:** Ledger entries preserve the history and make stock explainable.

## Decision 3
- **Chose:** One transfer record with source and destination.
- **Rejected:** Two independently submitted movement records.
- **Why:** One row represents one indivisible business action and avoids half-transfers.

## Decision 4
- **Chose:** Many-to-many staff/location assignment.
- **Rejected:** A single location field on each staff account.
- **Why:** The brief explicitly allows staff to work at multiple locations and locations to have multiple staff.

## Decision 5
- **Chose:** CSV row-by-row processing and reporting.
- **Rejected:** Rejecting the whole file after one invalid row.
- **Why:** Valid rows should still be imported when another row fails.

## Decision 6
- **Chose:** SQLite for local setup and PostgreSQL-compatible `DATABASE_URL` for hosting.
- **Rejected:** A database that only works on one machine.
- **Why:** It makes onboarding simple while allowing a managed production database.
- **Later reversed:** Not yet. Record a real reversal here if implementation evidence changes this choice.
