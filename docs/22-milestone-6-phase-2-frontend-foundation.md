# Milestone 6 — Phase 2: Frontend Foundation

Status: **Phase 2 foundation implemented and verified**. This milestone adds the Next.js design-system preview and reusable foundation only. It does not implement customer discovery, booking, payment, dashboards, or WebSocket UI.

## Runtime and compatibility

| Package/runtime | Installed version | Verification |
|---|---:|---|
| Node.js | 24.12.0 | Local runtime; meets Next.js `>=20.9.0` engine requirement. |
| npm | 11.6.2 | Local package manager. |
| Next.js | 16.5.3 | Stable release; React peer range accepts React 19. |
| React / React DOM | 19.3.0 / 19.3.0 | Matching versions; installed and built successfully. |
| Tailwind CSS / PostCSS plugin | 4.3.5 / 4.3.5 | Tailwind v4 CSS-first setup. |
| TypeScript | 6.0.3 | Strict typecheck and Next production build pass. |
| ESLint / eslint-config-next | 9.39.5 / 16.5.3 | ESLint CLI flat config; no `next lint`. |
| Vitest / jsdom / Testing Library | 4.1.12 / 27.2.x / 16.3.x | API and primitive tests; Vitest patched to address registry advisory. |

Versions are pinned by `frontend/package.json` and `frontend/package-lock.json`. Registry metadata confirmed Next engine/peer compatibility, React and React DOM availability, and stable Tailwind 4.3 and TypeScript 6.0 releases. Node was not changed. Next build initially could not open its Turbopack PostCSS worker loopback connection in this environment; setting `experimental.turbopackPluginRuntimeStrategy` to `workerThreads` resolved that runtime limitation. A OneDrive cloud reparse point in the prior ignored `.next` cache blocked subsequent cleanup, so build output now uses the separately ignored `.next-build` directory rather than altering that cache. Google fonts are optimized through `next/font` and were present in a successful build output.

## Structure and commands

```text
frontend/
├── scripts/                 # Repeatable WCAG contrast audit and pair matrix
├── src/app/                 # App Router, root layout, global tokens, preview
├── src/components/shared/   # Shared app shell
├── src/components/ui/       # Reusable accessible primitives and tests
├── src/lib/api/             # Typed API client, errors, contracts and tests
├── src/lib/config/          # Server environment configuration
├── .env.example
└── package.json
```

From `frontend/`, run `npm ci`, copy `.env.example` to `.env.local` if local overrides are needed, then use `npm run dev`. The preview is at `http://127.0.0.1:3000/design-system`; `/` redirects there only in development. Set `CAFESEAT_API_BASE_URL` and `CAFESEAT_WEBSOCKET_URL` to local service origins as required. These values are configuration, not credentials. `.env*` is ignored except `.env.example`; `NODE_ENV` is managed by Next and is not included in the example.

Useful verification commands:

```powershell
npm run lint
npm run typecheck
npm run test
npm run contrast
npm run build
```

## Design and accessibility

Direction: **Cafe timetable, with a warm editorial margin**. The preview uses Newsreader for display text and Schibsted Grotesk for interface copy, with fallbacks. Tokens cover warm page/raised/subtle surfaces, graphite text, canopy green, apricot accent, semantic states, spacing, radii, shadow, motion, and visible focus. Disabled buttons retain readable contrast. Reduced-motion preferences disable animations and smooth scrolling.

`scripts/contrast-pairs.csv` records actual foreground/background pairs; `scripts/contrast_audit.py` computes WCAG relative luminance and contrast. The measured pairs cover normal/muted text and placeholders on paper/raised/subtle surfaces; links; primary normal/hover, danger, disabled; large display; success, warning, error, reserved, occupied, cleaning, unavailable, selected; control boundary; and focus ring. All checked pairs passed: text at least 4.5:1, large text and non-text boundaries/focus at least 3:1. Decorative apricot is not used as text foreground. Statuses include explicit words and a shape marker.

Reusable primitives: Button, Input, Label, Select, Checkbox, Badge, StatusLabel, Surface, Divider, Skeleton, Loading, InlineError, EmptyState, Dialog, ConnectionIndicator, and NavigationLink. Status presentation covers AVAILABLE, RESERVED, OCCUPIED, CLEANING, and UNAVAILABLE without implementing domain logic. The preview shows default/hover/disabled/loading/error states, forms, status rows, a static dialog, and focus examples.

## API foundation and session handling

`apiRequest<T>` centralizes server-side API origin, JSON headers, optional explicit bearer token, no-store fetch, timeout, HTTP errors, FastAPI validation detail normalization, and sanitized network/timeout messages. It never logs tokens or response internals. `BranchResponse` and availability types mirror the implemented Pydantic outputs in the backend. No unsupported endpoints, token persistence, refresh flow, or browser authentication storage are added. Callers must explicitly supply a token if/when an approved session strategy exists.

## Verification results

- `npm run lint`: passed.
- `npm run typecheck`: passed.
- `npm run test`: 8 passed across API request/error/timeout behavior and UI primitive accessible states.
- `npm run contrast`: 23 foreground/background pairs passed WCAG AA thresholds.
- `npm run build`: passed; Next generated the production static routes.
- Browser visual review: `/design-system` opened in Chrome at desktop full-page and mobile 390 × 844 with reduced motion. Navigation, responsive table reflow, controls, statuses, system states, dialog, and spacing were visually inspected. The first mobile review caught flex-wrap overflow in the keyboard example; `flex-wrap: nowrap` fixed it, then document width was measured at 390 px with no horizontal overflow. No screenshot artifact was committed. Browser reported a missing favicon request (404); this does not affect the preview layout.
- `npm audit`: 0 vulnerabilities after updating the test-only Vitest package from vulnerable 4.0.15 to patched stable 4.1.12 (Node 24 engine-compatible). `npm audit --omit=dev`: 0 vulnerabilities. No forced dependency upgrade was used.

## Limitations and Phase 3 handoff

This is a foundation preview, not a production customer page or role dashboard. API contracts cover current branch and availability reads only; data fetching journeys are deferred. Dialog is a presentational primitive, not yet wired to an action. Browser token/session strategy remains intentionally undecided. Presence/connection preview is illustrative and does not connect to the WebSocket service. Phase 3 can begin only after review approval and should implement actual product flows against the existing backend/OpenAPI without inventing unsupported endpoints.
