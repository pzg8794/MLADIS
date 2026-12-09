# Release 2026.12.09-11 verification

Scope: [public.agent.discoverability](../qa/public.agent.discoverability.json).
Viber approved candidate `a5fb709694854c06c76846385a97836ab436406b`. The release
commit `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942` adds the manifest only.

- Production runtime artifact SHA-256 `3cb454a49cf301854e04d3b56227326a58d5b6c22822e4ac1e044a5c2384c2f6`.
- Existing non-pruning deployment pipeline passed. Application and proxy active; health, collectstatic and Django check passed with no migrations pending. Verified preflight and pipeline SQLite/runtime backups, rollback `release/2026.12.09-10`.
- Canonical local serves the same Git revision with matching JavaScript and CSS after the expected collectstatic rewrite. Loopback, tunnel, and production smoke passed health, public routes and anonymous protections. Ordered public policy titles/descriptions match on all three and are unchanged from release 10. Local owner work, data and environment were preserved.
- On homepage and all three stays, actual 1440x900 and 390x844-browser checks in English and Spanish passed (16 on production; 16 on canonical local). Booking agent and contextual sign-in are visible, login reaches the existing flow, inquiry remains available, anonymous composer is unavailable, and Trust Promise and rules section/tab persist. Zero app exceptions or writes; production CDN telemetry was intentionally blocked.
- Pre-release evidence includes 32 isolated browser cases with real local password sign-in, mocked replies and denial recovery; 28 focused and 337 bookings tests; reproducible assets, Django check and migration drift passed.
- Protected Drive archive `public.agent.discoverability-release-2026.12.09-11-qa` and receipt were read back for SHA-256, length and named-user permissions.

**Release verifies discoverability, not production agent responses.** No real
production guest login, provider request, payment, or business mutation. Overall
operational acceptance remains on hold pending separate authorized canary.
