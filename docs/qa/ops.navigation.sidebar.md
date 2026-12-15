# Shared Sidebar Hover Verification

Feature: `ops.navigation.sidebar`.
Classification: restoration / interaction defect correction, not a redesign.
Current application: `6889f5261b6cb5fbff290875b2f9e4ea00fa7bee`.
Original hover restoration: `fe05bd2441ed48519698151a451126e19726e417`.
Baseline: `8c5fd4f8f04454667cdaaf71664a22788526d1ab`.
Date: December 15, 2026, America/New_York.
State: LOCAL OWNER ACCEPTED; deployment AUTHORIZED but RELEASE PREFLIGHT BLOCKED.

## Sidebar-only release preflight

Piter accepted the local result and explicitly authorized deploying ONLY the
sidebar fixes, then verifying at100% zoom on desktop/tablet/mobile and checking
local parity. No repeat owner deployment confirmation is required. This does
not authorize unrelated feature promotion or bypassing the release contract.

### Actual baseline established

Strict known-host SSH with an existing identity reached the documented production
VM. Host/user/service and release metadata were read only; no database, environment
secrets, backup, serving file, service or scheduler was changed.

- Production service: active; public `/healthz`:200 / `ok`.
- Production release: `release/2026.12.12-3`.
- Production SHA: `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`.
- Rollback recorded by production: `release/2026.12.12-2`.
- Production source JS SHA-256:
  `0de8ff65ee5ac75828fbfa9a9fd9d5fbd2115baf37ef63f89f124a64a8287fca`.
- Production source CSS SHA-256:
  `8d026f88a4ac9ee6ca65d6a200ae3c7be56d17eb426e5f5a19a5a44fea70c9d8`.
- Canonical local: `d64137c15c619cf00bb8eab8e051e0b1e7c699c6`, with the
  accepted sidebar application `6889f5261b6cb5fbff290875b2f9e4ea00fa7bee`
  and pre-existing owner changes/staging. Formal local release marker is NOT
  evidence that local source matches production.

Initial cloud API inspection lacked instance-read permissions. Existing strict
SSH access succeeded without changing the active cloud account, credentials,
host trust or infrastructure; access recovery is NOT the release blocker.

### Concrete failed release gate

The local branch has unrelated unreleased ratings/public presentation,
reservation-entry/workspace and sign-in changes. Comparing the exact production
SHA to local confirms different forms/services/views/routes/settings/templates
and compiled bundles. Shipping current `app.js`/`app.css` or using the standard
whole-app installer would violate the owner's sidebar-only instruction.

The documented code-only pipeline was inspected through exact packaging/tooling
source `6ea725ecca298908a4b287265de2a640872ca7d9`. Its pinned profiles do not
admit this mixed sidebar payload (the server-rendered base template plus paired
JS/CSS assets). There is no revision-matched sidebar-only release profile or
qualified candidate based on the actual production baseline. Calling the
ordinary installer would additionally run migrations, dependency installation
and account/provider provisioning; it was NOT invoked. No profile guard was
changed or bypassed. Existing maintenance/preservation qualifications were not
represented as live-ready merely because fixture tests exist.

### Earliest incomplete stage and next bounded action

Release packaging/tooling qualification, not application redesign. Isolate only
the accepted navigation source changes onto the verified production baseline;
preserve production's unrelated header links, public pages and booking behavior.
Generate the paired bundles from that source, qualify one exact existing-runner
profile for the template/assets, and rehearse activation/rollback/recovery before
tagging or activation. Keep canonical local/owner work intact. Viber has been
asked for the minimum compatible release path, not another framework.

No release tag, fresh runtime backup or deployment was created under this failed
preflight. Both environments remain unchanged by this release attempt. Actual
live sidebar100%-zoom checks and sidebar release parity are BLOCKED/NOT TESTED,
not PASS. The accepted local result remains available; production remains on its
established baseline. Stripe HOLD. Same Git master/ledger and protected Drive
binding carry this disposition; no competing tracker.

## Normal-zoom and short-height layout correction

The owner reported that navigation was usable only at67% zoom. This was a real
CSS inheritance defect, not an instruction to shrink the browser. Between921px
and1180px, an older `.modern-admin-sidebar nav` rule supplied FOUR grid columns
to the 248px overlay, clipping labels into narrow cells. At<=920px, legacy grid
layout plus `max-height:min(58vh,560px)` and hidden scrollbars wasted available
height. Previous width-only checks did not assert readable rows or reachability
of every navigation item.

