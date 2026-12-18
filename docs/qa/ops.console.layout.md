# MLADIS operations console: responsive workspace verification

## 2026-12-18 | ops.navigation.sidebar / ops.console.layout | Local navigation

Implementation 3f659930b360861eba12bf4a75cf6e97721cf00e; canonical local fa9df4341b6658408c8a6fdd409592ffbf0c7ab6; revert only the scoped files from 9e9ecbc0d89c42638ea47b8ff9e9f64c22c5afc7 after checking owner edits. No schema, production, or financial change. Local Gmail status-copy difference retained. Gunicorn health 200, four served script hashes matched the build.

- Run bookings.test_sidebar with MLADIS_SIDEBAR_BROWSER=1 in the isolated browser environment. Start signed in at Workboard; traverse Command Center, Reservations, New reservation, Calendar (grid/List/Rooms/Analytics), Guests, Maintenance, Payments, Deposits, Reports, FairAgent, Properties, Settings and Admin. Exercise filters, property tabs, four settings sections and Back/Forward. At 1440/834/390: 60 route observations, no document requests after initial entry or uncaught JS errors, Admin offsets restored. Separate browser cases cover details, filters, downloads and editing with synthetic records.
- On actual loopback in the existing Codex tab visited all 17, including Workboard from Maintenance. Back returned to the same order. One early pointer click on Reservations timed out during menu navigation; keyboard and expanded pointer recheck passed. Left original Administration open. Zero console warnings/errors observed.
- Initial reused DB had stale Maintenance references; fresh run 77/78. Guests measured 1262px before settling at 390px; added load wait, same assertions passed on focused rerun across all three sizes. Separate isolated Gmail pipeline browser 1/1; frontend 35/35 after updating mixed order labels; build:django and Django check passed. Existing image resolution and size warnings remain.
- Navigation only: authorized same-origin GET workspaces, not Django site administration, OAuth, downloads, financial writes, unsaved drafts or arbitrary POSTs. Native fallback for redirects/errors; in-memory history offsets, not persistent draft storage. No claim of frame-by-frame visual continuity or real provider verification.

Evidence: MLADIS_ops_console_navigation_3f65993.json, SHA-256 a58fb8db58ea523255cad576f77589181ec0e7e995515b745c7564a1470fa8c2.

## 2026-12-16 | In-console Back | LOCAL VERIFIED

Canonical local `a2d39f3995815568b6332dd85f4de321794ee56b`, implementation `3f5062da14251e525815ee235be67e136cb07e3e`. Both shells use one script. Back traverses only a marked previous same-origin console GET; otherwise it selects a parent or disables at the dashboard. Nested ledger offsets share the GET marker; pagehide replaceState lost preceding markers in the initial consecutive-Back test. No guarantee for unsaved form state.

Signed-in local at `880843c3ae8b3acb558ecf4f4f421344a2ac7eee`: 1440/834/390, Calendar Analytics -> Airbnb Paid page 2 -> page 1 -> Direct, zero viewport overflow. Follow-up CSS for reduced-motion sidebar focus (earlier intermittent keyboard timeouts) verified by served hash and unchanged isolated browser assertions. Final combined: 21/21 Django including 24 sidebar route/size combinations and touch; 35/35 Node. Django check and build:django passed (existing stay-6br runtime and size warnings). Private backup verified; owner index, edits and modes preserved. Recovery: restore only the scoped paths from `8e7fa3034af63d8ac3d8fe9104dcd29209636d56` after drift check; no data rollback. No production.

