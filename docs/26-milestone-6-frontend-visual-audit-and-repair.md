# Milestone 6 — Frontend Visual Audit and Repair

Status: **Visual repair complete; visually verified on 14/15 production routes across desktop (1440×900), tablet (1024×768), and mobile (390×844) using an ephemeral mock API fixture**. Live backend/runtime acceptance (Phase 3C authenticated OWNER/STAFF, Redis/Socket.IO end-to-end delivery, and live database-backed visual spot-checks) remains **Pending Verification** (Priority 2).

No backend code, API contract, database schema, business rule, or authentication/authorization logic was modified.

## Root causes identified and repaired

| # | Severity | Root cause | Evidence (Before) | Fix applied |
|---|---|---|---|---|
| 1 | **P1** | **Unresolved `:root` font variables** (`next/font/google` injected `--font-display` and `--font-interface` on `<body>`, while `globals.css` derived `--font-heading` and `--font-body` on `:root` / `<html>`) | `body` fell back to system sans-serif; every `font:` shorthand using `var(--font-heading)` collapsed to invalid and rendered **`16px`** on `/account` `h1`, `/staff/monitoring` `h1`, `/payment` `h2`, `/bookings` `h2`, and `.booking-panel > h2` (`metrics-before.json`) | Moved `${display.variable} ${interfaceFont.variable}` onto `<html>` in `frontend/src/app/layout.tsx`; converted critical heading rules in `customer.css` and `public.css` to explicit longhand `font-family`/`font-size`/`font-weight`/`line-height` |
| 2 | **P1** | **Cascade collision on `.margin-note` and `.eyebrow`** (`globals.css` redefined both after `@import "./public.css";`) | On `/` (`before-home-1440x900.png`), vertical margin text `"A little more considered."` rendered directly over the letter `M` in `"Make room"` and eyebrows lost canopy-green styling | Scoped preview-only rules to `.preview-page .margin-note` and `.preview-page .eyebrow` in `globals.css` and `.public-site .margin-note` in `public.css` |
| 3 | **P1** | **Mobile operations navigation hidden** (`public.css` rule `.public-header nav { display: none; }` at `<= 600px` matched `.ops-nav`) | `before-staff-monitoring-390x844.png`: all 7 staff/admin/owner links had `display: none` | Changed to `.public-header nav:not(.ops-nav){display:none}`, added `.ops-header` wrapping layout, raised specificity to `.ops-header .ops-nav`, and added `aria-current="page"` indicator via `usePathname()` in `operations-nav.tsx` |
| 4 | **P2** | **Operations board column shift, incomplete status tokens, and low-contrast disabled state** | `before-staff-monitoring-1440x900.png`: `B-02 Cleaning complete` stretched across ~500px in column 3; `.ops-status.cleaning` and `.unavailable` lacked color rules; disabled button used `opacity: .58` | Anchored `.ops-table-meta` and `.ops-table-action` into explicit columns 3 & 4 in `operations-workspace.tsx`; aligned all 5 `.ops-status.*` states and `:disabled` styling to verified `globals.css` tokens; added `.ops-page .auth-error` top margin |
| 5 | **P2** | **Customer flow layout & alert selector mismatch** | `before-branch-detail-1440x900.png`: `Check availability` wrapped onto row 2; `payment/page.tsx` and `bookings/[bookingId]/page.tsx` used `.account-page` instead of `.customer-flow-page`, missing styled `[role="alert"]`; `account/page.tsx` stacked `Explore cafes` and `Sign out` awkwardly | Switched payment & booking detail pages to `.customer-flow-page`, styled `.account-page [role="alert"]`, added `.account-actions` row on `/account`, set desktop `.booking-fields` to `repeat(4, minmax(0, 1fr)) auto` (2 cols on tablet `<= 1024px`, 1 col on mobile `<= 600px`), and styled inline retry buttons in `.auth-error button` |
| 6 | **P2** | **Mojibake encoding errors and brand casing typo** | `booking-panel.tsx` rendered `Checkingâ€¦` and `Â·`; `payment-client.tsx` rendered `Loading payment sessionâ€¦` / `Processingâ€¦`; `login/page.tsx` rendered `YOUR CAFeseat ACCOUNT` | Restored clean UTF-8 `…` and `·` characters and corrected `YOUR CAFESEAT ACCOUNT`; formatted IDR prices consistently in `booking-detail.tsx` |
| 7 | **P3** | **Minor consistency polish** | `OperationsShell` wordmark lacked `<span>c</span> cafeseat` mark; `.select` class in `primitives.tsx` had no rule; `.auth-page` inner form leaned left inside `640px` container | Aligned `OperationsShell` wordmark with `SiteHeader`, added `.select { cursor: pointer; }`, narrowed `.auth-page` to `min(100%, 540px)` |

