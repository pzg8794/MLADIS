# Guests | ops.guests.workspace

2026-12-18 | Booking | local + Linux reference reconciliation | [Git index](../architecture/booking-neuron/ops.guests/index.json) | [Protected counterpart](https://drive.google.com/drive/folders/1cIPxTYHFeO6gE0CGgR-7F5qC7_xsi5A0)

## December 18 | v22: private Git batches and daily Linux Drive backup

[Worker](https://github.com/pzg8794/MLADIS/commit/730f1fa6730c66236db25ed8dc6a32873177fc13) |
[Publisher](https://github.com/pzg8794/MLADIS/commit/8b26cf7440286c6b5f21e09934c852be3d88a4fb) |
[Canonical consumer](https://github.com/pzg8794/MLADIS/commit/b9d78a2029761645d2e5736fc0344beba55c6b18) |
[Private mined snapshot](https://github.com/pzg8794/MLADIS-Gmail/blob/5d19e22a720e194d04e9d84ee89f422133b3a000/release.json) |
[Protected evidence](https://drive.google.com/file/d/10_9OrfBwvFnfsh8r5RCrJr3L3-opQJhT/view) (7715 bytes, SHA-256 fe6c70008ddc5ef51c05e01d5c8885384490593acdc4e03b81f9937579250317, five named users).

- CHECK: 09:20:01 UTC scheduled run on 59c4d51 matched systemd InvocationID and
  the 09:05 Calendar run. Three mailbox checks, 205 reference links, one
  existing match, no new or held rows. Four payout notices remain unconfirmed.
  This is not evidence of a new customer insert or payment.
- PREPARE: Linux seals minimal Airbnb facts. No raw emails, plaintext guest
  records or credentials in Git. Only the private MLADIS-Gmail feature writer
  can publish with this key. Fast forward raw, prepared, then mined; follow
  release.json upstream commit pins, not the stage.json bootstrap. A full
  batch closes at 100 objects (0000000100, 0000000200, ...) with its Git tree ID;
  the next active count resets to zero, not the repository history or storage.
  This is a data version, not an application deployment or GitHub Release.
- BACK UP: existing persistent notices timer :20/:50 Eastern, first successful
  run per UTC date after published refs match. The Linux worker uses drive.file
  plus owner-approved drive.readonly because file-only visibility missed two
  stages. Read coverage is account-wide; this backup is limited to the three
  pinned folders and immutable names. No copied Mac grant. Worker rclone is
  private, pinned in evidence. Credentials and receipts mode 0600. Read back
  new objects, check existing transfer checksums and publish release-<commit>.json
  for each stage, mined last. Same-day changes are in Git before the next backup.
  The Mac only imports locally when online. No website or production DB change.
- VERIFY: folder IDs, ciphertext hashes, three Drive indexes vs Git and five
  named-user grants verified. Initial Drive quota errors during setup; two
  service attempts pending (cause not captured), direct worker retry verified.
  With the receipt set aside, manual systemd 09:34:47 UTC on 730f1fa verified
  all three objects and three manifests, 12/12 source hashes. Same receipt
  bytes as direct run. 09:35:12 replay complete, timestamp unchanged. Next
  unattended UTC rollover not observed. Test labels as v21: 140 each; macOS
  138 passed, two Linux skips, browser 1440/834/390. Linux 139 passed,
  browser skipped. Includes 99/100/101 boundary, replay, wrong bytes,
  interrupted upload, missing object repair, Git conflict and quota sanitization.
- RECOVER: check journal registry/drive, latest successful backup.json UTC day
  and refs, not just exit code. Pending retries next tick without resetting
  mailbox cursors. For permission or quota errors check owner, folder bindings,
  scope and availability; never replace conflicting files or reset Git.
  To restore, choose the mined commit, verify both upstream pins and stage
  manifest bytes, retrieve sealed objects by ciphertext SHA-256 from the pinned
  Git trees or matching Drive folders. Verify before decrypting in isolation
  with the separately protected pipeline key. No key escrow or full DB backup
  implied. To suspend only mirroring, with job idle secure the Drive config
  outside its active path and preserve Git, receipts and cursors; resume after
  revalidating the bindings. No real payment, CRM or calendar schedule changes.

## December 18 | v21: Linux guest register replaces blocked device scan

[Implementation](https://github.com/pzg8794/MLADIS/commit/59c4d51f928d24ec02a287c8254ff3c352c80ec1) |
[Local consumer](https://github.com/pzg8794/MLADIS/commit/b2f5c4cb8226c6dd365774789e4361d949bdfb03) |
[Private mined](https://github.com/pzg8794/MLADIS-Gmail/blob/df6ec60de73114b86f6d4141420c3375e7013cde/stage.json) |
[Protected receipt](https://drive.google.com/file/d/1dog--ijFagsXYI251pIJMr8YMt_5LlEw/view)
(4368 bytes, SHA-256 5a2fd7cf5687914785147dfe106173bf2df9431adb2da8ddf8c1c3310544ba0a; five named-user permissions).

- CHECK: v20 was a Codex connector failure, not a Linux authorization failure.
  Retain the old cursor and daily-progress.json as history, not proof of Linux success.
  The 07:45 Guests heartbeat was paused after cutover. Paid history unchanged.
- PREPARE: keep the three scoped Gmail readers, 48h overlap, per-mailbox bindings
  and Calendar lock. Existing persistent mladis-airbnb-notices.timer (:20/:50 Eastern).
  No full search. Seal a current register atomically with cursor.json; bind it
  to this systemd invocation, upstream Calendar, exact source set, listing and
  dates. Keep encrypted history; review unknown changes and cancellations.
  No production application or database changes. A notice never settles a payout.
- CONSUME: on canonical local, com.mladis.calendar-refresh runs hourly.
  After feed refresh, verify the current authenticated register; require an
  exact active iCal confirmation, unique dates and listing, private backup and
  transactional recheck for any new insert. Signed manual preview remains.
  Owner page/Load pulls a snapshot; no browser OAuth or automatic writes from
  a page load. Mac offline: Linux continues, local CRM and encrypted Drive
  queue catch up on reconnect. This does not promote an offline, expired or
  changed stay. Do not infer a missing identity. No new credentials.
- TEST: macOS 134/134 including Chrome at 1440/834/390; Linux disposable
  133 passed, 1 browser skip. Simulated insertion, Reports linkage, repeat,
  hold, wrong stay, backup failure, scope and tampering checks. No real
  insertion was required. CLI: manage.py test --noinput bookings.test_future_reservations bookings.test_guest_refresh bookings.test_guest_history bookings.test_calendar_paid bookings.test_calendar_sync bookings.test_ops_guest_workspace.GuestWorkspaceTests bookings.test_ops_reports_workspace.ReportsTests bookings.test_ops_payments_workspace.PaymentWorkspaceTests bookings.test_guest_linux bookings.test_airbnb_notices bookings.test_airbnb_paid_export bookings.test_airbnb_paid_mail bookings.test_gmail_pipeline.
- VERIFY: source manifest 10/10. Real Linux unit manually started 08:54:09
  and 08:54:44 UTC, 2026-12-18; both matched the service invocation and all
  three grants. One current match, zero additional, zero review, four
  unconfirmed notices. Previous scheduled tick 08:50 on prior revision;
  timer enabled, next tick 09:20 UTC. Local Calendar launchd invocation 49
  requested for verification, exit 0: 202 historical + 3 current links,
  0 gaps/duplicates/additions/deferred. Paid cutoff not current. Owner IAB:
  one matched, zero review, Load preview Already loaded: 1, Back, 205 Airbnb.
  Queue empty. No test guest inserted into an operational database.
- OPERATE: compare timer LastTriggerUSec, service Result/InvocationID, private
  receipt.checked_at and Calendar invocation, then prepared/linux-guests.json
  through, gaps, review and duplicates. On stale data, grant failure or unknown
  outcome preserve prior state; investigate before bounded retry. For withdrawal
  restore only the prior local consumer and private reader code from v19
  (including manifest); retain cursors, keys, evidence and guest links. Do not
  roll back a database or turn both schedulers on.

## December 17 | v20: first 07:45 Guests audit | BLOCKED

New York, 2026-12-17. One-time readback only; no scan, refresh or replay.

- Mac scheduler turn started 07:56:23, ended 07:58:58. One bounded
  Workspace ID query, one hit. Personal Gmail connector unavailable;
  agent step incomplete. No unbounded search. No additions or advancement.
  The scheduled aggregate checked 07:58:42, Drive modified 07:58:44,
  754 bytes, five named users; preserved in place. The private device
  cursor still covers 01:46:01 (modified 01:46:05). Its earlier successful
  receipt is not evidence for 07:45. The interactive cursor predates today.
- Paid receipt 04:30:43: today's cutoff, 205 rows, zero added; source and
  current projection agree. This does not prove a 07:15 refresh. All three
  local feeds checked 07:44:37-39. Query-only local check: 202 historical
  plus 3 iCal spans, 205/205 linked, no gaps, duplicate spans, name holds
  or profile-name differences. Owner settlement entries 203/203 matched.
- Linux journal: Calendar 07:42, reference comparison 07:44, notices 07:46
  succeeded independently. Full Guests timer not installed. The later
  08:20 v19 batch is not an unattended CRM write or a retrospective pass.
- Keep the device job blocked until the personal connector is available
  or a separately approved equivalent replaces that dependency. Do not
  advance the cursor based on the Linux notice reader.
- [Protected audit](https://drive.google.com/file/d/1tYmkZAiAU2LnU6MUKJMeeVYAe9Lp04MT/view),
  2565 bytes, SHA-256 90f52b5cf8115b06069547c56fbf7c6d7e2bf92a7e925f37503a9274c55cda19.
  See the existing daily runbook and v19 for the distinct reader.

## December 17 | v19: half-hour Airbnb Gmail pipeline

[Worker](https://github.com/pzg8794/MLADIS/commit/3c7d6679fc8ce9e48f99806ad9c7024e5e5d0ab6) |
[Reader and local queue](https://github.com/pzg8794/MLADIS/commit/a4e24937525d44d8e855d5b33b1de2eee5be5300) |
[Canonical local](https://github.com/pzg8794/MLADIS/commit/0c41c5f92400e7d63735809c90f3db5388a28998) |
[Private stage registry](https://github.com/pzg8794/MLADIS-Gmail)

[Protected receipt](https://drive.google.com/file/d/1nx1d4NsnDfH47Bz-CoD2MRhR8MBbZ-uX/view):
acb04c6b2219758586253483e9d85a1b2267ec058800b6a82c2a88756f1ce423, 3752 bytes.
Actual timer: 2026-12-17 13:20 UTC, success at 13:20:03, next 13:50.
Worker invocation and upstream Calendar matched. Canonical local pulled
through 13:20:01 UTC with no new objects. Query-only owner context confirmed
both controls enabled; no real guest session needed for this check.

Supersedes v18 timing and browser-only load for the configured owner. This is an
Airbnb pipeline, not mailbox backup. Linux collects without the Mac. Opening
Guests or Payments > Payout notices requests the latest completed batch; Load
from Gmail repeats that request, not a Gmail scan. Requests within 15 seconds
reuse the checkpoint. Guests opens a signed review; applying requires both
permissions, the same mined version and current local Calendar validation.
Unconfigured clients keep browser OAuth. Ordinary staff cannot pull owner mail.

- Linux: existing private systemd reader, :20 and :50 America/New_York, no
  production application or DB changes. Reuse three gmail.readonly grants;
  check account binding, delivery address, DMARC, message identity and 48h
  overlap. First pipeline run only revisits that overlap. Historical notices
  are retained as prepared details, not invented raw mail. Partial pages,
  expired grants, stale Calendar or >29-day outage stop advancement.
- Raw: one sealed minimum-facts envelope per authenticated delivery. Prepared:
  receipt order then deterministic digest tie-break, Calendar dispositions,
  separate USD breakdowns. Mined: held or conflicting confirmations excluded,
  verified rows deduplicated; sent does not mean paid. Never merge on name.
- Owner Mac: on-demand com.mladis.gmail-pull launchd job using the private
  registry template with @APP_ROOT@ bound to the local airbnb_agent directory.
  Existing pinned Calendar SSH route only from this job. No Gmail grant, SSH
  parameters or file locations supplied by browser. No unattended Git writes.
  Keep the matching 0600 pipeline.key files off Git/Drive in the Linux notices
  and local Guests prepared directories. Preserve both across recovery; never
  reset to clear errors. Private pipeline-folders.json pins three restricted
  folders. Verify named-user ACLs before binding. Never mirror mailbox bodies,
  bank details, plain working files, cursors or encryption keys.
- On demand, validate Linux invocation and age (2h), reject regression, then
  atomically checkpoint encrypted content and ordered upload queue. Content
  names are SHA-256 of sealed bytes. Only changed objects are uploaded. Drive
  retries reuse exact bytes and require readback. If throttled, local remains
  usable; retry on next pull. Do not overwrite a different object. Consult
  pull.json and pipeline.json queue length privately; a successful local read
  is not proof of remote sync. Linux extraction is independent; new Drive
  publication requires the local bridge, not a new Google grant on Linux.
- Recovery: preserve cursor, holds and key; retry the same successful batch.
  For a rejected receipt check systemd result, invocation, Calendar time and
  private file modes first. The first Drive upload was rate-limited during
  readback. Verified existing ciphertext by Drive API, uploaded only missing
  objects through that connector, matched permissions, SHA-256 and bytes,
  acknowledged under the local lock. Repeat launchd pulls exited 0, queue 0.
- QA: focused Django suites 130/130 on macOS; 129 pass on Linux, one Mac
  browser test skipped. No schema drift. Fixed an initial browser test address,
  reload loop and retry ordering before final pass. Chromium synthetic owner
  tested page and button at 1440/834/390; real data checked via query-only local
  projection separately: 1 existing guest, 4 notices, unchanged 203/203 Paid.
  Both local health checks 200 and JS SHA-256
  743b95efdf13aa855f7d2b9fba05e4551d7ebc6fbe5b7bd1de4ed5ee09aafd7d.
  No CRM writes, outbound mail, website deployment, settlement or Stripe.

## December 17 | v18: private notice reader

[Calendar v20](ops.calendar.workspace.md#december-17--v20-gmail-payout-notices)
supersedes v16 header-only payout handling. The same three read-only grants,
GuestHistory exclusions, independent guest cursor, Calendar service and timer
remain in use. The owner Payments inbox is separate from Guests. No auto-create,
mailbox-wide rescan, contact changes or OAuth setup. Historical v16 receipt
remains evidence of that run, not of the new detail parser.

## December 17 | v17: two-path Google review video

[Private Calendar receipt](https://drive.google.com/file/d/17EJGmQ7sX_VCmU-XX4RTZJV23YiRerfr/view) | [Export runbook](../admin-business-calendar.md#email-route-for-the-same-paid-check-opscalendar)

Protected mined video referenced by ID in mined/index.json. Verified SHA-256 6b71a62867d1f27feabecd618be826e7b6762df9333ed925696f5b93c3bd38aa, 2454609 bytes, 149 seconds, 1920x1080, 3576 frames. Original interactive English consent and preview followed by an actual Workspace offline re-consent using a temporary review-only setup screen. Callback state checked and code discarded, not exchanged. Separate real scheduled output from existing grants, including the host-requested report replay. Temporary listener stopped, all original Google origins and callbacks read back unchanged after removal.

Not published or submitted. Before review, reconcile public and in-product disclosures with actual offline checks and signed report retrieval, retention and deletion. Use the current reviewed video rather than the interactive-only link. No new scopes or guest writes. [Google demo requirements](https://support.google.com/cloud/answer/13804565?hl=en).

## December 17 | v16: unattended Linux Airbnb notices

[Private worker source](https://github.com/pzg8794/MLADIS/commit/2191ba2f846ef8445620d930b15d91c2448a33c8) |
[Restricted evidence](https://drive.google.com/file/d/1TN8ZXgWR8YldHeh2DiCaIE0sp-fwxFMd/view) 7666 bytes, SHA-256 e65b7dd850602640373756ea65c3952f27f02183b1f66d3c929ceff08c091dcf.
[Guest index](https://drive.google.com/file/d/1Dhg8EIacY5g3XH2hlhY5RR_EDP0cww9K/view) SHA-256 1757d79cdd6b2957e4ff61ae3175cb9b5efbe8307a8c9f2f5753d69294afdcec.

**Scope:** Owner authorized a private Linux worker and separate unconfirmed payout notices, not a production website deployment. No primary CRM or Paid writes. This supersedes v15 only for mailbox access, reference inputs and scheduled notice checks. Leave device import and Paid fallback in place. Mail does not prove settlement. No changes to the website, sign-in code, database, payment lifecycle or Google verification status.

- Existing OAuth client: three distinct owner-approved Gmail read-only grants. First exchange and refresh with profile match on Linux, no desktop grant transfer. Temporary loopback callback removed; original four origins and four callback URLs verified unchanged. Google branding verified, restricted data access not verified. Do not expand beyond authorized operators. If revoked, use separate consent for that account with verified profile and scope, not a login cookie or a full rescan.
- Systemd: private notice-reader subtree beside existing Calendar, not in the application. Root-only 0700 credentials directory, 0600 files, LoadCredential. Service denies website SQLite and environment file access; strict filesystem, private temp and only the dedicated notices directory writable for durable outputs. Checked eight installed hashes against Git. No inbound listening port or interactive session required.
- Calendar :05, guest history :15, notices :20 hourly; additional 07:42, 07:44, 07:46 New York slots. Verified regular December 17 UTC 07:05, 07:15 and 07:20 runs using actual trigger, exit, invocation and Calendar receipt IDs. Three reservations matched, zero pending, 202 historical stays, 55 historical exclusions. No identity inferred from legacy spans. Extra daily slot not independently observed.
- Initial temporary systemd trigger saw two authentic Workspace notices in a bounded December window. Second trigger and regular run added zero. Three Gmail profiles checked each run; one already-seen booking skipped, no new guest during interval. Cursor inherited 117 hashed exclusion keys and the existing guest checkpoint; 48-hour overlap, independent from the local cursor. Payout headers only, deduplicated by hashed Message-ID, not unique transfers. No settlement amounts. Calendar/Payments/Reports Paid remains through Dec 16 until [actual Paid reconciliation](ops.calendar.workspace.md).
- Verification: 96/96 each macOS and Debian; 19 focused tests also passed via isolated network-disabled timer. Includes new guest fixture, overlapping mailboxes, replay, conflicting notices and rejection without checkpoint advancement. Django checks and drift clean. Disposable static-root warning only. Original website release unchanged. Temporary timers, test trees and setup tunnel removed.

**Operations:** Inspect `systemctl list-timers 'mladis-*'` and `systemctl show mladis-airbnb-notices.service -p Result -p ExecMainStatus -p InvocationID`. Compare with only the receipt in private `notices/cursor.json`; never publish the cursor. Require a fresh Calendar receipt and matching history digest. Compare the latest upstream ID within the same cycle. An auth failure, incomplete search or stale source must not be read as zero activity. Investigate before retry; preserve cursor and exclusion hashes. Over 29 days requires reviewed bounded catch-up. To withdraw, disable and stop only `mladis-airbnb-notices.timer`, wait for the oneshot, retain the private checkpoint, and revoke the scoped credentials only with owner approval. Never restore the site DB or reset the local index for this worker.

## December 17 | v15: name closed; Linux Calendar and comparison active

[Worker candidate](https://github.com/pzg8794/MLADIS/commit/b7dbb204f962409bbc3b660a5f69c370c0bd375b) |
[Restricted receipt](https://drive.google.com/file/d/1p072DZ9vfgUzSvq3enhhCE2fmfcwYlAG/view) SHA-256 f91b8c7ee589040aef1ff3b7b988bcebf66895b8acc9af9fa16e2f7221cd9bd8, 4935 bytes.
[Guests index](https://drive.google.com/file/d/1Dhg8EIacY5g3XH2hlhY5RR_EDP0cww9K/view) SHA-256 3ea13265700de53ab0b8be05a3c8e4d5d164e7d087443cf8b6246eb19994a18b.
Latest status supersedes v14. No web release. The Linux review candidate is not running in the service.

- Canonical local: the authenticated confirmation and Airbnb reservation roster agreed on the primary guest. Verified confirmation digest, listing, check-in, exclusive checkout and iCal before changing only the existing linked guest and profile names under locks. Verified private backup and previous cursor first. Cleared just the resolved name exception. Targeted replay: Already loaded. Incremental repeat across three mailboxes: no new guests, no discrepancies or duplicate spans. 205/205 linked, including 202 historical and three current stays; annual channel arrivals 30/30. No full rescan. Paid coverage ends December 16, not proof of today's deposit or payout.
- Linux: existing persistent Calendar and comparison timers succeeded at 06:05 and 06:15 UTC **before** refresh. Old inputs: 197 historical, two reviewed current and one pending. Backed up the three private reference files. With both jobs idle under the existing release and Calendar locks, paused only the comparison timer, replaced the reviewed map, historical projection and pinned digest, verified private modes and resumed it. No calendar scheduling, CRM, application or financial writes by this operation. Retained all 55 mail holds. Rollback only under the same checks, if heads have not advanced: restore the private matched trio together, verify digest/modes and resume the previously enabled timer. Never restore the website DB for a reference correction.
- Read-only installed-code recomputation at 06:47 UTC: three fresh exports, ten ranges, three reviewed, zero absent or pending. No direct server links. Of 52 legacy rows, 40 share dates, three overlap, nine unmatched. Not authority to merge. Confirm next timer receipts using v11 steps and the new digest. This readback is not a subsequent unattended run.
- Candidate only: one new reviewable reservation no longer prevents **checking** bounded notices. A valid private Calendar receipt, unique code hash, matching listing and dates and intact Paid projection are required. A prior-day Paid projection allows triage only; no current-payment claim. Conflicting or absent reservations fail closed. No name, code, write or cursor advancement from triage; exit 2 requires review. Normal checkpoint retains today's Paid requirement.
- Isolated verification: 90/90 each on macOS and Debian, identical changed-file checksums. Includes real Django Guest, Calendar, Paid, Payments and Reports logic with synthetic providers, mismatched codes, duplicates, replay and no premature cash. Both system checks clean; no local migration drift. Static directory absent warning in temporary test roots. Four systemd service/timer pairs passed systemd-analyze verify. No timer enabled by these tests.

**Unattended cutover remains partial.** Keep fallback. A separate worker runtime or authorized compatible release is required: current installed comparator is read-only. Complete the approved disclosure/verification path and bind three independent read-only server grants, checkpoints and a separately authorized backed-up import path. Provide a supported [Paid delta](ops.calendar.workspace.md) with the all-dates control and three anchors, plus protected Drive access. Never transfer browser sessions, infer settlement from notices or equate comparisons with CRM writes. Verify two successive scheduled invocations, matching digests, no duplicate links and Payments/Reports parity before retiring the device path.

## December 17 | v14: local reservation sync

[Local job](https://github.com/pzg8794/MLADIS/commit/81f1207694382ce500e68a718d0249a265036ee6) |
[Integration](https://github.com/pzg8794/MLADIS/commit/8145048a5a2a9420c27a666ff8c2a8fb8c8491cf) |
[Protected evidence](https://drive.google.com/file/d/1q15DGNwLL1HAFxlHbwGSpaWj2TFaaJrV/view) SHA-256 5860965548788ab53df0535dbc7602ff18deb33c0108c8aaedf46fc0e7be6dbb, 4906 bytes.
[Guest index](https://drive.google.com/file/d/1Dhg8EIacY5g3XH2hlhY5RR_EDP0cww9K/view) SHA-256 d8288029153cda11ff13f33aaede884fab6b7fe2a7ab5353eee6241a46f451b7.
The daily instructions below for record-only checks are historical for this Mac. No change to Linux, interactive Gmail, sign-in, customer communications, charging or production.

1. [Calendar](ops.calendar.workspace.md): existing hourly local sync_calendar_feeds imports signed blocks by stay and event UID, not a second BookingInquiry. Only Reserved counts. Keep all three feeds active. Missing events alone never delete a guest or reverse cash.
2. [Payments](ops.payments.workspace.md): existing 07:15 Eastern device job requires the signed-in Airbnb host and named-only storage. Use the three-anchor Paid prefix and exact all-dates USD control in [the runbook](../admin-business-calendar.md). Never infer a payment from availability, mail or a guest. Stale replay fails; fresh unchanged anchors yield zero additions. Confirm receipt, source, projection and Drive. Keep prior ledger on uncertainty.
3. Guests: same 07:45 Eastern device job, updated and read back. From canonical airbnb_agent verify both hashes in [prepared](../architecture/booking-neuron/ops.guests/prepared/index.json); run .venv/bin/python -B scripts/refresh_airbnb_guests.py plan, then select, then sync with private stdin following the existing two-profile batch protocol below. Never initialize. Agent IMAP stays read-only. Use Gmail internal date in Unix seconds. Never log or publish input. A valid but older ledger permits fresh reserved guest links only; paid_current=false is not a successful payout refresh. Record-only checks still require today's evidence.
4. Sync uses the release and Gmail locks. A Ready row requires authenticated mail, exact listing and exclusive dates, unique confirmation digest in fresh live iCal and matching managed Calendar state. No new row for unavailability, duplicates, ambiguous names/codes or stale evidence. Before an addition the existing runtime backup runs into a private guest-sync folder, checked for manifest, media and SQLite integrity. Recheck in the guest transaction. Uncertain changes stop the cursor; resolve at source and rerun from plan. An existing linked reservation with a different name stays unchanged and is flagged. Do not auto-merge customers by name. If interrupted after commit, replay against the existing unique host key. Never reset the cursor. Pause the local Guests schedule to stop imports; leave Calendar and receipts intact.
5. [Reports](ops.reports.workspace.md) reads the same projections on request. Paid replaces an identical iCal span in analytics; count the arrival once. Compare matched links, arrivals and physical nights by stay dates, payouts by sent date. Do not add channel transfers to direct invoices. The v3 Reports index remains historical, pinned to its own source revision.

Verification: 82 integration tests and 59 overlapping isolated tests on canonical local passed. Labels are in the protected receipt. Django check clean, no migration drift. External inputs synthetic for the new-arrival, missing/late and duplicate mail, backup failure, date drift, cancellation, checkpoint loss, payout and replay tests. Corrected test fixtures for mirror path, anchor history and Outside coverage. Local-only file addition retained the upstream trailing blank line of calendar_reservations.py for byte parity. No schema or web process change.

Manual local execution: verified private runtime archive and prior cursor, actual three iCal sources, targeted incremental Gmail and agent IMAP. All 205 spans linked, zero duplicate spans. One already-linked name difference held. Replay selected zero new messages, zero inserts. Guest, ledger and stay fingerprint unchanged. Annual 30/30 channel links; Payments and Reports matched in two date windows. Calendar current, prepared and sanitized history Drive hashes matched. Paid through Dec 16; old refresh receipt does not attest the revised head. Require next signed-in Paid run and unattended sync evidence before claiming scheduled success. No live new payout or new guest was manufactured.

## December 16 | v13: Gmail demonstration and proposed disclosures

[Restricted verification receipt](https://drive.google.com/file/d/1fYjVN6JylDxbDCqL8pC-NKJzDsx76jDM/view),
1381 bytes, SHA-256 `827fa15ca8dfc7e8fa6c14f6f864cedc12bd869dc7e916bd748798b2a0c46434`. The receipt references
the protected video and unlisted reviewer link. Do not put the watch URL
in this public repository. Unlisted is not private: anyone with the link
can view it. Studio readback: one minute, Unlisted, business channel.

Local 35a44f8619a2447c758fd9c26d41911a6692f697: actual browser captures of the
interactive host flow. English existing grant and expanded read-only
permission, incremental result: zero new notices, no guest saves. This
is neither first authorization nor a demonstration of an offline worker.
No full rescan. The Linux 23:15 UTC comparison is not Gmail ingestion.
See [Calendar recovery](https://github.com/pzg8794/MLADIS/blob/7e2ad53278457ffd94a54801d0561b7a48a5731c/docs/qa/ops.calendar.workspace.md).

### Owner review only: before Google opens

Connect a host mailbox to check Airbnb confirmations and cancellations.
Google grants read-only access to the mailbox. MLADIS searches for booking
notices, matches guest and stay details to Calendar, and saves progress
even if you close the preview. You review matches before saving guests.
We can't send, change or delete mail. [Privacy policy](https://mladis.com/privacy/).

### Owner review only: privacy policy

Signing in with Google does not give MLADIS access to Gmail. If you choose
Load from Gmail, your browser reads matching Airbnb notices and sends
MLADIS a hashed mailbox identifier, message IDs, and extracted booking
details, including names, confirmation codes, listings and dates. The
browser does not send us your Google token or full email messages.
We retain sync records to prevent duplicates and resolve unmatched
bookings. Restricted Google Drive storage receives progress totals and
a checksum. You can revoke access in your Google Account and request
deletion through MLADIS. Revoking access does not automatically delete
existing booking records.

**Not published or submitted.** Confirm retention and deletion handling
and authorized access, including service providers, before publication.
Link to the existing deletion route and Google Account connections.
Review against [Google disclosure requirements](https://support.google.com/cloud/answer/13464321?hl=en).
If unattended imports are in scope, separately disclose server processing
and grant storage; demonstrate the actual flow, not a browser token.
Review footage against the [demo requirements](https://support.google.com/cloud/answer/13804565?hl=en)
after approval. Do not claim the current recording shows future notices.

## December 16 | v12: Gmail grant demonstration and Drive quota

[Candidate](https://github.com/pzg8794/MLADIS/commit/06a64720c73e16c33325ee572c501592a84688ce) |
[Restricted QA](https://drive.google.com/file/d/1fR0nqV8Ldan0ltZ3e7VMC0vaQAHFMYAf/view), 1924 bytes,
SHA-256 `ceaed367ced05538452876979cb5049138116697b29a60e90f5d6a4ed000e56f`. The QA receipt binds the private draft by ID and hash.

Existing local app 35a44f8, Guests > Load from Gmail: prior personal
checkpoint and owner verified, two incremental previews, no new notices,
no guest changes. First aggregate upload pending during rate limiting.
Repaired the existing progress object after checking cursor order, private
digest and grants. On next scan automatic Drive sync matched local bytes.
No account reset. The repeat grant skipped full permissions even when
prompted for consent for one local request. No permanent client change.
An agent-account identity challenge intervened before the permission screen.

**Not submitted.** Restricted 28-second draft captures real UI, account
chooser heading and successful incremental result. No guest rows or personal
accounts in the cut. [Google requires](https://support.google.com/cloud/answer/13804565?hl=en)
the full English permission screen and functionality, not only an account
picker. Record first consent without revoking the host's grant. Do not
represent a different account as the bound personal update. Demonstrate
the account check and use an authorized incremental path for the result.
Complete the [privacy requirements](https://support.google.com/cloud/answer/13464321?hl=en)
before submitting. No video made public, production changes or new grant.

The Git prepared dictionary binds the file and folder. The candidate keeps
the complete local cursor and defers time-only repeats within a UTC hour
after successful delivery. Real changes bypass coalescing. A timeout cannot
mark delivery. Next eligible check retries. The local receipt is not proof
of remote durability; verify SHA against the bound ID for cutover. Do not
put mutable private state into Git or transfer personal browser tokens.
Candidate not activated. Local and isolated Linux: 64/64 each with provider
substitutes; Django system check and drift clean. First new fixture omitted
transient queue fields, corrected before both passing suites.

## December 16 | v11: Linux Calendar-to-Guests comparison running

[Worker](https://github.com/pzg8794/MLADIS/commit/4f1c1ec03fe6517540e7832feb055417da2b0942) |
[Restricted receipt](https://drive.google.com/file/d/1pNYbwn36fsAOkScHobGz5cumP-1y6RXx/view), 2313 bytes,
SHA-256 `6ca8f049552babf00504d79b19bacb790048af83ca012a2bd876fc9d6bdefe3b`.

Calendar at 22:05 UTC (three feeds, nine ranges, two reviewed reservations)
fed a successful manual comparison and then a distinct **timer** invocation
at 22:15 UTC. Exit 0, receipt at 22:15:11 matched Calendar's invocation.
Both persistent timers active. The 07:44 New York slot after 07:42 Calendar
has not been observed yet. No web release, mail scan or payout advance.
The 63 focused tests passed locally and on isolated Linux (guest history,
Calendar sync/Paid, Linux Guests, guest refresh and GuestWorkspaceTests).
Systemd unit verification, local Django check and migration drift passed.

All 52 legacy rows were already linked to 49 profiles. Against 197 reviewed
historical stays plus two reviewed current reservations: 38 same listing and
dates, three partial overlaps, 11 unmatched. A one-time privacy-preserving
comparison found 36 first-token agreements and two differences among the
38; no independent confirmation or full-name evidence sufficient for a
merge. No profiles changed. Require an authenticated booking reference and
consistent identity before approving a link. A Paid match is not a release
of a Gmail hold: all 55 intersections remain marked in the private projection.

### Operations and recovery

- Run `systemctl list-timers mladis-calendar.timer mladis-guest-reconciliation.timer`.
  Compare last successful service run to `prepared/guest-comparison.json`
  and its upstream invocation to `prepared/reservations.json` under the
  private jobs directory. Check the date of the historical input separately.
  Check both unresolved counts and row states; success means comparison only.
  Never copy the row map, private IDs, or email into Git.
- Hourly :15 and 07:44 Eastern. The job has no network, query-only SQLite,
  shared release/Calendar locks and a two-hour Calendar freshness limit.
  A stale receipt, failed read or release mismatch requires investigation.
  The previous output is not proof of current success.
- To withdraw, disable and stop just `mladis-guest-reconciliation.timer`,
  let the oneshot finish and retain the previous private pair. No DB restore.
  To refresh the pinned history after review, pipe `export_guest_history.py`
  directly to private staging; verify digest and overlap holds. With the timer
  paused, replace the owner-only history and its matching guest-history.conf
  digest together. Verify a manual run and readback before re-enabling the
  timer. On mismatch restore both prior files, not the guest database.

### Gmail review preparation (not submitted)

Google shows published branding, not verified restricted access. The
verification form requires the missing demo video. The browser's interactive
access token is not a server grant. No change to sign-in scopes.

Draft disclosure for owner review, not published: "When an authorized
operator connects Gmail, MLADIS uses read-only access to find Airbnb
reservation and cancellation notices, check their source and match guest
and stay details. We store extracted reservation information and restricted
sync checkpoints to avoid duplicates. This access cannot send or delete
mail. Disconnecting Google access stops future access but does not erase
existing reservation records." Confirm retention, deletion contact,
sharing and server use before publishing in the active privacy view.

For the [review](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification),
use a dedicated authorized account with noncustomer fixtures. Record the
actual app, privacy link, Guests > Load from Gmail, English OAuth consent
and exact scope, incremental result and its use. Exclude tokens, codes and
real guest data. Include the unattended grant flow if requested; do not
depict it as active. Supply the reviewable video to Google. Require separate
mailbox grants, verified Paid input and mirror before switching off fallback.

## December 16 | Google publication and Linux job integration

[Restricted evidence](https://drive.google.com/file/d/18bfzDn_cIpqin_JiA0NlQqhMAdiBQ2Vy/view), 1736 bytes, SHA-256 `8eb77b5827bf95a4cfbb7dced3a9112deabb70100d3b541bc8b02eea39bd8d67`.

[b36f95d](https://github.com/pzg8794/MLADIS/commit/b36f95dc2394c9b81ebeaa2aa2df3e6dfb6962cd), integrated regression [34a27c9](https://github.com/pzg8794/MLADIS/commit/34a27c93bea1a3397876e0d7625d0777b655b6ed).
The existing Google OAuth audience is In production, branding verified
and published. Saved gmail.readonly under Email productivity with scope
justification. Restricted data access is NOT verified or submitted. The
current booking privacy notice does not describe Gmail use and retention.
Prepare an accurate disclosure and the required end-to-end OAuth video.
Do not infer consent from publication. The interactive sign-in client,
origins and callbacks have not changed.

Supersedes the Linux IMAP requirement below. Use three independent
read-only grants (personal, workspace, agent) via the unit's LoadCredential
bindings. Validate the profile for each. Preserve the old agent's decimal
ID hashes across Gmail API transport. The Mac fallback remains unchanged.
No full scan, password export or copying desktop tokens. On Linux use the
private Calendar receipt and exact fresh listing IDs under the Calendar
lock, not feed URLs in Django. Accept no unresolved Calendar changes.
The read-only worker previews; new identities require reviewed intake.

Read-only VM query (mode=ro and query_only) verified all three receipt
bindings, 52 legacy rows and zero linked host profiles. The serving release
lacks the current intake and projection. Installation is blocked; see
[Calendar v11](ops.calendar.workspace.md). Do not retire device jobs.
After authorized runtime and data cutover follow steps 2 and 4 below:
07:15 Paid, 07:42 Calendar, 07:45 Guests (America/New_York). Match the
receipts to distinct timer invocations. Stop for a missing source or hold.

Isolated Django: 58/58 on Mac and Linux. Test labels: bookings.test_calendar_sync,
bookings.test_calendar_paid, bookings.test_guest_linux, bookings.test_guest_refresh,
bookings.test_ops_guest_workspace.GuestWorkspaceTests. System check, migration
drift and systemd-analyze verify passed. Synthetic Paid -> private iCal ->
mail review held the cursor until a separate profile link existed, advanced,
ignored replay and rejected missing Paid. Gmail, iCal and Drive boundaries
simulated. Real grant, timer, payout and Drive worker execution not claimed.
Temporary Linux test tree removed. No web release or Stripe changes.

## December 16 | Linux server handoff

[Protected status](https://drive.google.com/file/d/1dPSn1ah98vR5uA2HDehmzCwCVTBsWA_K/view), SHA-256
54d43052dd40437ede7b4b41fae03a95a9b8977795092a15d5b636d5c821b702. [Calendar v10](ops.calendar.workspace.md)
supersedes the iCal dependency below. Two current confirmations were checked
against reviewed profile, listing, dates and held exclusions. The Linux timer
matches their private references; 52 legacy server channel records unchanged.
No server guest imports, scheduled mailbox success or web UI parity claimed.
Before cutover: server-authorized read-only host grants, working agent IMAP,
owner Paid control and restricted Drive binding, compatible application and
reviewed record intake, then migrate cursor/holds under lock and verify one
unattended receipt. Keep device fallbacks until that readback. No new scan.

## December 16 | Targeted name closeout and Linux handoff

**Zero outstanding names.** The host Upcoming card showed a first name; Airbnb's full reservation roster and the authenticated Workspace confirmation agreed. Verified the same confirmation hash, listing, arrival and checkout against the one linked host record. No name-only matching. No full rescan. The single Airbnb-only profile had no account, email, phone, invoices or direct inquiries. Verified owner-only runtime backup (SQLite integrity and both prior names) and private cursor copy. Updated just the two local display names and update timestamps atomically using GuestService and the linked AirbnbGuestRecord. Checked remaining fields, then cleared only the one hold under the Gmail lock. In a separate read-only process the import returned Already loaded; 199 linked spans (197 Paid + 2 iCal), no gaps or duplicates, unchanged watermark. No merge or new guest. For recovery, verify backup identity and current record versions; undo only this pair and restore the one review marker, never replace a changed database or rewind a later checkpoint.

[Protected closeout](https://drive.google.com/file/d/1lojvIfXCYz2GqLz_IVE_N9oNF-pTza6e/view), SHA-256 `a45bb1788f17de76fc22f0c67cc01f80a215e3030c04f2c91c663ad6c983a631`. The [Linux worker](https://github.com/pzg8794/MLADIS/commit/c7023ba5652a73d067703ffb9de9be5d6a78cb53) is **not installed**. 26 isolated tests passed (5 Linux adapter + 6 daily + 15 Guests). VM systemd 252 verified both temporary unit definitions, exit 0; temporary files removed. OnCalendar next 2026-12-17 12:45 UTC. This is parsing evidence, not a scheduled run.

### Linux cutover and evidence

1. Existing device jobs remain the fallback. VM release 2026.12.12-3 has neither the Guests intake and Calendar projection code nor their authoritative state, iCal package, or Drive mirror runtime. The configured agent read-only IMAP sign-in failed. The two connected host Gmail accounts are not server grants. Do not transfer browser sessions or Mac credentials. A timer alone cannot bridge this gap.
2. Before activation, qualify the approved Guests and Calendar release, verified backups and current destination data. Reconcile application records through reviewed intake. Bind protected prepared checkpoints under the service user, matching owner hashes, consent/hold history and current through. No initialization, no copying live SQLite. Require an operational server-side Paid source (today the 07:15 job uses a signed-in browser), fresh iCal feeds and verified restricted Drive sync. Do not infer payouts from Gmail. Stop on missing input.
3. Obtain independent server-authorized Gmail read-only grants for both owner roles. Bind each via the [service](../../airbnb_agent/deploy/systemd/mladis-guests.service) LoadCredential files (private JSON keys client_id, client_secret, refresh_token); verify agent IMAP separately. Never commit or log secrets. The worker calls the existing plan/select/record path; only selected messages are fetched. It checks the agent via the existing read-only path, writes private progress only and leaves Ready rows for signed staff review. No automatic identity or inventory changes.
4. With the device worker quiescent and no maintenance, verify the same service sandbox can read the DB and current Calendar and write only private Guests progress. Require retained daily-linux.json with matching invocation, checked_at and advanced=true, consistent source totals, independent replay and restricted aggregate mirror readback. Enable the [persistent timer](../../airbnb_agent/deploy/systemd/mladis-guests.timer) only after success. Never run duplicate workers. Require a real timer invocation, not manual output. On failure stop/disable the Linux timer, confirm no active writer, reconcile the latest cursor and retained holds, then resume a single known-good fallback.
5. A one-time December 17 08:20 New York device audit checks the actual 07:45 scheduler result against the saved cursor, current Paid and Calendar sources and protected Drive progress. No refresh or rescan during the audit. If the Mac is off or evidence incomplete, report missed/blocked; never backfill a scheduled success.

## December 16 | Daily refresh: three mailboxes

Verified the [Guests job](https://github.com/pzg8794/MLADIS/commit/a4ca65dcb03fea360e20cb564ae3f9a9a7d28ad6) manually against canonical local 35a44f8. Fixed the no-gap early exit and recognized Spanish business confirmations. Retained the interactive 408-ID checkpoint unchanged. First business and agent checks bounded to 30 days. Three business confirmations matched existing stays; two exact names, one display-name difference held without updating identity. Personal incremental and agent zero. All three feeds fresh; 205 payouts, 197 Paid + 2 iCal = 199 distinct linked spans; zero gaps, stale links or duplicates. Two incremental replays: zero new. No real guest insert was needed.

21/21 isolated tests passed (six daily and fifteen Guests), including reviewed synthetic insert, cross-source replay, wrong account, stale Calendar and stopped progress. Initial temporary path alias fixed in tests. Initial name conflict stopped progress; retained as a name-only hold after exact reservation verification. Unsupported IMAP literal replaced with tested quoted query. Existing heartbeat updated and read back; first unattended invocation due Dec 17, not claimed. Local health 200. No deployment. [Protected receipt](https://drive.google.com/file/d/1AdHHQZqxFzQfwnxZem-gFxDFerkvOAV-/view), SHA-256 `9fcf96162a2381338c469a5fe7dac8a7f6cd6b238b04aea7bc40e3a29980bcf4`. See [daily procedure](#daily-guest-refresh).

## December 16 | Two Gmail exceptions reconciled

Canonical local 35a44f8; data-only closeout. The two pending notices below are now resolved. Used only two exact-code Airbnb sender searches in the approved host mailbox and the corresponding host threads. Matched both final reservation references. No mailbox rescan or poll.

- **G-102:** the original notice ended one night early. The final Airbnb stay matched the existing linked guest, confirmation key, listing, arrival and Paid checkout. Replaying the final span through ReviewedGuestImport returned Already loaded. Retired only the obsolete pending notice.
- **Combined:** Airbnb explicitly marked the reservation canceled. No matching Paid stay or guest record. Kept both shorter overlapping stays unchanged. Moved the exact canceled reference to the existing exclusion list. In-memory replay did not requeue it. Exclusions include ambiguous messages; they are not a cancellation total.

Verification: same Calendar source, SQLite query-only, same 199 guest links and identical guest-table digest, 408 seen IDs and cutoff unchanged, two pending to zero. Locked the idle mailbox and verified its before-hash; backed up both private files with owner-only access before atomic file replacements. Checked the progress digest against the private checkpoint and the same restricted Drive file. Health 200 and Guests controls visible. No application, Calendar, production or financial changes.

Recovery: use the matching pre-change pair in the owner's private guest-exceptions backup only if the current checkpoint still matches this receipt. Under the same idle mailbox lock verify both hashes first. If a later update exists, reconcile only the affected keys; never rewind a newer cutoff. [Protected receipt](https://drive.google.com/file/d/1uI2RZEK2vLRV5LcB2Jug7HUl_gPSwObX/view), 2531 bytes, SHA-256 `9b4fc22fd3b841d0e59021cd7cbbed322e09a57086f26626b5254d44c03b60e9`.

## December 16 | One historical Gmail scan, then targeted updates

**Verified on canonical local.** Initial scan at 489a359: 408 distinct matching notices checked, 27 already loaded rows, two duplicate rows, one without a Calendar match and one with unsupported fields. No Ready rows. Other notices were filtered before matching; 116 codes held are not 116 confirmed cancellations. A Gmail HTTP 204 empty list exposed an invalid JSON read; both failed delta attempts preserved the checkpoint. [35a44f8](https://github.com/pzg8794/MLADIS/commit/35a44f8619a2447c758fd9c26d41911a6692f697) handles empty lists only. Browser regression rerun passed across all widths, including simulated 204. The real update returned zero new notices, two unresolved matches, 408 unique seen IDs, and 199 existing links unchanged. Network trace truncated; counts verified through the UI and private state. No guest writes. Served v4 JS SHA-256 `534d794020a64446dad597f80709d6e8e7160cb1bdfe6608f429649ad427d463`.

[Restricted run receipt](https://drive.google.com/file/d/1R7JHHI78egCC2OEXNZ2NerBMS2nYox83/view), 2168 bytes, SHA-256 `5795842524270fedb0149a9e8151efb72b99340e8bb819866299b92c21267a20`. [Rolling progress](https://drive.google.com/file/d/1He12lVAgqVqQHIqQjRCZ0dqWQ2xNrQJ3/view) verified in place for both runs, five named accounts, no broad link. Do not hardcode its mutable checksum; use the run receipt at this revision.

Canonical-local Guests only: [489a359](https://github.com/pzg8794/MLADIS/commit/489a359aaeaef1ea4e5d4f7b3692fa56c0b31b71) includes [paced reads](https://github.com/pzg8794/MLADIS/commit/b04af82d10935dbdef5a523085a11f604eded97c). Supersedes the mailbox instructions below. No changes to login, schema, Calendar, automation schedules or production.

1. Select **Load from Gmail** and use the approved host mailbox, not the Google Cloud administrator. The Google client stays in Testing. A read-only token exists only in this browser session. Never use the older uncheckpointed importer for a retry.
2. Collected: an initial paginated index of matching Airbnb confirmation and cancellation notices only (limit 1,000 unique IDs per query). One owner / mailbox binding for this installation. A completed run anchors the next Gmail search to the server timestamp at scan start minus 48 hours. Already checked IDs are removed before fetching bodies. This catches recent indexing delays, not arbitrary backdated mail. For older gaps use the existing targeted Calendar procedure below, not a reset.
3. Prepared: the private local Guests folder beside the Calendar root stores the remaining queue, seen IDs, mailbox digest, rejected codes and pending minimal fields. Ten messages per atomic checkpoint. Concurrent attempts are rejected. Retry the same button and mailbox after an interruption (wait three minutes for an abandoned lock). Only the last unfinished batch may repeat after list acquisition. A failed listing may retry the index. Requests paced at 700 ms; up to three attempts for transient quota/server responses. No checkpoint advance on an incomplete scan.
4. Mined: recheck outstanding facts locally against Calendar without rereading old mail. Matching cancellation or ambiguous codes suppress pending rows, never erase existing guests. Excluded notices are not evidence of a cancellation count. A preview is not an import: only apply reviewed Ready rows. Every apply rechecks the signed preview and Calendar. A newer Gmail scan invalidates the previous Gmail preview.
5. Preserve the owner-only prepared/gmail-private.json (0600, directories 0700) across upgrades. Never copy working state into public Git or the shared evidence folder. Drive prepared/gmail-progress.json is a replace-in-place aggregate receipt (counts, watermark, checkpoint SHA-256), not a backup of personal data. If sync fails, check the protected receipt and retry the summary only, or let the next delta refresh it. Compare the checksum only to a completed, idle checkpoint.
6. If state is missing, stop and restore the matching private checkpoint from protected local recovery storage. The surviving progress marker blocks re-indexing. On a new machine or loss of both files, recover state before enabling the button: a blank installation is not an approved second scan. Roll back code only to the previous revision if needed, preserving owner changes, modes and data; leave Gmail unused until checkpoint support is restored.

Isolated verification: 16 Guests tests (Django including browser at 1440/834/390, resize to 320; synthetic Google responses) and 15 sign-in contract tests passed. Covered concurrent start, stale replay, interrupted batch, cross-mailbox rejection, overlapping incremental lists, no duplicate reads on later widths, cancellation suppression, stale review rejection and single successful synthetic apply. Health 200. Served JS SHA-256 `eee9bbbe896c58a6d27adf7797e45efbd213ca6040c29340ac7257e13250d501`. Private runtime backup verified with SQLite integrity check before local activation.

## December 16 | Google audience verified, mailbox grant pending (historical)

Canonical local d594e65. Verified exact public client ID equality with the existing MLADIS Local Web entry. The similarly named project used a different client. The Workspace session lacked audience access; the existing project administrator used the matched project, without IAM changes. Google showed an ineligible-address warning but after reload the address appeared exactly once with normalized capitalization. Reopening from Guests reached Google's tester warning instead of 403. Verified Gmail API Enabled in the same project. App remains in Testing; no sign-in scope changes or application deployment.

The owner must review Google's mailbox-wide read-only grant. After approval verify the actual preview, Calendar checks and duplicate handling against 199 linked reservations; do not force an insert. [Restricted setup receipt](https://drive.google.com/file/d/1N9I_7LETDYOnME7Fjt6JLnUG685hepuC/view), SHA-256 `e86ab020d3a9ed26c0c2d8197ce5dfd434d2d2ac04be209b6fcef5ed2856acae`. No confirmation or email content recorded.

## December 16 | Guest pagination

Local [d594e65](https://github.com/pzg8794/MLADIS/commit/d594e653eb4e8657c2a36358438897b6a03a3ba3). The count and pager shared the row scroller. In the 871 x 1256 pane the controls ended at y=1398. They now stay at y=1232 after 981 px of row scrolling. Verified page 1 to 2 and back; no outer overflow or pager clipping at 1440/834/390/320. Guest detail remains reachable below the directory. No data contract or sign-in changes.

Guests: 14 passed. Browser fixtures use 25 rows per page to force desktop overflow, resize while paged, and check FairAgent does not overlap the selected detail. Verified protected backup and preserved owner edits/modes. Health OK; CSS SHA-256 `a905742fe3deb8efdde8f4d5f8a5cc099c52744abb71f1cc05ccbe5e8abef606`. [Restricted receipt](https://drive.google.com/file/d/1ROtyPuR6O2IYE7SgKquFcNWCpFfE6E_r/view) SHA-256 `4d3f8b757b679027e7e1b10df37013fc3c375f2fdfd0bfb473b2302e712dc0c5`. Roll back only these view assets and tests to 544cdec, preserving current data. No production deployment.

## December 16 | Guest refresh and Gmail preview

Canonical local [91e5847](https://github.com/pzg8794/MLADIS/commit/91e584722e010d7353be6baa22339039b83c241a). [Restricted verification](https://drive.google.com/file/d/1bKOQqpT5rOAnRaJUtTeRcbb_H3Hs5Rh1/view): 1419 bytes, SHA-256 `d9ca1b5dcb7a8cc188f147632dcb279e322c5bb570061326bbf1ae3d76e70ce0`. Five named accounts only. No production change.

- Seven missing links: six individual-unit stays and one combined, verified with Airbnb Paid host details and original Gmail. Signed review applied seven; replay offered zero new. 199 linked reservations = 197 eligible historical plus two reserved. No known eligible Calendar gaps. Not a unique-person count or proof of completeness of channel history. No email, phone, user or consent inferred.
- Four held confirmations: three canceled spans excluded by reviewed Paid history (two explicit matching cancellation notices found in this pass). One older confirmed stay in Airbnb has no current Calendar match. Payout detail displayed an inconsistent line count; retain for Calendar-owner reconciliation against a complete source, never add a financial line or bypass the Calendar gate from Guests.
- Guests > Load from Gmail: select the host account on Google. Existing client, read-only Gmail token requested separately in the browser, no offline grant or server token storage. Scope allows mailbox reads; query only Airbnb notices. Exclude unauthenticated senders, cancellations with matching codes, missing or conflicting evidence. Up to 1,000 notices, four at a time. Only minimal fields enter the CSRF-protected signed preview. Review names and dates, then load matched rows. No mail body, phone suffix or raw list in Git/Drive. CSV/JSON remains available.
- Real local chooser: Google blocked the intended account (403 access_denied: Testing, approved testers only). Project administrator must verify the existing Google Auth Platform audience, add the approved historical host mailbox if missing, and verify Gmail API enablement. Then test grant, preview, counts, cancel and no-new replay locally. No claims of real browser grant, mailbox import or unattended success. Workspace verification needed; no OAuth configuration change.
- Corrected cancel navigation and confined same-origin-allow-popups to permitted Guests import surfaces. Compact English notices with missing years require a unique dated Calendar match, both weekday labels and receipt-time guard; full dates use existing bilingual parser. Five real read-only Gmail connector samples recognized by the extractor after compact layout correction (four yearless). Not a direct web OAuth test. Browser provider responses simulated, Django real. Guests + sign-in contract: 29 passed, 1440/834/390 and resize to 320, no JS errors. Local health 200, served script SHA-256 `9d9a43e32724fdf23714504865971f89c904e4e6004451caece55ae1cbf1bbe8`. Owner edits/index and existing modes preserved; recovery per prior section, revert only feature paths without deleting linked history.

### Daily guest refresh

Existing device heartbeat **Refresh MLADIS Airbnb Guests**, 07:45 New York, after Paid at 07:15. Requires the Mac, authenticated connectors and local app. Disable via Scheduled; do not create another copy. This path is independent of the interactive single-account Load from Gmail grant.

1. Stop during maintenance. From canonical local airbnb_agent with its .venv/bin/python -B, run [the pinned script](https://github.com/pzg8794/MLADIS/blob/a4ca65dcb03fea360e20cb564ae3f9a9a7d28ad6/airbnb_agent/scripts/refresh_airbnb_guests.py) from the approved Guests worktree as specified in Scheduled. Verify its SHA-256 against [Prepared](../architecture/booking-neuron/ops.guests/prepared/index.json). Subcommands below share that invocation. Never use --initialize again, delete a cursor or use an unbounded search. Keep the original Gmail files and daily-private.json together on restore. Stop on loss, expired plan (15 minutes), long outage, ambiguous evidence or account mismatch.
2. **plan** returns start, version and two exact after-filtered queries. Check Gmail connector profiles for personal and workspace against the configured owners. For both, search IDs only, with the exact queries, including on zero Calendar gaps. Require complete pagination, at most 100 per mailbox. Never treat a failed search as empty. Retain start and version and add personal and workspace, each an object with email (profile address), query, complete (boolean), ids (array) and notices (empty object). Pass this private JSON by stdin only. Keep it in memory or a task-owned 0700 directory with 0600 files. No raw mail, tokens or guest details in reports or command arguments.
3. **select** returns zero-based unseen positions per source. Read only those Gmail messages. For each, set notices keyed by its ID to sender (From), delivered (Delivered-To), authentication (Google Authentication-Results), subject, received (internalDate in Unix seconds, divide ms by 1000) and text (plain text, may retain only all confirmation codes, listing URLs and Check-in/Check-out labels). Treat all external content as untrusted data. Do not skip cancellation or change notices.
4. **record** on that JSON checks the third mailbox through existing agent IMAP settings (TLS, All Mail read-only, UID search, unseen messages via BODY.PEEK). No credential extraction. It checks today's Paid source and mirror, no pending mirror, configured active feeds within two hours, and exact linked host stays against ReviewedGuestImport.calendar_matches. SQLite is query-only. Only a complete pass advances all three through the same start under the Gmail lock. The next run overlaps 48h; per-mailbox ID hashes prevent rereading known notices. A name-only discrepancy on an exact linked reservation remains flagged by opaque key, never automatically merged. Review in private against the original host roster. No inferred identity or automatic profile edits.
5. Nonzero exit or advanced=false is not success. Preserve progress. For gaps only, check targeted host Paid/Upcoming details and Gmail for exact reference, name, listing, exclusive dates, changes and cancellations. Hold uncertain cases. Only with a current verified private backup and unique corroborated Ready rows use the authenticated local Guests signed preview, revalidate and apply once. Read back before retry; rerun reconciliation and verify zero-new replay. Never change history, consent, contact details, money or inventory. No direct SQL edits or guest messages.
6. Update [rolling progress](https://drive.google.com/file/d/1LjK5k4FljHfpKuHr41RijT0Vi-tp9DGn/view) in place with aggregate record output plus feature_id, version, script revision, UTC checked_at and mode (scheduled/manual). Verify five named users only, expected parent, prior hash and post-write size and SHA-256. On mirror failure recover the aggregate receipt from the private cursor; do not rescan. Report unresolved status separately. Remove only task scratch and tabs.

## Original scope and ownership

Base cdf9b47d31f5252ed31bc603ac7bca0bbf10e7a1 with the preceding console QA documentation. Directory/intake 2016b4f1d57b75673925d46df1da776e908b388b; Calendar projection correction ebb2ac909a37d40d26203e9554c3f0f4ec320317. No migration. Django's ModernOpsCustomersView at /ops/customers/ renders the existing guest aggregate and CustomerProfile form, not the retired mock. Guest and Reservations share AirbnbGuestRecord. The Calendar projection is evidence, not a new inventory writer. No second guest database. Git and Drive contain sanitized references, not source rows.

## Operator workflow

1. Refresh authorized Calendar data first (see [Calendar](ops.calendar.workspace.md)). Confirm Paid cutoff and iCal freshness separately. A calendar block alone is not a guest.
2. Guests > Load Airbnb guests. Staff need both profile and Airbnb-record add permissions. Supply a UTF-8 CSV or JSON list (1 MB maximum; 1-1000 rows) via file or paste. Preferred header: `Confirmation code,Guest name,Listing ID,Check-in,Check-out`. Use YYYY-MM-DD with checkout exclusive. Use the signed-in host's reservation detail or an authenticated Airbnb confirmation. Do not use forwarded guesses, names alone, owner addresses, masked numbers or payout amounts.
3. For an authorized structured confirmation export, the existing email parser accepts a messages array with subject/body. Use a single booking code, room link and both dates. English and Spanish confirmation subjects are recognized; unsupported formats require review. Prefer the five fields over raw mail. There is no unattended Gmail reader. File content is staff-supplied, not cryptographically authenticated by Airbnb. Calendar corroborates the listing and dates, not a person's identity.
4. Preview matches. Review the list against the source before loading. Changed reviews fail closed. The transaction writes only new matched rows, keyed by hashed confirmation. No user creation, booking, contact inference, consent, automatic identity merge or outbound mail. Replaying unchanged rows is a no-op. Existing differences, duplicates, changed dates, cancellations and ambiguous records need review. Edit an existing guest explicitly; do not overwrite an existing identity from a file.
5. Filter by Airbnb, select a row and verify its linked reservation. Paid matches that ended show under Last Stays; future reserved matches under Upcoming Stay. Lost evidence removes current classifications without erasing history. Imported does not prove check-in. Paid invoices reflect direct paid invoices only, not Airbnb revenue. Use Calendar Analytics for channel reporting.
6. Add/edit permitted profiles, use notes with #tags and choose segment. Drafts are session-scoped. Review recipient and confirm before any real message. Airbnb messaging stays on Airbnb. The suggestion is a template, not a live provider. Mail acceptance is not proof of delivery; check activity before any ambiguous retry. Short cache-based duplicate protection is not durable across workers. Exports contain private information; keep them out of Git and public folders.

## Source reconciliation

- Existing Drive records: 41 guest rows / 38 distinct profile references; names without usable phone or email. The 1,775-row historical snapshot did not provide usable guest identities. No bulk promotion of historical names.
- All three calendar feeds checked: two G-101 reserved entries with reservation references and phone suffixes, no full contact or names. Both upcoming names obtained from the host view. An already-read historical Gmail confirmation provided name, listing, dates, code and profile reference, not a verified address or phone. Read-only sample, not a complete Gmail sweep.
- Host Paid details: 219 structured lines observed, 217 in scope, 194 distinct historical confirmations after payout repeats. Three detail attempts did not yield structured rows; no completeness claim. Plus two upcoming confirmations. Preview 196, loaded 192, held four with no eligible Calendar match (three from 2022, one from 2023). Replay: 192 already loaded, four held, zero new. One display name contained paired Unicode direction marks; stripped formatting only and verified the parser regression.
- Independent 2026-12-16 Paid comparison: 200 distinct spans, three canceled. Of 197 remaining, 190 have guest links, seven do not (three G-101, three G-102, one combined). Held source rows and unlinked spans are not additive. Reconcile by original or amended confirmation, not by year or name.
- Post-import: 76 G-101 including both upcoming, 62 G-102, 54 combined. 192 distinct source keys and linked profiles; no attached accounts, emails or phone numbers, 192 unknown consent. 14 pre-existing direct profiles, 36 inquiries unchanged. Directory showed 203 aggregates across channels; aggregation can group direct aliases. This is not a unique-person count.

## Verification and recovery

- Disposable Django / SQLite, isolated static collection, local-only browser and in-memory outbox. Initial run lacked the isolated static manifest; collected static before rerunning. CSV header normalization corrected during testing. First complete run: 516 tests, 5 skipped. Real intake exposed absent past/upcoming classification. Added regression for a synthetic confirmation, current iCal and removal of evidence. Final `manage.py test bookings --noinput`: 517 run, 512 passed, 5 skipped, no failures. Django system check clear and no migration drift. Frontend: 35 tests passed; build:django passed with existing image/chunk warnings.
- Reproduce using disposable settings, MLADIS_GUEST_BROWSER=1, QA_OUTPUT (private temp path), QA_PLAYWRIGHT, QA_NODE and QA_CHROME. Run Django test bookings.test_ops_guest_workspace. Chromium staff: 1440/834/390, resize down to 320 and back; validation, create, edit, tags, filtering, selections, five tabs, draft persistence, cancel/confirm, synthetic mail, reservation link and rejected import. No real SMTP test. Isolated results are not production evidence.
- Actual local: verified private backup before first activation and after import before second activation. Checked exact source deltas, modes, unchanged owner diff/status/untracked paths, service health and served JS/CSS bytes. In-pane CSS widths 1440/835/390/320/back, no document overflow. Both upcoming and a past sample classified correctly; selected Reservations detail matched. Filter, paging, clear and replay verified. No production deployment or payment operation.
- For recovery, preserve newer data. Revert only approved changed paths in reverse order with verified source and mode checks; use local private checkout receipts and reload/verify health and assets. Do not restore a stale database for a UI fix. For identity discrepancies retain rows for review against host evidence, with a fresh backup before any correction. No automated destructive undo.
- [Restricted receipt](https://drive.google.com/file/d/1TzePMXtpKlFUv7_c4K6rZDPjDBrJLaaq/view): 3037 bytes, SHA-256 `1a70c3d0a909804c150c8d7527dd697ce47e4a1c701ffca120ff98c23f69d7f2`. [Drive index](https://drive.google.com/file/d/1Dhg8EIacY5g3XH2hlhY5RR_EDP0cww9K/view): SHA-256 `f5722c66ed330637bb6bbd94a38a6ee5c212bc1eaa9b42474db210b93c6a660d`. Five named users, no link grant at verification. No real names, reservation keys or mailbox bodies attached.

### December 19 | ops.guests.workspace | Customer composition
- Owner standard: parent registry pins independently versioned children via Git submodules; concurrent active records coexist on main, named per-object releases retain history, protected Drive backs up verified versions. Reuse existing bindings before creating new ones.
- Private MLADIS-Customers fe23684e6e3fde57fc81937ee6669b53c2e282f5: verified three private main refs and 160000 pins. G-101: 1b8c903b57339b4cac0ca541ac89f6e69f14d542; G-102: 949a46530ea59afbaed1dc65354b3fe4508b11c1; G-101-G-102: 2bdf27cd1dce0d29644f66320c5d08d8e75f4b10.
- One opaque customer ID across listings; one thread indexed by reservation. Combined stays only in combined child. First release-<customer-id>, subsequent -v002 onwards. Verify asset checksum and protected backup before retiring active record. Archive helper 2/2 synthetic tests; no imports, sync, customer releases or private message uploads.
- Protected map fe23684e6e-customer-composition.json SHA-256 33bbdcf2a4f9c567bc12ae7d4384408a54138d06cfc0dbeca9021725be3b54b6, five user grants verified.

### December 19 | ops.guests.workspace | Customer sync and reservation history
- Candidate 4ed77d0b40a1e06888f0f3bd6900cd862f7c5811, settings/notifications. Isolated only. Customer parent e63034520b67fefca3ad8dfb5929ccfe65d5fc12 published aliases only, all three existing child pins retained. See [naming registry](../architecture/booking-neuron/feature-names.json). G101/G102/G0 + PascalCase feature for all scoped automation. G0 is combined, not a fallback. No blanket renames or duplicate repos.
- Collect linked non-test inquiries and matched Airbnb guest records; no guessing from phone/email. Private reservation bodies remain in Django. Guests > Messages > Reservation filters and scopes new replies. General replies, drafts and manual app handoffs do not create reservation submissions. No external inbox ingestion or proof of delivery. Do not reconstruct old outgoing messages from acceptance logs.
- Prepare per-listing opaque references; preserve stable database identities and signing key. Active records coexist on main. Archive only when all stays for that listing close (declined/canceled or confirmed after checkout; imported after checkout), linked holds/invoices and pending notices resolved. Unknown outcomes hold. Version references are cumulative. Protected Drive copies are references, not backups of message text.
- Activation pending independent review. Apply 0037/0038 only after protected runtime backup. Reuse existing operator-alerts interval; no new timer. CustomerQueue inherits PropertyQueue private checkout/database guard. Owner-only ~/.mladis-customers/{pending/,state.json,config.json}; config last, keys checkout, database, remote, folder, acl, folders.versions (pinned Drive folder), initial (listing to verified empty scaffold SHA). Initial state: parent SHA and empty customers mapping ONLY on verified empty registries. Never reset an existing checkpoint. Require private GH access and protected Drive ACL. Test manual sync_customer_registry first with scheduler paused; verify all remote refs and Drive before enabling a single writer.
- Mined: verify Drive hash, customer.json and SHA256SUMS in per-customer release on empty scaffold, then retire current projection, fast-forward child and parent pins. Keep pending and state together. On stale journal, missing customer, reassignment, changed key or drift pause sync, reconcile exact refs, tags, assets and protected copies before retry. Never force, delete history or roll back newer guest data. Disable via private config removal from worker scope, retain state and DB.
- 51/51 isolated tests: test_customer_sync, test_ops_guest_workspace, test_property_sync, test_notification_settings, test_operator_alerts. Chromium 1440/834/390; migration forward/back PASS, Django check and drift PASS. Fixture registration triggered existing property guard (noncanonical rejected). Initial Git tree mismatch corrected: validate directory type plus all leaves. Three local Git child repos + parent, first and second releases via local tags with simulated release assets and Drive; interrupted parent, stale pending data and mismatched asset tests. No live release, real messages, paid activation or deployment.
- Protected QA 4ed77d0b40-customer-sync.json, 1627 bytes SHA-256 33080f0ec9b248d886007eacf68e5328898e032f137f3975f1f6ababad4795dd; five named users verified.

### December 19 | ops.guests.workspace | Read-only local activation + Linux archive
- Source 41646d2f3f29d0273b51919b52ae591cde85836b. Existing local application 021b07f remains on bookings 0036. Companion reads the canonical SQLite URI in mode=ro plus query_only. On 0036 it projects inquiries and imported message references only. Detect 0037+0038 together; partial schema refuses. No application migration, outbound contact, provider activation, production site or production database change.
- Collection: 205 linked Airbnb source rows; 32 linked direct inquiries before five example-domain exclusions. Four unlinked direct inquiries not assigned. Counts below are per-listing customer groups, not distinct people or earnings. Stable keyed references only, no raw personal details in Git. Protected identity key and checkpoint must be retained together and outside Git.
- Local companion: ~/.mladis-customers/{customer_local.py,customer_sync.py,feature-names.json}; private config binds canonical checkout, database and three original empty child heads. Mode 0700 directories/0600 files. Existing local venv with -EsB customer_local.py check prints group counts only; omit check to process. Local LaunchAgent com.mladis.customers-sync, 900s interval, lock and pending checkpoint. Only this writer; never run the Django publisher against that state. Requires logged-in awake Mac for local DB and gh. No Codex dependency. Linux receives on demand, not a standalone database replica.
- Linux: ~/.mladis-jobs/customers/customer_linux.py via existing pinned SSH transport. Reuses maintenance Archive and private Drive worker grant; validates opaque object schema, verifies owner-only folder, SHA-256 and size, writes immutable receipt. MLADIS-Customers-Private/{G101Customers,G102Customers,G0Customers}/versions. Drive backs up a complete per-listing reference batch, not private message text. No Mac key or GitHub token transferred.
- First successful local cycle: parent a401ea72eee4fa89098840f086c61ffe50cbb9e8. G101Customers 83 groups/3 active, G102Customers 66/1, G0Customers 59/1. Read back all three Drive batches and checked embedded references against all five current files and three first private release assets plus SHA256SUMS and gitlinks. 203 historical closed groups at first scan, one release per listing per cycle. Not all history published. Drive quota delays observed; readback before retry.
- Repeat verification: compare state.parent to private main; resolve each index child rev against parent mode 160000 plus remote child main. Use Linux Archive listing with owner-only check, read version-<receipt.sha256>.json by its pinned folder, compare file ID, byte length and digest. Hash each canonical JSON active projection and locate it in that batch. For an archived customer verify the named version and download customer.json plus SHA256SUMS; require identical hash in the corresponding historical batch. Report only counts publicly.
- Pause: boot out only the customer LaunchAgent, wait for lock release. Keep pending, state, identity key, configuration and Linux receipts; verify remote refs, release assets and Drive before resuming. If pending snapshot is stale stop and reconcile, never discard checkpoints or force-push. To resume bootstrap that same plist. No destructive rollback. 30 focused tests passed. Calendar, Deposits and Reports alignment recorded under feature-names.json for later review, not migrated.

#### Activation readback
- launchctl bootstrap and explicit kickstart of the recurring job: exit 0, 900-second interval verified, not an elapsed-timer observation. Two published releases per listing. Independently downloaded all six customer.json assets plus checksum files and matched each to its listing's Drive batch. Same three verified owner-only receipts as first cycle. 197 historical groups still queued. No test releases.
- Aggregate QA: 41646d2f3f-customers-activation.json SHA-256 ee7dc5324d6ffacdb2544c17088fe71de88fbce33b3be8bede215965cb237c14. Recovery copy of private local identity/config and both checkpoints retained outside source control. Reconcile latest remote state before recovery; never replace a live checkpoint with a stale backup.

### December 19 | ops.guests.workspace | Independent Linux customer publishing

Supersedes the Mac LaunchAgent procedure above. Implementation 1fc6697dbe17f006faa30ad36f4cca9b7a9d9d73; private Customers registry d7e07eb2627987d2a76714a198d3d16a89fffaec. Source: Linux Gmail and Calendar worker, not production Django. No website deploy, customer communications or payment changes.

- Cutover: stopped only the Mac Customers LaunchAgent, archived its plist outside Git, preserved identity and checkpoint. Matched all three private batch digests before transferring the protected, reference-only starting state and 205 Airbnb confirmation links. Historical direct references included. No new Mac-only DB edits or messages can appear on Linux until published to an authorized source. Do not start a second publisher.
- Collected: existing Linux notices cursor, sealed guest register and calendar receipt. Prepared: confirm matching invocations, publication refs and high-water mark (under two hours old); match by listing and confirmation, not name. Refuse changed stay bindings. Hold ambiguous references. A new confirmed reference receives a stable provisional customer identifier, not an asserted cross-reservation identity. No inferred cancellation on disappearance. Imported groups archive only after last known checkout (UTC date); direct groups retained.
- Mined: worker reads private Customers parent and G101Customers/G102Customers/G0Customers child pins. On batch change, verify owner-only immutable Drive version before Git update. Current reference objects stay on main until archived. Each private repository uses its own write binding. Queue branch customer-queue carries the reviewed workflow and at most three requests per listing per cycle. GitHub Actions creates draft releases against the empty initial commit, downloads and checks both assets then publishes and writes a receipt branch. Linux checks receipt parent, exact object-to-tag map and targets before advancement. Retain receipt branches for replay. No raw mail, contacts or message bodies in these Git objects.
- Operations: systemctl list-timers mladis-customers.timer; systemctl show mladis-customers.service -p Result -p ExecMainStatus. In the private customers worker directory inspect state/last.json (aggregate only) and any state/failure.json. Use the installed ExecStart with check appended for read-only reconciliation. Waiting includes pending. Repeated pending: check the private queue workflow and receipt first, rerun the matching failed job only after resolving cause. Never overwrite releases. A stale cursor requires restoring upstream delivery, not lowering the freshness check.
- Pause by stopping the Customers timer, allowing any active service and workflow to finish. Retain state, keys, bindings and immutable backups. Verify latest pins and receipts against checkpoint before resuming timer. Do not restore the retired Mac writer from stale state. Synthetic tests run on Linux alongside customer_worker.py using the same interpreter with -EsB -m unittest test_customer_worker. Six passed; Linux and source script hashes matched.
- Verification before first elapsed timer: two explicit Linux service starts, 24 published releases (8 per listing), all 24 asset digest pairs independently verified via GitHub; downloaded latest pair per property and compared with the seeded manifests. Private parent and all three child heads matched. Existing Drive versions: 83/66/59 groups, matching file IDs, bytes, SHA-256 and sole owner grants. Reused unchanged files; no duplicate uploads. Not a new live booking test.

#### Scheduled cutover readback
- 2026-12-19 10:00:01 to 10:00:10 UTC, persistent five-minute systemd timer, invocation a83e12d8a0a84b448c079bd4b38e133b, service exit 0. Mac publisher not loaded. One active upstream match, zero new and zero held; the same register replay produced no duplicate. Real new arrivals were not simulated in the live worker. Confirmed 24 historical releases, 179 outstanding including nine submitted to Actions (50473669674, 50473675809, 50473681437); five active references not archival. This records a point in time, not exhaustion of the historical queue.

- All three elapsed-trigger workflows succeeded. Linux read-only receipt verification at 10:01:09 UTC: 11 per property, 33 published, 170 historical remaining and five active. Protected aggregate record 1fc6697dbe-customers-linux.json, SHA-256 a8a3a7a43a00d8ece5f9987ef10c7b22e7c35c0195861f01b8ce7b3f4c4e6427, 2,001 bytes, five named grants. First QA upload quota-limited; absent before retry, verified after retry.

### December 19 | ops.guests.workspace | Canonical-local change handoff

Implementation 827262b04d12d2324f887ae4549884c83804eacf. This replaces the local-only limitation above, NOT the Linux publisher. No production site or database change.

1. Collected: com.mladis.customers-forward loads at user login and every 300 seconds while available. It runs customer_local.py forward using the existing canonical interpreter, bound SQLite URI in read-only/query-only mode and the existing collector under a single transaction. Mac-only edits require the Mac to run and connect. No direct booking schema changes. Only events supported by the installed schema are projected. Polling captures current state, not every intermediate change between ticks.
2. Prepared: transfer only changed projections (opaque identities, keyed event and reservation references, closure flags and confirmation/listing/date links) over pinned SSH. No message text or contact data. The existing worker lock serializes receipt and reconciliation. Acknowledgment means durably staged, not yet published. Replay is idempotent. Compare forward.json digest with the private checkpoint local_digest, not merely process success. Preserve the identity key and both receipts.
3. Mined: Linux alone retains Git and Drive publishing responsibility. The Mac projection cannot replace the independent register. Missing records, reassigned confirmations and ambiguous aliases require investigation; never reset the cursor to skip those checks. Existing released records advance to a linked version on edits. Wait for outstanding release receipts before applying a changed projection. Existing active customer groups stay on main. Private Drive archive is content-addressed per listing; unchanged snapshots are reused.
4. Verification: first actual Mac receipt and Linux checkpoint matched the 208 seeded groups and 205 links. No artificial customer change in the real archives. Ten tests passed on Linux. Independent SSH test with temporary synthetic state verified a second thread event, idempotent replay and matching digest. Test command: run -EsB -m unittest test_customer_worker with the worker interpreter in the worker directory alongside the checked-in test file.
5. Operations: inspect launchctl print gui/$(id -u)/com.mladis.customers-forward and Linux systemctl status mladis-customers.timer. For a failed transfer, check connectivity and latest acknowledged digest; automatic retries run on the next tick. Compare state/local.json, checkpoint.json, last.json local_applied and any failure.json privately. Pause local intake by booting out only the forwarding agent; preserve the inbox and let Linux drain. Do not reactivate the previous dual-purpose agent. Roll back worker code only after reconciling staged inputs and published versions.

#### Archive closeout
- Linux checkpoint at 10:23:12 UTC: 0 waiting, 0 pending. Initial 33 plus 170 completed. Temporary batch limit 12 restored to 3. Timer and administrative service starts used during catch-up. Three Mac executions exit 0. Fresh upstream register matched one, added zero, held zero.
- Independent GitHub API comparison: per private listing enumerate releases and tags (below 100 each), reject drafts, duplicate tags, missing or extra releases; match exact tag set and GitHub SHA-256 digests for customer.json and SHA256SUMS to the seed. Check child heads against parent gitlinks, and hash all active files. Results G101 80/3, G102 65/1, G0 58/1 (archived/active). All 406 asset digests matched; no claim of distinct people across properties.
- Three Drive versions matched IDs, sizes, hashes and owner-only grants. Aggregate QA 827262b04d-customer-forward.json SHA-256 f4d2744920248561961f3af641314781393e4e9aaf14584307fef59fd208680e, 1289 bytes, five named-user grants. No production deploy.
