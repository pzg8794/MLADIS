# Booking inquiry completion production verification

- Feature: `public.booking.create`, Booking / Reservation Request.
  [Feature record](../qa/public.booking.create.json).
- [Release manifest](2026-12-08-3.md): `release/2026.12.08-3`, deployed
  commit `c652b2ae6ef5a87e3730054290b47f2af8dd7b35`. The application matches
  Viber-approved implementation `4e4f41d2d2e904accde73b2618e6c566c50a1ec7`.
- VM package identity timestamp: `20261209T031416Z` (December 8, 10:14:16 p.m. EST).
  Artifact SHA-256:
  `badd6ca6e3c7f609f108b30b5630735880af2c1b0b72f07e6062e192941ef6d4`.
  The VM and public HTTP bundle matched the committed JavaScript hash:
  `d4ef1a2a40a1b8beb1dbf861a849451226a895da490b1e961c9ee29cba608910`.
- Rollback: `release/2026.12.08-2` at
  `4dcdec75e413f1fe54767f710edc3b515bb37286`. Retained
  `mladis-runtime-20261209T031433Z.tar.gz` (10,653,486 bytes) on the VM.
  The SQLite and manifest entries were readable. No migrations applied,
  no pruning, no runtime restore, and no schema reversal required.
- Preflight: 322 bookings tests, nine sign-in tests, Django system check
  and reproducible bundle passed; no migration drift. Authenticated local
  browser testing verified autofill and actual SQLite account linkage.
- VM collectstatic and Django checks passed. MLADIS and Caddy remained
  active. Health, homepage, summary and login returned HTTP 200; admin and
  ops dashboard redirected to their expected login routes.
- Live Chromium passed four cases: homepage and G-102 detail at both
  1440 x 900 and 390 x 844. The deployed bundle preserved the draft after
  a simulated validation error, displayed the fixture reference, suppressed
  a repeated submit, and restarted with clean inputs and the correct stay.
  No uncaught JS errors or horizontal overflow were observed.
- Production browser requests that could write were intercepted. The four
  simulated failures and four simulated successes never reached the booking
  endpoint. **Production persistence and notification delivery were not
  tested.** No real inquiry, email, hold or payment was created.
- Matching protected Drive evidence:
  `public.booking.create-release-2026.12.08-3-qa`. The archive and receipt
  passed readback for parent, named-user access, checksum and length.
- Viber explicitly approved the exact candidate after the signed-in QA
  and is the closeout reviewer. No next feature is authorized here.
