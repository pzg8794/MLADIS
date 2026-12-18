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

## 2026-12-18 | Unified order register and manual estimates

Active object: work_orders, ops.maintenance.workspace. Proceed on the existing
approved clean codex/calendar-operational-20261215 at a9e27bcd56d08e8064e4056a178931cdc32d353d;
local 4ed54c1278a1bcf8b61bf35c9aa8745183be0e68 with owner edits preserved; 31 known worktrees, no stash.
Allowed: Maintenance projection, service, controller, template, paired CSS,
publisher/command, Operations item post-commit capture only, catalogue, tests
and matching feature records. No schema, auth, billing, other workspace,
scheduler configuration, or production changes. Require identity, permissions,
one-order grouping, estimates vs actual costs, publication/replay, rollback,
responsive UI and local parity checks. Stop on drift, mixing or access failure.

### Current procedure (supersedes the separate website list)

- /ops/maintenance/ is the June 20 dashboard for both sources. With
  operations.view_operationsworkitem, the default ledger shows property orders
  first and registered website features alphabetically. Property only and
  Website only scope the same table, tabs, detail and CSV. Existing links with
  section=website still work. Use feature=ops.calendar.workspace for direct
  selection. Non-authorized viewers see property orders only.
- The OperationsWorkItem is the website order, not a duplicate MaintenanceEvent.
  Open it for the jobs, timing, estimates, Git evidence and verified private
  history. 31 orders, 79 job descriptions, no property data generated.
  Captured and Planned count as pending; overdue uses an explicit due date.
  Website Date means Workboard update, not the historical date of implementation.
  Done is controlled by Workboard, never inferred from commits or job count.
- Update the existing feature-orders.json row in the local application via the
  normal Git process. Use one immutable feature ID; append jobs as title and
  hours [low,high], add verified revision references, and retain prior history.
  Do not create an order for a fix, branch, job, test, retry or commit. New
  feature IDs only for distinct work. Reconciliation reads the local catalogue,
  not all remote branches. It does not invent job names from commit messages.
- On this Mac the existing com.mladis.maintenance-sync agent watches pending
  and runs every 300 seconds while the user session is active. Workboard saves
  queue after transaction commit. The scheduled command drains pending, adds
  only missing catalogue items, compares snapshots, and publishes changes.
  A failed publication retains the pending file. If the Mac is off, or a
  catalogue revision was superseded between scans, only current local state
  can be reconciled; Git preserves intermediate catalogue edits separately.
- Website branch identity is derived from the feature ID, not the editable
  title. Every verified snapshot advances the same private branch. The branch
  index references a hash-verified, owner-only Drive version. Completing a
  website order in Workboard creates v001; reopen and finish again for
  v002. Ordinary revisions do not create a completion release. Do not mark
  real orders done to test this. Property completion still requires its own
  photos and description, independent of website rules.

### Manual labor scenario

The estimates are engineering judgment, not time sheets, invoices, provider
quotes, budget commitments or observed savings. Assume a developer familiar
with MLADIS working without AI or existing task automation, using normal
development tools. Ranges include manual implementation, integration and
verification of the stated jobs, not idle time awaiting third-party approvals
or future recurring operations. Narrow corrections require fewer hours than
multi-system work, state reconciliation or recovery testing. Shared work
may overlap. Edit job hours and the illustrative manual_rate_usd in the
versioned catalogue to refine assumptions. Both range bounds sum by order
before multiplication. At USD 50/hour, 709–1,364 hours total gives
USD 35,450–68,200. Website only summarizes search/filter matches across
statuses before tab selection. CSV separates manual columns from actual
cost and currency. The combined monthly cost card sums only property events.

### Evidence and recovery

- Catalogue and post-commit capture fc48d6b3f4fc42192fec6e87a17dcb2cabe71b1d,
  dashboard 723cf782379ab18a0d8145da63d6bb47b76b2f39,
  immutable retry guard d31aa1aa5f4b21f02eeb3886f2b0d7b7a2c62d7a.
  Pinned folder transport 5e0247f59f5610e00cfbfc8e990e728866f7d797.
  Canonical local f42134692140b2354b890133c1edcae5512b56ac matches all 12 implementation paths.
  No migration, new scheduler or production activation.
