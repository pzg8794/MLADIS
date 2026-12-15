# Reservations Workspace Verification

## Booking-entry design follow-up - December 15

Owner identified that New reservation still opens the legacy operational Django
admin form. The workspace verification below does not establish acceptance of
that form's visual design. [Responsive booking-entry proposal](../design/reservation-create/README.md)
is DESIGN REVIEW ONLY, awaiting Piter's visual acceptance. No application route,
form service, data, bundle, runtime or production change is included. It proposes
a staff specialization of the existing BookingInquiryForm and shared reservation
objects, not another booking subsystem. Viber informed through Issue #3.

Browser design checks: 1440/834/approximately 390 CSS px; no horizontal overflow,
broken logo or console errors; invalid guest count shows retained-value inline
errors; combined-unit summary and explicitly non-saving preview dialog work.
These are design checks, not reservation-creation or deployment tests.

---

Feature ID: `ops.reservations.workspace`.
Classification: operational defect correction, not a redesign.
Application: `bd219df900c2c8856b8cfc7bc221a048dd338c3a`.
Starting application: `a5bc50af6e8f2ed938ceca41e63ccd089f1575a2`.
Date: December 15, 2026 (America/New_York).

## Outcome and Boundaries

The existing Reservations workspace is operational for local owner review.
It retains the existing layout, domain models, Django admin editing/creation,
canonical navigation and transactional confirmation service. No replacement
dashboard or reservation subsystem was introduced.

Full mutations were tested only against disposable SQLite and synthetic
customers using an actual Django live test server and the generated React
bundle. The account was regular staff, not a superuser, with explicit booking
add/change/view and property-view permissions. Browser response mocking was
not used. One deliberate network abort tested Retry.

Actual canonical-local verification was read-only in Piter's existing Codex
tab at `http://127.0.0.1:8000/ops/reservations/`. Existing local reservations
were not changed. Existing historical comparison source/service and owner
Git modifications were preserved. No production inspection or deployment.

## Functional Results

| Workflow | Isolated Django/browser result |
| --- | --- |
| Create a request through the existing Django admin | PASS at 1440/834/390; persisted correct property, dates and NEW status |
| Search, listing/channel filters, status filters and reset | PASS; honest empty result |
| Active-hold filter | PASS; derives from actual authorized hold records independently of booking status |
| Pagination, selection and all five detail tabs | PASS; current middle page reachable; named single-record radio selection |
| Export | PASS; exact filtered reservation dataset, CSV escaping and formula neutralization |
| Mark reviewing and confirm | PASS; backend state checked, no payment/deposit created |
| Edit existing reservation | PASS through existing permission-checked Django admin; persisted changed guest count |
| Cancel / keep current status | PASS; explicit confirmation; no payment or deposit mutation |
| Collision | PASS; HTTP409 shown in the UI; original inquiry remains NEW |
| Stale command and lost-response retry | PASS; stale changes rejected; identical successful request is a no-op |
| Load failure and recovery | PASS; first request aborted, Retry retrieves real server state |
| Permissions and CSRF | PASS; guests/anonymous denied; staff without model permissions do not receive Edit/New actions; read-only profile permission retained |

The backend operation reloads the current record under a transaction. It uses
the established SQLite write reservation / row-lock path and retains the
existing model confirmation guard for physical inventory collision checks.
No provider call, receipt/email send or financial action is part of changing
reservation status.

## Data Corrections

- Booking confirmation no longer implies Paid. Authorized and captured are
  distinct, and actual financial state survives booking cancellation.
- Unknown imported amounts and countries are not fabricated. Missing guest
  counts and document versions remain unknown, not invented defaults.
- Imported guest records are labeled Imported, not assumed confirmed/completed.
- Only stored guest inquiry/excerpt text appears as messages. Generated replies
  and fake sender initials were removed from conversation history.
- Financial steps refer only to existing hold/payment records; no invented
  capture schedule. Existing stored inquiry amounts remain visible as records,
  not a newly reviewed quote or verified provider settlement.
- Record update time is labeled as an update, not invented staff/audit history.
- Currency and existing profile view/change permissions are preserved.

## Visual Evidence

These are **actual isolated application screenshots with synthetic data**, not
production or canonical-local customer screenshots. Captured on December 15,
2026 around 08:36 America/New_York. Route: `/ops/reservations/` on Django's
temporary loopback live-server port. No customer-private evidence is committed.

### Desktop 1440px
![Desktop Reservations](evidence/reservations-workspace-2026-12-15/reservations-1440.jpg)

### Tablet 834px
![Tablet Reservations](evidence/reservations-workspace-2026-12-15/reservations-834.jpg)

### Mobile 390px
![Mobile Reservations](evidence/reservations-workspace-2026-12-15/reservations-390.jpg)

Visual inspection caught a negative horizontal focus offset that a document
scroll-width assertion missed. The reservation containers now use clipped,
non-scrollable overflow; the table and tabs retain their own deliberate
horizontal scrolling. The heading, filters and detail panel are checked on
both edges. The original overlay navigation remains; Close/Escape restores
focus to its toggle. No push-sidebar redesign was retained.

The earlier clipped mobile render is retained as diagnostic evidence only:
[pre-correction render](evidence/reservations-workspace-2026-12-15/reservations-390-before-clip.jpg).

## Verification

- Focused backend: **16 PASS**.
- Frontend domain: **5 PASS**.
- Full bookings suite: **364 discovered, 363 PASS, 1 browser test intentionally
  skipped in the default invocation**. That exact browser test was then run
  explicitly and **PASSED**, executing the real workflow at all three widths.
- Final browser: all three widths PASS; no page JavaScript exceptions; no
  provider traffic; database assertions confirm created/edited/canceled states,
  collision rejection, unchanged pre-existing synthetic hold and zero new holds.
- Django check PASS; migration drift NONE; `npm run build:django` PASS.
- Independent read-only review found three retry/currency/view-permission
  issues. All three were corrected, covered with tests and independently read
  back. The reviewer did not execute tests or verify serving hosts.
- Canonical-local read-only PASS at 1440/834/390: heading/filter/detail geometry
  remains in viewport, new controls present, generated reply absent, console
  error list empty. Viewport restored and existing tab left open.
- Both local health URLs PASS; loopback-only server and named tunnel retained.

Actual served bundle SHA-256 matches the committed generated files:

| Artifact | SHA-256 |
| --- | --- |
| `assets/app.js` | `d5d8af4cf67e0bde8010b691134e2ef2cd0d7e10e1c863643eef944eb5bce8ef` |
| `assets/app.css` | `c31bdadb94fb6f53e43185e7db6ec3ae1066350d6faf25159ec8cfb125f6222e` |

Existing Vite size and `stay-6br.jpg` warnings are unchanged; no unrelated
asset project or dependency upgrade was introduced.

## Remaining Scope

Owner usability acceptance is pending. Production is **NOT DEPLOYED / NOT
TESTED** for this candidate. The formal release marker was not changed.
Reviewed-quote issuance/acceptance, provider checkout/settlement and outbound
guest communications remain separate tracked work; this is not full financial
or whole-website end-to-end acceptance. Stripe remains HOLD.

The Git website master, existing feature ledger, matching restricted Drive
binding and Viber Issue #3 carry this same ID and exact application revision.
Protected evidence includes the disposable settings needed to reproduce this
run. Fetch it on demand rather than keeping duplicate local archives. The
temporary database/static/settings directory and diagnostic-only downloads
are removed at closeout; final public-safe visual evidence is intentionally
retained in Git and the owner review location.
