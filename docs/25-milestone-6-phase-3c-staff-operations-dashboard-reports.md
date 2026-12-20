# Milestone 6 Phase 3C — Staff Operations, Dashboard & Reports

## Delivery status

Phase 3C runtime follow-up (2026-12-20): the restarted frontend and API are reachable in the browser. OpenAPI exposes the dated owner report parameter; anonymous requests to protected reports and ticket issuance return 401. The frontend root renders and the browser reports `[HMR] connected` and a successful Fast Refresh. Authenticated owner/staff workflows, Redis subscriber count, outbox delivery, and operational/public event isolation remain pending because this browser session has no acceptance login and the running service logs are not exposed to the verification session. The screenshot capture tool stalled, so visual screenshot evidence was not persisted.

## Role and authorization model

| Role | Frontend scope | Backend enforcement |
|---|---|---|
| CUSTOMER | Redirected from staff/admin/owner pages. | Staff routes reject customer membership; owner reports validate `organizations.owner_id`. |
| STAFF | Authorized branch monitoring and booking lookup; check-in, checkout, cleaning completion. | `require_branch` requires branch membership with STAFF or BRANCH_ADMIN for transitions and STAFF/BRANCH_ADMIN for branch booking lookup. |
| BRANCH_ADMIN | Staff functions plus table/menu management and branch report. | Master-data CRUD and report routes require BRANCH_ADMIN membership for that branch. |
| OWNER | Operates owned branches and views reports for owned organizations. | Branch helper checks organization `owner_id`; organization reports use that owner id and active branches only. |

`GET /api/v1/me/permissions` returns only the current user's staff/admin memberships, owned branch IDs, and active organization IDs. Frontend route checks control navigation; every data-changing and report endpoint independently enforces backend authorization.

## Staff workflows

- `/staff/monitoring` loads all active branch tables and paginated branch bookings. For the selected date/time window, a table is Available when active and operational with no overlapping CONFIRMED or CHECKED_IN booking; CONFIRMED overlap is Reserved; CHECKED_IN is Occupied; CLEANING and MAINTENANCE map to Cleaning and Unavailable. Guest count above table capacity is shown as Unavailable for that filter. PENDING_PAYMENT does not reserve a table.
- `/staff/bookings` loads all branch booking pages and searches booking code client-side, so search is not limited to the backend's default 200-row page. It displays the booking code, table, schedule, guest count, menu quantities, booking status, and payment status. Customer name is omitted because `BookingOut` has no customer-name field; the UI does not make a separate unscoped customer lookup.
- Check-in allows an action only for CONFIRMED rows and relies on the backend's locked state transition. Checkout allows only CHECKED_IN and changes the table to CLEANING in the same transaction. Cleaning completion only changes CLEANING to ACTIVE; MAINTENANCE and inactive tables are rejected.
- `/admin/tables` and `/admin/menus` call the existing CRUD APIs. Table status/active mutations and menu catalog changes write a transactional realtime outbox event. Menu management uses an admin-only list that includes unavailable menu items; the public menu list remains availability-filtered.

## Dashboard and metric definitions

- `/admin/dashboard` displays branch booking counts grouped by current status, payment attempt counts grouped by status, and a table-state snapshot.
- `/owner/dashboard` aggregates only active branches of the requested owned organization and shows per-branch counts for comparison.
- A report may use `local_date`. Backend converts day boundaries using each branch's IANA timezone; organization aggregation calculates boundaries separately for each branch. ISO `start_at`/`end_at` filters are also accepted and must include a timezone.
- Booking counts include bookings whose `start_at` is in the selected period, grouped by their current backend status. Payment counts include attempts for those bookings, grouped by current payment status. Payment is simulated and is not reported as real revenue.
- Table snapshot is current when the report is generated: inactive/MAINTENANCE => unavailable; CLEANING => cleaning; CHECKED_IN => occupied; currently overlapping CONFIRMED => reserved; otherwise available. No occupancy-rate percentage is invented.

## API changes

