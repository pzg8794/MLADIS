# Business Calendar

This document covers the modern business calendar for stays, availability, manual holds, nightly pricing, and future Airbnb feed sync.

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
- `blocked`: a manual `AvailabilityBlock` closes that date and no active reservation already covers it.
- `available`: no active reservation or manual block covers that day.

Each day cell also shows pricing:

- Default nightly price comes from `BookableItem.starting_price`.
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

## Manage Availability

Use `Block` in day/range details to close a date range manually.

Fields:

- `Start date`
- `End date`
- `Reason`
- `Notes`

Saved blocks appear in the grid and day details. Authorized staff can remove
them from those details; the original record identity is retained even when the
closure is projected onto the combined product. Form errors retain entered values.

## Manage Nightly Pricing

Use `Price` in day/range details to apply a temporary nightly rate.

Fields:

- `Start date`
- `End date`
- `Nightly price`
- `Label`
- `Notes`

Saved overrides appear in the grid and day details, where authorized staff can
remove them. A rate override does not consume inventory. Form errors retain values.

## Reservation Visibility

Day details and List View link to the existing reservation workspace. Shared
inventory projections preserve the owning reservation identity and do not
double-count a record in aggregate totals. Search does not hide the booked state
of a displayed night. Rooms shows real nights, not invented hourly inventory.

That means the calendar is the visual scheduling surface, while the `BookingInquiry` record stays the source of truth for reservation details.

## Data Models Behind The Calendar

- `BookingInquiry`: CONFIRMED, non-admin-test reservations shown as booked nights.
- `AvailabilityBlock`: manual closures for owner holds, maintenance, or blackout dates.
- `DailyPriceOverride`: temporary nightly pricing for selected date ranges.
- `CalendarFeed`: Airbnb iCal and Google Calendar feed metadata for each stay.

## Airbnb iCal Sync Roadmap

MLADIS already stores Airbnb iCal URLs on `CalendarFeed.airbnb_ical_url`. The calendar UI must not pretend a stay is synced just because a URL exists. Treat these as separate states:

- `feed configured`: `CalendarFeed.airbnb_ical_url` exists and the feed record is active.
- `feed synced`: a backend sync job successfully imported or updated events from that feed.
- `calendar rendered`: imported reservations, manual blocks, and price overrides are shown through the existing calendar API.

Recommended implementation:

1. Add a backend service named `AirbnbICalSyncService`.
2. Add a management command named `sync_calendar_feeds`.
3. For each active `CalendarFeed` with an `airbnb_ical_url`, fetch the iCal feed, parse `VEVENT` records, and persist them through the booking domain.
4. Preserve external identity using Airbnb/iCal fields such as `UID`, `DTSTART`, `DTEND`, `SUMMARY`, and `LAST-MODIFIED`. Add explicit external-source fields or an `ExternalCalendarEvent` model before mutating reservations if the current `BookingInquiry` schema cannot safely store that identity.
5. Upsert records instead of blindly creating duplicates.
6. Store sync metadata on `CalendarFeed`: last sync time, last status, last error, and imported count.
7. Show sync warnings in `/ops/calendar/` notifications when a feed is missing, stale, or failed.

The source of truth for the rendered calendar remains:

- `BookingInquiry` for reservations.
- `AvailabilityBlock` for manual blocks.
- `DailyPriceOverride` for price overrides.
- `CalendarFeed` for external-feed configuration and health.

Do not fake imported Airbnb reservations in the UI. If a feed is not synced, the UI should say the feed is configured but awaiting sync.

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
