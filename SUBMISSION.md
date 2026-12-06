# STOCKFLOW — Project Submission

## 1. Submission links

- **Public GitHub repository:** Pending — add the public repository URL after pushing this project.
- **Live deployed application:** Pending — add the URL after deploying and testing the hosted application.
- **Submission form:** Complete the course-provided form and paste the verified links above.

The links are intentionally marked pending because a repository and hosted deployment cannot be truthfully listed until they have been created and verified.

## 2. Project overview

STOCKFLOW is a responsive, role-aware inventory and stock-control application for a business operating across multiple storage or retail locations. It provides a shared item catalogue, movement-based stock tracking, location permissions, low-stock alerts, CSV workflows and an audit history.

The main design choice is to calculate on-hand stock from movement records instead of allowing users to overwrite a quantity field. A transfer is represented as one movement with a source and destination location so the two sides of the operation remain connected.

## 3. Demo login credentials

| User role | Email | Password |
|---|---|---|
| Inventory manager | `manager@stockflow.demo` | `Stockflow@123` |
| Warehouse staff | `staff@stockflow.demo` | `Stockflow@123` |

These are local demo credentials created by the database initialization command. Replace them before public production use. Public self-registration creates staff accounts only; a manager must assign their locations.

## 4. Technology stack used

| Layer | Technology | Use in the project |
|---|---|---|
| Frontend | HTML, Jinja templates, Bootstrap 5.3, Bootstrap Icons | Responsive pages and navigation |
| Client-side | JavaScript, Chart.js, browser local storage | Charts and persistent light/dark theme preference |
| Backend | Python 3.11+, Flask 3 | Application routes and business rules |
| Authentication | Flask-Login, Werkzeug security | User sessions and password hashing |
| Database access | Flask-SQLAlchemy | ORM and data relationships |
| Local database | SQLite | Local development and demo data |
| Hosted database option | PostgreSQL, psycopg | Deployment database support |
| Production server | Gunicorn | WSGI server |
| Version control | Git, GitHub | Source control and submission repository |
| Hosting | Not deployed yet | Select a host, configure PostgreSQL and add the verified URL |

## 5. Assessment against the ten project goals

Statuses below describe the implementation present in the project files. They must be changed to **Verified** only after the listed tests have been run on the final deployed version.

| # | Goal | Implementation delivered | Current assessment / evidence to capture |
|---|---|---|---|
| 1 | Accounts and roles | Sign-in, staff self-registration, hashed passwords, manager/staff roles and manager-only operations | **Implemented; testing required.** Capture successful registration/login and staff-versus-manager permission tests. |
| 2 | Item management | Item catalogue, unique SKU, categories, edit, archive and restore | **Implemented; testing required.** Capture create/edit/archive/restore and duplicate-SKU validation. |
| 3 | Stock movements | Initial quantity on item creation, receipts, issues, transfers and manager-only adjustments | **Implemented; testing required.** Verify opening stock creates one receipt ledger entry, then capture each movement type and insufficient-stock rejection. |
| 4 | Stock ledger | Stock derived from movement rows; transfer stored with source and destination in one row | **Partially hardened.** Test balances and concurrent operations; database-enforced append-only protection remains a production hardening task. |
| 5 | Location management | Multiple locations and many-to-many staff/location assignment | **Implemented; testing required.** Capture assignment and verify staff cannot operate on an unassigned location. |
| 6 | Item discovery | Search, category/location/status/low-stock filters, sorting and pagination | **Implemented; testing required.** Capture combined filters and pagination. |
| 7 | Bulk data | CSV item import, stock receipt import and stock export | **Implemented; testing required.** Capture successful and rejected rows and verify exported quantities. |
| 8 | Dashboard | Summary metrics, category/location totals, movement chart and low-stock view | **Implemented; reconciliation required.** Compare dashboard values with inventory and movement records. |
| 9 | History and audit | Movement history and item audit events for creation, edits and notes | **Implemented; coverage testing required.** Capture actor, date/time and relevant event details. |
| 10 | Low-stock alerts | Reorder threshold alerts and manager dismissal until stock recovers | **Implemented; lifecycle testing required.** Capture alert, dismissal, stock recovery and alert clearing/reappearance. |

## 6. Additional usability features

- Staff can create their own account without receiving manager privileges.
- New staff accounts are prompted to contact a manager for warehouse location assignment.
- Light and dark modes are available on authenticated and public authentication screens.
- The selected theme is remembered in the current browser.
- Responsive Bootstrap layout supports desktop and smaller screens.

## 7. Local setup and run instructions

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app init-db
flask --app app run --debug
```

Open `http://127.0.0.1:5000`. Full setup, CSV formats and deployment configuration are in `README.md`.

## 8. Documentation included

- `docs/architecture.md` — system architecture and component communication.
- `docs/schema.md` — database design and relationships.
- `docs/plan.md` — work plan and sequencing.
- `docs/decisions.md` — technical decisions and alternatives considered.
- `docs/ai-prompts.md` — AI prompt record. Keep this accurate to the prompts actually used.

## 9. Time spent

**Actual time:** To be entered by the project author after recording the time spent on implementation, testing, documentation and deployment. Do not estimate retrospectively as an exact measured figure.

**Project brief estimate:** Approximately 12 hours across one week.

## 10. Closing questions

**What would I improve with another 12 hours?**

I would add automated unit and integration tests, database-enforced append-only protections for the stock ledger, stronger transaction locking for simultaneous stock operations, CSRF protection, rate limiting, password reset and email verification. I would also add deployment monitoring and test the application with a larger sample dataset.

**What part of the codebase needs the most improvement?**

The stock calculation and movement workflow need the most additional hardening. The current application validates stock before writing a movement, but simultaneous requests can still require stronger database transaction and locking guarantees. The ledger should remain the source of truth while those protections are added.

**What is the current deployment status?**

The application has been started and opened locally by the project author. A public GitHub URL and live deployment URL have not yet been supplied, so those submission fields remain pending.
