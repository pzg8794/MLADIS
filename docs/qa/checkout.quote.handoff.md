# checkout.quote.handoff

**State:** Locally verified; not deployed. **Owner:** Booking.
**Application revision:** `86aafda2b4f60772a0b5da01bd8dcbfea6c01cbf`, branch `review/checkout-quote-handoff`.

- Staff: Reservations > Send reviewed quote. Review the dates, occupancy, final stay price, fees and deposit terms; then send. A failed email is reported without losing the saved quote.
- Guest: the linked account or the private email link opens the reviewed stay amount, separate refundable damage deposit hold, and terms. An inquiry or quote does not reserve the stay, collect payment, or create a hold.
- Checkout requires reviewing and accepting the current revision. It uses saved amounts and checks availability and policy consistency again. Changed stay details or terms require a fresh review.
- Initial verification at `8840ac3d`: 27 targeted tests; 393 isolated bookings/operations tests; Django checks, migration drift and collectstatic passed; Django frontend bundle built; staff and guest Django-rendered quote pages checked in Chromium at 1440px and 390px. Browser testing used synthetic rendered pages with external requests blocked. Email and Stripe were simulated.
- Evidence: synthetic-only fixture report in the matching restricted Drive folder. Drive metadata readback verified its parent, named-user permissions, 1494 bytes and SHA-256 `e9c654ff6392fc365eaa7dc0a802ab6810169558716ea554ca516672b9535f6a`. Drive record ID: `18CAc5ibboR8sFHeqNTOz3ZXA-eTYiB3S`.

No production deployment, guest email, or live payment was performed.

## Compatibility With Payment Receipt

The receipt application's diff from shared base `085961d4` to `934fc1ad5743c614bed0bfd9a9ceba533bd63254` applied cleanly to a disposable archive of quote application revision `8840ac3d4c57ccdc5d6100b262eec78d67053e52`. All 397 isolated bookings and operations tests passed with Django check, migration drift and collectstatic. This was a compatibility check, not a branch merge or approved release.

Restricted Drive evidence: `1EEtq7jq1r2c6bUqUoFr30mWzEq8dQ2et` (610 bytes, SHA-256 `6df6d121bf7067f6cd51c76cb474cd688960593db4bf6d27037c197cd01e5926`; parent and named-user permissions verified).

## Checkout Lifecycle Follow-up

The old checkout link no longer reopens a stored provider URL. Active quotes return to review; qualifying recorded authorizations can still open their receipt. Browser return and Stripe setup completion both use the same final authorization check for current terms, dates and physical inventory. Approval does not change the existing inventory-blocking states.

Retries verify the provider's session status; only a confirmed expired session can be replaced. Interrupted requests reuse stable keys, and partial authorization retains the first recorded hold. An unresolved attempt outside the retry window requires staff reconciliation. See Stripe's [session states](https://docs.stripe.com/api/checkout/sessions/object) and [idempotency contract](https://docs.stripe.com/api/idempotent_requests).

Verification on the new application revision: 36 focused tests, 402 isolated bookings/operations tests, and 34 focused tests with the separate receipt patch applied in a disposable checkout. Django check, migration drift and collectstatic passed. Existing markup and bundle are unchanged by this follow-up.

Restricted Drive evidence: `1eUnycEqhNz0-N1DiBIiy_H2PoDXm2Qgn` (963 bytes, SHA-256 `6f9689f4bc185c54fad0f2ff6c9843f2bb6181ced63e12e5e72f6b3deadc9fbf`; parent and named-user permissions verified). No real provider traffic, guest communications or production changes.

## Payment Status Follow-up

New quote checkout requires the reviewed stay and deposit together. Historical payment callbacks and records still work. Provider intent status, not checkout completion, governs authorization, reconciliation and the user-facing result. Pending intents neither trigger scheduled capture/release nor send authorization confirmations.

The exact application revision passed 404 isolated bookings/operations tests, Django check, migration drift and collectstatic. The focused suite passed 55 tests with the separate receipt patch in a disposable checkout. No schema changes, live payment calls, emails or deployment.

Restricted Drive evidence: `1IOT2Fiy9PmU-IAmABvR-eKG42m4549XS` (769 bytes, SHA-256 `db585f4e38ed9b00c7a71a1b4893ec28fb88c74f36e5e8cac1a6702becb84a32`; parent and named-user permissions verified).

## Migration Rehearsal

A disposable SQLite database preserved an existing synthetic inquiry through `0033` → `0034` → `0033`. The forward migration initializes an empty quote. Reversing it drops the quote column and any quote data; code rollback and database rollback are therefore distinct decisions.

The full feature changes templates, the committed frontend bundle and schema. It is not eligible for the Python-only deploy path. Any separately authorized release needs the documented standard pipeline, pre-deployment backup and an explicit data-preserving rollback plan. No release was attempted.

Restricted Drive evidence: `1h3bSVxnUObP7-lwRvzfpRxf19ZT_XD66` (545 bytes, SHA-256 `a3b8bc29a1cecfa80f6d679a47b8b17e1b6125ae63a48b10185d90b97410ca43`; parent and named-user permissions verified).

## Integrated Browser Verification

The separate payment receipt patch `934fc1ad5743c614bed0bfd9a9ceba533bd63254` was applied only in a disposable archive of the quote application revision. The combined bookings/operations suite passed 408 tests. Chromium at 1440, 834 and 390 px exercised the public inquiry, staff issuance, simulated email, private guest quote acceptance, mocked Stripe return, actual receipt download and duplicate callback. Account and staff projections agreed with persisted authorization and reservation states.

The real browser exposed a null-Origin CSRF rejection on the staff and guest quote forms. Token redemption keeps `no-referrer`; the private form pages use `same-origin` so normal CSRF validation continues to apply. No CSRF settings or trusted-origin allowances changed.

Current contract: all new reviewed quotes use the stay-plus-deposit checkout. Historical transaction reconciliation remains separate. The different-contact-email inquiry failure is a separate defect: a signed-in guest with an existing linked profile can receive HTTP 500 when submitting with a different email. It was observed on synthetic data and was not changed in this cycle.

Restricted Drive evidence: `1_doscecLoftNE5NhWExekRIssLTSY0mQ` (1136 bytes, SHA-256 `55997e0848b661e96ef0166b58f385f8f70b0bc451ab8f44e38450a1e5f93468`; parent and named-user permissions verified). No live integration or production change.
