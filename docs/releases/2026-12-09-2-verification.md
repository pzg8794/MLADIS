# Reservation edit production verification

- Feature: `account.reservation.edit`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.edit.json).
- [Release manifest](2026-12-09-2.md) and VM identity: `release/2026.12.09-2`
  at `38d6ed71d9bf1616eb1bd7594f81c9899e1ff079`. Only the manifest was added to
  Viber-approved candidate `a4ccf8f66a6ef29a399024df2c35ec0b202d16c8`.
  VM package timestamp `20261209T114447Z` (6:44:47 a.m. EST), SHA-256
  `93d0d9ebe95af449f7acb01d507d94d04c994a0beaa0e340fb533a4c4658de6b`.
- Documented non-pruning release; no migration pending. Django check and
  collectstatic passed. MLADIS and Caddy active; local runtime export restored.
- Rollback: `release/2026.12.09-1` at
  `85269dd80f32411eebf0ce6222604f58a084cde5`. Both retained archives were
  readable and included SQLite and manifest entries. Launcher backup:
  `mladis-runtime-20261209T114510Z.tar.gz` (10,654,775 bytes), SHA-256
  `a35f1256648732c155c0aad9f7f385ef355666ba20d3e4c1b580626472b2f15c`.
  Preflight backup: `mladis-runtime-20261209T114400Z.tar.gz` (10,654,764 bytes).
- Live JS matched the approved bytes:
  `b3be397cd52e508b22512f9a4ed7170811db3c0d105fb3f11481f7c460ec8388`.
  Collected CSS differed from approved source only by the expected hashed
  image URL; served SHA-256:
  `76700b767cc6ad7082749215ca4a1eeb4e1cefb7b266beb58e39d20034421c7d`.
  Both were served with `account-reservation-edit-20261209-1`.
- Actual anonymous smoke: HTTP 200 for home, health, and login. Protected
  account/edit/ops routes redirected to sign-in. Account summary returned
  no profile or reservations.
- Deployed bundle passed rejection, recovery and reload at 1440 x 900 and
  390 x 844. The browser harness fulfilled four POSTs locally, simulated
  save navigation, and served synthetic account documents and data. Field
  errors, focused summary, five retained inputs, success feedback, and
  reference/status presentation passed. No page errors, failed application
  resources, horizontal overflow or production mutations.
- Authenticated production ownership, server-side validation, actual pricing
  and persistence remain **NOT_TESTED**. No real guest records or payment
  flows were used. Existing parent and progress feature statuses unchanged.
- The protected Drive QA archive and receipt were verified against local
  SHA-256 and byte length, the correct parent and named-user permissions.
