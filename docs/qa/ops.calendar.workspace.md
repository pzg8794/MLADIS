# Calendar Workspace Restoration

## December 16 - v3: real Airbnb feeds and hourly local update

Supersedes the v2 missing-link status. [Code](https://github.com/pzg8794/MLADIS/commit/29b00f9b8f1175dd81877ed4a7de8aa6b9cef934)
and [operations](../admin-business-calendar.md). Protected [v3 receipt](https://drive.google.com/file/d/1o2PtZ86ALk29yjYmwqaKpbtniHWGB5Dc/view)
09552a42544256c5bb7ce701fbaa4141c6d9fb3d8ae483df5c2e2431842113ea
(2302 bytes; owner and four named writers). No feed links in Git or Drive records.

- Actual host page IDs matched all three stays; fourth listing excluded.
  Older URL validator missed token-only exports. First two local attempts
  crashed the forked process before committing. Disabling ambient proxy use
  alone was insufficient. Darwin getaddrinfo crash resolved by isolated exec
  with private stdin. Existing block identity, permissions and CSRF retained.
- Codex pane: connected each export and clicked Update calendars. Each
  imported timestamp advanced. Independent iCal reread matched all active
  local ranges including the empty feed; a combined closure blocked both
  apartments. These are unavailability signals, not confirmed revenue.
  Google Calendar: three named subscriptions still checked after navigating
  back to the Agent's week. Current-week events visible for populated feeds.
- Local launchd RunAtLoad exited 0 on all three; 3600-second interval read
  back. Timestamps advanced with identical IDs, ranges and update times.
  Initial run verified, not a guarantee of future uptime. No reverse sync.
  Collected and prepared Drive hashes matched. Mined references unchanged.
- 50 focused Django tests and 15 frontend tests passed; build:django passed
  with existing stay-6br and chunk warnings. Week grid: 21 cells at measured
  1439/834/390 CSS pixels; no document or cell overflow. Improved price
  hierarchy, today marker and distinct closed nights. Both local health
  paths and served JS/CSS verified. Prior owner changes preserved; private
  receipts retained. No production change, migration or Stripe activity.

## December 16 - rates, Airbnb and Drive, v2 (canonical local)

Supersedes the unconfigured rates and mirror status below. [Runbook](../admin-business-calendar.md)
and [object](../architecture/booking-neuron/ops.calendar/index.json).
Implementation [0c2ac12](https://github.com/pzg8794/MLADIS/commit/0c2ac1204bb7218a365a4f069da9328a6fec5166)
plus [ee53327](https://github.com/pzg8794/MLADIS/commit/ee5332738b526f43946d7d4a1992ef81269d972b) for one-click Update calendars.
No production, Stripe, migration, historical server or checkout price changes.

- Backup before activation: existing archive verifier, SQLite quick_check and
  receipt recheck passed. Restricted [receipt](https://drive.google.com/file/d/1fcwzPklOwmh9BAqh45nvgyQ9aYvtAprb/view)
  SHA-256 f57f8bc4fe39a43b39cb786df2921a514d73e75dc347efd6abc34a3f2f1e74bb,
  2164 bytes, owner and four named writers. Private local recovery directory
  under ~/.mladis-private-backups identified in receipt; includes before.env,
  checkout.json, runtime archive and verification receipt. Never publish it.
- Port 8000: exact 26-path delta including prior v1 docs from ffb00ef.
  LocalCheckout checked index, prior bytes and owner changes, preserved
  existing modes, staged edits and untracked state. Runtime-only launcher
  reused the tunnel. Both health checks passed; served JS/CSS hashes matched
  the committed assets in the receipt. Historical 8001 workers untouched.
- Isolated Django 47 focused passed. First broader runs exposed sandbox
  runtime_datastore write denial and missing static manifest. Used temporary
  data directory and collectstatic in scratch; final bookings run 491 total,
  486 passed, 5 skipped, 0 failures. System checks clean; no migration drift.
  Frontend calendar domain/layout 15 passed; build:django passed (existing
  stay-6br and chunk size warnings). Run bookings.test_calendar_sync plus
  bookings.test_calendar_workspace and the calendar tests in bookings.tests.
- Existing signed-in Codex pane: 1440/834/390 week grid and settings, 21
  cells, no document overflow. G-101/G-102/G-All $50/$50/$100 defaults.
  Update calendars opened three disconnected controls. Invalid non-Airbnb
  URL rejected. No stored export links; live retrieval NOT TESTED.
  Synthetic tests: scoped URL/redirect, malformed calendars, CSRF, permissions,
  stale update, idempotent refresh/removal, manual preservation, exclusive
  checkout, shared inventory, privacy, skip unchanged and rollback suppression.
  Batch test: one failure did not prevent another update, duplicate and
  disconnected entries skipped.
- Mirror: forced initial upload, then genuine local one-night G-101 override
  on an empty 2027-06-23. Observed changed protected prepared SHA-256 before
  deleting only that override. No repeat command needed. Verified zero test
  rows, restored base rate, initial fingerprint, both Drive IDs/bytes/hashes,
  one owner and four named writers, sent state and no pending work. Drive
  quota errors on readback resolved with bounded retries. 1,095 nightly
  rows across three products, not independent inventory. See v2 receipt.
  Next: link actual Airbnb exports privately, compare dates and refresh twice.

## December 16, 2026 - canonical local PASS, production NOT TESTED

Supersedes the local HOLD below for this incident only. [Calendar index](../architecture/booking-neuron/ops.calendar/index.json)
and [restricted verification receipt](https://drive.google.com/file/d/1t_ffk3Wf38nz0YFYI1ejLxOpRni6DSgp/view?usp=drivesdk) link the same three ledger IDs.
Receipt SHA-256: `f962aadc946eebdfbb0508dc86abf89281e1200589bdc8ca73c39633d82e0cfe` (4558 bytes).

- Root cause: after worker replacement the deployed model expected reviewed_quote;
  the local SQLite database was still at 0033. Health alone masked a calendar API 500.
  Earlier shared-writer assessment corrected: the old checkout's default symlink
  exists but running 8001 uses legacy_settings and separate synthetic 0027.
  Observed historical response header, health and unchanged worker pair.
- Viber accepted a single-owner local exception only. The initial and post-drain
  SQLite Backup API archives passed the existing private verifier. A private copy
  received only 0034. Compared previous columns across 55 tables including sessions;
  FK and integrity checks passed. No destructive reset, migration of original
  bytes or owner edit replacement. Source and index transition limited to the
  exact 22-path direct child [ffb00ef](https://github.com/pzg8794/MLADIS/commit/ffb00efde7221329350a3297f1c090eb53bc9113).
- Tested same-volume swap and reverse before draining. Paused local tunnel ingress,
  stopped 8000 gracefully, rechecked fingerprints and no observed open handles or
  sidecars. Exchanged closed files atomically, retained the original inode in
  private recovery storage and verified both identities. No admin authority or
  kernel writer exclusion claimed. Keep 0034 after new writes; never swap a
  stale backup over them. No tag or change to the prior release marker.
- A first isolated check lacked a static manifest. Actual local configuration
  and isolated collectstatic/read-only retry passed. Canonical write-denied readiness
  passed. Runtime-only launcher skipped setup. Served JS/CSS matched the pinned
  bundle. The first tunnel probe failed; repeat contract and HTTPS 200 passed.
- 14/14 isolated calendar API tests passed. Actual signed-in pane: API 200,
  Calendar, List View, Rooms and Analytics opened. 1440 month G-101, 834 week
  G-102, 390 day combined: no document overflow, selection and next-day checkout
  links correct. Mobile opened the prefilled reservation form without submission.
- Local synthetic G-101 block 201: G-101 and combined blocked, G-102 available.
  Remove 200. Price override 201: G-101 only. Remove 200. UI restored and DB
  checked for zero remaining test rows. No provider, payment or production test.
- Default prices are absent locally. Do not infer zero. Drive collection metadata
  is historical; prepared data is a December local snapshot, not a live replica.

## Local activation follow-up - December 15, 2026

The owner expressly authorized backup and canonical-local activation; no
additional generic owner GO is needed. Application remains exact `ffb00ef`.
Existing tooling was extended narrowly at
[`76984325dfe1a47b4b25be2f444ae07c41282a0f`](https://github.com/pzg8794/MLADIS/blob/76984325dfe1a47b4b25be2f444ae07c41282a0f/docs/qa/ops.release.code_only.md#december-15---exact-calendar-profile-compatibility-native-authority-absent)
to accept the exact calendar source, while retaining the original32673 profile,
private-readiness boundary, backup, identity, native-control and recovery gates.
24 distinct isolated cases passed (23-case wrapper178.598s plus final3-case
focused33.492s, two repeated). Actual calendar controller interruption/recovery
preserved newer synthetic data. Independent source review found no material
issue; execution remains worker-attested, not Viber acceptance.

Actual starting HEAD remains `e19ed84`, worker7733/61586 and serving marker
`release/2026.12.12-3` unchanged. A new authorized private online backup
`mladis-runtime-20261216T042308Z.tar.gz` is270742bytes, SHA256
`1006b879bf3053a59502473982e8c8f06f1006fe4f8ff01e7fa490dbea84bb4f`.
Extracted integrity_check passed, schema0033 and absent reviewed_quote confirmed.
Owner/staged/untracked recovery and byte-equal private configuration/identity
were retained0700/0600. Raw backup stays outside shared QA. This is not a fenced
maintenance receipt. Existing owner fingerprint and all checked600 modes match.

**Actual activation remains BLOCKED, not completed.** The existing native
adapter supplies only an abstract maintenance authority and same-UID disposable
fixture, not a real installed host controller. `sudo -n -l` requires a password.
No authority-backed storage/admission/runtime binding exists to inject into the
existing migration gate. A cooperative lock or stopping Gunicorn cannot be
silently promoted to the previously required native host exclusion.
No migrate, source staging, worker reload, account/ACL/storage change, release
tag, provider call or production contact occurred. Post-activation desktop,
tablet and mobile tests were not possible and are not claimed from prior
isolated screenshots. Both local health URLs remained healthy.

Viber receives the exact missing native-administrator binding decision, rather
than another application rewrite or generalized infrastructure prototype.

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