| Method | Path | Access / behavior |
|---|---|---|
| GET | `/api/v1/me/permissions` | Authenticated caller's branch roles and ownership scopes. |
| GET | `/api/v1/branches/{branch_id}/bookings?limit=&offset=` | Existing branch-scoped lookup, now paginated (limit max 200). |
| POST | `/api/v1/bookings/{booking_id}/check-in` | Staff/admin of booking branch or organization owner; CONFIRMED → CHECKED_IN. |
| POST | `/api/v1/bookings/{booking_id}/check-out` | Staff/admin of booking branch or organization owner; CHECKED_IN → COMPLETED and table → CLEANING atomically. |
| POST | `/api/v1/tables/{table_id}/cleaning-complete` | Branch staff/admin or owner; CLEANING → ACTIVE only. |
| GET | `/api/v1/branches/{branch_id}/menus/manage` | Branch admin/owner; includes available and unavailable items. |
| GET | `/api/v1/reports/branches/{branch_id}` | Branch admin or organization owner. |
| GET | `/api/v1/reports/organizations/{organization_id}` | Validated organization owner only. |
| POST | `/api/v1/realtime/ticket` | Authorized staff/admin/owner; returns a 60-second branch-scoped, one-use ticket. |
| POST | `/api/v1/realtime/ticket/consume` | Internal WebSocket server only; requires `X-Realtime-Consumer-Secret`. |

No endpoint is duplicated for existing CRUD. OpenAPI is generated from these route/schema changes. No database columns or tables were added, so no migration is required.

## Realtime and security

Check-in, checkout, cleaning completion, table mutations, and menu changes persist outbox rows in the same transaction as their database changes. Supported event `MENU_CATALOG_CHANGED` was added to the existing version-1 envelope. REST remains authoritative.

The browser obtains the ticket from the Next.js BFF; it does not receive the HttpOnly Phase 3B bearer session. FastAPI stores the ticket in process memory, binds it to the authenticated user and branch, expires it after 60 seconds, and consumes it once. Socket.IO exchanges the ticket server-to-server using `REALTIME_TICKET_CONSUMER_SECRET` (backend) and `WS_TICKET_CONSUMER_SECRET` (WebSocket server). It then holds the backend session only in server memory, performs current branch authorization, restricts the socket to the ticket branch, and revalidates the session/membership through existing APIs. The ticket consumer secret must be set to the same private value in the two ignored local environment files. No secret value is recorded here.

The in-memory ticket store requires a single FastAPI process. A shared atomic store is required before running multiple API workers. Socket.IO presence also remains process-local as documented in Milestone 5.

## Testing and quality gate

Latest completed checks against the source tree:

- Backend: `python -m pytest backend/tests -q --tb=short` — **51 passed**, using `cafeseat_test` only. This includes check-in/checkout/cleaning transitions, duplicate/invalid state rejection, branch and owner report authorization, inactive-menu management, outbox rows, and ticket expiry/one-use/branch scope.
- Frontend: `npm.cmd run typecheck` passed; `npm.cmd run lint` passed; `npm.cmd run test -- --maxWorkers=1 --testTimeout=20000` **51 passed across 13 files**; `npm.cmd run contrast` **23 pairs passed**; `npm.cmd run build` passed. The serial run was used after parallel worker contention caused timeouts earlier.
- WebSocket: `npm.cmd test` ??? **7 passed, 1 opt-in Redis E2E skipped**. Tests cover ticket consumption, branch scope, public versus staff event isolation, room presence, heartbeat, reconnect and revoked sessions.
- `git diff --check` — passed after the documentation update.

## Runtime verification (dedicated development acceptance data)

The seeded role accounts use unknown random passwords by design, so they could not be used to sign in. An acceptance owner was created through `backend/scripts/provision_first_owner.py`; branches and staff/admin/customer accounts were then created through the supported API registration, branch creation, and membership routes. Test rows are confined to this new organization and its two branches. No existing customer transaction was changed or deleted.

