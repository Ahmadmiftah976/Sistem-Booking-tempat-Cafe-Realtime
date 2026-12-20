# Milestone 6 Phase 3A — Public Experience & Cafe Discovery

## 1. Overview

Phase 3A adds the public CafeSeat landing page, cafe directory, and public branch detail. Its acceptance status is **Accepted with Known Limitations**, reflecting desktop review acceptance and the outstanding mobile and interaction evidence listed below. The implementation reads public API data and does not add booking or payment behavior.

## 2. Design direction

The visual direction is **Cafe timetable, with a warm editorial margin**: warm paper surfaces, graphite text, canopy green accents, editorial spacing, and indexed directory rows. The pages reuse Phase 2 tokens in `frontend/src/app/globals.css`; headings use Newsreader and interface text uses Schibsted Grotesk from the root layout. The public page styles are in `frontend/src/app/public.css`.

Unverified Unsplash references were removed. The hero and branch visual areas use CSS illustration; they are illustrative atmosphere and do not depict actual CafeSeat branches.

## 3. Routes and page behavior

| Route | Implementation |
|---|---|
| `/` | Editorial hero, search entry point, up to three featured active branches from the API, “how it works” section, and footer. Search navigates to `/cafes?q=…`. |
| `/cafes` | Loads organizations and branches, lists active branches, and provides queryable directory results with empty and API error states. Error state includes retry. |
| `/cafes/[branchId]` | Loads a branch by ID and its available menu, presenting branch name, address, timezone, menu descriptions, and prices. A missing/inactive branch uses the not-found response. |

Booking, availability selection, checkout, and payment are outside this phase.

## 4. Component architecture

Public-specific components are `SiteHeader`, `SearchForm`, `RetryButton`, and `DiscoveryResults` under `frontend/src/components/public/`. Discovery filtering is a client component; page data loading and the landing/detail pages are server-rendered. `frontend/src/lib/api/public.ts` wraps the Phase 2 `apiRequest` client and declares organization, branch, and menu response types. Existing shared UI primitives remain in `frontend/src/components/ui/`.

## 5. API integration

The API client uses `CAFESEAT_API_BASE_URL`, falling back to `http://127.0.0.1:8000`. Requests use the shared no-store, timeout, and normalized error behavior. The public routes require no bearer token, according to runtime checks performed by the user.

| Method and path | Use | Response fields consumed |
|---|---|---|
| `GET /api/v1/organizations` | Resolve organization labels in directory and branch detail | `id`, `name`, `is_active`, `created_at` |
| `GET /api/v1/branches` | Complete directory dataset and landing featured list | `id`, `organization_id`, `name`, `address`, `timezone`, `is_active`, `created_at` |
| `GET /api/v1/branches/{branch_id}` | Branch detail | Same branch fields |
| `GET /api/v1/branches/{branch_id}/menus` | Available catalog for detail | `id`, `branch_id`, `name`, `description`, `price`, `is_available`, `created_at` |

The API schema also contains fields not currently shown (such as IDs and creation timestamps); these are not customer-facing page content. Development data verified by the user consisted of 2 organizations, 3 branches, and 3 menu items for the Losari example branch `fb629c5c-7b3a-59b7-90e0-51488745307d`. These are development records, not production catalog claims.

## 6. Search and discovery

`GET /branches` returns the loaded branch dataset; the frontend joins active organization names by `organization_id` and filters active branches. `DiscoveryResults` performs case-insensitive client-side matching over organization name, branch name, and address. The `q` query parameter is retained in the URL. The source endpoint has no keyword search or pagination contract, so results are only complete for the dataset returned by that request. No unsupported ranking, availability, operating hours, or rating is presented.

An empty dataset produces no branch rows; a query with no matches has a dedicated empty-result message and clear-search link. API failure preserves navigation and displays a retry action.

## 7. Rendering and state behavior

Landing, directory data loading, and branch detail use Next.js Server Components and the shared server API client. Directory search uses a Client Component and URL query parameters. The directory is dynamic and requests fresh API data. The directory has an explicit error/retry state. The branch detail currently propagates non-404 API failures rather than rendering a dedicated inline retry state. No fake success data is substituted when the API is unavailable.

## 8. Visual and responsive implementation

The pages use editorial typography, numbered rows, restrained dividers, and warm surfaces. Layout breakpoints reflow the hero, directory, menu, and footer for narrower viewports. The visual block is CSS-only and has no external image source, photographer attribution, watermark, or image license dependency. Decorative CSS is hidden from assistive technology where appropriate; it is not represented as a real branch photograph.

## 9. Accessibility

The implementation uses semantic headers, navigation, main content, sections, forms, labels, headings, and links. Inputs have associated labels; focus-visible styles are provided; search is keyboard-submittable; reduced-motion preferences are respected. Contrast pairs are recorded in `frontend/scripts/contrast-pairs.csv` and computed by `frontend/scripts/contrast_audit.py`.

## 10. Testing and verification

The following latest regression run was performed after the lint and CSS-illustration changes:

| Check | Result |
|---|---|
| `npm.cmd run typecheck` | Passed |
| `npm.cmd run lint` | Passed |
| `npm.cmd run test` | Passed: 8 tests across 2 files |
| `npm.cmd run contrast` | Passed: 23 pairs; normal text minimum 4.5:1, large text and relevant boundaries/focus minimum 3:1 |
| `npm.cmd run build` | Passed; `/`, `/cafes`, and `/cafes/[branchId]` included in route output |
| Public API HTTP checks | User verified anonymously: organizations (2), branches (3), Losari detail, and its menu (3). Codex did not repeat a successful runtime integration in its environment. |
| Browser review | User reviewed desktop screenshots in Chrome on Windows and accepted desktop presentation. |

The API checks and visual screenshots above are user-provided verification, not claims of Codex having reproduced those checks. During Codex’s later attempt, the local API and frontend localhost were inaccessible from its execution environment.

## 11. Visual review evidence

The user reports desktop screenshots reviewed for the landing page, cafe discovery, and Losari branch detail; desktop review was accepted. The screenshots were supplied for review and are not recorded as repository artifacts. Full mobile review was skipped by user decision. The CSS illustration replacement has not received separate independent visual review evidence.

## 12. Known limitations

1. Full mobile visual review has not been performed; responsive behavior is implemented but not certified by that review.
2. Search interaction does not have a separately documented end-to-end browser test.
3. The replacement CSS illustration has not received an independent visual review.
4. The checked catalog came from development data, not production data.
5. There is no backend keyword search or pagination; client search covers only the loaded branch dataset.
6. Branch detail lacks a dedicated inline retry/error view for non-404 API failures.
7. Booking, availability selection, authentication, checkout, and payment are not implemented here.

## 13. Acceptance status

**Accepted with Known Limitations.** The three core public routes and API-backed presentation were accepted, with desktop screenshots reviewed by the user. Mobile review, separate search interaction evidence, and independent review of the CSS illustration remain outstanding.

## 14. Phase 3B handoff

Phase 3B may address customer authentication/session, availability and table selection, booking menu quantities, checkout, simulated payment, and booking detail/history. These are future scope and are not implemented or claimed by this document.

## References

- [UI and navigation](08-ui-and-navigation.md)
- [Milestone 6 UI/UX specification](21-milestone-6-ui-ux-design-specification.md)
- [Milestone 6 Phase 2 frontend foundation](22-milestone-6-phase-2-frontend-foundation.md)