Restoration stays in the shared View stylesheet: explicit flex-column sidebar,
single-column/start-aligned content-sized navigation rows at every breakpoint,
non-shrinking brand/footer, full remaining-height scroll area, thin scrollbar,
and no horizontal overflow. Existing mobile footer visibility, row typography,
branding, routes, hover/keyboard/touch interaction and business behavior remain.
No new component, menu definition, auth or booking logic. Generated JS unchanged.

### Executed checks

- RED: captured the actual four-column corruption at1100x700 in the isolated
  Django app; new readable-row assertion FAILED before correction. Two tests ran,
  one contract PASS and one browser error; not counted as a successful run.
- GREEN: **35 targeted tests PASS, zero skips,44.509s**, all three browser opt-ins.
- Sidebar: four routes x six100%-zoom Chromium viewports:1440x900,1100x700,
  1001x700,834x700,390x640,834x480 =24 combinations, plus touch fallback.
- Every item has a readable full-width row (>=180px,40-54px high), unclipped
  label; actual wheel scrolling reaches and hit-tests the LAST item. No unused
  58vh cap. Existing hover/leave, keyboard/Escape, form/header hit targets,
  no-layout-shift, overflow and console checks PASS. Booking entry/workspace
  workflows at1440/834/390 remain PASS.
- Django system check PASS as part of this run; frontend build PASS with the
  unchanged known warnings. Existing0600 modes and owner changes preserved.

### Actual Codex application

Verified canonical Gunicorn cwd, graceful local worker reload, both health URLs
and runtime contract. Actual Admin at1100x700 and the visible New reservation
pane at1001x700 have228px single-column rows and a535px navigation viewport;
wheel scrolling reaches Admin (scrollTop~171). No console errors. These are
temporary CSS-viewport checks under the pane's retained zoom, not a claim that
the Codex zoom toolbar was changed. Normal100% browser execution is covered by
the isolated Chromium tests above. Temporary emulation/viewport overrides cleared.
The empty form's existing test option was retained, and no reservation submitted.

```text
JS unchanged c9df6eba5248947756435006577813596586ad9e2aaf506b4c8c630ca001cdd7
CSS          33ad0464d6d66de49cefdefb9796e1cf86ee97eeed95a51f2eb627e785d6a2f0
```

Source and served CSS match. Formal release marker unchanged; no production
deployment, provider, financial, learning or Stripe activity. Owner review pending.

### Before / after, public-safe synthetic evidence

[Full structured assertions](evidence/sidebar-normal-zoom-2026-12-15/sidebar-results.json).

![Before: corrupted four-column menu](evidence/sidebar-normal-zoom-2026-12-15/before-1100x700.jpg)
![After: readable original single-column menu](evidence/sidebar-normal-zoom-2026-12-15/admin-open-1100x700.jpg)
![After: Admin reachable by wheel scroll](evidence/sidebar-normal-zoom-2026-12-15/admin-scrolled-1100x700.jpg)
![Mobile: last item reachable](evidence/sidebar-normal-zoom-2026-12-15/react-scrolled-390x640.jpg)
![Short tablet window: last item reachable](evidence/sidebar-normal-zoom-2026-12-15/template-scrolled-834x480.jpg)

## Codex-pane inset target correction

The owner's subsequent report established a second issue beyond the historical
tab confusion below. Actual inspection of the CURRENT `/ops/admin/` inside the
Codex pane found a 14px-wide hover target: x=8 hit it, x=24 hit page content,
and hovering at x=28 did NOT open navigation. The previous successful extreme
edge checks did not establish that the target was comfortably reachable.

The bounded repair changes only the shared stylesheet and its generated CSS:
width 14px -> 32px, z-index 89 -> 59. The target now reaches farther into the
pane but stays beneath the existing command bar (z-index60), so it cannot
intercept its buttons. Normal writer, booking, auth, navigation data and
JavaScript behavior remain unchanged. The existing menu button retains click
behavior; no hover handler was added that could cover it with the opening menu.
Both console renderers inherit this same CSS. Coarse-touch suppression remains.

### Executed regression evidence

- RED: the new browser assertion failed on the previous 14px compiled target
  (`Embedded-pane hover target must reach 28px inside the page`). Two tests ran:
  contract passed; browser failed. This is reproduction evidence, not a pass.