- Initial 53 passing tests and 18 isolated captures: restricted QA archive
  ops.maintenance.workspace-unified-723cf78.zip, SHA-256
  a51ca4fb6b6249b1100750d1ba685016c48ce842844561812e80798914f0ceea,
  1589984 bytes, five named grants, verified. Signed-in local Maintenance
  showed 31 rows, Website only totals and Calendar (3 jobs, 46-84 hours).
  Browser suite: 1440/834/390, pagination, search, selection, details, export,
  permissions and property workflow. Django check passed; no migration drift.
- First archive pass stopped after 11 with CalledProcessError (cause not
  recorded); 20 queued, none of those on either destination at inspection.
  Retry guard records only tool/step, exit and rate flag. Check for
  duplicate names and verify the matching ACL and hash. Retry a quota
  interruption only after rechecking the private folder and target.
  Bound read of a previously archived object passed; isolated suite 54/54
  including an ambiguous upload response and mismatched Drive folder ID. Reopening
  and completing a website order twice was simulated, not done to actual rows.
- Second pass reached 15. A nested rclone lsjson exited 3, leaving one
  matching private Drive file without a Git branch. Read-only inspection
  confirmed the exact bytes by SHA-256 via the pinned versions folder.
  Address that ID directly after checking parent binding; never re-upload
  when a matching version exists. Final test rerun 54/54 (16.998s); no
  page errors at any tested width. All 106 distinct referenced commits
  resolve locally; 85 primary/covered IDs belong to exactly one order each.
- On interruption leave the queue in place. Check failure.json and compare
  pending hashes, private branch heads and archive IDs before resuming.
  Stop for divergent remote changes. Never force-push, rewrite tags, remove
  pending versions or restore an old database for a publication problem.
  For local code rollback, quiesce the publisher under owner control, retain
  queue/checkpoints, and revert only the four scoped local changes in reverse
  order on a clean branch. Verify the application against 4ed54c1 before
  local application; do not feed website snapshots to a property-only worker.
  Preserve private history for a compatible resume.

### Final synchronization verification

Local launch agent exited 0; 31/31 distinct private branch heads with matching
owner-only Drive objects (revision 1, SHA-256, byte length, identity). No
pending versions or failure marker. Unchanged replay published zero. Calendar
manifest and byte comparison passed on read-only retry (first sample cat
returned exit 1). Digest of sorted feature/revision/head/snapshot JSON:
c1ec041d77d39652aa378c72886257ece2c9d02ad45774cc9ef770369a4590b3.
These are recorded orders, not assertions that all work is complete.
Existing work statuses and unrelated records unchanged; no property entries
or expenses imported. Production not deployed.

## 2026-12-18 | Linux synchronization and monthly labor

Active object: ops.maintenance.workspace. Existing approved clean branch
codex/calendar-operational-20261215 at 9495aa9b30e3a0566b9e705d79a82bba30c57e78; 31 known trees,
no stash. Canonical local f42134692140b2354b890133c1edcae5512b56ac has preserved owner edits.
Allowed: Maintenance publisher, relay, service summary, catalogue, private
worker, Maintenance timer, focused tests, QA, stage and progress records.
Excluded: production site/DB, other schedulers, authentication, financial
posting or revision of owner statuses without evidence.
Verify duplicate-free handoff, staged history and ACLs, off-device scheduler,
monthly totals, currency separation and responsive browser behavior.
Stop for drift, missing access, failed identity or permissions checks.

### Current operator procedure: Linux is the publisher

This supersedes Mac publication, not the original order/evidence contracts.
The local web app is the source of form edits. It does not need to be
running to version registered feature job changes committed in Git or to
finish accepted transfers. A new edit or photo still only on an offline
device cannot reach Linux until that source reconnects. No live DB copy.

- The local com.mladis.maintenance-sync command is a relay only with
  publisher=linux. After commit, the private queue retains edits until the
  pinned SSH destination acknowledges the exact hash and serial. Photos
  must resolve below their event path and match their checksum. Sent markers
  suppress repeats until a verified receipt catches up. A lost reply can be
  replayed. No network call in the request. WatchPaths and 300s interval
  remain for local delivery and receipt refresh, not Git/Drive publication.
