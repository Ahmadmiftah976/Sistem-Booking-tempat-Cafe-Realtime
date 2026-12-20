# Milestone 6 Phase 3B — Authentication & Customer Booking

## Status

Frontend Phase 3B behavior tests pass. The local FastAPI runtime and development database were reachable through the browser-hosted frontend BFF and were exercised on 2026-12-20. One development booking was paid with the simulated payment flow and confirmed by the backend. This verifies the tested path only; it is not production verification.

## Implemented

- Auth BFF endpoints: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, and `GET /api/auth/me`. Backend tokens remain in an HttpOnly, SameSite=Lax cookie; the browser receives sanitized user/session data.
- Auth pages `/login`, `/register`, and `/account`; the account page loads customer booking history through the BFF.
- Customer BFF allowlists availability, menus, history, booking creation/detail, payment status/session, and simulation routes.
- Branch booking uses the branch IANA timezone, backend availability, backend menu IDs and prices, and the capacity-based minimum quantity rule.
- Payment UI uses the backend `deadline_at` and only treats a booking as successful after a backend `CONFIRMED` status.

## Runtime verification

Runtime was reached in Chrome at `http://127.0.0.1:3000` and FastAPI at `http://127.0.0.1:8000`. `GET /health/ready` returned 200 with database ready; `/openapi.json` loaded and exposed the contracts below. Requests were exercised through the frontend BFF where authenticated.

| Operation | Runtime result |
|---|---|
| `GET /health/ready`, OpenAPI | 200; database ready; OpenAPI available |
| `POST /api/v1/auth/register` via `POST /api/auth/register` | 201; development customer created |
| `POST /api/v1/auth/login` via `POST /api/auth/login` | 200 with the newly created development account |
| `GET /api/v1/me` via `GET /api/auth/me` | 200 while logged in; no session token returned to browser |
| `GET /api/v1/organizations`, `/branches`, `/branches/{id}`, `/branches/{id}/menus` | Previously verified anonymous 200; live branch/menu content was rendered in frontend |
| `GET /api/v1/branches/{id}/availability` via customer BFF | 200; three active tables returned for Losari on 2026-12-22 18:00–20:00 Asia/Makassar, guest count 2 |
| `POST /api/v1/bookings` via `POST /api/customer?booking=1` | 201; `PENDING_PAYMENT`, minimum 1, quantity 1, server total `24000.00` |
| `GET /api/v1/payments/{id}` | 200; `PENDING`, amount `24000.00`, server deadline returned |
| `POST /api/v1/payments/{id}/simulate` with `SUCCESS` | 200; payment `SUCCESS`, booking `CONFIRMED` |
| `GET /api/v1/bookings/{id}` | 200; booking `CONFIRMED` |
| `GET /api/v1/me/bookings` | 200; included the booking under its owning customer (one history entry) |
| Logout, then `GET /api/auth/me` and customer history | Logout 200; both protected reads returned 401 after session revoke |

Verified booking identifiers: booking `15d75821-9ea1-4062-9b33-7390bd5d5c30`, code `CS-20261220-4C0A967151C3`; payment `413d2d6d-5e3f-446c-b095-cc423ca466d0`. The transaction used existing development branch Losari, table T-01, and Americano. No manual database edits or migrations were used. Passwords, tokens, and secrets are intentionally omitted.

The runtime transaction verified backend pricing and the pending-to-confirmed path. It did not independently prove table-lock behavior while payment is pending, simulate expiry, exercise payment failure, or test cross-user access with a second logged-in customer. Session expiry was not tested. No destructive operations were run.

## Frontend tests with mocks

`npm.cmd run test` passed 45 tests across 11 files. Coverage includes auth form errors and return paths, booking draft recovery and duplicate submission, timezone conversion, payment deadline polling and simulation, booking status/error responses, history, and customer journey behavior. These tests use mocked BFF responses; they are separate from the runtime transaction above.

## Final quality gate

Latest run on the current working tree:

- `npm.cmd run typecheck` — passed.
- `npm.cmd run lint` — passed.
- `npm.cmd run test` — 45 passed, 11 files passed.
- `npm.cmd run contrast` — 23 pairs passed.
- `npm.cmd run build` — passed.
- `git diff --check` — passed after documentation update.

## Known limitations

- Only one successful payment simulation was exercised at runtime; payment failure and expiry remain verified through tests with mocks only.
- Session expiration and cross-user isolation were not exercised live.
- Runtime evidence is from a development database and does not establish production data or behavior.
