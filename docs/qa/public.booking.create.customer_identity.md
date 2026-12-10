# public.booking.create.customer_identity

**State:** Locally verified; independent review pending; not deployed.
**Application:** `5cc21c8317dfd3c89d727ef5b5959ea689dc8d47` on `review/inquiry-customer-identity`; independent of quote and receipt branches.

An authenticated repeat guest changing only the booking contact email could hit a one-to-one customer-profile constraint and receive an HTTP 500. The inquiry now uses the signed-in account's own profile, preserves the separate per-request address, and rejects conflicting account email without relinking records. Explicitly owned reservations and their invoice summaries cannot be claimed by a matching contact email. Unassigned, unambiguous historical records remain accessible and signup no longer reassigns an already-owned booking.

54 focused tests and 388 isolated bookings/operations tests passed. Django check, migration drift and collectstatic passed. No migration, provider calls, real guest messages, branch merge or production work.

Restricted Drive evidence: `14dxIEvsl3fLCiykrCwYeW0YNNXHYYwHC` (801 bytes, SHA-256 `e52b07d35e514a483830be83c978726cc78de8a308132df85a6239cddbcb38a0`; parent and named-user permissions verified).

## Compatibility With Quote and Receipt

All 412 bookings/operations tests passed in a disposable composition of the identity application, quote `86aafda2b4f60772a0b5da01bd8dcbfea6c01cbf`, and receipt `934fc1ad5743c614bed0bfd9a9ceba533bd63254`. Migration drift and collectstatic passed. Apply the identity payment-context ownership predicate, retain the quote's read-only GET, and omit the superseded exception handling for repricing. The branches remain separate; no integration release was made.

Restricted Drive evidence: `1KHoZX8JTkyQ_dc8ctRqfhk_BlBs_r8TA` (615 bytes, SHA-256 `316d21041cfbd99bd65cf0218e68e547e9d5c2c364692ba9c55307627612770a`; parent and named-user permissions verified).
