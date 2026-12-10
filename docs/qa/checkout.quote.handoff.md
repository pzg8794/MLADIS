# checkout.quote.handoff

**State:** Locally verified; not deployed. **Owner:** Booking.
**Application revision:** `8840ac3d4c57ccdc5d6100b262eec78d67053e52`, branch `review/checkout-quote-handoff`.

- Staff: Reservations > Send reviewed quote. Review the dates, occupancy, final stay price, fees and deposit terms; then send. A failed email is reported without losing the saved quote.
- Guest: the linked account or the private email link opens the reviewed stay amount, separate refundable damage deposit hold, and terms. An inquiry or quote does not reserve the stay, collect payment, or create a hold.
- Checkout requires reviewing and accepting the current revision. It uses saved amounts and checks availability and policy consistency again. Changed stay details or terms require a fresh review.
- Verification: 27 targeted tests; 393 isolated bookings/operations tests; Django checks, migration drift and collectstatic passed; Django frontend bundle built; staff and guest Django-rendered quote pages checked in Chromium at 1440px and 390px. Browser testing used synthetic rendered pages with external requests blocked. Email and Stripe were simulated.
- Evidence: synthetic-only fixture report in the matching restricted Drive folder. Drive metadata readback verified its parent, named-user permissions, 1494 bytes and SHA-256 `e9c654ff6392fc365eaa7dc0a802ab6810169558716ea554ca516672b9535f6a`. Drive record ID: `18CAc5ibboR8sFHeqNTOz3ZXA-eTYiB3S`.

No production deployment, guest email, or live payment was performed.
