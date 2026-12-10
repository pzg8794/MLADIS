# Calendar Block to Public Availability

- Feature: `ops.calendar.block`. Owner: Booking Operations.
- State: isolated backend QA PASS; browser and production not tested for this composition.
- Source: exact composed source from [recovery QA](ops.release.data_preserving_recovery.md).
- [Restricted Drive evidence](https://drive.google.com/file/d/1O-kKM0PEo7ICiNitRv0CcVgHTVetJ8Qa/view): `2101` bytes, SHA-256 `3166c0a52644f4f28f83cdc821b420adb7dfff33a32c84836aa83b902f9bb9f1`. Parent, size, checksum and user-only permissions read back on 2026-12-10.

Seven focused tests passed. A block staff placed on either unit persisted and
made the unit and the combined stay unavailable through the guest API without
blocking the other unit. Removing the block restored the confirmation-required
response. Dates after the block remained clear. Existing tests also verified
calendar endpoints and local price-override records. This is not verification
of Airbnb calendar-feed freshness, public price presentation, or live booking.