Organization `fee9152d-4c89-421e-bd7f-f4c34d1d99fc`; test branches `ea963426-82c7-4ecf-ad50-f92cfbf3b03e` (A) and `b453f331-6f03-4cd1-8825-9be064a05a7c` (B); table `bd67ee8d-982d-42f0-8e61-45d8b5df51d5`. Passwords, bearer tokens, and ticket values are omitted.

| Workflow or role | Actual result |
|---|---|
| Owner `GET /api/v1/me/permissions` | `200`; returned only the new owner's two test branches and test organization. |
| STAFF A branch A bookings / branch B bookings | `200` / `403`. STAFF B successfully joined only branch B. |
| BRANCH_ADMIN A branch A report and menu management | `200` / `200`; branch B booking lookup returned `403`. STAFF A menu management and branch report returned `403`. |
| CUSTOMER branch booking lookup | `403`; navigating to `/staff/monitoring` redirected to `/account`. |
| Owner own organization report without date / foreign organization report | `200` with two owned branches / `403`. Direct owner report with `local_date` returned `500` from the serving backend (date schema mismatch). |
| Booking lookup | Staff branch list returned `200` and included the newly confirmed booking code; booking detail returned `200`. The API is complete and paginated. |
| Check-in | Confirmed booking -> `CHECKED_IN` (`200`); duplicate check-in -> `409`. |
| Checkout | `CHECKED_IN` -> `COMPLETED` (`200`); table became `CLEANING`. |
| Cleaning completion | `CLEANING` -> `ACTIVE` (`200`); table GET confirmed `ACTIVE`. |
| Branch report after three test transactions | `200`; `COMPLETED: 3`, simulated `SUCCESS: 3`, snapshot `available: 1`, all other table counts zero. |
| Owner organization report without date | `200`; aggregated the two test branches and three completed test bookings. |
| Next.js BFF | Staff booking/table reads and Admin menu/report reads returned `200`; unauthorized staff menu/report reads returned `403`. BFF check-in, checkout, and cleaning calls completed the third dedicated booking. |

Test booking identifiers: `05d86eb6-abf6-430a-897d-42471cc8c307` (`CS-20261220-F71651463558`), `fd624aa2-a9dd-4bc2-a9e3-fc3bd5294533`, and `06d0b51c-7f08-4135-92ca-bcef521277ed` (`CS-20261220-5BEA286ECA9A`). All three ended `COMPLETED` with successful simulated payments; the test table ended `ACTIVE`.

The owner report failure was traced to `ReportPeriodOut.local_date` being typed as `str` while the service returns a Python `date`. Source now declares `date | None`; a regression assertion for `local_date=2026-12-20` passes in the backend test suite. The active FastAPI process still returned `500` after the source edit, so it has not loaded the fix yet. The BFF source also previously dropped `local_date`; it now forwards the approved report query fields through a tested path builder. The browser session did not load this source edit because its Next.js HMR handshake repeatedly failed, and the date filter did not reach the serving backend during that session. A frontend and backend reload is required before runtime acceptance for dated reports.

## WebSocket runtime

- Two real Socket.IO clients authenticated as STAFF joined their own branches with `access_scope: STAFF`; presence updates and server heartbeats were observed, and a disconnect/reconnect followed by room rejoin succeeded.
- STAFF A joined branch B with `PUBLIC` scope. Before the source fix, this scope shared the staff room; although the probe observed no branch A event at branch B, the room design allowed private events emitted in branch B to reach a public client. Source now routes PUBLIC clients to `branch:<branch_id>:public`, forwards only availability/catalog events, and keeps check-in/checkout events in `branch:<branch_id>`. WebSocket regression test verifies the split. The live Node process still runs the prior source and needs reload.
- The probe observed no `BOOKING_CONFIRMED`, `CUSTOMER_CHECKED_IN`, `CUSTOMER_CHECKED_OUT`, or `TABLE_STATUS_CHANGED` message after committed test operations. The corresponding outbox rows were marked published, but a read-only Redis check found `NUMSUB=0` and no active channel subscribers. The serving Node process was therefore not subscribed to the backend publisher's configured channel at verification time.
- The Phase 3C BFF ticket request returned `503` with `Realtime ticket consumer is not configured`. This confirms the serving backend has no valid ticket-consumer secret loaded. No secret value was read or recorded. The successful Socket.IO probe used the supported server-side legacy bearer revalidation path; it does not verify the intended BFF ticket path.

