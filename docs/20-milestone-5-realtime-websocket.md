# Milestone 5 — WebSocket & Realtime Monitoring

## Architecture and local setup

PostgreSQL remains the source of truth. Booking/payment transactions write domain changes and `realtime_outbox` rows atomically. The Python publisher claims committed rows with `SELECT ... FOR UPDATE SKIP LOCKED`, serializes a versioned envelope, publishes it on Redis Pub/Sub channel `cafeseat:realtime:events`, then records `published_at`. The Node.js Socket.IO process subscribes to that channel and emits to `branch:<branch_id>`.

The repository contains `websocket-server/src/` modules for config, session calls to FastAPI, logging, Redis subscriber, event validation/delivery, branch rooms, presence and server lifecycle. `backend/app/business_logic/outbox_publisher.py` and `backend/scripts/publish_realtime_outbox.py` implement publication. Install Node.js 20+, run `npm.cmd ci` inside `websocket-server`, configure `.env` from `.env.example`, and start with `npm.cmd start`. Configure backend `.env` with `REDIS_URL` and `REDIS_EVENTS_CHANNEL`; run the outbox publisher as a separate long-running process. `--once` processes one batch. PostgreSQL, the FastAPI app and Redis must be available for end-to-end delivery.

### Redis/Memurai on Windows

Start the already-installed Memurai service from Windows Services (or the service management method configured on the development machine). Verify the endpoint without printing its URL or credentials:

```powershell
redis-cli -h 127.0.0.1 -p 6379 ping
```

Expected response is `PONG`. Set the same Redis endpoint in the ignored root `.env` for Python and in `websocket-server/.env` for Node. Do not commit either local `.env` file.

## Authentication, rooms and lifecycle

Legacy Socket.IO clients may carry a CafeSeat bearer session. The Phase 3C frontend obtains a 60-second, branch-scoped, one-use ticket through its BFF; the browser never receives the Phase 3B bearer session. The WebSocket server consumes the ticket through FastAPI with the internal `WS_TICKET_CONSUMER_SECRET` / `REALTIME_TICKET_CONSUMER_SECRET` shared setting, then keeps the backend session token server-side for the existing session and branch revalidation. Each `branch:join` request is UUID-validated, restricted to the ticket branch, and checked through `POST /api/v1/realtime/authorize-branch`. Sessions and active branch memberships are revalidated every 30 seconds by default. Origins, connection rates, and room join rates are constrained. Raw bearer tokens and tickets are never logged.

Clients may join multiple authorized rooms. STAFF/BRANCH_ADMIN/OWNER scopes use `branch:<branch_id>`; `PUBLIC` scope uses `branch:<branch_id>:public`. The public room receives only bounded availability/catalog events and presence/heartbeat messages. Check-in and checkout events remain in the authorized operations room. Disconnect removes the socket's scoped membership; reconnect requires a new handshake and a new authorized join. Room events omit booking code, payment identifiers and customer details. A client must fetch a fresh availability snapshot over REST after reconnect; WebSocket messages are notifications, not authoritative booking state.

## Presence, heartbeat and event contract

The version 1 Redis envelope contains `event_id`, `event`, `schema_version`, `branch_id`, optional `table_id`, status and booking time interval when relevant, UTC `timestamp`, and `refresh_required`. Supported outbox events are availability changed, booking confirmed/expired/cancelled, customer check-in/out, table status changed, and menu catalog changed. Staff check-in, checkout, cleaning completion, table changes, and menu changes use transactional outbox rows. The publisher validates schema and branch consistency and maps confirmed booking state to `RESERVED`; customer check-in maps to `OCCUPIED`. It strips identifiers not needed by clients.

The Socket.IO process tracks active sockets separately from unique authenticated users; opening multiple tabs counts as multiple connections but one user. `ONLINE_USERS_UPDATED` is emitted when branch presence changes. `SERVER_HEARTBEAT` is pushed every five seconds to occupied staff and public branch rooms with UTC timestamp, branch counts and global count fields. Timers are cleared on shutdown.

## Delivery and operational limitations

Outbox publication is at-least-once: a process can publish successfully and fail before recording `published_at`. Consumers deduplicate by event id in bounded in-memory cache. Redis Pub/Sub is ephemeral and cannot replay messages to disconnected subscribers; REST resynchronization is required. Publisher retries failures with exponential delay starting at 2 seconds and capped at 300 seconds. Retry scheduling is persisted in the additive migration `d6e2a871c4f9`; already applied migrations were not modified. Malformed/unsupported rows are retried and require operator inspection/repair rather than being silently discarded.

Multiple outbox workers can claim different rows using PostgreSQL row locks. Presence and event-id deduplication are process-local, and a Redis subscriber on every Socket.IO instance would broadcast to local rooms only. Multi-instance deployment therefore still needs a Socket.IO Redis adapter/shared presence and an explicit deployment topology. Configure TLS, Redis credentials, backend URL and allowed browser origins for deployment. At the initial milestone implementation Redis was absent; the real Redis verification performed afterward is recorded below.

## Verification performed

