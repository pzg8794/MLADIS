# Reservations Workspace Verification

## December 16 | Linux Calendar reconciliation

[Calendar v10](ops.calendar.workspace.md) updates availability and privately
reconciles explicit Reserved spans in the same job. Two reviewed references
matched; neither is a server guest row. The existing server Reservations
view reads AirbnbGuestRecord and treats future imports as confirmed even
without fresh evidence. No insert or delete based on a calendar alone.
The current reference projection is not a web release or staff UI sync.

## December 16 - responsive results, details and entry

`ops.reservations.workspace` shares the [v9 local verification](ops.calendar.workspace.md)
and [protected record](https://drive.google.com/file/d/1-a-NIh_Rp421k9hVIoenKRp9TwXfhjJ1/view).
Application f52f0a621038254c07db6475d391abf0b782bbe7. No transaction or data-model changes.

Results use a sticky table header on wide panes. Below the table width,
the same nine cells reflow into labeled rows. Search stays visible; Filters
expands listing/channel/country/risk controls on phones. Selection opens a
separately scrolling panel. Expanded filters can require extra workspace scroll.
New reservation scrolls the form with its summary. No reservation was submitted.
Local browser checked all six sizes, phone filter expansion, selection, status
label widths and End on results/details/entry without page movement. Page 2
reset results to the top. The isolated mutation suite was not run against
the serving app. No production changes.

## Modern booking entry - locally implemented December 15

Feature: `ops.reservations.workspace`, booking-entry increment.
Owner accepted the design and explicitly authorized local implementation only.
Application: `35d7dabe2a01d7a8bf1cc1c754ce6e4cf8cf08b0`.
Starting HEAD: `0ddf2f1d8d9e1ec737f197a3957970bb239561dd`.
No production deployment or release tag.

### Architecture and relationships

- `OpsReservationCreateForm` inherits `BookingInquiryForm`; it adds no persistence
  model and retains inherited date/capacity/coupon/availability validation.
- `StaffReservationRequestService` specializes `ReservationRequestService` via
  request-context and submission-event hooks. Shared creation, guest preparation,
  pricing and inventory recheck are reused, not copied. The public inquiry flow
  retains its original identity/attribution behavior.
- `BookingInquiry` remains the aggregate. Existing `CustomerProfile`/guest User
  and `BookableItem` relationships are reused. The staff actor is not linked as
  the guest; an existing known guest profile/user is preserved.
- The existing private object-lake writer emits
  `ops.reservation_request.created`, with the staff actor and object identity.
  Staff creation is not recorded as a marketing conversion or learning event.
- The Django FormView owns CSRF-protected POST, server errors and redirect.
  React renders the server form projection through the scoped domain,
  repository/service/factory layers, using the existing `ReservationDates` value
  object. Properties, capacities and labels come from operational sources.
- The existing availability controller supplies truthful calendar-confirmation
  status. No new database/schema, duplicated booking/payment state or separate
  storage pipeline was introduced. The class/relationship mapping is recorded in
  [the accepted design record](../design/reservation-create/README.md#implementation-mapping-to-the-existing-class-schema-and-relationship-model).

### Working behavior

New reservation now goes to `/ops/reservations/new/` inside the shared console,
not Django admin. It requires active staff and the model add permission on both
page access and service execution. Guest/anonymous access is denied or redirected;
CSRF remains enforced. The legacy admin remains available to authorized operators
for existing administrative uses; this increment does not redesign Edit.

Server errors retain all entered values and focus an accessible error summary.
Guest, dates, coupon, property and capacity validation remain server-side. The
availability result resets when stay inputs change and stale check responses are
ignored. Availability is rechecked during creation. SQLite busy errors return a
controlled retained form, not an unhandled error.

Creation persists a NEW inquiry and guest link, then redirects to Reservations
with its canonical request reference, selected record and genuine success notice.
The browser prevents repeated in-flight submits; successful-page reload follows
POST/redirect/GET and does not create another request. No claim is made of a new
persistent exactly-once command mechanism.

No confirmation, payment/deposit object, charge, hold, invoice, email or provider
call is initiated. Financial totals, account links, attribution, accepted terms,
delivery flags and status cannot be changed through overposted form fields.
The existing test-reservation flag retains its existing zero-value/non-inventory
semantics. Unknown prices/fees are not represented as an issued quote.

### Exact verification

| Check | Actual result |
| --- | --- |
| New booking-entry backend tests | 15 passed |
| Initial combined focused slice | 53 passed before adding the busy-error case; final entry slice 15 passed |
| Full bookings suite at final application | 380 discovered: 378 passed, 2 opt-in browser tests skipped in default run |
| New entry browser suite | 1 passed; real Django/React at 1440, 834, 390 px |
| Existing workspace browser suite | 1 passed separately; real workflows at all three widths |
| Existing frontend reservation-domain tests | 5 passed |
| Django system check | No issues |
| Migration drift | None |
| `npm run build:django` | Passed, committed generated JS/CSS |
| Browser JS errors / broken images | None |

The isolated browser uses regular staff, not a superuser. No UI response fixtures
were substituted. It verifies blank operator-independent guest defaults, inherited
capacity error/retention/focus, blocked dates at check and submit, combined stay
capacity, date/product context, summary, creation, redirect/selection and reload.
Django asserts exactly the expected created rows, correct status/property/guest
link, no new payment/deposit holds and no sent email. Existing workspace flows
still pass: edit, review/confirm/cancel, collision protection, filters, export,
selection, pagination and failed-load retry. Fixtures use synthetic records,
in-memory mail and deny external sockets/DNS; databases are destroyed afterward.

Non-breaking existing build warnings remain: runtime-resolved `stay-6br.jpg` and
chunk size. Neither was broadened into this task.

### Actual canonical local

Verified existing Gunicorn master PID 7733, canonical working directory and
loopback binding before a graceful worker reload. No launcher/setup/account,
database, secret, permission or scheduler changes. The existing Piter Codex-pane
session was reused, not Chrome or another profile.

- New reservation link observed as `/ops/reservations/new/` and clicked to form.
- Actual form rendered at 1440, 834 and approximately 390 CSS px (389 measured
  under retained browser zoom); no horizontal overflow or off-screen fields.
- Genuine property options loaded; guest name/email remained blank. No real
  reservation was submitted during serving-site checks.
- Temporary viewport override reset; actual form remains open for Piter.
- Both canonical `/healthz` URLs passed. Served JS/CSS exactly match the committed
  artifacts below. Formal release marker remains unchanged; this is local DEV,
  not a production release or local/production parity claim.

Served SHA-256:

```text
JS   8cc16c2111824c16eda48900a85a587e08cce63c17502116526b93136fa05337
CSS  ea8c7743cd50d357e4c535c3000e975919e3091d248b1695e2f096d15c57394e
```

### Visual evidence - isolated actual application

These screenshots show the built Django-served application and synthetic
test-only records, not the standalone design mock or production. Captured
December 15, 2026, approximately 11:43 EST; candidate bytes were subsequently
committed unchanged as `35d7dab`. Assertions are retained in
[entry-browser-results.json](evidence/reservation-entry-2026-12-15/entry-browser-results.json).

#### Desktop - 1440 px

![Actual synthetic entry desktop](evidence/reservation-entry-2026-12-15/entry-1440.jpg)

#### Tablet - 834 px

![Actual synthetic entry tablet](evidence/reservation-entry-2026-12-15/entry-834.jpg)

#### Mobile - 390 px

![Actual synthetic entry mobile](evidence/reservation-entry-2026-12-15/entry-390.jpg)

#### Server error retention - 390 px

![Actual capacity error and retained entries](evidence/reservation-entry-2026-12-15/entry-invalid-390.jpg)

### State and cleanup

LOCAL IMPLEMENTED / VERIFIED; Piter's actual form review remains the next step.
Production NOT DEPLOYED / NOT TESTED. Stripe HOLD. Viber informed, no additional
approval gate introduced. Same feature is maintained in the existing Git master,
feature ledger, QA record and protected Drive binding; no competing tracker.
Private fixture settings/evidence are retained in the matching restricted archive,
not the public repository. Owner changes/staging and original 0600 file modes are
preserved. The obsolete static design listener and disposable test resources are
removed after evidence retention; canonical runtime and final review tab remain.

---

## Booking-entry design follow-up - December 15 (historical, superseded locally)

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
