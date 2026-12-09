# Reservation stay identity production verification

- Feature: `account.reservation.stay_identity`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.stay_identity.json).
- [Manifest](2026-12-09-5.md) and VM identity: `release/2026.12.09-5` at
  `e3677255653ff82f4d4e1165c4066fcd3e04a4a3`. Only the manifest differs from the
  Viber-approved `d75de21011ecd2fdf4648d12160c67a575efd007`.
- VM package stamp: `20261209T125038Z` (7:50:38 a.m. EST).
  SHA-256: `938a8245afa941f31a108d50af740a83211a9728f46a485df2dd96a8160d1398`.
  Non-pruning deploy. No migrations pending; collectstatic and Django check
  passed. MLADIS and Caddy active. The ignored local export was restored.
- Rollback: `release/2026.12.09-4` at
  `f9fedfe462a2c789ef2478f694296f20ceb0e8c1`. Both retained VM backups were
  readable and contain the SQLite snapshot and manifest. Launcher backup
  `mladis-runtime-20261209T125107Z.tar.gz` (10,655,374 bytes), SHA-256
  `96bc0e99f72d24b8bb2e1610015e51ab6ce9a8fab96a78aa4de67d8bff935a2d`.
- Home, health and sign-in returned 200. Account, reservation detail and
  ops dashboard redirected to sign-in. Anonymous summary contained no
  reservation records.
- Live JS byte hash: `1d400e91f76e3625b2240b5b9305471065eb232be3d9990849ef11c1163ee178`.
  Live collected CSS after the expected static image URL rewrite:
  `0651609869ec5801bc0e71241ceaee9cae1f541ec6e1c42aa953bf2890941d5f`.
- Deployed bundle in Chromium: 16/16 browser-local synthetic cases across
  1440x900 and 390x844. Valid exact association, overlapping names both
  catalog orders, renamed property, null ID, missing public property, old
  response without ID, empty catalog and empty history. Correct photo URLs
  and image decode, accurate selection and no overflow or app errors.
- Actual authenticated production ownership, persisted property association
  and the authenticated account API remain **NOT_TESTED**. No real guests,
  booking submissions or provider calls. Browser mutations blocked.
- Evidence archived with the same feature ID in restricted Drive; receipt
  and archive verified against stored SHA-256, byte length, parent and ACL.