## Route visual verification matrix

All 14 production routes were captured using headless Chrome (CDP) against the **production build** (`next start`) paired with an **ephemeral read-only mock API fixture** (zero backend mutations, zero auth bypass — session cookie still validated via Next.js BFF against the fixture). Screenshots are stored in `artifacts/ui-audit/` (**52 PNG files**: 10 `before-*` + 42 after).

| Route | 1440×900 | 1024×768 | 390×844 | Overflow X | Visual status | Notes |
|---|---|---|---|---|---|---|
| `/` | `home-1440x900.png` | `home-1024x768.png` | `home-390x844.png` | None | PASS (mock fixture) | Hero `.margin-note` collision fixed; canopy eyebrow restored |
| `/cafes` | `cafes-1440x900.png` | `cafes-1024x768.png` | `cafes-390x844.png` | None | PASS (mock fixture) | Directory search and 3 branch rows cleanly aligned |
| `/cafes/[branchId]` | `branch-detail-1440x900.png` | `branch-detail-1024x768.png` | `branch-detail-390x844.png` | None | PASS (mock fixture) | `BookingPanel` heading now `Newsreader` 48px; 5-col desktop timetable row |
| `/login` | `login-1440x900.png` | `login-1024x768.png` | `login-390x844.png` | None | PASS | `YOUR CAFESEAT ACCOUNT` fixed; clear input/Show/Sign in spacing |
| `/register` | `register-1440x900.png` | `register-1024x768.png` | `register-390x844.png` | None | PASS | Clean vertical rhythm, Show toggle, password hint |
| `/account` | `account-1440x900.png` | `account-1024x768.png` | `account-390x844.png` | None | PASS (mock fixture) | `Hello, Rani Pratama.` restored to `Newsreader` 68px; `.account-actions` row |
| `/payment/[paymentId]` | `payment-1440x900.png` | `payment-1024x768.png` | `payment-390x844.png` | None | PASS (mock fixture) | Centered 840px `.customer-flow-page`; clean reference badge & action buttons |
| `/bookings/[bookingId]` | `booking-detail-1440x900.png` | `booking-detail-1024x768.png` | `booking-detail-390x844.png` | None | PASS (mock fixture) | `Confirmed by CafeSeat` badge; consistent IDR currency format |
| `/staff/monitoring` | `staff-monitoring-1440x900.png` | `staff-monitoring-1024x768.png` | `staff-monitoring-390x844.png` | None | PASS (mock fixture) | `Newsreader` 56px heading; 5 token-aligned status pills; right-anchored button; 7 mobile nav links visible |
| `/staff/bookings` | `staff-bookings-1440x900.png` | `staff-bookings-1024x768.png` | `staff-bookings-390x844.png` | None | PASS (mock fixture) | Lookup bar, cards, check-in/checkout actions legible |
| `/admin/tables` | `admin-tables-1440x900.png` | `admin-tables-1024x768.png` | `admin-tables-390x844.png` | None | PASS (mock fixture) | Add table form and row actions consistent |
| `/admin/menus` | `admin-menus-1440x900.png` | `admin-menus-1024x768.png` | `admin-menus-390x844.png` | None | PASS (mock fixture) | Populated menu list with IDR formatting verified |
| `/admin/dashboard` | `admin-dashboard-1440x900.png` | `admin-dashboard-1024x768.png` | `admin-dashboard-390x844.png` | None | PASS (mock fixture) | Booking, simulated payment, and table snapshot KPI tiles legible |
| `/owner/dashboard` | `owner-dashboard-1440x900.png` | `owner-dashboard-1024x768.png` | `owner-dashboard-390x844.png` | None | PASS (mock fixture) | Populated owner dashboard & metric cards verified |
| `/design-system` | — | — | — | — | **BLOCKED (dev-only)** | Route calls `notFound()` in production by design; `next dev` timed out (>40s) inside sandboxed headless capture. Requires live dev server visual check |

