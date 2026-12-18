# ops.maintenance.workspace | Maintenance & Work Orders

Local restoration scope: June 20 view 8b6bb3aa4a0d1a293073c1dfe43db0e65589c467, confirmed by Piter.
The archived WorkOrder class diagrams match docs/architecture/work-orders. The June 12 form/ledger is not the approved layout.

CHECK: clean codex/calendar-operational-20261215 at a40f9668536453d87b620979602a84743e005c81; canonical local b4303df3523a6cc548403796b7242d374e16985c with unrelated owner edits preserved. Reuse existing worktree; no stash or new checkout. Zero local events and photos; legacy service filled empty pages with examples and hardcoded counts.

Scope: MaintenanceEvent and its MaintenancePhoto evidence, existing service, forms, staff view, workspace template and paired CSS assets, entry links from Properties, focused tests and existing feature records. Keep auth, payment processing, database schema, other workspaces, deployment and providers unchanged. Stop on scope or identity drift. Require isolated CRUD (non-destructive archive), evidence, export, authorization, layout and navigation checks before local activation.
Piter addendum: one independent branch per item and named completion releases.
Include maintenance_sync, its maintenance-only post-commit signal, local management command,
private publisher binding and tests. Git holds reference manifests, not order content.
Protect snapshots separately from shared QA. No deployment or changes to other jobs.

## Staff workflow

Use Properties > View maintenance > New work order for a preselected listing, or
Maintenance > New Work Order. Choose the matching direct reservation if applicable.
Save a Draft without photos or add JPEG, PNG or WebP evidence (10 MB per file,
10 per save). Non-drafts require pictures. Completed work requires a description;
paid or reimbursed records need a receipt or invoice reference. Times use Santo Domingo.
Editing includes assignments, priority, status, photos, billing references and notes.
Choose Archived to retain history without deleting records. Saved AI suggestions
are previewed only after explicit confirmation; review text before saving.
The print/PDF view requires a description and picture. It is not a fiscal invoice,
charge, email or payment action. Staff Agent JSON is private.

Filters narrow the ledger and metrics. Tabs then narrow the table and CSV;
Open includes Draft, Logged, Scheduled and In progress; Pending is Draft.
Overdue means still open over seven days from reporting, not an invented due date.
Closed includes completed, documented, billed and archived. Monthly costs use
report date and separate currencies. Sparklines are counts per reported day
over 14 days, grouped by current state, not historical status snapshots.
Check rows for selection-only CSV or export all matches. Page size eight.
The selected order opens below the table or beside it on sufficiently wide screens.
The work order number is a display prefix; the full UUID is authoritative.

## Recovery and archive contract

MaintenanceEvent remains authoritative, with MaintenancePhoto children and
BookingInquiry references. Structured Django LogEntry changes hold explicit
priority (unset for legacy orders); preserve admin history with DB backups.
No cost-based priority, inferred assignee, stock evidence or sample fallback.
The existing MAINTENANCE object lake remains compatible. New archive publication
does not require enabling global object mirroring.

On commit, the bound local checkout queues a private snapshot in
`~/.mladis-maintenance/pending`. The maintenance-only launch agent watches it
and retries every five minutes while the user session is active. Six-hour
reconciliation finds missed current states. It cannot recover never-captured
intermediate edits. Web requests do not invoke GitHub or Drive. Preserve pending,
per-order checkpoints, media and config on recovery. Use the same canonical
Python and `manage.py sync_maintenance_registry` for manual retry; read failure.json
and verify access/branch identity first. Never delete a blocked job, force a ref,
or replace an archive object. No automated restore or deletion of private records.

