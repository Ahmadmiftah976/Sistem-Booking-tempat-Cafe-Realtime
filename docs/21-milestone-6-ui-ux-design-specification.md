# Milestone 6 — UI/UX Design Specification

Status: Phase 1 specification for review. This document supplements `docs/08-ui-and-navigation.md`; it does not remove or redefine its routes, tasks, or user journeys. No frontend code, dependencies, backend changes, or database changes are part of this phase.

## 1. Direction card

**Audience:** customers choosing a cafe and slot; branch staff monitoring live operations; organization owners managing branches.

**Primary job:** let each role understand availability or operational state and take the next authorized action without mistaking stale or pending data for a confirmed reservation.

**Tone:** welcoming, precise, composed.

**Direction:** *Cafe timetable, with a warm editorial margin.* The core visual system borrows the structure and numerals of a Swiss timetable, with the warmth of hospitality expressed through a restrained paper tone and food photography on customer discovery pages. Its signature move is a branch availability board: real time ranges, table labels, and clear status words arranged like a useful departure board. Avoid gradients, generic dashboard card grids, and decoration that competes with availability data.

**Composition:** strict 12-column desktop grid for customer discovery; indexed rows for cafe/branch search; compact operational board for staff. Responsive layouts reflow rather than shrink the desktop board.

## 2. Visual identity and tokens

The same tokens serve customer and operations experiences. Customer pages use more photography and generous editorial spacing; staff tools emphasize density, scanability, and stable alignment.

| Token | Proposed value | Use |
|---|---|---|
| `--surface` | `oklch(0.985 0.012 85)` | Warm page background |
| `--surface-raised` | `oklch(1 0 0)` | Forms and focused content areas |
| `--surface-subtle` | `oklch(0.945 0.018 85)` | Secondary sections and selected rows |
| `--ink` | `oklch(0.23 0.018 55)` | Primary text |
| `--ink-muted` | `oklch(0.43 0.018 55)` | Secondary text |
| `--line` | `oklch(0.82 0.018 80)` | Dividers and field boundaries |
| `--brand` | `oklch(0.48 0.10 150)` | Primary action and selected wayfinding |
| `--brand-ink` | `oklch(0.99 0.008 85)` | Text on primary action |
| `--accent` | `oklch(0.68 0.13 48)` | Small warm emphasis, not body text |
| `--danger` | `oklch(0.48 0.16 28)` | Error/destructive action |
| `--success` | `oklch(0.43 0.10 150)` | Success state |
| `--warning` | `oklch(0.78 0.13 82)` | Warning surface, paired with dark text and label |

These are design candidates, not measured final tokens. Before implementation sign-off, calculate every foreground/background pair for WCAG 2.2 AA: body text and placeholders at least 4.5:1, large text at least 3:1, control boundaries and focus indicators at least 3:1. Status always includes text and, where useful, an icon or shape; color alone never carries meaning. Keep a contrast-pairs file with the eventual token implementation.

### Typography

- Display/headings: **Newsreader**, with a warm editorial voice and restrained size contrast.
- Interface/body: **Schibsted Grotesk**, clear at small operational sizes.
- Times, counts and table codes: tabular numerals; use the interface family unless a distinct mono label materially improves scanability.
- Body copy 16–18 px, line height 1.5; long-form width around 65 characters. Dense staff tables may use 14 px with strong contrast and adequate row height.
- Load only used weights with `font-display: swap`; provide system fallbacks and do not block the primary task on font download.

### Spacing, shape and motion

Use a 4 px base scale (`4, 8, 12, 16, 24, 32, 48, 64`). Controls have minimum 44×44 px touch targets where practical. Use square-to-soft 4–8 px corners for operational tools, larger image crops only on customer discovery pages, hairline dividers, and minimal tinted shadow. Motion is purposeful and brief: 120–180 ms state transitions, no animated counters that impair reading, no motion required to understand status, and honor `prefers-reduced-motion`.

## 3. Navigation and shared components