### Remaining minor polish notes (P3, non-blocking)

- On mobile (`390×844`) for operations pages (e.g., `owner-dashboard-390x844.png`), `.ops-nav` wraps its second row right-aligned due to inherited `justify-content: flex-end`. Setting `justify-content: flex-start` inside `@media(max-width:600px)` for `.ops-header .ops-nav` will left-align wrapped rows consistently.
- `booking-detail.tsx` still displays raw `branch_id` and `table_id` UUIDs because the backend `BookingResponse` contract does not yet include branch/table display names (no API change was made).
- `SiteHeader` on mobile hides `Find a cafe` and `How it works` while preserving `Explore cafes ↗` (intentional compact mobile header).

## Computed-style telemetry (`artifacts/ui-audit/metrics-after.json`)

- **Body font:** `"Schibsted Grotesk", "Schibsted Grotesk Fallback", "Segoe UI", sans-serif` (fixed from `-apple-system, BlinkMacSystemFont, "Segoe UI", ...`)
- **Operations `h1` font:** `Newsreader, "Newsreader Fallback", Georgia, serif` at `56px` (1440px), `51.2px` (1024px), `36px` (390px) (fixed from `Schibsted Grotesk | 16px`)
- **Customer `/account` `h1` font:** `Newsreader` at `68px` (fixed from `16px`)
- **Stylesheets loaded:** 1 bundled production CSS chunk (`367` rules)
- **Horizontal overflow:** `0 / 42` captures (`overflowX: false` on every route and viewport)
- **Operations nav on mobile (390px):** `display: flex`, `7` links visible (fixed from `display: none`)

## Files changed

- `frontend/src/app/layout.tsx`
- `frontend/src/app/globals.css`
- `frontend/src/app/public.css`
- `frontend/src/app/auth.css`
- `frontend/src/app/customer.css`
- `frontend/src/app/login/page.tsx`
- `frontend/src/app/account/page.tsx`
- `frontend/src/app/payment/[paymentId]/page.tsx`
- `frontend/src/app/bookings/[bookingId]/page.tsx`
- `frontend/src/components/public/booking-panel.tsx`
- `frontend/src/components/public/payment-client.tsx`
- `frontend/src/components/public/booking-detail.tsx`
- `frontend/src/components/operations/operations-shell.tsx`
- `frontend/src/components/operations/operations-nav.tsx`
- `frontend/src/components/operations/operations-workspace.tsx`
- `frontend/src/app/style-contract.test.ts` (expanded from 3 to 6 regression tests)

## Quality gates

| Command (run in `frontend/`) | Result |
|---|---|
| `npm.cmd run typecheck` | PASS |
| `npm.cmd run lint` | PASS |
| `npm.cmd run test` | PASS — 14 files, 59 tests (`style-contract.test.ts`: 6 tests) |
| `npm.cmd run contrast` | PASS — 25/25 pairs |
| `npm.cmd run build` | PASS — Next.js 16.5.3 production build, 15 page routes + 7 BFF routes |

## Distinction: Visual vs Live Runtime Verification

- **Verified visually (ephemeral mock API fixture):** All 14 production routes above across 1440×900, 1024×768, and 390×844.
- **Pending Verification (live runtime):** End-to-end visual confirmation against live FastAPI + PostgreSQL + Memurai/Redis + Socket.IO with real authenticated CUSTOMER, STAFF, BRANCH_ADMIN, and OWNER sessions (Priority 2 — Phase 3C Acceptance).
- **Not started:** Tahap 9 (10 materi praktikum) — awaiting user visual review and approval.
