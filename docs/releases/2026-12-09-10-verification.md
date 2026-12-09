# Release 2026.12.09-10 verification

Scope: [public.home.house_rules](../qa/public.home.house_rules.json), Booking.
Viber approved candidate `d8c0a41e4b575b2febf777777f2bd29bfcb04ce6` for rules only.
The release commit adds only the [release manifest](2026-12-09-10.md).

- Production and canonical local: `5db54b847c7144957a8a34d71ec2f04f0efdccd8`.
- Production artifact SHA-256: `c9cfbc88efb097ac76bbf6e53af27bb047bed543cb01e5060c03d4a9b5cb4a07`.
- Verified rollback: `release/2026.12.09-9`. Preflight and release-pipeline SQLite/runtime archives verified for presence, length, SHA-256 and DB/manifest entries. Production deploy used the documented non-pruning pipeline.
- Production Django check and collectstatic passed; no pending migrations. Application and proxy active. Production, canonical loopback and its tunnel all passed health checks.
- Canonical owner launcher serves the same tag. No tracked runtime diff against the tag. Local data and configuration remained local; untracked files were preserved byte-for-byte and independent document edits reconciled. SQLite quick check passed; no pending local migration.
- [Critical read-only smoke](../qa/public-critical-smoke.mjs) passed across both environments: served JS byte match, collected CSS match after static filename normalization, public boot and anonymous access restrictions. The ordered public rule titles and descriptions matched across production, loopback and tunnel. No private database or configuration was copied between environments.
- Browser verified home Trust Promise and featured rules, plus the section, anchor and complete House Rules tab on G-101, G-102 and the combined stay. At 1440×900 and 390×844, rendered rule text and order matched the APIs; no app exceptions or writes. Spanish, more than four rules, an empty response and a different featured stay were tested without writes. Deliberately blocked browser telemetry is not an app exception.
- Rules QA: 50 focused and 337 full bookings tests passed, plus 9 standalone sign-in checks. Django check, migration drift and reproducible frontend build passed on the candidate.
- Matching protected Drive evidence, `public.home.house_rules-release-2026.12.09-10-qa`, was read back for SHA-256, length and named-user permissions. The feature record links its receipt by key.

The release corrects a hidden rules section (gated on unrelated review
highlights), a truncated rules tab and a homepage anchor that showed general
guidance instead of actual rules. A narrow feature check or healthy process was
not evidence that public capabilities still worked across releases.

**System operational acceptance stays on hold.** Guest discovery of the booking
agent is a separate incident. The isolated signed-in composer passed, but
authenticated production agent access and provider response were not tested.