- Backend regression/integration tests: **45 passed** against `cafeseat_test`, including authorization, session revocation, committed-only outbox visibility, sanitization, retry/backoff, `SKIP LOCKED` worker concurrency and rollback.
- Socket.IO tests: **3 passed**, including simultaneous clients, branch isolation, presence across multiple tabs, reconnect/rejoin, revoked-session disconnect, malformed/unauthorized joins, deduplication and 5-second heartbeat. Tests used local Socket.IO clients and an injected Redis subscriber/event publisher.
- PostgreSQL migration `d6e2a871c4f9` applied to `cafeseat_dev`; Alembic current is head and `alembic check` reports no new operations. Test fixture independently applies full history only to `cafeseat_test`.
- `pip check`: no broken requirements. npm audit could not reach the registry from this environment, so the current audit status could not be independently refreshed.
- No browser UI or frontend dashboard was implemented in this milestone.

### Phase 3C client integration

The staff monitoring page requests a scoped ticket, joins `branch:<branch_id>`, deduplicates event IDs, displays connection/presence/heartbeat state, and refetches REST table/booking snapshots after room join, operational events, and reconnect. If the ticket consumer secret is not configured identically in backend and WebSocket environments, realtime fails closed and the UI remains in REST/offline state. The in-memory one-use ticket store requires a single FastAPI process; multi-worker use requires shared atomic storage before deployment.

## Real Redis verification continuation

Memurai was subsequently started as a Windows service and verified at `127.0.0.1:6379`. Python redis-py `PING` returned `True`; Node's Redis client also returned `PONG`. Both services used the same configured host. The E2E test uses a unique channel under `cafeseat:test:milestone5:<uuid>` and unique Redis subscriber client name; it does not create or delete Redis keys.

`node --test tests/realRedis.integration.test.js` with `CAFESEAT_REAL_REDIS_E2E=1` completed **1 passed**. The integration helper was restricted to `cafeseat_test`, migrated it through Alembic without dropping existing tables, and created uniquely named owner/customer/branch/table/menu/booking records. The actual `BookingService` created a pending booking and `PaymentService` confirmed it, committing the booking, payment and outbox event atomically.

The test verified the following against real Redis and real Socket.IO clients:

- A forced booking transaction rollback left no new outbox row visible to the publisher. No message was sent for that attempt.
- A publisher using an intentionally unreachable Redis port recorded retry count 1 and left `published_at` unset. Once the real Redis host was used after the scheduled backoff, publish succeeded and `published_at` was set.
- Python redis-py published the committed event to Memurai. Node's Redis subscriber received it and emitted the same event id to two simultaneous clients in that booking branch. A client joined to another branch received no event.
- Republishing the identical envelope on the same Redis channel resulted in one delivery per subscribed client; Node logged the duplicate as ignored.
- The test force-closed only its own uniquely named Redis subscriber connection with `CLIENT KILL ID`. The Redis server remained responsive (`PONG`), the Node subscriber reconnected/resubscribed, and a second committed booking event reached the room.
- Presence reported two same-user sockets as two active connections and one unique user; after disconnect it reported one and one. A replacement client reconnected and rejoined the authorized room. The test's REST availability resync request confirmed the reserved table was absent from the available snapshot.
- Two server heartbeat timestamps were checked for a 4.9–5.3 second interval.

The final full suite after this integration run: backend **45 passed** on `cafeseat_test`; normal Node suite **3 passed, 1 skipped** (the opt-in real Redis scenario is run separately and passed). `pip check` was clean. `npm audit --omit=dev` was retried, but the npm registry audit endpoint remained unavailable; dependency advisory status is still unverified.

Runtime acceptance later identified that `PUBLIC` authorization previously joined the same Socket.IO room as staff. Source now separates public and operations rooms and allows only availability/catalog event types into the public room. A regression test verifies a public client receives a booking availability update but not a `CUSTOMER_CHECKED_IN` event. Runtime reload and Redis subscription must be verified before treating this change as deployed.

To repeat the opt-in run in PowerShell from `websocket-server` without echoing the Redis URL:

```powershell
$redisLine = Get-Content ..\.env | Where-Object { $_ -match '^REDIS_URL=' } | Select-Object -First 1
$env:REDIS_URL = $redisLine.Substring('REDIS_URL='.Length)
$env:CAFESEAT_REAL_REDIS_E2E = '1'
node --test tests/realRedis.integration.test.js
```

The integration helper leaves uniquely identified PostgreSQL records in `cafeseat_test`; it never runs `FLUSHDB`, `FLUSHALL`, or deletes Redis data. As with the existing regression fixture, the regular pytest fixture recreates only the dedicated test database schema on the next suite run.

## Useful commands (PowerShell)

```powershell
cd websocket-server
npm.cmd ci
npm.cmd test
npm.cmd start
```

In another terminal from repository root:

```powershell
.\.venv\Scripts\python.exe backend/scripts/publish_realtime_outbox.py
# One batch only:
.\.venv\Scripts\python.exe backend/scripts/publish_realtime_outbox.py --once
```

Full regression and integration checks (run sequentially; the pytest fixture recreates schema only in `cafeseat_test`):

```powershell
cd ..
.\.venv\Scripts\python.exe -m pytest backend/tests -q --tb=short
.\.venv\Scripts\python.exe -m pip check
cd websocket-server
npm.cmd test
# Run the real Redis E2E separately, not concurrently with pytest:
$redisLine = Get-Content ..\.env | Where-Object { $_ -match '^REDIS_URL=' } | Select-Object -First 1
$env:REDIS_URL = $redisLine.Substring('REDIS_URL='.Length)
$env:CAFESEAT_REAL_REDIS_E2E = '1'
node --test tests/realRedis.integration.test.js
```
