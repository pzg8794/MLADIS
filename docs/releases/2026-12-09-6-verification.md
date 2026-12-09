# Reservation host contact production verification

- Feature: `account.reservation.contact_host`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.contact_host.json).
- [Manifest](2026-12-09-6.md) and VM identity: `release/2026.12.09-6` at
  `6f918f37a4291f59c3bcfdc4caa26b8111de3955`. Only the release manifest differs from
  Viber-approved `f3e9a67ea5e7295d2863bd77acda40a3ae4a35ed`.
- Package stamp `20261209T131131Z` (8:11:31 a.m. EST); SHA-256
  `154ebf1de30c88d40b670f96886c5fce794895df21e07dcd40886e852ead070a`.
  Non-pruning deployment; no pending migrations, collectstatic and Django
  check passed, MLADIS/Caddy active. Ignored local runtime export restored.
- Rollback `release/2026.12.09-5` at
  `e3677255653ff82f4d4e1165c4066fcd3e04a4a3`. Both retained backups
  readable; SQLite and manifest entries present. Launcher backup
  `mladis-runtime-20261209T131158Z.tar.gz` (10,655,585 bytes), SHA-256
  `0280ffd449ce1c04ee3072f0f010cfbc0f7116041356f4c484d1a22373cff7bd`.
- Actual home, health and sign-in returned 200. Account, detail, and ops
  dashboard redirected anonymously. Anonymous account API had no reservations.
- Live JS matches committed SHA-256
  `7f2e814d497070185f48554d63c31fd8464ff376a7498892978ce01a10ec9a16`.
  Collected CSS matched after expected static URL rewrite; SHA-256
  `b218671e5434350ef3e640277cf6edc39a4c95db145be1ffefbcea65c3eacf6d`.
- Chromium verified all seven acceptance categories at 1440x900 and
  390x844 (14/14). Tested the usable configured production contact without
  recording its value; alternate/missing/malformed contact and reservation data
  remained browser-local. Canonical selected subject, older and flexible
  reservations, empty account, keyboard, and detail/edit/cancel/history
  navigation passed. No JS errors, overflow, or application writes.
- Actual authenticated production reservation context, email client
  activation and delivery remain **NOT_TESTED**. No real guest records,
  mails or configuration edits.
- Production QA archive and matching restricted Drive receipt are pinned via
  the same feature ID. Verified SHA-256, byte length, parent and named-user ACL.
