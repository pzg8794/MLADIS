# Account reservation route identity: production verification

- Feature: `account.reservation.route_identity`, Booking / Reservation Request.
  [Feature record](../qa/account.reservation.route_identity.json).
- [Manifest](2026-12-09-9.md) and VM identity: `release/2026.12.09-9` at
  `ddc2c3fc4aade0154ab8ff85db2798456bd7c9b7`. Only this manifest differs from the
  Viber-approved candidate `7136bdfa5b3265f0c5d2469c96d1f679d705a54f`.
- Package stamp `20261209T200616Z`; artifact SHA-256
  `4fb4accc5b5901dd07964975420a171f336696d29635605973172b0327c6592f`.
  Non-pruning deployment, no migrations, collectstatic and Django check
  passed. MLADIS/Caddy active. Ignored local runtime export restored.
- Rollback `release/2026.12.09-8` at
  `c6ef6dc89f9f02265794e729c39d2eb7cff9a992`. Both retained VM backups
  readable with SQLite and manifest. Launcher backup `mladis-runtime-20261209T201134Z.tar.gz`,
  10656475 bytes, SHA-256 `a0ae7e31ae66788f63f9523eab89979376e0cd6438aae8da879c9d08fea5e605`.
- Home/health/sign-in 200. Anonymous account/detail/edit/cancel/ops dashboard
  redirected; anonymous summary returned no reservation data.
- Live JS SHA-256 `13513689c7e830051f120b1ec626bfa8ce2b74737330edb6c38422986aea7904`.
  Collected CSS matches after expected static URL rewriting, SHA-256
  `af5a0e281bd1efa832afbcc4d56bfc46b10712279b3db43cdd63786450dfd4a1`.
- Deployed Chromium bundle: 16/16 desktop/mobile fixtures. General account
  default, exact older detail and documents, valid edit/cancel, missing
  routes with and without siblings, and both retry outcomes passed.
  Keyboard/focus, draft retention and property/host context preserved;
  no application writes or page exceptions.
- Actual authenticated ownership, retrieval and route identity in production
  remain **NOT_TESTED**. Local isolated Django protection passed 200/404/302.
- Owner local runtime check passed after deployment: loopback port 8000 and
  named `local.mladis.com` HTTPS healthy on existing `MLADIS-deploy-rebrand`
  source, not the new candidate. Owner worktree and .env preserved.
- Matching restricted Drive QA archive and receipt verified by SHA-256,
  byte length, expected parent and named-user permissions.