Owner-only Drive: immutable photo bytes by SHA-256, then the event snapshot with
photo references and reservation ID instead of guest details. Private Git repository
[MLADIS-Maintenance](https://github.com/pzg8794/MLADIS-Maintenance): one
`work-orders/<uuid>` branch per order, index.json with verified Drive reference
and hashes. First evidence-backed completion creates a GitHub release pinned to
`work-orders/<uuid>/v001`, titled with WO number, controlled work type, date and
version. Documentation/billing edits advance the branch but do not move a release.
Reopen and complete again to get v002. Archiving alone is not a completion.
To retrieve a version, open the tag's index, verify the Drive file's length and
SHA-256, then verify each photo against its archived digest. Do not import a
historical snapshot over current data. Private access is required to see releases.

## Verification

Django system check clean; migration drift none. 61 isolated tests passed:
maintenance (including original API), property workspace and publishing, sidebar,
navigation and route permissions. Synthetic Chromium: 1440, 834, 390 and dynamic
resize through 1600, direct work-order links, creation, stale/duplicate protection,
photo uploads, editing, CSV, report/print control, draft cancellation and JSON.
Initial fixture selected the wrong seeded listing; now selected by name. Initial
Properties checks raced navigation and resize; test waits for settled UI with
original assertions retained. No actual AI call, print device, or production test.
Branch/release transitions tested with isolated transport; real owner-only Drive
QA proof is distinct from a real order. No fake branch or example release in the
operational repository.

## Local readback | 2026-12-18

- Implementation 4826496488b4ae4dbbef9570072e1d8133d25106, canonical local 7737b3f44b367097f944b89cac24d5d1621f5fb1.
  All 14 delivered paths match between those commits. Original staged and
  unstaged owner edits retained. Gunicorn workers reloaded; loopback and local
  HTTPS health passed. Signed-in Codex pane: empty ledger, New Work Order and
  Cancel verified without saving. No example work orders in the real database.
- [Feature dictionary](../architecture/booking-neuron/ops.maintenance/index.json):
  private main base ef305606b7355dfd20863d384cd3229a3267fcf3. Do not move this base casually.
  LaunchAgent com.mladis.maintenance-sync exited 0 with no orders to publish.
  Owner-only Drive transport proof: 131 bytes, SHA-256
  f5c7552a3288db6398b911987f86fc4b2e1b035ce27a0dbc4937a82373c3b367.
  Queue/branch/tag/release/replay were tested with isolated doubles. On the
  first genuine completion, verify the status, branch head, tag, release title,
  archive digest and photo digests; live Git publication not yet exercised.
- [Protected QA folder](https://drive.google.com/drive/folders/1S176xzZRuGQmHPkKjDUuiSkBYYRq_f8L),
  ops.maintenance.workspace-4826496.zip, SHA-256
  0c1315f6187953aa42d56f6b50d1872e17f78a86e3b1c40aa80bb41b9ac0c194.
  Two historical references, synthetic ledger, editor, details and report at
  each width, browser summary and implementation-time QA. No production changes.

## Follow-up | completion proof and feature work history

Active object: work_orders. Allowed: maintenance versioning and staff history service,
view, template, paired CSS, scoped tests, feature references and QA. Exercise the
real private Git and Drive publisher with one clearly synthetic order, isolated
SQLite, queue and media. Verify branch, tags, release titles and restored archive
bytes through reopen. Exclude engineering work from physical property data,
payments and cost reports. Check Git provenance, pagination, permissions, mobile
and local owner edit preservation. Stop on drift, data mixing or ACL failure.
No changes to auth, schema, production, provider settings or unrelated jobs.

### 2026-12-18 | Local result: one feature, one order

- [Feature catalogue](../architecture/booking-neuron/ops.maintenance/feature-orders.json):
  31 high-level orders, 79 nested job descriptions and 85 mapped identifiers,
  including the 80 IDs from ledger 097581aec0f971d6f2a4219af9742881742d9b35.
  Revisions are evidence, not a count of jobs, completion or expenses.
- Open /ops/maintenance/?section=website with Maintenance and Operations view
  access. Expand the job count to read the breakdown; search by job, ID, status
  or commit. For example Calendar groups dates and prices, Airbnb sync and
  navigation. Append jobs and Git references to that same order. Only a new
  feature needs a new catalogue entry with a unique ID and distinct job labels.
- From airbnb_agent, preview with `python manage.py index_maintenance_history`;
  add `--apply` only for intended missing orders. Existing Operations items
  own status; do not infer Done from commits. Local: 30 created, Workboard
  reused, 0 on replay. All 8 prior items unchanged. No apartment rows created.
- For physical work use one property order per project. Detail jobs in its
  description; enter the order total once. Website jobs do not enter apartment
  cost totals or CSV. No per-job invoices or amounts inferred.

### Completion and reopen proof

- Fixed queue sequencing to use the prior revision counter, not an absent
  version key. Verified draft, completion v001, reopen to in-progress, completion
  v002 via the Django editor with CSRF, isolated SQLite/media/queue and explicit
  sync command per save. Real private GitHub and Drive; no scheduler claim.
  Verified one linear branch, two named releases at distinct commits and the
  unchanged first tag. Four owner-only archive downloads matched their hashes.
  A nested photo lookup initially missed; the bound versions root returned
  the exact photo digest. Kept the synthetic remote evidence only.
- Versioning e2ce233e928e0abc7bf7d47d4540c34467adcff6; grouped jobs 5505b6ba83ae05e2517af9ab2ce25659b51cb387;
  canonical local 4ed54c1278a1bcf8b61bf35c9aa8745183be0e68. 50/50 passed:
  bookings.test_ops_maintenance_workspace, bookings.tests.MaintenanceOpsTests,
  operations.tests, bookings.tests.OpsRoutePermissionRegressionTests. Browser:
  1440/834/390, order lifecycle, export, report, filter, pagination, nested
  jobs and no page errors. No production deployment or real apartment charges.
- Protected QA ops.maintenance.workspace-e2e-5505b6b.zip, 1453281 bytes, SHA-256
  be54b6204bb911fb0dc8ff1de23efac85bc3c6aa7001b5b31cbd407a67b2ee11. Five named users; no public links.