The exact environment inherited by the running Node process was unavailable. At the earlier runtime check, `websocket-server/.env` was absent and Redis `NUMSUB=0`; the file has since been created with matching local Redis and ticket settings. Source defaults still disable Redis subscription if `REDIS_URL` is absent. The running WebSocket process has not been restarted, so active subscription remains pending.

## Visual review

Browser review covered the Owner dashboard at 1440 x 900, Admin table management at 1024 x 768, and Admin table management at 390 x 844. The layouts use the existing CafeSeat typography, warm surfaces, green actions, and responsive form layout. The long test branch name initially caused mobile horizontal overflow; CSS now constrains the branch selector, and at the 390 CSS-pixel viewport `scrollWidth` equals `390`. At 1024 pixels, `scrollWidth` equals `1024`. Keyboard Tab reached the CafeSeat link with a visible 2.4 px green focus outline.

The current browser session repeatedly reported a failed Next.js HMR WebSocket handshake. Server-rendered admin/owner pages loaded, but client pages remained at `REST snapshot pending` / `Socket.IO Connecting`, and client click handlers did not hydrate in this browser session. API and BFF operations were therefore verified separately from the rendered UI. Browser screenshots were captured for visual inspection, but the DevTools screenshot tool refused saving them under the workspace path; no screenshot files were persisted in the repository.

## Source fixes from runtime review

- Backend response schema now uses a date type for organization report `local_date`; a backend regression test covers the dated response.
- Staff BFF now forwards `local_date` to branch and organization report endpoints; four path-builder tests cover dated reports, pagination, and invalid identifiers.
- Staff workspace CSS constrains long branch selectors on mobile to prevent horizontal overflow.
- No database migration or backend contract change was required beyond correcting the response schema type.


## Runtime repair and service reload preparation

The three source fixes are present and regression-tested: `ReportPeriodOut.local_date` uses `date | None` (backend operations tests: 4 passed); the staff BFF path builder forwards `local_date` (BFF path/origin tests: 6 passed); and Node separates `PUBLIC` from operational rooms, with availability/catalog-only delivery to public scope (WebSocket suite: 7 passed, 1 opt-in Redis E2E skipped).

Configuration names verified from source: backend `REALTIME_TICKET_CONSUMER_SECRET`; Node `WS_TICKET_CONSUMER_SECRET`; both `REDIS_URL` and `REDIS_EVENTS_CHANNEL`; frontend server-side `CAFESEAT_API_BASE_URL` and `CAFESEAT_WEBSOCKET_URL`; Node `BACKEND_API_URL`, `WS_CORS_ORIGINS`, and `PORT`. The backend and Node subscriber use channel `cafeseat:realtime:events`. The ignored root `.env` and `websocket-server/.env` now share the same Redis endpoint, channel, and generated ticket-consumer secret. `frontend/.env.local` points the local API and Socket.IO destinations at the development services; the browser origin is `http://localhost:3000`. No secret value is stored in source or documentation.

Git ignore was checked for `.env`, `websocket-server/.env`, and `frontend/.env.local`; all are ignored. Redis PING returned true, and a secret-safe comparison confirmed backend/Node Redis URL and channel match and the ticket-consumer settings match. A short-lived Node subscriber created from the local config subscribed successfully to the event channel and then closed. The running Node process was not restarted; its last runtime check had zero subscribers. It must be restarted and report `redis_subscribed` before the publisher is allowed to send acceptance events. The running FastAPI process and Next.js process also need reload to consume the corrected report schema, shared secret, BFF query forwarding, localhost origin and HMR allowlist. No service was restarted by this task.

