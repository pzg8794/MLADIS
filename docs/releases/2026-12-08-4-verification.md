# Account reservation reference production verification

- Feature: `account.reservation.reference`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.reference.json).
- [Release manifest](2026-12-08-4.md): `release/2026.12.08-4`, deployed
  revision `675ed3f6da81b3fccaae15f8dc48205bba937291`. Application and launcher match
  `fc59ba06eda2b090e5f8397dfa8ae261f21b1404`, explicitly approved by Viber.
- VM package timestamp: `20261209T040015Z` (December 8, 11:00:15 p.m. EST).
  Artifact SHA-256:
  `28e2b11eea62ee4f4c7b6187a5069dee7af7e2a21e8193bcc7f44dc830e579bd`.
  VM and public hashed bundle matched the committed JS SHA-256:
  `ef4a02da41cc80d3605c97f66cb9dfafd11504cac47c01f4eb6d60ed07295336`.
- Rollback: `release/2026.12.08-3` at
  `c652b2ae6ef5a87e3730054290b47f2af8dd7b35`. The VM retained the
  10,653,684-byte pre-deployment archive
  `mladis-runtime-20261209T040034Z.tar.gz`; its SQLite and manifest entries
  were readable. No migrations applied, no pruning or runtime restore.
- Local acceptance: 24 focused, 323 bookings, nine sign-in tests and six
  browser cases passed. The release build reproduced the committed bundle.
  VM collectstatic and Django checks passed. MLADIS and Caddy were active.
- Production smoke: health, homepage and login returned HTTP 200; admin,
  ops and account paths redirected to login as expected. Anonymous account
  summary returned no reservation data.
- Four browser cases loaded the production JavaScript with a browser-local
  account route document and synthetic account response. Two creation years
  matched the expected reference and decoded host-contact subject at
  1440 x 900 and 390 x 844. No horizontal overflow or uncaught JS errors.
  No real guest data was accessed. Authenticated production API, ownership
  and persisted-reference parity remain **NOT_TESTED**. No requests to
  create, edit, cancel, pay or send mail were performed.
- Restricted Drive archive and receipt for
  `account.reservation.reference-release-2026.12.08-4-qa` matched each
  local SHA-256, byte length, parent and named-user access on readback.
- This verification does not change the status of `account.reservation.view`.
  Stop at Viber release closeout.
