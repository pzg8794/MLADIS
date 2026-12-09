# Homepage featured-stay production verification

- Feature: `public.home.featured_stay`, Booking / Homepage.
  [Feature record](../qa/public.home.featured_stay.json).
- [Release manifest](2026-12-08-2.md): `release/2026.12.08-2`, deployed
  commit `4dcdec75e413f1fe54767f710edc3b515bb37286`. The application matches
  the approved implementation `d10d9cd27c9dc71362a327c881852305f417dd00`.
- VM identity timestamp: `20261209T022223Z` (December 8, 9:22:23 p.m. EST).
  Archive SHA-256:
  `92dad7a0aa88e8a5c7e000a145f39ccb6f01f1a1eb4126d8acd1ce7466d0f381`.
  The VM and live HTTP bundle matched the committed JS SHA-256:
  `e6442ad7449b4fd9e8da3030f31013a52eade6254985b4efba75416224a8e7d9`.
- Rollback: `release/2026.12.08-1` at
  `446bc4c5b35d0f8b888b9e0d245b5de6f6fbaa2b`. The VM retained the
  10,652,847-byte pre-deployment archive
  `mladis-runtime-20261209T022328Z.tar.gz`; the SQLite and manifest entries
  were readable. The previous release passed its homepage and summary checks
  on a test SQLite database with migration 0033 applied. No reversal is
  needed for the tested code rollback.
- Preflight: 322 bookings tests and nine sign-in tests passed, Django check
  passed, no migration drift, and the release launcher rebuilt the committed
  frontend. VM migration 0033 applied, collectstatic and Django checks
  passed, and both MLADIS and Caddy were active after release. No pruning.
- Live route smoke: homepage, site summary, login, and health returned
  HTTP 200. Admin and ops dashboard redirected to their expected login pages.
- Live Chromium at 1440 x 900 and 390 x 844: the first eligible stay
  (G-101) led the hero and comparison and was preselected in the booking
  form, consistent with the unset production setting. All three comparison
  cards and their images/links, the map link, the booking CTA, manual stay
  selection, and the detail-page-specific default worked. No uncaught
  JavaScript errors or horizontal overflow. The production setting was not
  changed, and no inquiry or payment was submitted.
- Protected Drive evidence:
  `public.home.featured_stay-release-2026.12.08-2-qa`. The corresponding
  receipt binds the archive to the deployed revision. Archive and receipt
  SHA-256, byte length, parent, and named-user access were verified against
  Drive metadata. Previous local QA remains separately versioned.
- Owner approval followed local desktop/mobile review. Viber authorized
  this release scope in [issue 47](https://github.com/pzg8794/MLADIS/issues/47#issuecomment-7538074481).
  Stop after closing the release. Ask Viber for the next scoped direction
  and wait for an actual response before starting the next change.