Next.js development config explicitly allows only the `localhost` hostname. The WebSocket CORS origin is restricted to `http://localhost:3000` in source defaults, example config, and ignored local config. Use `http://localhost:3000` consistently in the browser; earlier HMR failures occurred while browsing through `127.0.0.1:3000` against a different development origin.

After manually stopping the old FastAPI, Node, and Next.js processes (Ctrl+C in their own terminals), start in this order:

1. From the repository root: `.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload`.
2. From `websocket-server/`: `npm.cmd start`; confirm a `redis_subscribed` log entry and a nonzero subscriber count before proceeding.
3. From the repository root: run `.\.venv\Scripts\python.exe backend/scripts/publish_realtime_outbox.py` only if no outbox publisher is already running. Do not launch a second publisher.
4. From `frontend/`: `npm.cmd run dev -- --hostname localhost`, then browse only `http://localhost:3000`.

Keep PostgreSQL and Memurai running. After reload, verify the dated owner report, BFF ticket issuance, Redis subscriber count, public/private event split, presence/heartbeat, reconnect REST resync, and browser hydration. Do not replay or delete the acceptance transactions documented above.

## Known limitations

- Runtime acceptance still needs FastAPI reloaded with the report date schema fix, the staff BFF reloaded with local_date forwarding, a matching ticket consumer secret loaded by both services, and the WebSocket Redis subscriber connected to the outbox channel. The Node service also needs the public/operations room split reloaded.
- Visual review was performed at the requested viewport sizes, but interactive hydration and persisted screenshot evidence remain unavailable in the current browser session.
- Ticket storage is one-use and process-local; horizontal API scaling needs shared storage.
- Branch booking detail does not expose customer name, so staff UI omits it rather than retrieving personal data through an unrelated endpoint.
- Payment metrics are counts of simulated attempts, not financial totals or revenue.

## Runtime & visual acceptance follow-up (2026-12-20)

Evidence collected through the browser connected to the restarted services:

| Check | Actual result | Acceptance status |
|---|---|---|
| `GET http://localhost:3000/` | `200`; server-rendered landing page and directory content appeared. The directory contained the two seeded branches and the previously created Phase 3C acceptance branch. | Passed for public page availability. Existing data was not changed. |
| Next.js HMR | Browser console logged `[HMR] connected`, then `[Fast Refresh] rebuilding` and `[Fast Refresh] done in 109ms`. | HMR connected. |
| Socket.IO Engine.IO polling handshake from `http://localhost:3000` to `http://localhost:3001` | `200`, `text/plain`, Engine.IO open packet received. | Transport listener and configured frontend CORS origin respond. This is not an authenticated namespace connection or Redis event proof. |
| CORS probe from `http://localhost:8000` to Socket.IO | Browser blocked the request because that origin is not allowed. | Expected restricted-origin behavior. |
| `GET http://localhost:8000/docs` and `/openapi.json` | Swagger UI loaded; OpenAPI included `GET /api/v1/reports/organizations/{organization_id}` and `POST /api/v1/realtime/ticket`. | Passed. |
| Dated owner report contract | OpenAPI declares `local_date` as an optional query string with `format: date`; response references `OrganizationReportOut`. | Contract is loaded. The actual report result is pending because no authenticated owner session was available. |
| Anonymous owner report | Request with `local_date=2026-12-20` returned `401`. | Expected auth enforcement; does not verify owner report behavior. |
| Anonymous ticket issuance (API and frontend BFF) | Both returned `401`. | Expected auth enforcement. This does not prove authenticated ticket issuance or that the prior 503 is resolved. |
| Owner dashboard | Navigation redirected to login; browser storage had no CafeSeat session keys and no session cookie was visible. | Pending authenticated acceptance account. |
| Redis subscriber, outbox delivery, operational check-in/check-out/cleaning events, PUBLIC isolation, presence, heartbeat, reconnect/resync | No event stream or service log was available in the verification browser. No operational transaction was issued. | Pending runtime evidence. Prior acceptance bookings were left untouched. |
| Visual review | Landing page accessibility tree showed the expected header, search form, directory cards, and footer. The screenshot tool stalled after invocation, so no screenshot was saved; mobile layout was not measured in this pass. | Partial review only. |