- Public/customer shell: wordmark and cafe search on desktop; compact menu/account navigation on mobile. Keep the search action prominent.
- Staff shell: persistent branch selector, connection state, branch monitoring and booking validation.
- Branch Admin shell: branch-scoped navigation for monitoring, tables, menus and bookings.
- Owner shell: organization selector and branch management; show only routes supported by available APIs.
- Shared components: `AvailabilityBoard`, `StatusLabel`, `ConnectionIndicator`, `BranchPicker`, `DateTimeRange`, `GuestCountField`, `MenuQuantityControl`, `PriceSummary`, `DeadlineNotice`, `BookingStatusTimeline`, `EmptyState`, `InlineError`, `ConfirmActionDialog`.
- Every interactive component specifies default, hover, focus-visible, pressed, disabled, loading, error and success behavior. Use semantic buttons/links and visible keyboard focus.

## 4. Page-specific direction and journeys

This section preserves all pages and tasks in `docs/08-ui-and-navigation.md`.

### Public and customer

1. **Home:** a clear search-first hero with a single cafe/branch search; supporting copy explains checking availability before visiting. Use authentic cafe imagery as secondary context, not as a text background.
2. **Cafe/branch results:** indexed list with branch name, address, operating information only if available from API, and a detail action. Empty and failed search states retain the search controls.
3. **Branch detail and availability:** branch identity and menu information above a time-slot availability board. Filter by date/time and guest count. Distinguish operational status from availability for the selected slot. `PENDING_PAYMENT` is visibly “waiting for payment; table not reserved.”
4. **Login/register:** concise forms with labels, field-level errors, password visibility control, disabled/loading submit state, and no claim of role selection during public registration.
5. **Booking flow:** slot and guest count → table selection with capacity and computed menu minimum → menu quantities → backend-priced review → payment simulation. Show conflicts from server response and preserve user input where safe.
6. **Checkout/payment:** label payment as simulation; display server `deadline_at`, derive countdown only for presentation, warn that expiry/conflict is server-decided, and show distinct success/failure outcomes from API. Never show a success state before the API confirms it.
7. **Booking detail/history/profile:** status timeline, schedule, table and price snapshots from API; separate Reserved from Occupied. Do not fabricate check-in instructions or cancellation actions while unsupported.

### Staff, Branch Admin and Owner

- **Staff monitoring:** dense branch-specific board with date/time range, guest count, status totals, connection indicator, last refresh time, and explicit stale/offline banner. Include booking lookup and authorized check-in/check-out only when endpoints exist.
- **Branch Admin:** monitoring plus table/menu CRUD screens aligned to existing `/api/v1` endpoints; confirm operations that change availability. Avoid implying a catalog save succeeded before API response.
- **Owner:** organization and branch management plus membership administration supported by current endpoints. Dashboard/report metrics, audit log, and booking operations without endpoints are marked pending and are not represented with fake data.
- **Audit log:** reserved for authorized admin users, but the current backend does not expose an audit-log listing endpoint; do not implement as if available.

### `/csr` and `/ssr`

Both pages show the same branch and availability data with identical query parameters and visual content. `/csr` renders a shell then fetches its main dataset in the browser with loading/error states. `/ssr` obtains the same data on the server and includes it in the initial HTML. Include a small technical label that identifies the rendering mode without changing the customer task. Do not compare unlike data or cache personalized responses publicly.

## 5. Data, API and realtime behavior

- Centralize REST base URL and typed request/response handling. Use the actual OpenAPI response fields; show API errors by status/code without stack traces.
- Current backend exposes public branch/catalog reads, availability, auth, organization/branch/membership/table/menu management, bookings, payment sessions/simulation, and realtime auth endpoints. Check actual OpenAPI before implementation because some written endpoint tables are aspirational.
- Known absent APIs include booking cancel, staff check-in/check-out, reviews/evaluation, reports, audit-log listing and administrative booking search. These are blockers for the corresponding UI actions; do not substitute mock “success”.
- Existing bearer token is opaque and logout revokes its server session. Do not log it. Confirm browser storage/session handling against existing backend behavior before selecting persistence; prefer minimizing token exposure and do not invent refresh-token behavior.
- Availability REST response is authoritative. Socket.IO events trigger targeted refresh or invalidate cache; events may be duplicated or missed. On reconnect, reauthorize the branch room and fetch a fresh REST snapshot before returning to a “live” state.
- Deduplicate events by `event_id` for client effects. `SERVER_HEARTBEAT` indicates transport health, not that the availability snapshot is current.
- Payment countdown reads the returned `deadline_at`; client clock is approximate and never confirms/extends payment.