- GREEN: **35 targeted tests PASS, zero skips, 28.530 seconds**, covering sidebar,
  reservation entry and Reservations workspace with all three browser opt-ins.
- Sidebar browser: Admin, Reservations, New reservation and server-rendered
  Properties at **1440/834/390** (12 route/width combinations), plus coarse-touch
  open/outside-dismiss at390. Open at x=28, leave, fast exit, pointer-focus,
  keyboard/Tab/Escape, click toggle, no layout shift/overflow/JS errors all PASS.
- Hit tests prove the widened target does not cover the leading edges of header
  controls or reservation fields. Existing booking flows pass at all three widths.
- Django check PASS. `npm run build:django` PASS; existing asset/chunk warnings
  unchanged. No schema change, providers, communications or real reservations.
- Generated JavaScript is byte-identical; only generated CSS changed. Existing
  source/static 0600 modes and owner-delta fingerprint preserved.

### Actual current Codex pane

Verified canonical Gunicorn master7733/cwd, graceful local worker reload only,
both health URLs and the existing runtime contract. Actual served CSS equals:

```text
JS unchanged c9df6eba5248947756435006577813596586ad9e2aaf506b4c8c630ca001cdd7
CSS          8b35403ae4425816eb55e0d4b6445461a20ae7f46d737e63a5f50464a1d95d0d
```

In the actual Codex Admin tab, the measured target is31.992px; x=28 now hits
the target and opens navigation. Pointer exit closes it. Actual embedded Admin
checks pass at measured1440/835/390 under retained zoom, no overflow or console
errors; temporary viewport override reset. Current New reservation in the same
pane also passes x=28 open/leave-close. Existing sessions retained; no new tab
or account. This is actual LOCAL development verification, not deployment or
owner acceptance. Formal release identity and production remain unchanged.

### Public-safe isolated visual evidence

These are synthetic fixture captures of the actual Django application, not
screenshots of private canonical records. [Structured results](evidence/sidebar-inset-2026-12-15/sidebar-results.json).

![Admin desktop open](evidence/sidebar-inset-2026-12-15/admin-open-1440.jpg)
![Admin desktop closed](evidence/sidebar-inset-2026-12-15/admin-closed-1440.jpg)
![Properties tablet open](evidence/sidebar-inset-2026-12-15/template-open-834.jpg)
![Properties tablet closed](evidence/sidebar-inset-2026-12-15/template-closed-834.jpg)
![New reservation mobile open](evidence/sidebar-inset-2026-12-15/react-open-390.jpg)
![New reservation mobile closed](evidence/sidebar-inset-2026-12-15/react-closed-390.jpg)

## Defect and bounded repair

The owner requested the established left-edge hover menu: open while hovering,
hide when the pointer leaves. The actual owner tab had `is-sidebar-pinned` and
the Unpin menu control before this fix.

Three causes were corrected in the existing View layer:

1. At <=920px, CSS changed the off-canvas menu into a permanently visible sticky
   header. It is now the same fixed 248px overlay, without shifting page content.
2. The edge hover target had no leave reset, and click-pinning/pointer-created
   focus could keep the menu open. Pointer exit now dismisses it, including rapid
   exit before the transition reaches the pointer. Explicit controlled visibility
   prevents CSS hover/focus from overriding a closed state.
3. Escape only worked when its event originated inside the React tree. A
   hover-open menu can leave focus on the document body. Document-level Escape
   dismissal and suppression of immediate hover reopening cover that case.

Both current renderers are covered: the shared React `DashboardLayout` and the
existing server-rendered `base_ops.html` View adapter. The authoritative
navigation definitions, routes, booking domain objects, auth, schema, pricing and
financial behavior remain unchanged. No business model or analytics/learning
pipeline was added for presentation state.

Keyboard access remains available through the menu button and ArrowDown, with
normal Tab navigation and Escape returning focus. Genuine keyboard focus is not
treated as pointer-created sticky focus. Touch users can open by tapping and
dismiss by tapping outside; the hover edge is disabled on coarse touch devices.

## Executed checks

- Focused navigation contract + browser run: 24 passed before the body-focus
  Escape addition. Final focused sidebar rerun: 2 passed after that correction.
- Final full bookings run with all three browser suites explicitly enabled:
  **382 tests passed, zero skips**, 60.284 seconds.