A browser console 404 was observed for `/favicon.ico`; it did not prevent the landing page or HMR from loading. No source defect was established from that request.

Regression checks run during this follow-up:

- `frontend`: `npm.cmd run test -- --run src/lib/server/staff-api-path.test.ts src/lib/server/session.test.ts` ? **6 passed** across 2 files.
- `websocket-server`: `node --test tests/backendAuth.test.js` ? **3 passed**.
- A repeat of the full backend operations test could not connect to local PostgreSQL from the execution sandbox (`WinError 10013`, permission denied); it produced setup errors before assertions ran. The full WebSocket test command did not exit in this run and was stopped; it is not counted as a pass here. Earlier completed results remain documented above and are not presented as results of this follow-up.
- `git diff --check` passed after this documentation update.

To complete runtime acceptance, provide or establish a safe authenticated owner and staff acceptance session, then capture the running Node `redis_subscribed` log/nonzero channel subscriber count and observe a newly created safe acceptance event in both an operational client and an isolated PUBLIC client. Do not reuse or modify the already-completed acceptance bookings listed above.

## Authenticated runtime completion follow-up (2026-12-20)

### Verified in this follow-up

| Area | Evidence | Result |
|---|---|---|
| Redis service | Redis PING returned `true`. `PUBSUB NUMSUB cafeseat:realtime:events` returned `1`. Redis `CLIENT LIST` showed one `subscribe` client named `cafeseat-realtime-subscriber`. | Active Node subscriber is confirmed on the requested channel. |
| Channel configuration | Backend and Node local config still match on Redis URL and `REDIS_EVENTS_CHANNEL`; channel is `cafeseat:realtime:events`. Secret values were not printed. | Match confirmed. |
| Outbox regression | `pytest backend/tests/test_realtime_outbox.py backend/tests/test_operations_api.py backend/tests/test_realtime_tickets.py -q --tb=short` against isolated `cafeseat_test`. | `10 passed`; includes commit-only visibility and rollback behavior. `cafeseat_dev` was not used by this test run. |
| WebSocket regression | `npm.cmd test` in `websocket-server/` with loopback access. | `7 passed, 1 opt-in Redis E2E skipped`; includes PUBLIC event isolation, duplicate event suppression, presence, heartbeat, reconnect, and ticket authorization. |
| Browser hydration | On the login page, the `Show` control changed to `Hide` after a real browser click and changed back after a second click. | Client interaction is hydrated on the login page. This does not establish staff dashboard hydration. |

### Still pending or blocked

No OWNER or STAFF session was present in the connected browser after the login form was opened. No credentials or tokens were requested or recorded. Consequently, authenticated `/api/auth/me`, permissions, ticket issuance/consumption, owner report results (dated or undated), and the operational booking workflow were not run. No new transaction or mutation to existing acceptance bookings was made.

Publisher process inspection was inconclusive. Windows process metadata returned four matching Python PIDs in two identical command-line groups, each appearing as a parent/child pair. Command lines were not printed. This may represent two publisher launches or launcher/interpreter pairs; the current check cannot prove that exactly one publisher is active. No process was stopped and no publisher was started. Publisher log correlation and committed event delivery through PostgreSQL -> outbox -> Redis -> Node -> Socket.IO remain pending.

The login page accessible tree and client toggle were reviewed. DevTools screenshot capture stalled in the prior follow-up; no screenshot was persisted. Although device emulation reported a 390 px mobile viewport, `window.innerWidth` remained 1440, so tablet/mobile layout measurements are not claimed. Authenticated Owner and Staff visual review remains pending.

The runtime follow-up is not an end-to-end acceptance pass. Complete it after an authenticated OWNER session and then STAFF session are visible in the connected browser, and after one active publisher can be confirmed. Do not replay or modify the completed acceptance transactions listed earlier in this document.

