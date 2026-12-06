# STOCKFLOW — Inventory & Stock Control

**A role-aware inventory workspace for teams that need a clear, traceable view of stock across multiple locations.**

STOCKFLOW is a Flask web application designed around a simple idea: stock should be explainable. Instead of editing a quantity directly, users record receipts, issues, transfers and adjustments. Opening stock entered during item creation is also saved as a receipt ledger entry at the selected location. The current stock position is calculated from those movement records, while item changes and important notes appear in an audit timeline.

## What is included

- Email/password sign-in and public staff self-registration.
- Manager and staff roles. Public registration always creates a staff account; only a manager can create manager accounts or assign locations.
- Manager-managed staff-to-location assignments, including multiple locations per staff member.
- Item catalogue with SKU, category, unit, reorder level, archive and restore.
- Initial quantity can be entered while creating an item; it is recorded as an opening receipt at the selected location.
- Receipt, issue, transfer and manager-only adjustment workflows.
- Stock position calculated from movement history rather than a manually editable quantity.
- Inventory search, category/location/status/low-stock filters, sorting and pagination.
- CSV item import, receipt import and stock export.
- Dashboard summaries, category/location breakdowns and movement trends.
- Low-stock alerts with manager dismissal until stock recovers.
- Item audit timeline and movement history.
- Responsive layout with a persistent light/dark appearance preference.

## Technology

| Layer | Technology | Purpose |
|---|---|---|
| UI | HTML, Jinja, Bootstrap 5.3, Bootstrap Icons | Responsive screens and components |
| Interactivity | JavaScript, Chart.js | Theme preference and dashboard charts |
| Backend | Python 3.11+, Flask 3 | Routes, validation and application logic |
| Authentication | Flask-Login, Werkzeug password hashing | Session management and hashed passwords |
| ORM/database | Flask-SQLAlchemy, SQLite | Data model and local persistence |
| Hosted database support | PostgreSQL via psycopg | Production database option |
| Production server | Gunicorn | WSGI serving |
| Version control | Git and GitHub | Source history and collaboration |

## Run locally on Windows PowerShell

Use `python` if the Python Launcher command `py` is not installed.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
flask --app app init-db
flask --app app run --debug
```

Open **http://127.0.0.1:5000** in your browser. Keep the terminal running while using the application. Press `Ctrl+C` to stop the development server.

If PowerShell blocks virtual-environment activation, run this in the same terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Demo accounts

The `init-db` command seeds these local evaluation accounts and sample inventory data when the demo manager account does not already exist.

| Role | Email | Password |
|---|---|---|
| Manager | `manager@stockflow.demo` | `Stockflow@123` |
| Warehouse staff | `staff@stockflow.demo` | `Stockflow@123` |

Change or remove demo credentials before using a public production deployment. Do not reuse these demo passwords for real accounts.

## Create an account

1. Open `/register` or select **Create a staff account** on the sign-in screen.
2. Enter your name, email and a password of at least eight characters.
3. The new account is assigned the **staff** role automatically and is signed in after registration.
4. A manager must assign one or more warehouse locations before the staff member can record movements there.

There is intentionally no public manager-registration option. This prevents a visitor from granting themselves elevated access.

## Appearance

Use the **Dark mode / Light mode** control in the top bar or on the sign-in/register pages. The selected preference is saved in that browser using local storage and remains selected on later visits from the same browser.

## CSV formats

**Items** — header row:

```csv
sku,name,description,unit,reorder_level,category
EL-5001,USB Keyboard,Compact keyboard,pcs,10,Electronics
```

**Receipts** — header row:

```csv
sku,location_code,quantity
EL-5001,WH-01,25
```

Category names and location codes must already exist. Review the row-by-row import report for rejected rows.

## Deployment configuration

The application reads `SECRET_KEY` and `DATABASE_URL` from environment variables. For a hosted deployment:

1. Provision a managed PostgreSQL database.
2. Set `DATABASE_URL` to the provider's PostgreSQL connection string and `SECRET_KEY` to a long, random secret.
3. Install dependencies from `requirements.txt`.
4. Initialize the database with `flask --app app init-db`.
5. Start the web process with `gunicorn app:app`.
6. Configure the host's persistent environment variables and health-check path `/health`.
7. Verify login, registration, role permissions, movement workflows and database persistence on the deployed URL.

Do not publish secrets, `.env` files, production credentials or real customer data to GitHub. The included `.env.example` is a template only.

## Requirement coverage and verification

The project brief identifies ten goals. The implementation map below describes the features present in this codebase; it is not a substitute for testing every edge case on the final deployed build. See `SUBMISSION.md` for the reviewer checklist and remaining evidence.

| # | Goal area | Implementation in this project | Verification still required |
|---|---|---|---|
| 1 | Accounts and roles | Sign-in, staff self-registration, manager-created users, password hashing and manager-only routes | Test new registration, duplicate email, wrong password, staff denial on manager routes and manager access |
| 2 | Items | SKU catalogue, categories, edit, archive and restore | Test duplicate SKU, invalid category, archive/restore and item audit events |
| 3 | Stock movements | Receipt, issue, transfer and manager-only adjustment with validation | Test insufficient stock, invalid quantities, same-location transfer and unauthorized location |
| 4 | Stock ledger | Movement rows are the source for stock calculations; transfers store source and destination together | Test repeated/concurrent requests and confirm no negative balances; database-level append-only enforcement is a hardening item |
| 5 | Location assignment | Many-to-many staff/location relationship and manager assignment screen | Test one staff member with multiple locations and access to unassigned locations |
| 6 | Finding items | Search, category/location/status/low-stock filters, sorting and pagination | Test combined filters, page navigation and correct location-specific quantities |
| 7 | Bulk import/export | CSV item import, receipt import and stock-position export | Test valid and invalid rows, duplicate SKUs, malformed files and exported totals |
| 8 | Dashboard | Stock summaries, low-stock list, category/location breakdown and eight-week movement chart | Reconcile displayed totals against ledger data and test empty/new databases |
| 9 | History | Movement history and item audit events for creation, edits and notes | Verify actor, timestamp, old/new values and note visibility for all relevant actions |
| 10 | Low-stock alerts | Reorder-level alerts and manager dismissal until stock recovers | Test threshold boundary, dismissal, recovery and alert reappearance |

## Project documentation

- `docs/architecture.md` — application components and request flow.
- `docs/schema.md` — database tables, relationships and constraints.
- `docs/plan.md` — build sequence and time tracking.
- `docs/decisions.md` — technical choices and alternatives.
- `docs/ai-prompts.md` — AI prompt log; update it with prompts actually used during your work.
- `SUBMISSION.md` — submission details, goal assessment and reviewer notes.

## Current limitations to disclose

- A newly self-registered staff account has no location assignment until a manager assigns one.
- Database-level immutable-ledger enforcement and robust concurrency/locking need further hardening before production use.
- CSRF protection, rate limiting, password-reset/email verification and automated regression tests should be added before a real public launch.
- GitHub repository and live deployment links must be added after you create and verify them; they are not invented in this local project copy.

## License

Add the license required by your course or organization before public distribution.