- Private Linux worker path: ~/.mladis-jobs/maintenance. Restrict permissions
  to owner. bin holds the shared version contract, worker, binding, verified
  rclone, distinct repository key and pinned known_hosts. inbox holds durable
  transfers and state holds per-order progress, acknowledgments, rotation
  cursor, published.json and last.json or failure.json. Never commit these.
  Uses the existing Linux Drive grant with a separate executable; no Mac
  credentials copied. Production application path is inaccessible to the unit.
- systemd mladis-maintenance-sync.timer runs at :01/:06/... UTC with
  Persistent=true. The oneshot service uses a private lock. Check timer,
  service Result and compare InvocationID to last.json. A failure marker is
  authoritative over a previous good receipt. Do not retry during an active
  batch. Resolve duplicate names, access or history drift before retrying.
- Resolve codex/calendar-operational-20261215 to a commit before reading
  feature-orders.json. Reconcile only its job, coverage, dated estimate,
  rate and evidence fields against registered Workboard snapshots. A brand
  new feature needs its canonical Workboard binding via the existing local
  registration command first. No inferred completion, no arbitrary Git text
  mining, no new order per job. Append changes under the same permanent ID.
- Verify private versions folder and ownership, then match all active
  snapshot IDs, SHA-256 and lengths. Require the individual owner-only ACL
  before adopting each new object. Rotate an existing-object ACL audit per
  run; this is not a per-run comprehensive ACL audit. Check immutable targets
  after quota interruption. Update only work-orders/<UUID> descendants, never
  rewrite an order. Check tag and commit, not just local submission.
- Private Maintenance workflow ccdd4110d78d1a3222be33a6990c2f49c3731fcb
  checks tag creation events when delivered and reconciles missing releases
  every four hours. A release is distinct from a branch acknowledgment;
  inspect Actions and the release target before reporting completion.
  Existing v001/v002 test history retained. Main is pinned separately from
  the original reference-only order branch base.
- Rollback: pause only the Maintenance timer and relay, wait for any running
  sync, preserve inbox, sent markers, queue, checkpoint and Git/Drive history.
  Compare branch heads and archive IDs; never restore older records over newer
  edits. Resume last compatible worker, not a second competing publisher.
  A return to Mac publication needs reviewed main/release compatibility,
  complete receipt reconciliation and explicit handover. No DB rollback.

### Monthly value and completion

The mixed dashboard adds this month's website estimates once per order
to reported USD property costs; DOP and other currencies remain separate.
Website only remains all-time across filtered statuses, property only
remains recorded costs. The backfill dates each order once using its latest
referenced commit date in Santo Domingo, not the import date. This is a
planning convention, not historical labor allocation; update estimate_date
deliberately, not on a title/status edit. USD 50/h; December 2026 has 23
orders, 600–1,150h or USD 30,000–57,500, no recorded property expenses.
Only Homepage reconciled as done: all three jobs have explicit releases
and checks in feature-verification-ledger.csv (public.home.stay_comparison,
public.home.featured_stay, public.home.house_rules). The date of entry is
the reconciliation date. Do not infer other closures from passing fixtures.

### Linux results and recovery evidence (UTC)

- Implementation cbc1569786dc692942228c9ad70214f0cfb37cf6; canonical local
  4602d646a4267597368c1fe2b92341c7789165f7. Ten scoped paths compared equal.
  58/58 focused Django tests passed; checks clean and no migration drift.
  Browser fixtures at 1440, 834 and 390: completion, report and export
  passed, no page errors. Signed-in local screen confirmed mixed totals:
  30 open, 1 completed, 0 overdue. 31 feature orders, 79 nested jobs.
- Fixed stale raw catalogue reads by resolving a full commit first. Drive
  quota interrupted initial upload after 13; resume checked immutable names
  and retained results, advanced 18 and verified 31. At 12:31:01 with Mac
  relay unloaded, systemd published one queued completion and verified all
  31. After reconnect: zero pending or awaiting, 31/31 fresh local snapshot
  hashes matched remote receipts, Drive hashes and Git branch heads.
  Completion file separately downloaded and byte-compared. No website deploy.
