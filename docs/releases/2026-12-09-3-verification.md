# Reservation cancellation production verification

- Feature: `account.reservation.cancel`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.cancel.json).
- [Release manifest](2026-12-09-3.md) and VM identity: `release/2026.12.09-3`
  at `67bbbbbdac0bcdd70b565a7f4935482e1d8d54a2`, differing from
  Viber-approved `2e424d96c23ecc8a1fb970e15291a6788a41d25f` only by the manifest.
- VM package stamp `20261209T120623Z` (7:06:23 a.m. EST), SHA-256
  `cdd709b93e297711bb1f75f679c59a6f3b4ed048334fd6166d72350e77679897`.
  No pruning, no migrations to apply, Django check and collectstatic passed.
  MLADIS and Caddy active. The excluded local runtime export was restored.
- Rollback: `release/2026.12.09-2` at
  `38d6ed71d9bf1616eb1bd7594f81c9899e1ff079`. Both preflight and launcher
  archives readable and retained with SQLite and manifest entries.
  Launcher archive: `mladis-runtime-20261209T120644Z.tar.gz` (10,654,733 bytes),
  SHA-256 `007cfc4172fe5fcc88873c354df64017b241d17344e4058a5758f62988e70856`.
- Live JS matched approved source:
  `24e90a170f38a8489d72fcf3df4517f53db5ad26be9ad0204c61aa6591db80e2`.
  Served CSS differed only by the expected static image URL rewrite:
  `c253e8fd7bea6d496189a3015f3122ab9f95c4c5656c1b8e77bf3f38c088933e`.
- Home, health and sign-in returned 200; account, cancel and ops redirected
  to sign-in. Anonymous account summary returned no profile or reservations.
- Six deployed-bundle Chromium fixture cases passed at 1440 x 900 and
  390 x 844: success, policy rejection, and success with unresolved-hold
  warning. The browser fulfilled every fixture POST locally and used synthetic
  account data only. No JS errors, overflow or failed app resources. No real
  reservations, provider calls, emails, or production mutations.
- Actual authenticated ownership, cancellation-policy enforcement, persistence
  and payment-provider state remain **NOT_TESTED**. The local sequential
  repeat check passed and does not establish production behavior.
- Matching protected Drive archive and receipt verified against local hashes
  and byte lengths, expected parent and named-user permissions. Historical
  August evidence and previous/parent feature statuses remain unchanged.
