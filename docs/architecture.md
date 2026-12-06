# Architecture

## Moving pieces
STOCKFLOW is a Flask monolith. The browser renders Bootstrap-based server templates. Visitors can sign in or register as staff; public registration cannot grant manager privileges. Flask routes authenticate users, enforce role/location permissions, validate operations, and query SQLAlchemy models. A browser-local theme preference switches the interface between light and dark appearances. SQLite is the local default; `DATABASE_URL` can point to managed PostgreSQL in deployment. Chart.js renders dashboard charts from server-computed aggregates.

## Where each piece runs
- Browser: HTML, Bootstrap, Bootstrap Icons, JavaScript and Chart.js; local storage remembers the light/dark theme choice.
- Application: Flask + Flask-Login + Flask-SQLAlchemy on the application host. Werkzeug hashes passwords; manager-only routes protect privileged actions.
- Database: SQLite locally or PostgreSQL through `DATABASE_URL`.

## Representative request: transfer stock
A staff member submits a transfer form. Flask checks the user's source and destination assignments, confirms the item is active and the source has sufficient stock, then inserts one transfer ledger row containing source and destination. The on-hand calculation subtracts it from the source and adds it to the destination. A failed validation rolls back the request.

## Deliberately not built
Barcode scanning, supplier purchasing workflows, email notifications, serial/lot tracking and multi-unit conversions are stretch features. The initial version focuses on the ten required goals.

## Representative request: self-registration
A visitor submits their name, email and password on the registration page. The application validates required fields, password length, confirmation and email uniqueness, hashes the password and creates the account with the `staff` role. The role is assigned on the server and any submitted role field is ignored. A manager must assign the new staff member to one or more locations before they can record stock movements there.
