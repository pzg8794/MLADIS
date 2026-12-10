# Calendar Pricing to Reviewed Quote

- Feature: `ops.calendar.price_override`. Owner: Booking Operations.
- State: calendar records and issued-price integrity verified locally; calendar-to-quote context is incomplete; production not tested.
- Source: exact composition in [recovery QA](ops.release.data_preserving_recovery.md).
- [Restricted Drive evidence](https://drive.google.com/file/d/1iIUbh4tW_wkaHkXBMkbh_wDQfJoI73Co/view): `6359` bytes, SHA-256 `cbfa9a3c41b915f9bd977721654f9334c15f72b65a7df7fbf39164561a32068c`. Verified 2026-12-10.

Desktop staff Calendar created a block; Django admin removed it and created
and removed nightly overrides. The calendar showed the override, but a new
two-night inquiry and its staff quote form still started with the prior $100
estimate. Staff could issue a manually reviewed $187 quote. The 390px guest
page and SQLite both retained $187 after a price change, with no payment or
deposit authorization. One focused role test verified nonstaff cannot add
or remove either type of calendar record.

Proposed follow-up: show active nightly overrides on the staff quote form
as review context, without recalculating the final staff-entered amount or
rewriting issued quotes. Current pricing contracts do not establish how to
combine overrides across physical units or replace maximum occupancy, base
rate, or fees.

Ledger baseline: 44 rows at release 11 and the tooling review; 45 on the
authentication review branch after the additional feature record. The
historical 13 production-user passes do not verify this candidate.
