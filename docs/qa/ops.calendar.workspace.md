# Calendar Workspace Restoration

Classification: RESTORATION / DEFECT CORRECTION. Date: 2026-12-15.
Existing feature identities: `ops.calendar.navigation`, `ops.calendar.block`,
`ops.calendar.price_override`. Branch: `codex/calendar-operational-20261215`.
Starting revision: `098d7166d5598299673a0264e253c4ea8b33576c`.

## Scope and Architecture

The owner authorized reuse of the existing calendar worktree and preservation of
all canonical owner edits. The object is the existing booking calendar, including
its handoff to the existing reservation form. No new booking model, schema,
authentication mechanism, payment flow, or release framework was introduced.
`BookingCalendarService` reuses the physical-inventory service. Controllers
validate/authorize mutations and return authoritative state. Frontend domain
projections own presentation calculations; React renders them.

Changes repair the bounded responsive grid, keyboard/touch controls, async retry
and stale-response handling, actual block/price forms, permission enforcement,
physical-unit projections, selected-room status, unique counts, and civil dates.
New Booking now preserves property/dates into the existing request form instead
of creating an AvailabilityBlock. Fake hourly availability and non-saving settings
were removed. Feed configuration is not presented as verified synchronization.

## Execution and Results

| Check | Actual result |
| --- | --- |
| Backend focused calendar/reservation slice | 55 passed (26 new calendar workspace tests + 29 existing) |
| Complete bookings suite, final run | 484 discovered; 479 passed, 5 existing opt-in browser skips; 0 failures/errors; 11.388 s |
| Frontend domain/layout regressions | 14 passed, 0 skipped |
| Django system check | PASS |
| Migration drift | No changes detected; no calendar migration added |
| `npm run build:django` | PASS; existing non-breaking `stay-6br.jpg` and chunk-size warnings retained |
| Actual isolated Django browser at 1440 / 834 / 390 | PASS: populated grid, no document overflow, stable controls, no console errors |
| Month / Week / Day | PASS: 126 / 21 / 3 cells for the synthetic January 2038 fixture |
| New Booking handoff and actual form POST | PASS: selected G-102, Jan 14-15, NEW inquiry persisted |
| Synthetic inquiry financial state | 0 payment holds, 0 deposits, 0 invoices; no email sent |
| Block / nightly rate create and remove | PASS; combined row reflected the component block; test additions removed |
| Read-only staff | PASS: disabled controls and backend 403/CSRF regression coverage |
| List / Rooms | PASS: component records retained under combined filter; selected room's own night status |
| Analytics | Route/real-record rendering smoke only; not an independent audit of every analytics metric |

The five skipped tests are existing opt-in browser harnesses, not a claim that
browser testing was executed by that suite. Calendar browser execution was
performed separately in the Codex pane against the actual isolated Django app.
The fixture used synthetic records, local-only sockets, in-memory email, no
financial/agent keys, task-local SQLite/media/lake, and disabled Drive sync.
Three confirmed fixture bookings remained; the UI-created NEW inquiry did not
consume inventory. Its configured pricing snapshot is not a financial hold.

## Visual Evidence

Before is an actual canonical-local capture, cropped to exclude the owner header.
After images are actual isolated application captures with synthetic identities,
not mocks and not production deployment evidence.

### Before: mobile date stack

![Actual canonical calendar before layout correction](evidence/calendar-operational-2026-12-15/calendar-before-390.jpg)

### Full candidate: desktop, tablet, mobile

![Isolated calendar at 1440px](evidence/calendar-operational-2026-12-15/calendar-1440.jpg)
![Isolated calendar at 834px](evidence/calendar-operational-2026-12-15/calendar-834.jpg)
![Isolated calendar at 390px](evidence/calendar-operational-2026-12-15/calendar-390.jpg)

### Existing reservation form handoff

![Selected property and dates](evidence/calendar-operational-2026-12-15/calendar-handoff-390.jpg)
![Actual reservation form prefill](evidence/calendar-operational-2026-12-15/calendar-reservation-prefill-390.jpg)
![Created payment-free NEW inquiry](evidence/calendar-operational-2026-12-15/calendar-created-inquiry-390.jpg)

### Night-based room projection

![Selected G-102 night states](evidence/calendar-operational-2026-12-15/calendar-rooms-390.jpg)

## Actual Canonical Local Boundary

Only the CSS-only increment `e19ed844a9a997e73755dc3f5c3a8acc731ed1f3`
was fast-forwarded into the canonical checkout, using umask 077. Actual browser
checks at 1440, 834, and 390 showed bounded layout without document overflow and
no console errors. Backend and JS were not activated. The owner edit fingerprint
remained unchanged, and checked source/CSS/JS modes remained 0600.

The canonical worker still runs the existing backend against schema 0033 while
accepted pending booking work requires 0034. The pre-existing local migration and
recovery qualification gate was not bypassed. Therefore full functional-calendar
acceptance on the actual canonical site is **BLOCKED**, despite isolated PASS.
The serving release marker remains `release/2026.12.12-3` / `cb1b89e`.
No production inspection, activation, financial provider action, or Stripe work.

| Served artifact | SHA-256 |
| --- | --- |
| Actual canonical and candidate CSS | `3d01b4087775d4cf61ee26dcd2215c2c0afad3d4a3b34c93a43f2ea69a610359` |
| Functional candidate JS | `1e21f7daa0c857fad82c4fddc8845798eaca9cddab6e46d9418893f0c0d60895` |
| Actual canonical JS, unchanged | `8989cd68f0cfbc9f7a8434ead0fb9e11590bca1f6fd7a7e2c914f64a25cade8e` |

## Test Isolation Incident and Correction

An initial localhost fixture used default cookie names, causing the canonical
browser session to sign out because cookies are host-scoped across ports. The
fixture was stopped and assigned distinct QA session/CSRF cookie names. The owner
session was restored through normal Google sign-in using the existing identity,
then remained signed in across subsequent QA login/logout and read-only-role
checks. No authentication source, credentials, Workspace account, or business data
was changed. This session side effect is disclosed rather than omitted.

## Earliest Unfinished Gate

Independent candidate review and the already-open canonical-local migration/
recovery gate precede full backend/JS activation. Reuse that existing release
work; do not create another framework. Actual-local end-to-end confirmation and
separate production authorization remain unclaimed.