- First scheduled release check failed on a trailing slash (404); corrected
  workflow dispatched on main and read back the exact private non-draft v001.
  Tag alone is not proof of release. No instant create-event run observed;
  use the four-hour sweep or dispatch. Verify pinned main and ordered
  workflow_parents back to the original branch base before resuming changes
  to the private automation. Both intervening commits touched only the workflow.
- 12:36:00 automatic replay on cbc1569786dc692942228c9ad70214f0cfb37cf6:
  verified 31, advanced 0 after quota backoff. Repeated local readback
  preserved the same ordered digest. Repeating the private workflow left
  exactly one release at the same ID. No test of a later scheduled Actions
  sweep is claimed. Protected results + 18 isolated captures, SHA-256
9080439ccd30e9f383a4e0c55674f440c1e1cefea8a5cb133a373e5215bd21ef.

## 2026-12-18 | Reconcile feature work and browse in place

Implementation 51077c15ad481f67e08db5953989aea625d45852 + 6626938858785af15d57e580363396b0025b8a09;
canonical local 15fee6e73432fa9a26c0c116349697a60fe8c77d + 76a9e75ad483a3bfcc6074ccdb7a59072ea93277.
No production deployment. One order per feature; 79 jobs, 31 orders.
Checked the 106 distinct catalogue references, Git master 947564f3a0261e12dec0b8a3c84bfa81cdbb93d0,
ledger a18253b56de14612dbae0f43dceac84b77b7d5d9, matching Drive binding and
all current Git heads / Linux receipts / protected Drive snapshot IDs, sizes
and SHA-256 against local projections before and after the change.

The order covers its listed jobs only. Done is not production acceptance.
Reconciliation time is not historical effort or a charge. Thirteen captured
orders matched their original hash, title, source and untouched owner fields;
marked done via the existing model under one transaction. All other snapshots
remained identical. Evidence gaps and owner-managed work remain open.

| Feature | Order | Basis or outstanding check |
|---|---|---|
| public.stays.guest_ratings | Closed | Both widgets restored (d851cfb), packaging 6ea725e and local confirmation 7073290. Not production acceptance. |
| public.home.load | Already done | Previously closed: comparison, configured feature and house rules. Existing v001 retained. |
| public.agent.authenticated_access | Open | Payment guidance rollback; unresolved FAQ and authenticated real reply. |
| public.booking.create | Closed | Inventory and payment-free path covered by regression tests; CTA and keyboard focus recorded in release history. |
| account.reservation.view | Closed | Released reference, history, status, edits, cancellation, contact and retry series (ledger). |
| account.authentication.trust | Closed | Sign-in layout, feedback, help and sign-out released; redirect verified locally. No claim of automatic reset. |
| checkout.quote.handoff | Open | Staff quote handoff/updated tablet flow remains a held candidate. |
| checkout.payment_confirmation.state | Open | Receipt and cancellation corrections tested in isolation, activation not established. |
| checkout.stripe.authorization | Open | Provider delivery still held. No Stripe activity. |
| checkout.paypal.authorization | Open | Replay protection candidate does not establish provider verification. |
| notifications.customer.authorization | Open | SMTP test used one physical mailbox; separate end-recipient confirmation incomplete. |
| ops.dashboard.load | Open | Layout evidence alone does not verify the complete dashboard data connection. |
| ops.reservations.workspace | Closed | Local reservation list, staff entry and responsive checks recorded in master. |
| ops.calendar.workspace | Closed | Calendar stays, blocks, prices, feed ingestion and navigation verified locally. Paid export is separate. |
| ops.guests.workspace | Closed | Guest matching, Gmail preview and incremental sync documented; 205 links reconciled. OAuth review separate. |
| ops.maintenance.workspace | Closed | Local orders, costs, feature jobs and versioned Drive/Git publication with prior reopen test; current reconciliation below. |
| ops.payments.workspace | Closed | Local invoice browsing, payout reconciliation and pagination supported by Payments QA. Not new charges. |
| ops.deposits.workspace | Open | Four historical checkout starts remain provider-unverified. No assumption of active money. |
| ops.reports.workspace | Closed | Local exports, annual stay and cash reconciliation and guest link QA in master. |
| ops.fairagent.workspace | Open | No complete dashboard verification in feature ledger. |
| ops.properties.workspace | Closed | Three independent listing revisions plus parent and retry checks verified. |
| ops.tasks.workspace | Open | Preserved existing owner-managed work item in progress. |
| ops.settings.workspace | Open | No full settings and logo verification in ledger. |
| ops.admin.workspace | Open | Admin access and agent configuration not jointly confirmed. |
| data.history.promotion | Open | No final promotion confirmation for unresolved historical candidates. |
| agent.interaction.learn_use | Open | Exclusion candidate 22396d4 exists on separate branch; implementation not verified in current local tree. |
| airbnb.inbox.poll | Open | Inbox workflow and safe response path not demonstrated end to end. |
| ops.release.code_only | Open | Maintenance recovery and release readiness remain separately gated. |
| ops.navigation.sidebar | Closed | Console navigation, hover, responsive layout and return links verified in prior QA. |
| public.marketing.attribution | Closed | Campaign attribution and active-listing checks passed in current regression run. |
| ops.guests.gmail_pipeline | Open | Manual backup and scheduled Guests refresh verified previously; no unattended daily backup receipt in reviewed master. |

