# Account reservation progress production verification

- Feature: `account.reservation.progress`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.progress.json).
- [Release manifest](2026-12-09-1.md): `release/2026.12.09-1` at
  `85269dd80f32411eebf0ce6222604f58a084cde5`. Viber approved candidate
  `4e8abb69d5a36b8e2540654f31ac7948b1ce6ac1`; the release differed only by
  its manifest. The scoped implementation was `7ba442a`.
- VM package timestamp: `20261209T110346Z` (6:03:46 a.m. EST).
  Package SHA-256: `5900d347578dca9797258164e5a90a1a09e68f1b247c19ea656304fa19e5e365`.
  The non-pruning launcher completed with no pending migrations; VM
  collectstatic and Django check passed. MLADIS and Caddy stayed healthy
  after the restart. The local runtime export was restored after packaging.
- Rollback: `release/2026.12.08-4` at
  `675ed3f6da81b3fccaae15f8dc48205bba937291`. Both preflight and launcher
  archives were retained and inspected for the SQLite and manifest entries.
  Launcher backup: `mladis-runtime-20261209T110408Z.tar.gz` (10,655,488 bytes),
  SHA-256 `a6c528d0ae37b3d00784c9e31e30e70cb5d7c48f87f4a3412feea3048810891b`.
  Preflight backup: `mladis-runtime-20261209T110304Z.tar.gz` (10,655,481 bytes).
- The live template used version `account-reservation-progress-20261209-2`.
  JS matched the approved bundle:
  `6d6a39a845d07eca015697ab57039acb37cf6aab024e0923a4b47fc2f2241b7c`.
  Served CSS matched the VM's collected output:
  `640a2396f54f11459452de17f26409c90311bf0dabc7ce238c73e4eb42bdd3da`.
  Its only difference from approved source was the expected static image URL
  rewrite; the hashed image returned HTTP 200.
- Actual server smoke: health, home and sign-in HTTP 200; account, account
  detail and ops redirected to sign-in. The anonymous summary returned no
  profile or reservations.
- Browser smoke: live home rendered at 1440 x 900 and 390 x 844. With live JS
  and CSS, the protected document and account response were replaced in the
  browser with the live shell and synthetic fixtures. Nine progress cases
  passed at each width (18 total). No uncaught page errors, failed application
  resources or horizontal overflow. The harness blocked non-read requests.
- Authenticated production API, ownership, persistence and current payment
  provider state remain **NOT_TESTED**. No real guest records, payments,
  emails, edits or cancellations. The parent verification status is unchanged.
- The matching restricted Drive archive and receipt were read back and
  checked for SHA-256, byte length, parent and named-user permissions.
