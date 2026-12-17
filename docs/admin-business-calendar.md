# Business Calendar

Operator and recovery guide for ops.calendar: availability, rates, Airbnb imports and scoped Drive mirroring.

## Where It Lives

- Primary operator route: `/ops/calendar/`.
- Calendar subviews:
  - `/ops/calendar/list/`
  - `/ops/calendar/rooms/`
  - `/ops/calendar/analytics/`
- Django Admin fallback links under `Bookings` -> `Bookable items` redirect staff to the modern `/ops/calendar/` route.

The modern ops calendar is the main operator-facing calendar surface. The old admin calendar should remain only as a safe redirect/fallback while this surface is tested.

## What The Calendar Shows

For the selected stay and month, the calendar shows each day as one of these states:

- `booked`: a CONFIRMED, non-admin-test `BookingInquiry` overlaps that night.
- `blocked`: a manual or imported Airbnb block closes the date, with no active reservation covering it.
- `available`: no active reservation or block covers that day.

Each day cell also shows pricing:

- Use explicit `BookableItem.starting_price` first (including zero). When absent,
  use ReservationPricingService.policy_for_item for the three- and six-bedroom stays.
  Current bases: $50 for G-101 or G-102 and $100 for G-All. This is not a final quote.
- If an active `DailyPriceOverride` covers that day, the override price is shown instead.

Single-unit and combined products share physical inventory through the existing
`StayAvailabilityService` mapping. A confirmed single-unit booking or active
block affects the combined product, and a combined booking/block affects both
units. NEW, REVIEWING, and QUOTED inquiries do not own inventory. Rates remain
product-specific. Reservations use checkout-exclusive ranges; manual blocks and
price overrides include their final selected date.

Click, tap, or keyboard-activate a day to inspect its actual records. Desktop
drag selection retains the selected product and night range. The grid scrolls
inside a bounded region on small screens; date headers and unit labels remain
visible rather than becoming an unbounded one-column date stack.

`New Booking` continues to the existing reservation entry form with the selected
property, check-in, and checkout. Checkout is the day after the final selected
night. It does not create a block, payment, or reservation by itself. The existing
form owns validation and creation of a payment-free NEW inquiry.

## Workspace controls (December 16, v4)

Use Previous/Next, Today and Month/Week/Day to pick the period. Day always
shows the requested date, even with weekends hidden in wider views. The grid
centers on the focus date; scroll across dates when the window cannot fit
them all. The unit name remains pinned. Resize without changing browser zoom.

- Use the stay totals to isolate one listing. Use the chips to build a selection
  or Filter to uncheck one from All. Reset clears stay/search/weekend filters.
  Calendar tabs retain date, period, stay IDs and weekend preference on reload;
  free-text searches and drafts are not URL parameters.
- List View narrows by stay, text, record type and time. Expand the date,
  select a record for Day details, then Open reservation for a booking.
  Rooms selects the default for New Booking. The selector offers visible
  stays when there is more than one; day details use the stay tabs instead.
- Analytics shows counts, not charges. The mix uses records in the period;
  the daily chart scrolls separately for long periods. Notification dismissal
  affects this page session only; it never removes inventory.
- Use Settings for weekends and individual feeds. Cancel abandons a link
  replacement. Update calendars refreshes all configured feeds, including
  filtered stays. Do not enter a replacement unless rotating an export.
- First and last night define one continuous range, including any intervening
  hidden weekends. Check the dates before saving. Rate and block drafts are
  separated by action and property. Closing the dialog discards drafts.

## Analytics and history (December 16, v5)

Open **Analytics** and use **Arrivals by month** for history. That picker
counts starts, across all dates for the selected listings; selecting a month
clears text search. The report counts distinct stays touching the selected
dates, including stays that began earlier. Checkout is exclusive. The bars
count bookings active each night, not occupancy, revenue or guest arrivals.
The combined product is one booking; component closures are not extra sales.
Listing buttons compare products while the report follows the selected filter.
Direct guest names come only from existing direct records.

1. Direct: current confirmed, non-test MLADIS records. Never promote an inquiry.
2. Airbnb live: Update calendars and the hourly job classify only explicit
   Reserved events on authenticated imports. Generic unavailability, including
   related-product closures, is not a reservation. Deletions or changes in
   a valid feed replace this evidence. Google Calendar is not a second sale.
3. Airbnb history: signed-in Earnings > Paid > All dates, All listings. This
   is separate from iCal. A transfer may include adjustments and canceled
   stays. A stay may span multiple transfers. Neither proves physical occupancy.
   Aggregate identical listing/date pairs once; omit reviewed cancellations
   without reversing a payout. The Calendar API exposes amounts only to an
   active staff superuser with both a configured Workboard owner username
   and a verified configured owner email. Agent admin alone is insufficient.
   API responses are private and not cacheable. This is not host-level
   isolation against a machine or database administrator. Earnings
   use USD sent date, not nights, prices, expected earnings or net profit.
   Shared transfers count once for the whole selection; never split amounts
   among an incomplete subset. Guest searches hide earnings.