## 6. Responsive behavior and states

- **Wide desktop (≥1200 px):** 12-column layout; availability list/board and contextual branch information can sit side-by-side.
- **Tablet (768–1199 px):** collapse secondary context; retain table identifiers, statuses, and time filters without horizontal scrolling.
- **Mobile (<768 px):** single-column search and booking; each table becomes a readable row with status, capacity and selection action; date/time controls stack; booking summary remains reachable without covering content.
- **Loading:** skeletons preserve layout; submit buttons show progress and prevent duplicate actions.
- **Empty:** explain no branch/table/menu results and offer a useful filter adjustment when applicable.
- **Error/offline:** preserve safe form state, state whether data is stale, offer retry/REST refresh, and never imply realtime while disconnected.
- **Success:** confirmation comes from API response and uses explicit booking/payment labels.
- **Conflict/expiry:** explain that the requested slot is no longer confirmable; show a path back to availability without claiming the table was held.

## 7. Accessibility and motion

- Target WCAG 2.2 AA. Semantic landmarks, logical heading order, associated labels, inline errors with `aria-describedby`, `aria-invalid`, keyboard-operable dialogs and `:focus-visible` on all controls.
- Announce meaningful payment/connection transitions with restrained `aria-live`; do not announce every heartbeat.
- Status uses text labels and optional distinct icons/shapes. Tables have accessible headers; mobile representations preserve row/column context.
- Links remain underlined in prose or otherwise distinguishable beyond color. Placeholder text is not a label.
- Verify contrast for normal, hover, selected, error, warning, disabled, focus and all surfaces. Test keyboard, zoom/reflow, reduced motion and grayscale.

## 8. Implementation priority and open questions

1. Frontend foundation and public discovery integrated with supported read APIs.
2. Authentication and role-aware navigation based on actual responses.
3. Booking/payment customer flow and boundary/error states.
4. Branch monitoring and CRUD for supported staff/admin permissions.
5. Realtime invalidation, reconnect and REST resynchronization.
6. CSR/SSR equivalent pages, responsive/accessibility review and measured Lighthouse runs.

Open questions/blockers for implementation: exact deployment origin/API base URLs; browser token storage/session UX; whether branch list/detail should remain public; missing operational endpoints listed above; canonical date/time-zone presentation (branch timezone exists, booking times are aware); real image asset/license source; and whether metrics/audit pages require backend work. None changes business rules or API during this specification phase.

## 9. Phase 1 audit notes

- `docs/08-ui-and-navigation.md` is retained as the functional page map. Its listed cancellation, check-in/out, dashboard/report and audit-log items are not all backed by current routes.
- Booking API/backend makes pending bookings non-blocking, computes menu minimum from table capacity, snapshots prices, and confirms payment plus booking transactionally. The interface must reflect those facts.
- Auth routes return opaque bearer token, expose public CUSTOMER registration, and rely on server role/membership checks. UI visibility is convenience, not authorization.
- WebSocket server validates sessions/branch joins through FastAPI, emits room-scoped events and a five-second heartbeat. Redis Pub/Sub may miss offline messages; REST snapshot resync is mandatory.
- Proposed aesthetic draws on the Swiss timetable recipe with one adaptation: warm hospitality surfaces. Contrast figures above are proposed OKLCH tokens, not yet measured; implementation must run a pair audit and rendered-page review.
- No implementation-phase UI screenshot exists yet, so the UI review skill's screenshot critique is deferred until a rendered frontend exists. No contrast pass is claimed at specification stage.
