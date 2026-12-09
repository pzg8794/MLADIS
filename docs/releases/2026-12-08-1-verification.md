# Homepage stay comparison release verification

Piter accepted the local preview on December 8, 2026. Viber independently
reviewed the GitHub source and contracts in the MLADIS Framework Manager and
cleared continued validation subject to the release gates. The
[release manifest](2026-12-08-1.md) records the dispositions and the approved
layout limits. The approved application payload is `188f5ca4af309324a108ed17f09224f582aab1de`.

- Release `release/2026.12.08-1`, deployed commit
  `446bc4c5b35d0f8b888b9e0d245b5de6f6fbaa2b`. The release commit adds only the
  manifest to the approved candidate.
- The active VM identity recorded `20261209T015510Z` (December 8 at
  8:55:10 p.m. EST) and archive SHA-256
  `c9ed920b439cf0f0e206e2c89fbba14bbd017c5d130fda1e57e98fedaf966446`.
  The generated CSS and JavaScript on the VM matched the approved files.
- The launcher created and retained the 11 MiB runtime backup
  `mladis-runtime-20261209T015616Z.tar.gz`. The preflight VM identity and the
  tags checked locally and on origin resolved rollback to `release/2026.10.29-2` at
  `bbaecfb05286bd5c7688bea8e75aa73deddddf8f`.
- The full bookings suite passed all 317 tests using environment values
  scoped to the test process. The nine sign-in contract tests, Django system
  check, migration drift check and Django bundle build passed. The named
  local HTTPS runtime contract and interactive desktop/mobile checks passed
  before the release.
- Production reported no migrations to apply, completed `collectstatic` and
  Django system checks, and reported `mladis` active. `/healthz`, `/` and
  `/accounts/login/` returned 200. `/admin/` and `/ops/dashboard/` returned
  their expected sign-in redirects.
- Live Chromium checks at 1440 by 900 and 390 by 844 verified the Bento
  and stacked layouts, loaded stay photos and map, the map link, all three
  stay detail URLs returning 200, and both homepage CTAs. The booking CTA
  opened the existing inquiry form with four stay selector options. No
  horizontal overflow or application errors were observed. The live smoke
  ended at the form before submission.
- The existing MLADIS Drive QA evidence folder contains the verified archive
  `MLADIS-homepage-release-2026-12-08-1-QA.zip` with the live desktop and mobile
  screenshots. The release branch is the existing
  `codex/marketing-funnel-unblocker`. Production package pruning was disabled.
