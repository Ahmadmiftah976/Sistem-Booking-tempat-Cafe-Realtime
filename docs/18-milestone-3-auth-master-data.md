# Milestone 3 — Authentication & Master Data

## Implemented

- Registration and login issue random opaque bearer tokens. The database stores only an HMAC-SHA256 digest in `auth_sessions`; expiry uses `ACCESS_TOKEN_EXPIRE_MINUTES`; logout revokes the current session. `SECRET_TOKEN` is required and must be at least 32 characters.
- Passwords are stored as salted scrypt hashes. Existing seed PBKDF2 hashes remain verifiable for compatibility; no seeded plaintext passwords are provided.
- Registration and login use per-process IP attempt limits (20 and 10 requests per minute). Multi-worker/replica deployment needs a shared rate-limit store; this process-local limiter is intended for local/demo execution.
- Registration creates a CUSTOMER account and cannot grant roles. Creating additional organizations requires an existing OWNER. Bootstrap the first owner through trusted local command `python backend/scripts/provision_first_owner.py`, restricted to `cafeseat_dev` and development/demo mode. OWNER scope comes from `organizations.owner_id`; an old branch membership with role `OWNER` is retained as legacy data and does not itself grant organization ownership.
- OWNER manages organization, branches and staff/admin memberships. BRANCH_ADMIN manages table/menu data in assigned branches. STAFF and customers cannot mutate master data. Public catalog routes expose active organizations/branches/tables and available menus.
- Organization, branch, and table DELETE operations deactivate records; menu DELETE sets `is_available=false`. No historical row is physically deleted.
- Table capacity/status, unique branch table code, menu price and membership roles are validated. ORM unique/FK/check constraints remain database-enforced.

## API endpoints

- Authentication: `POST /api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/logout`; profile `GET/PATCH /api/v1/me`.
- Organization: `GET/POST /api/v1/organizations`, `GET/PATCH/DELETE /api/v1/organizations/{organization_id}`.
- Branch: `GET/POST /api/v1/branches`, `GET/PUT/DELETE /api/v1/branches/{branch_id}`; owner membership management at `/api/v1/branches/{branch_id}/memberships`.
- Tables: branch `GET/POST /api/v1/branches/{branch_id}/tables`; item `GET/PUT/DELETE /api/v1/tables/{table_id}` and `PATCH /api/v1/tables/{table_id}/operational-status`.
- Menus: branch `GET/POST /api/v1/branches/{branch_id}/menus`; item `GET/PUT/DELETE /api/v1/menus/{menu_id}`.

Swagger: `/docs`. Schemas use explicit response models so password hashes and organization owner IDs are not returned.

## Schema decision and migration

The original ERD had no organization-owner FK, revocable bearer session table, or table/organization deactivation flag. Revision `f3a9c120b641` adds `organizations.owner_id`, `organizations.is_active`, `cafe_tables.is_active`, and `auth_sessions`. Existing owner IDs are backfilled from the first OWNER membership on a branch ordered by branch UUID. Upgrade fails if any existing organization has no OWNER membership; it does not discard data.

Applied to development database `cafeseat_dev`. `alembic current` returned `f3a9c120b641 (head)` and `alembic check` returned “No new upgrade operations detected.”

## Run and verify

Set a local `SECRET_TOKEN` with at least 32 random characters. Do not print it or commit `.env`.

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\.venv\Scripts\python.exe -m pytest -q
```

Tests are restricted to `cafeseat_test`. The current run passed **21 tests**: the prior 14 regression tests, five security/schema contract tests, and two DB-backed API tests. API tests cover password hash/verification including legacy seed hashes, duplicate registration, login/logout/profile, owner isolation, membership role assignment, table/menu CRUD and deactivation, invalid capacity/price/status, and denied customer mutations.

## Scope not implemented

Booking, payment, dashboard, availability engine and WebSocket are outside this milestone. Account disablement, password reset and administrative owner transfer are not implemented and need design before production use. Rate-limit state is process-local, not shared across multiple workers.