### Publication checks (UTC)

- [First successful scheduled sweep](https://github.com/pzg8794/MLADIS-Maintenance/actions/runs/50337670869)
  at 16:25 and [replay](https://github.com/pzg8794/MLADIS-Maintenance/actions/runs/50381274078)
  at 20:24 on ccdd4110. These verified the existing release, not new creation.
- The 21:31 Linux timer published 13, verified 31. Replay verified 31, published
  zero. The local relay queue and sent markers were clear. To avoid waiting
  for the next four-hour sweep, [dispatched the same private workflow](https://github.com/pzg8794/MLADIS-Maintenance/actions/runs/50393451167).
  Each of the 14 completed orders has one named non-draft v001, matching
  tag and commit. Homepage release 487867921 unchanged. Not a website release.
- For corrections, reopen the existing order through Workboard and verify
  the new version on completion. Never replace old snapshots or release IDs.

### Covers and navigation

- Viber supplied eight original sheets and a 31-icon set. Converted 29
  individual icons (trimmed neighboring artwork on Reports); retained intact
  Viber sheet versions for FairAgent and Properties due to clipped edges.
  File keys are catalogue IDs. Property rows prefer real protected photos;
  an illustration never qualifies as photographic evidence for a report.
- The existing authorized view returns the shared detail template for
  panel=1. Standard URLs still work without JavaScript. Open a row,
  browse previous/next on this page, Escape or close to return. Modified
  clicks remain links. Back/Forward restore the selection. Failed requests
  provide a direct link; late responses cannot replace a newer selection.
- Final 82/82 Django tests (workspace, operations, permissions, attribution,
  availability) including Chromium at 1440/834/390 and resize to 1600;
  stable document, checked rows, history, keyboard close, cover decoding,
  CRUD, upload, report and CSV. Check clean, no migration drift. Local
  authenticated Codex pane: Release and recovery > Reports > previous;
  14 complete / 17 open. Final local GETs matched all 31 covers and CSS.
  Existing staged/unstaged diffs and owner-only modes preserved.
- Protected archive maintenance-orders-662693885.tar.gz SHA-256
  f021d6457aef60a7365e3e485a15c1d5cb82898a64add99467c59c61cefe51c5. Contains audit, receipts comparison, synthetic
  captures and original artwork. No private order data in public Git.

## December 18 | Local verification of the remaining 17 orders

Supersedes the open-state decisions above, not the original evidence. Seven
verified local closures, ten open. One feature per order, no changes to
apartment orders, amounts, assignments or the workboard access policy.
No production deployment, real provider transaction, live agent question,
guest contact, real mail, new account or historical data import.

- Feature branch: c97c704d8c2354d7efab7c730d894915783b1eed, from aaf6ad61e5907949afdbf43b2beaaaf93abd4bd8.
- Canonical local: dea416ba18e3a33107518e9e89958afdcda4feb1, from 76a9e75ad483a3bfcc6074ccdb7a59072ea93277.
  All 23 selected files matched across both commits. Existing file modes
  and staged, unstaged and untracked owner fingerprints matched. Reloaded
  local Gunicorn only; health 200. Signed-in Maintenance: 21 done, 10 open.
- Quote journey 78b2d5c + c97c704; learning 938dcb1; agent policy and
  provider provenance 5ac20dc; Dashboard/FairAgent cefe49c; completion input
  81628bb; inbox dry-run lock ee62236. No migration or bundle change.

| Feature | Disposition | Verification and remaining dependency |
|---|---|---|
| public.agent.authenticated_access | Open | Sign-in from the property returns to #booking at all three widths. Restored inquiry-first English/Spanish policy, FAQ routing and provider provenance. No verified live provider response; historical mode labels alone are insufficient. |
| checkout.quote.handoff | Closed locally | Guest inquiry, staff issue, account link, explicit acceptance and controlled checkout failure passed on all widths with file-backed SQLite and in a separate in-memory run. Earlier intermittent in-memory load failure noted below. |
| checkout.payment_confirmation.state | Closed locally | Receipt regressions distinguish a pending request from staff confirmation; captured, canceled, outstanding and released states remain separate. No money moved. |
| checkout.stripe.authorization | Open | Reviewed eligibility and local synthetic signature checks passed (valid no-op 200, changed body 400, missing secret 503). Provider delivery and checkout remain on HOLD. |
| checkout.paypal.authorization | Open | Six local tests passed for reference validation, closed-state replay, competing updates and mail failure. No provider-backed sandbox checkout verified. |
| notifications.customer.authorization | Open | Local SMTP sink received two separate guest and two staff copies, replay sent zero duplicates. Canonical SMTP configured. Two independent real inbox receipts remain unverified. |
| ops.dashboard.load | Closed locally | Command Center now excludes admin tests and counts documented damage authorizations in separate currencies, not checkout attempts. Database/API totals and all three widths checked. |
| ops.deposits.workspace | Open | 29 local rows reconciled: no documented business authorization. Four older damage checkouts lack current provider disposition. Do not infer release, expiry or available funds. Staff action and receipt tests passed. |
| ops.fairagent.workspace | Closed locally | Removed demonstration visitors, fabricated intent volume, sentiment, conversions and timing. API, page and dashboard agree on eligible chats. Empty-state, legacy and QA regressions and three widths passed. |
| ops.tasks.workspace | Open | Actual synthetic task completed and reopened at all widths. Reject malformed completion flags. Original linked item calls for owner-only access; current policy explicitly allows active staff. Preserve in-progress state until owner scope is reconciled. |
| ops.settings.workspace | Closed locally | Denied ordinary staff editing without permission. Authorized admin save persisted to Settings and the public summary including configured logo URL. Fallback resolves locally. All widths passed. |
| ops.admin.workspace | Closed locally | Admin route and permission regressions, isolated account provisioning and three widths passed. Exactly one matching active configured staff administrator found locally; no account change. |
| data.history.promotion | Open | History collection, hash rejection, conflict preservation, promotion and replay passed in fixtures. All 205 current Airbnb rows have profile, property and dates. No key-level proof for the earlier one identity and two reservation exceptions; no speculative merge. |
| agent.interaction.learn_use | Closed locally | Restored server-owned interaction classification in the current tree. QA excluded from learning, exports and operations totals; quota and audit retained. Legacy and forged-origin cases passed. |
| airbnb.inbox.poll | Open | Django messaging guards and four offline inbox adapter cases passed. Dry run now rejects unexpected authorization and non-boolean send flags. No verified unattended 15-minute inbox poll or external send. |
| ops.release.code_only | Open | Five journal/rollback and five migration/private readiness/recovery tests passed in local fixtures. The fixture fence does not qualify native maintenance or authorize a real release. |
| ops.guests.gmail_pipeline | Open | Linux publication matches all three current Git heads. All three December 18 Drive manifests matched their pinned earlier Git bytes; five named grants each. Wait for a separate unattended daily rollover receipt. |

### Reproduction and limits

Use isolated Django settings, disposable file SQLite, collected static,
test-only media and lake roots and provider credentials disabled. Use only
synthetic users and blocked outside browser requests. The protected companion
contains labels and the additional loopback probes; never replay on a serving
database. Customer, deposit and maintenance browser suites require their
opt-in environment variables. No synthetic order created in the real register.

- 253 Django tests including isolated probes: 251 passed and two Linux SDK
  path skips. Both skipped Git replay and Drive restore tests passed separately
  with the installed macOS SDK library path in the disposable copy. No claim
  of Linux execution for those two tests. System check and migration drift clean.
- Browser: 1440/834/390, real local test server. Inquiry through staff quote
  and guest acceptance, forced checkout failure, Deposits, Maintenance,
  Dashboard, Settings, Workboard completion and reopening, Admin, FairAgent.
  No horizontal page overflow or uncaught page errors in the five-page probe.
  Delivery: SMTP loopback and replay, not two independent physical inboxes.
- Earlier shared in-memory runs intermittently missed the Review quote link
  even with a successful summary response. Instrumented failed responses;
  two file-backed browser passes and a separate in-memory pass without
  clicking Retry. No established root cause; retain as a watch item. A prior
  suite flushed the linked workboard seed; test setup now supplies its own.
  An intermediate probe started before its new task fixture; the synchronized
  probe and combined run passed. Initial absent static manifest corrected
  only in the test directory.
- Node offline responder 4/4. Release fixture source
  9424f72352995c073489401392a457dfbd8e2729: 5/5 journal, health, rollback,
  SIGKILL recovery, backup and identity scenarios; 5/5 migration forward,
  failed private health, fresh recovery, unsafe rollback and SQLite writer
  refusal. Native maintenance, OAuth, mail, provider and scheduled evidence
  cannot be inferred from these tests.

### Registry checks

Linux timer invocation 2100510c67cf4fcb969afe3d2a9cd603 published seven and
verified 31. Relay replay: zero. The first independent listing read hit
Drive per-minute quota; subsequent read matched every head, SHA-256 and
byte length. Seven snapshots advanced exactly once; 24 unchanged. No
pending relay or acknowledgement files. Private Maintenance workflow run
50397881235 (manual sweep) verified a single v001 for each of 21 finished
orders, not a deployment. Order audit after SHA-256:
aea41603c61aed5c02ec8c487c3630e1deb72c30d00109104d97ba541fa02d41.
Protected package maintenance-17-c97c704.tar.gz, SHA-256
32c2ce7e28e37a9fb6466d49c96c504c650e3bdd5464bc1bcb75e531ff64223c.

## December 18 | Maintenance navigation without document reloads

- Source 12a0035a38a10f930b5ad3e6fa028b2415dd8c4e, local 9e9ecbc0d89c42638ea47b8ff9e9f64c22c5afc7. Existing order details already loaded in the drawer. Tabs, filters, pagination, editor, save and report now use the same document. No changes to data models, access, storage or production.
- Django still validates the signed version and CSRF-protected multipart forms. Swap only the Maintenance content when ready, discard outdated responses and keep the previous view on failed navigation. Downloads and other modules retain their native links.
- Local isolated `bookings.test_ops_maintenance_workspace` including the Chromium workflow: 19/19 passed. Widths 1440 / 834 / 390: zero Maintenance document navigations after initial load (downloads excluded), identical document time origin and main element, zero page errors. Pagination Back restored table offsets 37 / 612 / 1513 px respectively. Checked rapid tabs, failed view load, filtering, selection, drawer history, new/invalid/save, photo update, report, print hook, exports, edit, cancel and resize.
- Canonical local Django check passed, health 200. Existing signed-in Codex tab: Completed > 2 > Homepage > Next > Previous > Close (focus returned) > Open > New > Cancel. Open 10 / Completed 21, no console errors. No real orders submitted during the click-through.
- Synthetic screenshots and results: maintenance-nav-12a0035.tar.gz, SHA-256
971d1226f8df19163f2f1f2f2fe9d2f406c2a2bdc225cb5260a815741c9a5d11.