- Navigation browser: React reservation-entry and server-rendered Properties
  pages at **1440, 834 and 390px**, plus React coarse-touch fallback.
- Verified hover open, pointer leave, fast edge exit, pointer focus not pinning,
  click-toggle then pointer exit, keyboard/Tab/Escape, Escape while hover-open,
  fixed positioning, unchanged content bounds, no horizontal overflow, unclipped
  form inputs, and no browser JavaScript errors.
- Existing booking-entry and workspace browser suites passed at all three
  widths in the same final full run; isolated providers denied, synthetic data.
- Django system check passed. No model/migration changes.
- `npm run build:django` passed; existing stay-6br/chunk-size warnings unchanged.
- Owner changes/staging fingerprint and original 0600 modes preserved.

Earlier execution evidence is not hidden: the first browser harness accidentally
clicked the brand link during its pointer-focus scenario; its target was corrected
to menu padding. The first full run then exposed the real body-focus Escape
failure (381 passes, one browser error); that handler was corrected and the full
382-test run repeated successfully. Neither failed run is counted as a pass.

## Actual canonical local

Existing Gunicorn master PID 7733/canonical checkout and loopback binding were
verified; workers were gracefully reloaded, not provisioned/reconfigured. The
existing owner Codex tab was reused and its booking form was confirmed empty
before reload. No real reservations or financial actions were performed.

Actual pointer open/leave/closed behavior passed at 1440, 834 and ~390 CSS px
(389 measured under retained browser zoom), fixed overlay, no overflow, no JS
errors. Temporary viewport override reset and the actual form left open. Health
and served bundle verification passed. Formal release identity is unchanged;
this is local development activation, not a production release/parity claim.

```text
JS   c9df6eba5248947756435006577813596586ad9e2aaf506b4c8c630ca001cdd7
CSS  e2d970f013857c350314b40a5e02d4fc802a4ed3ee8bbdf2adc3fcbd5f9032e5
```

## Actual isolated application visuals

Synthetic operator only; built Django-served application, not a standalone mock
or production. Final run captured approximately 12:15 EST. Structured assertions:
[sidebar-results.json](evidence/sidebar-hover-2026-12-15/sidebar-results.json).

### Desktop open
![Desktop open](evidence/sidebar-hover-2026-12-15/react-open-1440.jpg)

### Desktop closed
![Desktop closed](evidence/sidebar-hover-2026-12-15/react-closed-1440.jpg)

### Tablet server-rendered open
![Tablet template open](evidence/sidebar-hover-2026-12-15/template-open-834.jpg)

### Tablet server-rendered closed
![Tablet template closed](evidence/sidebar-hover-2026-12-15/template-closed-834.jpg)

### Mobile open
![Mobile open](evidence/sidebar-hover-2026-12-15/react-open-390.jpg)

### Mobile closed
![Mobile closed](evidence/sidebar-hover-2026-12-15/react-closed-390.jpg)

## Records and cleanup

### Owner-tab follow-up, December 15 at 12:35 EST

The owner reported that refreshing Reservations and New reservation still
showed no change. Direct inspection found the selected Reservations tab was
the deliberately unchanged historical comparison at port 8001 (revision
`3f15dc4`, synthetic owner, read-only comparison label). The current New
reservation tab was already at port 8000 and contained the fixed controls.
The earlier handoff had left both generations open without making the active
runtime distinction clear enough.

Reused the historical Reservations tab by navigating it to the actual current
`http://127.0.0.1:8000/ops/reservations/`; no new tab, login, account or record
was created. Its New reservation link resolves to `/ops/reservations/new/`.
Direct pointer checks passed on BOTH current routes: left-edge hover opens;
pointer exit closes and makes the sidebar hidden. The current form had no
console errors. The actual canonical process cwd and both served asset hashes
still matched the application above. No additional application repair,
rebuild, restart, fixture test repetition or deployment was necessary.

Both current review pages remain open in the Codex pane; the historical
comparison page is no longer occupying that Reservations tab. Its repository,
runtime, source evidence and all existing owner work remain preserved.
This follow-up does not claim owner acceptance or production verification.

Same feature identity is recorded in the existing Git master/ledger and protected
Drive evidence binding. Viber informed, not used as another approval gate.
No new tracker, accounts, infrastructure, deployment or Stripe activity. Fixture
DB/static/cache and duplicate captures are removed after protected retention;
required synthetic evidence, canonical runtime and owner review page remain.
