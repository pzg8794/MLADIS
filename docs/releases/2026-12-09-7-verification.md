# Reservation edit amount preview: production verification

- Feature: `account.reservation.edit.amount_preview`, Booking / Reservation
  Request. [Feature record](../qa/account.reservation.edit.amount_preview.json).
- [Manifest](2026-12-09-7.md) and VM identity: `release/2026.12.09-7` at
  `d2989bb47658825ace19ba955b7feb89a7c23235`. Only the manifest
  differs from Viber-approved `cce57742e2a852959dc3bc8544a7e536f6a407ba`.
- Package stamp `20261209T132746Z` (8:27:46 a.m. EST); SHA-256
  `32e1ee42c1c1bf94392bdff412a352625b5e10de8cf4b0cd874b6af7c7f3bae5`.
  Non-pruning deployment, no pending migrations; collectstatic and Django
  check passed. MLADIS/Caddy active. Ignored local runtime export restored.
- Rollback `release/2026.12.09-6` at
  `6f918f37a4291f59c3bcfdc4caa26b8111de3955`. Both retained runtime
  archives readable with SQLite and manifest entries. Launcher backup
  `mladis-runtime-20261209T132816Z.tar.gz` (10,655,992 bytes), SHA-256
  `b184d7459dd42f5c1e70d7c236ac7ac2d447a16daf20b318d4f9bfce1f07123f`.
- Actual home, health and sign-in 200; account, edit and ops dashboard 302
  when anonymous. Anonymous summary returned no reservations.
- Live JS matches approved SHA-256
  `2a91f383d97dc645e5ff64e358bbf07513e02d8f438520f809992ae0302fad16`.
  Collected CSS equals the unchanged approved CSS after static URL rewriting,
  SHA-256 `b218671e5434350ef3e640277cf6edc39a4c95db145be1ffefbcea65c3eacf6d`.
- Deployed bundle Chromium: eight acceptance categories at each of
  1440x900 and 390x844 (16/16). Wording, date and guest calculations,
  discounts, zero/positive deposit projection, synthetic authorization,
  422 retention and successful feedback/navigation verified. The browser
  intercepted all edit POSTs and served synthetic responses; the success
  fixture then opened the detail view explicitly. No overflow or page errors.
- Actual authenticated production validation, pricing/persistence,
  server redirect, and financial lifecycle remain **NOT_TESTED**. The real
  local Django validation/save path already passed; no production customer
  records, application writes, or provider calls in this smoke.
- The protected Drive QA archive and receipt share the same feature ID.
  Verified SHA-256, byte length, expected parent, and named-user permissions.
