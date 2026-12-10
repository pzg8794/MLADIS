# Calendar Rates on Staff Quote Review

- Feature: `ops.calendar.price_override`. Local implementation `fa8807049aa5a54942f7f00001f487a11c95fc52`; production not changed.
- Prior gap: [calendar-to-quote assessment](https://github.com/pzg8794/MLADIS/blob/0386f6533afaec35b8900d38060a2291316e82bb/docs/qa/ops.calendar.price_override.md).
- [Restricted Drive QA](https://drive.google.com/file/d/1fgfkcauOi4K1xGhkX_hmtzm5T2twe2bk/view): `82064` bytes, SHA-256 `37df27f7679f8472fa1862a9b3925b830e8af85f8ebadfa3841f24d955926122`, same protected feature folder. Verified parent, size, checksum and named-user permissions on 2026-12-10.

Staff see active overrides intersecting the actual stay nights, identified
as selected stay or component unit. Rates, stay dates and no-overrides state
are visible without saving anything. Checkout-day overrides are excluded.
Overlapping records are listed separately; neither the default nor the final
staff-entered amount is recalculated. Issued quotes and guest pricing are
unchanged.

23 quote tests and 418 composed booking/operations tests passed; Django,
migration drift and collectstatic passed. Local Chromium at 1440 and 390
verified the staff section, kept the existing amount until staff changed
it, and showed only the reviewed amount to the guest. Persisted proof found
no payment, deposit or acceptance. The archive contains the exact temporary
composition, fixture harnesses and synthetic screenshots.

React calendar rate edit/delete and automated rules for combining overrides
remain separate. No production or live provider operation.
