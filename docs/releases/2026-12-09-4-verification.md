# Reservation history production verification

- Feature: `account.reservation.history`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.history.json).
- [Manifest](2026-12-09-4.md) and VM identity: `release/2026.12.09-4` at
  `f9fedfe462a2c789ef2478f694296f20ceb0e8c1`. Only the manifest differs from Viber-approved
  `3fc79b78b8862a0fe389ee8e39c511cce83a702d`.
- VM package stamp: `20261209T122434Z` (7:24:34 a.m. EST).
  SHA-256: `ccf32a33ed5ea59e16608da18807194eb4a72eb4b9a9d12833aeffa20835588b`.
  Non-pruning deploy, no pending migrations, collectstatic and Django check
  passed. MLADIS/Caddy active. Excluded local runtime export restored.
- Verified rollback: `release/2026.12.09-3` at
  `67bbbbbdac0bcdd70b565a7f4935482e1d8d54a2`. Both retained VM backups
  were readable and contained SQLite and manifest entries. Launcher backup
  `mladis-runtime-20261209T122454Z.tar.gz` (10,655,147 bytes), SHA-256
  `fcd68da794c8641c5a27a3c125433bb7f671d4863e41c878ef510358e365d368`.
- Actual home, health and sign-in returned 200. Account, detail and ops
  redirected to sign-in. Anonymous account summary returned no records.
- Live JS matched approved bytes:
  `9a0d68c7ae79ab7d813bf9ec250ecf8fc99286ff85724561541fb2e7c553d060`.
  Live CSS matched after the expected hashed static image rewrite:
  `9a6391c349eb596c20caa4a3bada8ca9970dff8f5ab314f08aec2216aec6871e`.
- Chromium with the deployed bundle and synthetic account responses:
  12/12 cases, 0/1/4/5/7/9 records each at 1440x900 and 390x844. Counts,
  canonical ordering and links, keyboard toggle and older selected row
  passed. No overflow, page errors or production mutations.
- Real authenticated production ownership and persisted-history completeness
  remain **NOT_TESTED**. No real guest data was used. Parent and previous
  feature statuses remain unchanged.
- Matching protected Drive QA archive and receipt verified for SHA-256,
  byte length, expected parent and named-user permissions.