[Protected receipt](https://drive.google.com/file/d/1iIX9SYxo6RPj91tQp1D4XgEqjwM7nRUJ/view), 1464 bytes, SHA-256 `2fa11f47e4cf12908d1c080c8a35498b234003a097bd4b962db41a08abdca6d5`, five named users only.

2026-12-16 | Canonical local only | Application `cdf9b47d31f5252ed31bc603ac7bca0bbf10e7a1` on `fc469f587b6704f45869d51824f1e7fd9a073816`. No production deployment or data migration.

## Existing feature bindings

`ops.dashboard.load`, `ops.guests.workspace`, `ops.maintenance.workspace`, `ops.payments.workspace`, `ops.deposits.workspace`, `ops.reports.workspace`, `ops.fairagent.workspace`, `ops.properties.workspace`, `ops.settings.workspace`, `ops.admin.workspace`, `ops.tasks.workspace`, `ops.reservations.workspace`, `ops.calendar.navigation`. This is a presentation correction across existing workspaces, not new feature acceptance.

## Reproduce

1. Sign in locally as an authorized operator. On each route below resize the same tab without reloading: 1440x900 -> 834x1112 -> 390x844 -> 320x680 -> 1140x730 -> 1280x620 -> 1440x900. Wait for the real page content. Compare document width/height with the viewport and the main pane's scrollWidth with clientWidth.
2. At 390x844 focus the main landmark and press End; repeat inside each populated records region. Expect the active region to reach the bottom within one CSS pixel and the browser to remain at Y=0. Tabs can scroll independently. Calendar and Reservations keep their existing specialized panes.
3. Select one existing record (no edits) in Guests, Maintenance, Payments, Deposits and Properties. Repeat at 390, 320, 834 and 1440px. Check the profile/messages, work-order timeline, status, payment details and listing panel. Visit the four Settings sections at 1440, 834, 390, 320 and 1140 without saving.
4. From frontend: `npm run build:django`; `node --experimental-transform-types --test tests/calendar-domain.test.cjs tests/calendar-layout.test.cjs tests/reservations-layout.test.cjs tests/reservations-domain.test.mjs tests/ops-layout.test.cjs`.

## Browser evidence

Before: browser-level vertical overflow at 390px included 380px on Guests, 1,871px on Payments and 2,860px on Admin. Record widths, hidden headers and selected details were also checked separately. A nested three-column work-order grid initially clipped the timeline even after the outer card fit; the narrow grid now stacks.

| Workspace under /ops/ | Resize sequence | End / scroll range at 390px | Nested table End / range |
|---|---|---|---|
| dashboard | PASS | 1813 / 1813 | - |
| customers | PASS | 38 / 38 | 1889 / 1889 |
| maintenance | PASS | 326 / 327 | 1961 / 1961 |
| payments | PASS | 539 / 539 | 2464 / 2464 |
| deposits | PASS | 474 / 474 | 1605 / 1605 |
| reports | PASS | 1750 / 1750 | 253 / 253 |
| agent | PASS | 1698 / 1698 | - |
| properties | PASS | 9 / 10 | - |
| settings | PASS | 759 / 759 | - |
| admin | PASS | 3420 / 3420 | - |
| workboard | PASS | 965 / 965 | - |

Reservations, New reservation and Calendar (default, List, Rooms, Analytics) passed the same resize sequence. Alternate routes guests, legacy-dashboard, legacy-reservations, legacy-reports, stays and listings resolved to the expected views. Across 23 paths and seven sizes including return to desktop: 161/161 with zero document overflow on either axis and zero main horizontal overflow. Selected panels 20/20, Settings 20/20. No browser console errors in the final QA tab. The original Guests tab was refreshed and checked at 817px. These are layout and keyboard checks, not certification of write actions, financial operations, individual receipt documents, separate OAuth diagnostics or Django administration.

35 tests passed, 0 skipped. TypeScript and Vite passed with existing runtime stay image and chunk-size warnings. Served SHA-256 JS `84f78ee088a92050cabf0c32360e6f1c4a38e952c0f547ebce835a4c23ec100b`, CSS `cb7de6171af81d8f70b06b79d67553fc1d448088341f5887cc9f23696c88098d`. Private local backup and receipt verified before local updates; checkout edits and modes preserved. To revert use the established local restore procedure with pre-change revision `f52f0a621038254c07db6475d391abf0b782bbe7`, verifying the owner diff and served assets; no data restore is needed for a presentation rollback.

[Restricted browser metrics](https://drive.google.com/file/d/1jC5mMtT3p9IcNtEBqu0nGzNvZx7eSeSG/view) | 3541 bytes | SHA-256 `3dffc6f4eed729ca93f7292cf7db027e4c5f88d0657f59672e0485c3303503e3` | five named users, no link grant. No guest, payment or session data in this evidence.
