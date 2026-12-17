# ops.deposits.workspace | December 16, 2026

Canonical local only. [Feature dictionary](../architecture/booking-neuron/ops.deposits/index.json) and [protected verification record](https://drive.google.com/file/d/1GX0GBW6bsbL82oX3hc1liOiPLr1-Fe7d/view) (1403 bytes, SHA-256 `adf6744949a3b901c857df2c83a85d7b2e3337ee2029d26976dc636c062de8b3`). All three reference stages and evidence verified by hash, length, parent and restricted grants. Git contains no guest rows or exports.

- Implementation af30fcc84a2c466154d8dc883da3fa5125b1635c; interruption test 5037a89852303013128b7000c0ed717c34c85a99.
- Local a2d39f3995815568b6332dd85f4de321794ee56b -> e189ca7421e23c553f4d132d780010e83e22e0f4 -> a636bb2d65b74cb137de10dcad1acedc0d4626bf (last delta test only, branch `codex/deposits-local-20261216`). The eleven paths match the tested worktree; existing edits and modes retained.
- Local private runtime archive verified against initial revision, media presence and SQLite integrity before application. No migration. Local Gunicorn worker reloaded; origin and local tunnel health passed. Serves JS `c65c9c2909058f0e7972518219ddd4e155b0b380ef0a4ba7a01fd257b2b5f351` and CSS `fe599729f21eab4ae32f08cc3bac4e1e3e197a0824891067a3b424343c0199cb`.

## Domain and workflow

Use /ops/deposits/ for direct damage deposits and stay holds only. Payments and its Airbnb Paid evidence remain separate. One row per source plus primary key; filter on recorded status and kind. Refresh reads both tables; no synthetic backfill. An authorization requires the correct reference, not a checkout or staff assertion. Capture due uses a scheduled stay capture, not estimated provider expiry. Canceled counts records updated in seven days; status filter covers all dates. A linked stay statement is not a damage receipt or refund. See [earlier record-state controls](https://github.com/pzg8794/MLADIS/blob/0546fb05a024019cbedfdd32255d747548bac6c5/docs/qa/ops.deposits.workspace.record_state_integrity.md).

Review records a staff decision without moving funds. Guest requests require an eligible direct guest, matching email, privileges and explicit confirmation. No automatic customer contact. The version and database claim guard stale and duplicate submissions. If an external outcome is unknown, do not resubmit: check provider or mail logs and reconcile the pending record manually first. Provider releases are disabled by default. No real releases, messages, provider verification or production activity. Stripe HOLD.

## Verification

- Django isolated SQLite, memory email, simulated provider boundary: 62/62 passed including Payments, permissions, finance, dashboard and Deposits. System check, migration drift check and collectstatic passed. Frontend build passed with size warnings; layout/domain tests 35/35 passed.
- Focused repeat including interrupted initial GET and successful Retry: 10/10. Use Django test label `bookings.test_ops_deposits_workspace`, MLADIS_DEPOSIT_BROWSER=1 and QA_NODE, QA_PLAYWRIGHT, QA_CHROME, QA_OUTPUT in an isolated environment. The [browser script](../../frontend/tests/deposits-workspace.test.cjs) requires a disposable loopback port and blocks external browser requests.
- Desktop 1440, tablet 834, mobile 390: tested Refresh, Retry, search, Filters, kind/status, due-only, View all, scheduled item, Clear, filtered CSV, row/details, paging and page sizes, reservation and payment links, workspace fallback, Back, statement and download, review/cancel/confirm, guest request, simulated release, disabled states, close and Escape. Checked internal scroll and reflow through 320-1440. No uncaught page errors in the synthetic scenario.
- Existing signed-in local page: 29 records; checked summary, page navigation, list and selected detail with no horizontal spill at 1440/834/390. No guest actions on real rows. Stored authorizations do not establish current provider balances.
- Recovery: preserve unrelated work; restore only these changed application paths and paired assets from the local parent above, reload the local worker and verify health and hashes. Never roll back financial or guest data to revert a UI change. No production deployment.
