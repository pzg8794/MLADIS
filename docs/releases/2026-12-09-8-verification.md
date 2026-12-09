# Account reservation load recovery: production verification

- Feature: `account.reservation.load_recovery`, Booking / Reservation
  Request. [Feature record](../qa/account.reservation.load_recovery.json).
- [Manifest](2026-12-09-8.md) and VM identity: `release/2026.12.09-8` at
  `c6ef6dc89f9f02265794e729c39d2eb7cff9a992`. Only the manifest
  differs from Viber-approved `be78551e63bd5aa90f73e560c448e5152d2e39f7`.
- Package stamp `20261209T192530Z` (2:25:30 p.m. EST); SHA-256
  `0a93d56a068334f26ae7a3f659b26fa11f8973e9048da9c1f41676ec439e5422`.
  Non-pruning deploy, no migrations, collectstatic and Django check passed.
  MLADIS/Caddy active. Ignored local runtime export restored.
- Rollback `release/2026.12.09-7` at
  `d2989bb47658825ace19ba955b7feb89a7c23235`. Both retained backups
  readable with SQLite and manifest entries. Launcher backup
  `mladis-runtime-20261209T192613Z.tar.gz` (10,656,231 bytes), SHA-256
  `9477062191ab7c1486ea524f880ccc9bd79e67bd663e241d2e65aa2f5c0201ae`.
- Live home, health and sign-in 200; anonymous account, detail, edit and
  ops dashboard 302. Anonymous summary had no reservation records.
- Live JS SHA-256 `01d3cb88d3eea751a0f3d1dbd1b2b1585ac42b89fc01f3fcfe7debdc65ee59c9`.
  Collected CSS matched after expected static URL rewriting, SHA-256
  `80701fdfc86e409c873be2ee1adb502f873b0fc99372a81537716667ef5ddf04`.
- Live bundle passed eight cases at each of 1440x900 and 390x844 (16/16)
  using browser-local account responses: first load, empty, 500/network
  recovery, successive failures, duplicate-suppressed retry, safe invalid or
  expired response, older detail and rejected edit. Focus, navigation,
  existing draft/history/identity/host and actions preserved. No page
  exceptions, overflow or application writes. Intentional failure injection
  generated expected browser resource messages.
- Actual authenticated production retrieval and session recovery remain
  **NOT_TESTED**. No customer records or application mutations.
- The same feature ID indexes the restricted Drive QA archive and receipt.
  Verified SHA-256, size, expected parent and named-user permissions.
