# public.booking.create.customer_identity

**State:** Locally verified; independent review pending; not deployed.
**Application:** `5cc21c8317dfd3c89d727ef5b5959ea689dc8d47` on `review/inquiry-customer-identity`; independent of quote and receipt branches.

An authenticated repeat guest changing only the booking contact email could hit a one-to-one customer-profile constraint and receive an HTTP 500. The inquiry now uses the signed-in account's own profile, preserves the separate per-request address, and rejects conflicting account email without relinking records. Explicitly owned reservations and their invoice summaries cannot be claimed by a matching contact email. Unassigned, unambiguous historical records remain accessible and signup no longer reassigns an already-owned booking.

54 focused tests and 388 isolated bookings/operations tests passed. Django check, migration drift and collectstatic passed. No migration, provider calls, real guest messages, branch merge or production work.

Restricted Drive evidence: `14dxIEvsl3fLCiykrCwYeW0YNNXHYYwHC` (801 bytes, SHA-256 `e52b07d35e514a483830be83c978726cc78de8a308132df85a6239cddbcb38a0`; parent and named-user permissions verified).