### Payout notices from Gmail (v20)

Open Payments > Payout notices as the verified owner. On canonical local,
opening the page and **Load from Gmail** fetch the most recent completed
[Linux batch](qa/ops.guests.workspace.md#december-17--v19-half-hour-airbnb-gmail-pipeline).
On installations without the local pipeline, **Load from Gmail**
uses Google's read-only account chooser. Select the mailbox receiving Airbnb
payouts. First load: only payout subjects in the last 30 days. Subsequent
loads use the last successful start minus 48 hours. No general mailbox scan.
The browser sends reduced facts to the owner-only endpoint; it never submits
the OAuth token, bank fields, guest name or full message. Each selected
mailbox has an independent checkpoint. An incomplete page, >100 messages or
a failed fetch must not advance it. Browser submissions are owner input,
not authenticated settlement evidence. Do not use the Guests button for payouts.

The private Linux reader uses the three existing Gmail grants, not the browser.
Existing timer: :20 and :50 America/New_York. Only the first detail load replaces the normal overlap
with a bounded 30-day payout window. Reservations keep their own cursor.
Verify authenticated sender, delivered mailbox, message identity and dates.
Store the hashed payout ID, USD integer cents, sent and estimated arrival
dates, line cents, listing IDs, exclusive stays and hashed confirmation keys.
Retain unrecognized or conflicting notices for review. The parser supports
the observed Spanish USD format; English patterns are not verified against
real messages. Adjustments, missing plain text, changed templates or currency
require review. No MLADIS login, Google verification or consent changes.

- Collected: protected Linux notices/cursor.json alongside the pre-existing
  cursors. Inspect **only receipt** for operational status. Match invocation
  and upstream Calendar ID to the successful systemd jobs; a running timer
  alone proves nothing. Message counts are not transfer counts.
- Prepared: after a successful local sync_calendar_feeds refresh, opt-in
  collected/notice-worker.json under MLADIS_CALENDAR_ROOT (0600 in private
  directories; only "host": the existing SSH user@host, never a key) triggers
  a strict pinned SSH read. The Linux job needs no Mac. The Mac needs its
  usual connectivity to display new results. Reconnect it and run the existing
  local scheduled refresh if behind. No remote calls from web requests.
  Only the reduced projection goes to prepared/payout-notices.json. Reject
  transfer failures, stale (>2h), regressed or incomplete snapshots. Preserve
  the previous display and compare **Linux** and **Browser** check times.
  Manual loads remain separate in collected/payout-inbox.json. Neither file
  nor plaintext amounts belong on Drive or Git. Only sealed pipeline objects go to restricted Drive.
- Mined: join the two sources by payout ID digest. Require unique guest
  confirmation, listing and exact stay. For a Paid match require a single
  ledger transfer for the same USD cents and complete set of stay lines
  within three days of the sent date. Show the actual Paid date. This is
  a comparison, not a new row, bank confirmation, total or settlement.
  Missing joins or ambiguous matches remain under review. Check Airbnb
  before acting. Keep the Paid workflow below for confirmed history.

Recovery: preserve both private checkpoints and the last good projection.
Never delete the guest cursor or reset a mailbox to resolve an error.
To suspend the Mac pull, move only the host binding out of collected into
owner-only custody. To revert the private reader, wait for service exit and
under the same lock restore its eight original files and manifest from
2191ba2f846ef8445620d930b15d91c2448a33c8, preserving cursor data. The older
reader cannot add detail rows: reconcile the gap before resuming detail
collection. The prior local code baseline is 81f1207694382ce500e68a718d0249a265036ee6;
reverse only the scoped local changes if necessary, preserving owner edits.
No website deployment or database restoration is part of this procedure.

### Email route for the same Paid check (ops.calendar)

Airbnb host > Earnings > Paid: use all dates, all listings, all payout
methods, USD, and the same eight fields below. Choose **Send by email**
to the bound Workspace mailbox. No automatic reordering of reports. Use
one request per batch; the validated source is the report, never a
payment notification. No web session or browser is needed on Linux.

- Confirm the current private checkpoint and listings first. The independent
  operator input is incoming/control-YYYY-MM-DD.json, atomically placed
  on the private worker with only as_of (today New York) and usd_cents
  (integer from the unfiltered dashboard, not the CSV). Use the same
  owner-only permissions and authenticated transport as below. Do not
  overwrite an in-flight batch. An identical, previously verified file
  requires no new total and cannot generate another update.
- The systemd timer polls at :02 and every five minutes thereafter. Only
  the bound Workspace profile is queried, for the observed Spanish Airbnb
  report subject within the last 90 minutes. Multiple fresh results, wrong
  recipients, unverified senders, redirects, expired links, changed locale,
  host, fields, currency or control must not be treated as Paid success.
  Missing mail may also mean a changed subject; check the mailbox.
- Read systemctl status and journal for mladis-paid-mail.service. A
  control_required receipt under paid-export/mail means no import. Since
  v18 a matching private .csv contains only the checked eight columns.
  Supply the verified control before the New York day ends. The next
  successful poll checks the owner, cached digest and unseen message IDs;
  the link need not remain valid. A different unseen report while waiting
  blocks promotion. No signed URL storage. A later day's successful poll
  discards an intact expired cache and records expired_unverified. For
  a missing cache, request again if the link expired; inspect ambiguous
  receipts before retrying. Invalid or altered files require review.
- staged means the original offline validator still must run. Verify its
  receipt below before any local handoff. verified_replay means the
  exact prior CSV, already confirmed. already_checked means no unread
  work in the matching window, not a new successful import. No Gmail
  messages are marked read. A different same-day file needs review.
- After publication remove only the processed transient CSV, delta and
  matching dated input control. Preserve the digest receipts. For rollback,
  disable and stop only mladis-paid-mail.timer, allow its oneshot to exit,
  check for a pending marker and resume the direct path below. Do not
  disable the validator, other mail jobs or alter site data.

### Private Linux Paid export check (ops.calendar)

**Source:** Airbnb Hosting > Earnings > Paid, all dates, all listings, all
payout methods, USD. Read the total on that page independently in integer
cents. Use Export CSV > Download CSV > Deselect all. Select only Date,
Type, Start date, End date, Listing, Currency, Amount, Paid out, then
Export CSV. Do not send statements, browser cookies, bank or guest fields.
Download and email are on demand; neither timer requests an export.
No approved upstream schedule was found. Never relabel old input as new.

**Prepare the batch** privately on the owner device. Use the pinned
[scripts.airbnb_paid_export](../airbnb_agent/scripts/airbnb_paid_export.py)
with the existing application Python and New York date. Resolve the
current ledger with PaidHistory.current and call checkpoint(ledger).
Use the mapping verified against the current host and BookableItem IDs
below. Export titles must be exact, not fuzzy: verify changed titles
against the host before changing listings.json. Check validate(raw,
control, checkpoint, mapping), then PaidHistory.advance against the
same ledger. Stop on disagreement, ambiguous membership, unknown
adjustments, missing cancellation evidence or an updated local head.

**Worker:** separate ~/.mladis-jobs/paid-export on the authorized Linux
worker. Deliver files over the existing authenticated SSH route only.
Use 0700 directories, 0600 files; never overwrite pending or processed
input. In incoming/ place checkpoint.json, listings.json (title to ID or
other), YYYY-MM-DD.csv and LAST atomically rename a control into ready.json.
Control: as_of (today in New York), usd_cents (independent host control),
csv_sha256 (lowercase hash of exact bytes). These fields do not
authenticate the sender; only the owner or an approved connector may
deliver. One verified snapshot per day. No mail, network, CRM or DB access.
The timer checks every five minutes. A skipped unit is not a refresh.

**Verify:** check systemctl list-timers mladis-paid-export.timer and
systemctl show mladis-paid-export.service -p Result -p InvocationID.
Match the initial invocation, control, prior history digest and prepared/
verified-YYYY-MM-DD.json to the private prepared/paid-YYYY-MM-DD.json.
A replay preserves the first receipt; the delta alone is not success.
Signed details must balance each transfer. Historical order may differ:
compare the entire multiset of transfers and all spans (including repeated
lines and reviewed recoveries), then require the exact first three old
anchors. Never count the adjustment lines a second time. Detecting a
change to a historical line's individual allocation or type with unchanged
net amount and spans requires separate statement evidence.

**Private Linux publication (v18):** incoming/checkpoint.json also pins
projection_sha256 and the reviewed pending exclusions. This is the only
worker pointer. Read prepared/airbnb-paid-<projection_sha256>.json with
private_bytes, verify its digest, date and row count. Only the pointer,
not the presence of a dated receipt, means the worker advanced. The
worker compares the previous date projection from the historical CSV
suffix, preserves reviewed cancellations and exclusions, then publishes
the new sanitized Calendar dates using PaidHistory. The private delta
does not authorize guest, occupancy, payment or website changes.
Receipt published=false still means no owner publication. A skipped
timer, cached export, or unchanged old head does not prove current data.

Bootstrap only from an independently reconciled owner checkpoint and
matching sanitized projection. Never copy the owner ledger to Linux.
Keep v16/v17 receipts. After an interruption inspect the lock, marker,
immutable verified receipt, delta and pointer. Retry only identical
same-day inputs; do not reset a newer checkpoint. To revert the worker
pause its two timers between jobs, preserve pending input, restore the
pinned v16 validator and v17 mail reader with their original manifests
and the last reconciled checkpoint, verify hashes, then resume. Never
roll back bookings or owner cash data. No website deployment.

**Owner catch-up (v19):** For newly validated batches, the Linux worker
pins each verified receipt hash in the checkpoint. Receipt.previous binds the
prior count, date, three anchors, history, projection and preceding receipt
hash if one exists. Keep the reviewed base and all unacknowledged private
deltas and receipts. The pre-v19 checkpoint is a valid starting boundary,
not a v19 output. Do not rewrite old receipts. To roll back, wait for both
jobs to be idle, check for pending markers and restore just the v18 validator
and its pinned source manifest; preserve evidence and reconcile any gap.

Under the existing owner read locks, take checkpoint(ledger) plus just
projection_sha256 = SHA256(encoded(PaidHistory.sanitized(ledger))). Send
this JSON (no amounts) via the existing authenticated private pipe to the
worker's `python -EsB -m scripts.airbnb_paid_export --catch-up` in
~/.mladis-jobs/paid-export. The worker requires stdout to be a pipe;
never send it to a terminal or log. Check both exit codes. It walks backward
from today's verified head until the exact owner checkpoint, checks links,
amounts, anchors and input hashes, and returns one bounded private delta.
If stale, partial, interrupted or unbound, do not change the ledger. Reconcile
against a fresh full export and independent control. A matching previous
day does not demonstrate new earnings.

**Canonical publication:** only canonical local can publish to the owner
ledger and Drive. Check PaidHistory.advance and the resulting projection
against the pinned worker hash before any application. Do not assume the
latest daily delta alone covers missed days. Follow steps 3-5 below under the existing locks with SQLite
query_only. Refresh prepare_airbnb_settlements, compare owner entries,
and verify remote immutable dates and both current pointers. Keep the
original owner history and device job. Never copy owner amounts to Drive.
After verification remove only this input CSV, marker if still present
for a rejected batch after inspection. Retain receipts, links and private
deltas until owner readback; never rebase a newer worker on an older ledger.

**Recovery:** on invalid input no canonical write is allowed. Preserve
the prior ledger, verify the failed stage and correct only the source.
After interruption, replay identical input; different same-day output
must be reviewed. If the ledger advanced but the mirror failed, use
the existing recovery below. To pause intake stop and disable only
mladis-paid-export.timer and let any running oneshot exit. Do not touch
the website, Gmail or Calendar services. Enabling the timer automates
validation and the private dates projection, not upstream sourcing or owner publication.

**Removing the remaining manual steps:** [Airbnb](https://www.airbnb.com/help/article/3632)
documents PDF statements and on-demand spreadsheet exports. The observed
Paid workflow has no recurrence. Do not automate browser clicks or store
host sessions ([terms](https://www.airbnb.com/help/article/2908)).
A possible alternative to a CSV request is a separately authorized
[transaction feed](https://docs.hosttools.com/reference/get_api-getpayouts).
No connection or spend approved here. First verify provider authorization,
full owner scope and fresh successful sync. A 12-month initial import cannot
establish an all-time total. Reconcile overlap to the retained ledger, use
unique payout references, handle paging, late changes, fees and reversals,
and exclude estimates, pending, deleted or incomplete rows. Require a
separate authoritative all-dates USD control or an explicitly reviewed
replacement control before using it. Mail notices are never Paid evidence.
The existing Linux timer cannot write to a sleeping Mac. Fully independent
owner publication requires a separately approved owner-only Linux publisher,
scoped Drive access, one authoritative head, and a read-side sync on Mac
startup. Do not enable the web-root paid.service as a shortcut.

**Source review, December 17 (v19):** [Host Tools](https://docs.hosttools.com/reference/get_api-getpayouts)
is a separate rental-management service, not GCP hosting. No connection
verified. It documents a daily read, 12-month initial history and possible
stale results. Booking rows do not specify stay boundaries; require a unique
reservation join and explicit treatment of unlinked transfers, the outside
listing and adjustments. Use only owner-scoped paid transfers, never pending,
with channel-reported amounts and a separate independent control.
[Pricing](https://hosttools.com/pricing/) depends on billable listings;
do not assume a three-listing plan covers the fourth account history.
[Hospitable Essentials](https://help.hospitable.com/en/articles/8609392-accessing-the-public-api-with-a-personal-access-token-pat)
excludes API access, [HostPayout](https://www.hostpayout.com/) consumes
existing exports and [Zapier](https://zapier.com/apps/airbnb/integrations)
does not supply a native Paid connector. [Direct Airbnb access](https://www.airbnb.com/help/article/3418)
requires partner approval and appropriate scopes. No new account, grant,
billing or listing sync changes. A bank feed or payout notice is not an
all-dates Airbnb control. No recurring upstream verified.

### Paid refresh and recovery (ops.calendar)

Use the [collected dictionary](architecture/booking-neuron/ops.calendar/collected/index.json).
Device schedule **Refresh MLADIS Airbnb Paid history**, 07:15 local time daily,
requires the Mac, Codex and the existing signed-in host browser. The hourly
iCal job and Update calendars do not open the host mailbox or fetch earnings.
A successful manual replay is not proof of unattended browser availability.

Before maintenance, account for both the hourly launch agent and the daily
device job. Pause both and check for active work, including paid.lock; do
not release another worker's lock. Resume only after local checks. A new
paid-refresh.json with checked_at after the invocation started, today's
as_of in America/New_York, status, row count, additions and matching hashes
is required even on unchanged runs. It proves the command checked the
local chain, not what invoked it. Match to the Scheduled run and re-read
Drive metadata for all three files. A prior receipt, status.json alone,
or the ACTIVE badge cannot establish unattended success.

1. From canonical-local airbnb_agent run
   `.venv/bin/python -B manage.py refresh_calendar_paid --anchor` privately.
   Verify the restricted Calendar folder and named grants before processing.
   The first three rows identify the previous checkpoint, not three new stays.
2. In Airbnb host Earnings > Paid verify All dates, All listings, USD and
   read the displayed all-account Paid control, not upcoming or month totals.
   Expand Show details, newest first through all three consecutive checkpoint
   rows inclusive. Use every detail line, including repeated ranges. Match
   G-101 and G-102 to active BookableItem.airbnb_listing_id via existing
   listing records (G-101: 582161420407543691; G-102: 587194328968598250;
   six-bedroom: 588632365342578374 even with a G-102 suffix). Only the
   separately identified Vacation Day Apartment with Pool maps to "other".
   Stop if scope, year, order, cancellation, currency or listing is unclear.
3. Use an owner-private temporary JSON object only:
   `{"as_of":"YYYY-MM-DD","usd_cents":0,"rows":[["YYYY-MM-DD",1234,[["listing_id","YYYY-MM-DD","YYYY-MM-DD"]]]]}`.
   Format only: replace the zero with the complete control. Each row is sent
   date, integer cents, lines [listing, check-in, exclusive checkout]. No
   names, message text, guest or transfer identifiers, links or bank fields.
   Run `.venv/bin/python -B manage.py refresh_calendar_paid < "$batch"`,
   then only on success repeat with `--apply` before the redirection.
   Remove the temporary batch. Do not commit or upload it.
4. Reject mismatched control, duplicate, unexpected scope or mixed outside
   transfers. Do not retry with altered values. If signed out, resume after
   owner login. If the prefix changed, compare all Paid detail again before
   any manual rebase. A balanced prefix cannot detect offsetting historical
   edits: revisit new conflicts against Airbnb Messages and original host
   Gmail confirmations, never infer a completed stay from a payout.
5. Local 0700 root and collected folder, 0600 data files. paid-head.json
   points at ledger-<sha>.json, retaining prior versions locally. The
   restricted Drive copy is immutable airbnb-paid-<sha>.json with the
   reviewed canceled flag, not the financial ledger. Require status.json
   sent; match collected/current.json paid_history, SHA and bytes with the
   prepared projection and its analytics.source_sha256. Verify Drive readback.
   If the final projection transfer failed after local advancement, re-read
   the anchor; use mirror_calendar to resync, never append the same prefix.
6. Pause the device schedule for recovery. Verify a prior owner-only ledger
   against its SHA, private head and corresponding collected hash. With
   paid.lock held, atomically restore the prior pointer using CalendarMirror
   _write, or move the pointer to protected recovery storage to revert to
   the original verified v5 airbnb-paid.json and airbnb-paid.sha256 pair
   (dates only). Mirror, verify UI, then resume. If private cash history is
   lost, rebuild from complete signed-in Paid detail, never from Drive dates.
   Do not restore the booking DB to repair analytics.

## Responsive panels (December 16, v9)

Scroll in the date grid to reach later dates. In List View, scroll the records
below the filters; in Analytics, scroll the report. Focus a panel to use the
keyboard. Narrow windows can also scroll inside the workspace to reach a panel.
Reservations uses the same approach for results, details and the new request
form. On narrow screens use Filters to show or hide the optional selectors.

## Rooms: Nights (December 16, v8)

Select a stay in Rooms. Scroll inside Nights, use the earlier/later arrows,
or focus the list and use Page Up/Down, Home or End. Changing stay, date
or period resets the list. Narrow panes switch to unit labels; phones place
stays above the details. On short screens scroll to the Nights panel first.

## Manage Availability

Use `Block dates` in day/range details to close a date range manually.

Fields:

- `First night`
- `Last night`
- `Reason`
- `Notes`

Saved blocks appear in the grid and day details. Authorized staff can remove
them from those details; the original record identity is retained even when the
closure is projected onto the combined product. Form errors retain entered values.

## Manage Nightly Pricing

Use `Nightly price` in day/range details to apply a temporary nightly rate.

Fields:

- `First night`
- `Last night`
- `Nightly price`
- `Label`
- `Notes`

Saved overrides appear in the grid and day details, where authorized staff can
remove them. A rate override does not consume inventory. Form errors retain values.

## Reservation Visibility

List View opens Day details, which links to the existing reservation workspace. Shared
inventory projections preserve the owning reservation identity and do not
double-count a record in aggregate totals. Search does not hide the booked state
of a displayed night. Rooms shows real nights, not invented hourly inventory.

That means the calendar is the visual scheduling surface, while the `BookingInquiry` record stays the source of truth for reservation details.

## Data Models Behind The Calendar

- `BookingInquiry`: CONFIRMED, non-admin-test reservations shown as booked nights.
- `AvailabilityBlock`: manual closures for owner holds, maintenance, or blackout dates.
- `DailyPriceOverride`: temporary nightly pricing for selected date ranges.
- `CalendarFeed`: Airbnb iCal and Google Calendar feed metadata for each stay.

## Update calendars (Airbnb to MLADIS)

1. Sign in to the current local `/ops/calendar/` as authorized staff. Use the
   refresh icon **Update calendars** in Calendar tools. Without connected stays
   this opens setup and reloads the grid, not a successful Airbnb pull.
2. Once per stay, use [Airbnb's export instructions](https://www.airbnb.com/help/article/99)
   and paste the private Airbnb .ics export URL into the matching G-101, G-102
   or G-All field. Click **Connect and import**. Never put links in Git, Drive
   documents, chat, screenshots or logs. A listing page is not an export URL.
   The existing CalendarFeed must be active and match the stay's Airbnb ID.
3. Subsequently click **Update calendars** once. CalendarWorkspaceService uses
   every connected stay, regardless of filters, in separate serial requests.
   Check each result, last import time and affected dates. A failure does not
   undo another listing. Settings also supports **Refresh Airbnb** per stay
   and **Change link**. This is an operator-triggered pull, not a timed poll
   or a push back to Airbnb. A separate hourly job runs locally (below).
   Refresh before relying on external availability.
4. If unavailable, check staff access plus change_calendarfeed and
   add/change/delete_availabilityblock, session and CSRF. Do not bypass them.
   A failed response may mean the browser lost confirmation; reload and check
   last import before retrying. Re-importing an identical feed is idempotent.

The controller POST /api/ops/calendar/airbnb/ accepts a stay id and optional
link. AirbnbICalSyncService checks HTTPS host, listing and path, rejects
redirects, limits input to 1 MB and validates the entire all-day calendar
before an atomic replacement. Checkout is exclusive: June 10 to June 12
blocks June 10 and 11. Signed per-stay UID keys reconcile only owned blocks.
A valid empty calendar removes imported blocks. Invalid, duplicate, recurring,
oversized or stale input does not replace dates. Keep the signing key stable;
on identity validation failure investigate before touching any blocks.
No guest identity, event description, quote, payment or reservation is imported.
Unavailable dates can represent host closures, not necessarily bookings.

## Linux automatic inventory and reservation reconciliation

The enabled [timer](../airbnb_agent/deploy/systemd/mladis-calendar.timer)
runs on Linux at :05 every hour and at 07:42 New York time before the
07:45 device guest check. Persistent catch-up, not a promise of exact wall
time. The same [service](../airbnb_agent/deploy/systemd/mladis-calendar.service)
fetches the three exports once, then checks current reservation references.
Device jobs run against a different database. Neither system copies SQLite
or relies on the other computer being awake for inventory.

- Inspect `systemctl list-timers mladis-calendar.timer`,
  `systemctl show mladis-calendar.service -p Result,ExecMainStatus` and
  `journalctl -u mladis-calendar.service -n 12`. Expect a new invocation
  with three feeds. Compare checked_at with the last trigger, not just active
  timer status. Review pending, absent and server_links separately. A missed
  run, stale receipt or a failed service requires investigation.
- The worker in the service user's private .mladis-jobs directory is pinned
  to the site release via calendar.conf. feeds.json is a listing-to-export
  map loaded by systemd. No link arguments or web DB credentials. Use a 0700
  directory and 0600 inputs/results. Install only matching sidecar source
  and dependencies. Never use the web app to expose these files.
- Inventory commits only after all exports validate. An invalid feed keeps
  previous blocks. The projection follows that commit, so if it fails,
  inventory can be newer than the last receipt. Check both. After correcting
  the input, start only mladis-calendar.service and verify a new receipt.
- prepared/reviewed.json maps previously verified host keys (host- plus
  SHA-256 of the confirmation) to [listing ID, arrival, exclusive checkout].
  Refresh only from exact reviewed matches, after checking profile link,
  holds and current Calendar evidence. This file is a reference set, not a
  new booking or identity authority. prepared/reservations.json is replaced
  atomically. It includes active references and missing future keys. Both
  files stay private. No names, payment amounts or raw codes in job logs.
- Only a signed, explicit Reserved block with one unique code and an
  unambiguous physical inventory match can link. A changed, missing or
  ambiguous match requires targeted review. Never infer cancellation from
  absence. No changes to direct reservations, historical records, guest
  identities or payments. This projection is not the staff import operation.
- Before release or recovery stop the timer, wait for any running service
  to finish and use the existing maintenance flag and release lock. Recheck
  release and listing bindings after maintenance. Roll back the projection
  independently to the verified feed-only worker and units at 2f172b9 if
  necessary. Recheck systemd unit hashes, daemon-reload, start the service
  and verify readback before resuming the timer. Do not restore a stale DB
  over later bookings or clear blocks on a network failure.

## Local automatic refresh and Agent calendar

Use the host multicalendar listing ID against BookableItem.airbnb_listing_id,
not the title: the six-bedroom listing also mentions G-102. Under Availability
choose Connect another calendar, then Connect to another website. Use only
the Airbnb export. Current /calendar/ical/t/ links have opaque tokens; validate
the host listing page before pasting. Legacy numeric links still require an ID
match. Never paste a guest link, never reuse one URL for multiple properties.
Replacing a link in MLADIS does not change Google.

In the MLADIS Agent account only, use Other calendars > From URL. Keep public
access OFF. Name each subscription with CalendarFeed.google_calendar_name;
verify all three after reload. For a changed URL, check the replacement and
unsubscribe only the superseded feed. Do not edit Airbnb's linked listings.
Both readers pull Airbnb independently. Google is not an additional inventory
source; neither Google edits nor local manual blocks push back to Airbnb.
No monthly file download or import. Google controls its own refresh timing.

Local macOS job: ~/Library/LaunchAgents/com.mladis.calendar-refresh.plist
(user GUI domain, RunAtLoad, StartInterval 3600). Requires a logged-in Mac,
network, access to the canonical checkout, venv and local database. Sleep and
outages can delay updates. The job selects three explicit listing IDs from
the authorized setup, never reads URLs from arguments and refuses an unknown
database or incomplete binding. A failed stay keeps prior dates; check all
three timestamps and retry with Update calendars. Reload an already open
grid to see changes made in the background.

From the canonical airbnb_agent directory, the equivalent invocation is
`.venv/bin/python -B manage.py sync_calendar_feeds --local-db "$PWD/db.sqlite3" --listing <G101-ID> --listing <G102-ID> --listing <combined-ID>`
(substitute verified numeric IDs, not links). The plist pins absolute paths.
Check ~/.mladis-calendar/refresh.log and refresh-error.log for counts and
failures. Keep them private. Before code or database maintenance verify
the job is idle, then pause it; after verifying the three bindings resume it:

```sh
job=com.mladis.calendar-refresh
launchctl print "gui/$(id -u)/$job"
# Pause before maintenance. Also drain manual web actions and pending mirrors.
launchctl bootout "gui/$(id -u)/$job"
# Only after maintenance and rechecking local DB identity:
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/$job.plist"
```

For code rollback to ee53327, leave the job unloaded and move its plist
out of LaunchAgents to private recovery storage. That version cannot
read token-only exports. Do not restore an old DB over newer bookings.
Subscription changes are independent of code rollback. The Darwin download
uses a fresh interpreter to avoid unsafe DNS after fork; keep TLS on.

## Automatic Calendar Drive mirror

[Git object dictionary](architecture/booking-neuron/ops.calendar/index.json)
binds the existing restricted Calendar folder. Django is authoritative. Use
the installed rclone remote from MLADIS_DATASTORE_DRIVE_REMOTE. Set only
MLADIS_CALENDAR_ROOT to an absolute owner-only local directory outside Git
and MLADIS_CALENDAR_DRIVE_FOLDER_ID to that protected folder ID. Both are
required. Never enable the broad datastore switch for this. Check parent
and child grants before binding. No cron or new user account is required.

CalendarMirror runs after committed saves/deletes of stays, feeds, inquiries,
blocks and rates or inventory membership changes. It coalesces work into a
locked subprocess. Identical queued projections skip transfers. Rolled-back
transactions do not publish. Direct SQL/bulk updates without Django signals
and an idle month rollover require an explicit refresh. This mirror is not
a database backup, an Airbnb fetch or a customer data export.

- prepared/current.json: 12 months beginning with the current local month;
  stay slug, physical component references and date/state/rate/source. The
  separate analytics projection contains source hash, cutoff, exclusion count
  and listing-local item ID, source and dates across known history. Neither
  historical ranges nor chart selections change the availability grid.
- collected/current.json: source model references and the prepared SHA-256
  and byte length. Published last. Reject a mismatch or stale timestamp;
  the two Drive writes are not atomic. Mined stays reference-only.
- Inspect status.json in the private Calendar root. Require sent, matching
  prepared checksum and no active/pending work. On retry, check Drive access,
  quota and rclone PATH first. A later commit retries pending work. To force
  a refresh or repair deleted remote files without rewriting a booking, run
  `.venv/bin/python -B manage.py mirror_calendar` from airbnb_agent on the
  designated local writer. Compare both Drive IDs and checksums again.
  Do not replay an old snapshot into SQLite.

## Local recovery

Use the private backup receipt referenced in the QA entry. Verify archive
length, SHA-256 and SQLite integrity before a recovery. Preserve newer data.
To disable mirroring, stop new edits, wait for the uploader to finish, remove
only the two Calendar settings and restart the origin through the existing
runtime-only launcher. For code rollback use LocalCheckout with the recorded
checkout.json path list, prior modes and ffb00ef baseline; compare the owner
diff and reject drift. Keep the existing database, media and unrelated edits.
No schema rollback is needed. Imported blocks remain active; removing code
does not undo them. Verify the origin and named tunnel health, served assets,
staff grid and permissions before resuming edits. Port 8001 is historical.

## Validation Commands

Block and price creation/deletion require the matching Django model permission
on the server, in addition to staff access and CSRF. Read-only staff may inspect
the calendar but cannot invoke those actions. Snapshot permissions also control
the view. Calendar view settings only expose actual view options and link to the
existing settings page; no simulated role/security/notification saves remain.

The 2026-12-15 restoration evidence and actual-local activation boundary are in
[the calendar workspace QA record](qa/ops.calendar.workspace.md).

Focused calendar validation:

```bash
cd airbnb_agent
.venv/bin/python manage.py test bookings.tests.BookingCalendarServiceTests bookings.tests.BookableItemCalendarAdminTests
```

Broader relevant bookings slice:

```bash
cd airbnb_agent
.venv/bin/python manage.py test \
  bookings.tests.BookingInquiryFormTests \
  bookings.tests.BookingInquiryViewTests \
  bookings.tests.CalendarOpsTests \
  bookings.tests.BookingCalendarServiceTests \
  bookings.tests.BookableItemCalendarAdminTests \
  bookings.tests.DamageDepositTests \
  bookings.tests.DamageDepositAdminTests
```

## Isolated Backend Verification - 2026-12-15

The calendar backend sidecar on `codex/calendar-operational-20261215`, based
at `098d716`, passed **55 focused tests in 1.163 seconds**: 26 calendar
workspace tests and 29 existing tests. Django system checks reported no issues.

The executed test labels were:

- `bookings.test_calendar_workspace`
- `bookings.tests.BookingCalendarServiceTests`
- `bookings.tests.CalendarOpsTests`
- `bookings.tests.BookableItemCalendarAdminTests`
- `bookings.test_reservation_entry.ReservationEntryTests`

Coverage included shared physical inventory, collisions, checkout-exclusive
reservations, inclusive blocks/prices, admin-test exclusion, original event
identities, action permissions, CSRF, invalid inputs, read-only reservation
prefill, feed-configuration wording, and readable POST `error` messages alongside
the existing field-level `errors` map.

The run used the existing canonical virtual environment with settings outside
the repository, task-local SQLite files, local storage, in-memory email,
disabled data-store sync, and blocked socket connections. Independent prefill
probes for `9223372036854775808` and `9999999999999999999` returned empty initial
data with zero SQL queries and no `OverflowError`.

The disposable databases and settings directory were removed after retaining
these results. No canonical worker reload, canonical database connection,
migration, provider operation, commit, or push was performed. Full-suite and
actual-browser verification remain separate from this sidecar result.
