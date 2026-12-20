# CafeSeat — Focused 3-Role Flow & 10 Practical Materials Evidence

Status: **Implemented & unit/build-verified** (live Lighthouse Fast 3G measurements and full live multi-client Socket.IO runtime checks remain manual verification items when all local servers are running).

## 1. Focused 3-Role Flow & Navigation Audit Fixes

To match the project timeline while preserving existing backend security and role checks, primary flows are streamlined around **Guest**, **Customer**, and **Owner**:

| Role | Primary Entry & Flow | Navigation Fix Applied |
|---|---|---|
| **Guest** | `/` → `/cafes` → `/cafes/[branchId]` → check availability → prompted to `/login?next=...` when continuing to booking | `SiteHeader` now shows `Sign in`, `CSR`, `SSR`, and `Explore cafes ↗` |
| **Customer** | `/login` or `/register` → `/account` → booking panel → `/payment/[paymentId]` → `/bookings/[bookingId]` (includes simulated AI review evaluator) | `SiteHeader` shows `My account ↗`; `/bookings/[bookingId]` surfaces `ReviewEvaluator` on confirmed/checked-in/completed bookings |
| **Owner** | `/login` → **auto-redirect to `/owner/dashboard`** → `/admin/tables`, `/admin/menus`, `/admin/dashboard`, `/admin/audit-logs`, `/staff/monitoring`, `/staff/bookings`, `/account` | `POST /api/auth/login` resolves `defaultRedirect` via `/api/v1/me/permissions` (`OWNER` → `/owner/dashboard`, `STAFF`/`BRANCH_ADMIN` → `/staff/monitoring`, `CUSTOMER` → `/account`). Explicit safe `?next=` parameters are still honored. `SiteHeader` shows `Owner dashboard` / `Dashboard ↗` when signed in as Owner. `OperationsNav` and `/account` workspace card link to `/admin/audit-logs`. |

### Additional frontend bug fix
- Fixed mobile `.ops-header .ops-nav` wrapping alignment in `frontend/src/app/public.css` (`justify-content: flex-start` at `<=600px`).

## 2. Mapping of All 10 Practical Materials (`docs/10-practical-materials.md`)

| # | Material | Implementation | Verification |
|---|---|---|---|
| 1 | Python Immutable Data Structure & Audit Log | `LogEntry(namedtuple)`, `ILogTracker(ABC)`, `MemoryLogTracker` (`Counter` with 200/404/500, `defaultdict(list)`, `set`), `sanitize_endpoint` in `backend/app/business_logic/audit_log.py`; `SqlAlchemyAuditRepository` in `backend/app/data_access/repositories/audit_repository.py`; middleware in `backend/app/main.py`; `GET /api/v1/audit/summary` in `backend/app/presentation/routes/audit.py`; Owner UI at `/admin/audit-logs` | `backend/tests/test_practical_materials.py`, `frontend/src/lib/server/staff-api-path.test.ts` |
| 2 | SOLID Principles | Abstract interfaces & DI across booking/payment services plus `ILogTracker` (`MemoryLogTracker`), `IAIEvaluator` (`MockAIEvaluator`, `KeywordAIEvaluator`), and `ResilientAIEvaluator` | `backend/tests/test_practical_materials.py` (interchangeable concrete evaluators & tracker) |
| 3 | Git & Environment Config | `.gitignore`, `.env.example`, `pydantic-settings` (`backend/app/config.py`) | Verified present; git staging/commit managed manually by user |
| 4 | Layered Architecture & Error Handling | `presentation` / `business_logic` / `data_access`; `DomainError` + 8 named subclasses (`TableNotFoundError`, `TableCapacityExceededError`, `MinimumMenuNotMetError`, `TableUnavailableError`, `PaymentExpiredError`, `BookingStateError`, `BranchAccessDeniedError`, `DuplicateBookingConflictError`) in `backend/app/business_logic/booking_errors.py` | `backend/tests/test_practical_materials.py` |
| 5 | Database Design & Integration | PostgreSQL + SQLAlchemy + Alembic migrations (`audit_logs`, `organizations`, `branches`, `cafe_tables`, `menu_items`, `bookings`, `payments`, `realtime_outbox`) | Existing backend test suite + `SqlAlchemyAuditRepository` |
| 6 | REST API & Pydantic | FastAPI + Pydantic validation (`ReviewEvaluateIn`, `ReviewEvaluateOut`, booking/auth/master-data schemas), Swagger at `/docs` | `backend/tests/test_practical_materials.py`, existing API tests |
| 7 | AI Evaluator (Pydantic + ABC) | `GradingSummary(BaseModel)`, `IAIEvaluator(ABC)`, `MockAIEvaluator`, `KeywordAIEvaluator` in `backend/app/business_logic/ai_evaluator.py`; `POST /api/v1/reviews/evaluate` in `backend/app/presentation/routes/reviews.py`; UI component `frontend/src/components/public/review-evaluator.tsx` (explicitly labeled simulated) | `backend/tests/test_practical_materials.py` |
| 8 | Retry, Exponential Backoff & Fallback | `ResilientAIEvaluator` in `backend/app/business_logic/retry_fallback.py`: max 3 retries after initial attempt, delays `(1.0, 2.0, 4.0)`, transient-only retry (`TimeoutError`, `ConnectionError`, `TransientServiceError`/503), fallback `source="fallback"`, structured JSON logs (`timestamp`, `service_name`, `attempt_number`, `attempt_status`, `error_info`, `fallback_activated`) | `backend/tests/test_practical_materials.py` (first-try success, transient recovery, exhaustion fallback, no retry on permanent error) |
| 9 | WebSocket & Real-Time Monitoring | Socket.IO server (`websocket-server/`) + enhanced `frontend/src/components/operations/realtime-status.tsx` displaying connection status, online count, heartbeat timestamp (5s push), and recent event history on `/staff/monitoring` | WebSocket tests previously reported; live multi-client browser test requires running services |
| 10 | CSR, SSR & Lighthouse | `/csr` (`frontend/src/app/csr/page.tsx` + `csr-directory.tsx` fetching `/api/customer?directory=1` with loading/error states) and `/ssr` (`frontend/src/app/ssr/page.tsx` server-rendering the same branch directory on initial HTML) | Production build verified; **Lighthouse Fast 3G FCP/LCP/Performance Score pending manual run on live server** |

## 3. Manual Verification Commands (When Running Local Demo)

1. Run Lighthouse in Chrome DevTools (or CLI) against `http://localhost:3000/csr` and `http://localhost:3000/ssr` with **Fast 3G** throttling, and record actual **FCP**, **LCP**, and **Performance Score** (never estimate).
2. Restart FastAPI (`backend/`), Socket.IO (`websocket-server/`), and Next.js (`frontend/`) so the new login redirect, audit middleware, review evaluator endpoint, `/csr`, `/ssr`, and `/admin/audit-logs` routes are loaded.
3. Log in as Owner (`owner@ngopiyuks.com`) at `http://localhost:3000/login` and verify automatic redirect to `/owner/dashboard`.
