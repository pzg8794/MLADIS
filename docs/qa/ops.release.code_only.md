# ops.release.code_only

## December 16 - local calendar authentication and second writer inventory

**Local incident open.** Preserve the historical comparison instance: the
owner confirmed it is intentional, not an orphan. Its default SQLite path
is a symlink to the same device and inode as the canonical site. A listener
drain covering only the primary site is insufficient. No open DB descriptor
was visible at the sampling instant; that does not exclude a later open.
No live write was attributed to the historical site. The preexisting local
calendar API 500 is still unresolved, not a new production result.

**Scope**: `ops.release.code_only`, approved existing tooling branch
`codex/local-native-maintenance-20261216`. QA, existing master/ledger and
private evidence only. No checkout edits on either serving tree, no auth
code, launcher, payment, schema, credential, ACL, service or deployment change.
31 existing worktrees and zero stashes; normal owner work preserved.

**Native gate.** Owner requested an OS dialog. macOS returned success for the
administrator right with destruction on completion. Two command-scoped
`id -u` probes (noninteractive and PTY) returned authorization status only,
not an attributable child UID. Never interpret that status as identity proof.
[Apple's command implementation](https://github.com/apple-oss-distributions/SecurityTool/blob/main/authz.c#L634-L684)
writes status and forwards stdin, not child stdout. No password was requested
in chat, no credential exported and no helper installed. Both **real and
effective** UID 0 are required for the existing controller. No reviewed
launcher or operational `verify_native_closed` binding was found. Viber
declined a process-only exception and directed STOP at the identity gate.

**Read-only inventory**: verified loopback listeners, cwd, process parents,
start times, DB path stat/realpath, file and ancestor modes, named ingress,
visible launch items, current-user schedule and targeted open descriptors.
No active matching launchd label was found; a malformed historical plist is
not proof of restart control. Root/other users, external automation and
future admissions remain unverified. The ordinary owner retains replacement
rights. No actual SQL, HTTP, restart or live migration probe was needed here.

### Isolated compatibility: reference versus operational checkout

Real Django test client, authenticated synthetic staff, network denied,
private scratch only, clean Git exports and no serving DB or media. Tested
calendar page and API GET, existing BookingInquiry read and a model insert
rolled back inside the fixture, not the entire booking workflow. All tracked
rows compared after rollback; integrity and FK checks passed.

| Git revision | Synthetic schema | Page / API | Read / insert |
| --- | --- | --- | --- |
| Historical `3f15dc4` | 0027 | 200 / 200 | PASS / PASS |
| Historical `3f15dc4` | 0033 | 500 / 200 | PASS / rejected |
| Historical `3f15dc4` | 0034 | 500 / 200 | PASS / rejected |
| Compatible baseline `df10f09` | 0033 | 200 / 200 | PASS / PASS |
| Accepted calendar `ffb00ef` | 0034 | 200 / 200 | PASS / PASS |

The older page attempts a visit insert without required `event_name`; the
inquiry insert omits required `marketing_attribution`. Both failures predate
0034. The first disposable test stopped before 0034 for a missing fixture
lock; supplied its expected private lock and completed the comparison. No
fixture test is evidence of an actual host mutation or successful activation.

**Next**: preserve the original UI, but do not resume it as a writer against
the shared operational database. Review a distinct synthetic 0027 snapshot
for that comparison instance, without copying private records. No link was
changed. Require independently verifiable native execution, protected storage
and durable exclusion of both process families and all other writers before
fresh fenced backup, exact 0034, verified private readiness and real worker
checks. No speculative historical rollback or ordinary launcher restart.
The earlier private archive remains historical, not a new backup. Actual
1440/834/390 verification remains blocked. Production and Stripe untouched.

Protected evidence: `calendar-native-writer-inventory-20261216.tar.gz`;
SHA-256 `b54320e98d9b9c1ad007fc34e44211f358a8e49c421ad138e4bb820ab669011b`.
Existing restricted collection, five named principals. Contains methods,
fixture probe, results and incident-specific inventory; no real data copies.
The operational decision remains HOLD, not lack of owner consent.

## December 16 - calendar API incident and isolated runtime qualification

**Canonical local FAIL, recovery HOLD.** Supersedes the previous healthy-worker
observation below. The existing signed-in calendar shell loads, but the month
calendar GET returned **500**. Sanitized local Django diagnostic:
`OperationalError: no such column: bookings_bookinginquiry.reviewed_quote`.
Gunicorn logged a worker timeout and replacement at 00:46:51 ET. No operator
restart was initiated in this cycle. The replacement exposed a checkout/schema
mismatch; it does not explain what caused the timeout. Do not rely on local
calendar data, create bookings here, or restart the ordinary launcher as a fix.

| Source | Database | Health / calendar shell / calendar API |
| --- | --- | --- |
| Historical `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d` | disposable 0033 | 200 / 200 / 200 |
| Checkout `e19ed844a9a997e73755dc3f5c3a8acc731ed1f3` | same disposable 0033 | 200 / 200 / 500, exact column error |
| Candidate `ffb00efde7221329350a3297f1c090eb53bc9113` | separate disposable 0034 | 200 / 200 / 200 |

Historical and current commits ran in fresh Django processes on the same
synthetic SQLite inode. Authenticated, non-superuser staff GETs; requests rolled
back, tracked rows identical, FK and integrity checks clean. The first two
tests used the same month/date. Target tests used selected-stay context.
Historical compatibility is **not** authorization to roll back owner work.
Only the existing local pane/log and prior host inventory attest to the actual
incident. No real data were copied into the fixtures or QA evidence.

### Accepted isolated prerequisite, not a deployment

Viber reviewed source `bfe82514e6333b17ffd0a7a99f2f8fa42cd0d708`
and accepted its opt-in standalone runtime scope. Execution is worker-attested.
Original framework refusal remains intact. The new path uses pinned existing
standalone CPython 3.13.16 and unchanged venv packages with the same arm64
cp313 ABI as reference 3.13.3. SQLite 3.53.1 vs 3.50.4 and OpenSSL 3.5.9 vs
3.6.1 differ; this is not a replacement for the serving interpreter.
The unprivileged macOS sandbox denied network and writes outside private scratch
(except /dev/null) and denied reading the real DB family, media and environment.

- **59/59** serial tests (28 native primitives, 20 previous runtime tests, 11
  additions). Source reviewer closed stage provenance, preservation and relative
  reference issues and verified the existing negative readiness DDL assertion.
- First opt-in attempt rejected legitimate dyld move diagnostics. Restricting
  those to previously seen PID/image names let attempt two pass. Attempt three
  after review is authoritative: 21,258 entries, 109 dependency edges, 29 imports,
  419 loaded images / 572 trace records. Nine fresh Django processes, 402 images
  / 555 records each; verified origins and hashes. No loader fallback.
- Exact `df10f09cfde26e081f7cce156f10b4b275bd594b` synthetic 0033 to
  `ffb00ef`: only `bookings.0034_reviewed_quote`, SHA-256
  `8035129ad707e7f7247b8189f815e9fa5a685d553c79d635f9491fbac9943495`.
  Empty remaining plan, checks/drift, collected bundle, SQLite integrity/FKs,
  all seven tracked rows in five tables and a later reviewed quote verified.
- Ordinary synthetic staff: blocks and price overrides each denied 403, then
  created 201 and deleted 200 with explicit permissions. Database assertions
  verified, test transaction rolled back. Read-only Django health/home/login
  passed with DDL rejected and DB hash unchanged. This is SQLite mode=ro,
  not proof of system-wide exclusion.
- Per-stage private evidence records input pins, runtime and module origins.
  Application JS `1e21f7daa0c857fad82c4fddc8845798eaca9cddab6e46d9418893f0c0d60895`;
  CSS `3d01b4087775d4cf61ee26dcd2215c2c0afad3d4a3b34c93a43f2ea69a610359`.
  Previously observed local JS `8989cd68f0cfbc9f7a8434ead0fb9e11590bca1f6fd7a7e2c914f64a25cade8e`
  is not the candidate. No post-activation 1440/834/390 result is claimed.

### Incident-specific integration with LocalBookingBinding

An isolated trial reproduced a backup subprocess defect. Its sanitized
environment omitted `PYTHONDONTWRITEBYTECODE`. The helper's bare Python
imports created **28 paths, including 23 .pyc files**. Inventory verification
correctly rejected the changed snapshot. The same run exposed an unrelated
test-marker lifetime error: a live synthetic marker counted as an owner edit
during teardown. First attempt: five cases, three failures, one error, one
pass. The review authorized a one-entry backup child correction, not changes
to backup content, permissions or transaction semantics. The fixture now
removes precisely its own active marker after checking denial.

The only non-test change from `bfe8251` adds
`PYTHONDONTWRITEBYTECODE=1` to the existing backup subprocess. The pristine
copy comparison found **zero added paths** with it. This is cache suppression,
not filesystem enforcement. The second integration run passed six tests.
Independent source review flagged missing verification immediately before
recovery migration and forced exit, and missing post-recovery row assertions.
Those checks were added and reviewed again. Final fixture source SHA-256
`85fcba4cbd6b25a90edba6518d77d9ee5c827703e71ce0a6cddd00c03a5e2880`;
binding `8a493db08d63eb8081dbf568fcb7f4934336dd5ca64dfad4a31748446c84f030`.

The fixture composes the original transaction, backup verifier, journal,
authenticated evidence and retained lease. Full file/mode/alias inventory
is checked before backup, before either migration, at injected exit and at
normal return. Real Django children use the opt-in runtime. The coordinator,
seed and later synthetic data challenge use the reference environment. These
are **not** real operator exclusion or a complete privileged controller test.
The mode is non-root, same UID, offline. No fixture path grants native rights.

### Final incident integration: 6f361ec1d5bebfdd6d3b4482e4d801cdeee748bf

**6/6 PASS, 123.169s, no skips**. Forward, forced process exit before and
after migration with fresh-process recovery, pristine Python import A/B,
actual non-root authentication rejection and active writer refusal. Original
journal byte digest and lease preserved. Missing fence and changed journal
rejected. Recovery preserved original fields plus the empty quote default;
a later reviewed quote survived and all tracked rows matched. Integrity and
foreign keys clean. Each of the three modeled writer paths refused new work
while fenced. Reopening denied, journal retained, release identity and owner
state unchanged. Outcome: `PRIVATE_READY_SERVING_NOT_VERIFIED`.

The six cases are additional to the 59 focused verifier cases. Earlier trial
counts are not additive. An independent static reviewer closed both integration
findings against the final hash. Native credential rejection is an actual
unprivileged test, **not** evidence of successful privileged execution.

### Native execution handoff: local administrator boundary, not a run command

1. **STOP before credentials.** No supported authenticated administrator
   channel is available to this worker. The fixture cannot grant rights. Do
   not transmit a password, start the normal launcher, reload the current
   checkout, run a bare migrate or switch to the historical source as a shortcut.
   Obtain a supported human-controlled native path and independent review of the
   actual protected binding first. No directory accounts or permissions changed.
2. Under separately verified authority, protect the controller, reviewed tools,
   frozen runtime, binding, key, receipts and stage under the existing root
   `/Library/Application Support/MLADIS/LocalMaintenance/<32-hex-id>`; verify
   root ownership, private modes, non-writable ancestry, dependency and launch
   identities. Preserve source, config, media, staging, owner index, paths and
   modes. Record the real boot and process identities, not fixture constants.
   Pin the original SQLite device/inode, full checkout/plan and journal; reject
   ambiguous sidecars. Do not conflate release marker `cb1b89e`, on-disk
   `e19ed84`, and required staged `ffb00ef`. Exact staging still outstanding.
3. Verify complete distinct transient identity inventory. Independently close
   ingress and admission for web, scheduled payments and manual/external
   writers. Drain processes and open writable descriptors, prevent late writers
   and replacement through writable ancestors; retain the original authenticated
   lease. Qualify protected same-inode storage with the existing binding in
   isolation before any real transition. No live authority adapter is supplied
   by these tests. Deny if any writer, protected path or identity is unknown.
4. Under continuous exclusion obtain a **fresh** verified private SQLite/media
   backup using the existing helper and receipt verifier. Existing archival
   receipt below was rehashed, not a release-window backup. Require exact
   schema/plan, authenticate pending journal, and verify frozen runtime before
   schema change. After interruption retain the fence. On authenticated 0033,
   proceed only with the single approved step; on 0034 with no pending step,
   verify and prepare the target without replay. Never overwrite current data
   with the historical archive. Lost evidence, mismatched boot, unexpected
   media or incompatible schema requires separate reconciliation with admission
   closed, not automatic recovery.
5. Check data preservation, private Django read-only readiness, committed
   JS/CSS, actual worker source, identity, modes and authenticated calendar API
   against the correct schema. No identity advancement, journal disposal or
   reopening on an unverified result. Only a separately verified actual
   controller may finalize and safely admit writers. Verify actual 1440/834/390
   layouts and staff permissions before declaring service restored. Production,
   financial providers and Stripe remain outside this local incident.

**Reproduction (unprivileged disposable sandbox only):** use the existing
network/write-confined environment above with private physical scratch and the
reviewed inputs. From `airbnb_agent/scripts`, run the venv Python 3.13 with
`-B -s test_native_calendar_binding.py SOURCE PACKAGES SCRATCH` (physical
standalone executable, unchanged site-packages and private scratch parent).
No serving path as scratch, no elevated execution. The test verifies exact
upstream hashes, builds disposable working copies and exercises a cooperative
test fence only. Runtime and package inventory SHA-256:
`c146eb25e1d98fb82a6f289fab185aaaf4056e04f2dbfceb79a6568334fd5877`,
`3b01d367111741d1205be158011d7e1b0c81c8d48628fd11b529cb233d9ff083`.
Original standalone binary: `df68fc75042c7153b9214c2bc9f8d14756a08a3ca04ab479ec9410fefbba7dc0`.
Reference: `b466cd87f0ecc035de0bb2d6d0addd867ff69508668f84e95b019d40850a73b8`.

### Independent disposition and evidence

Viber read back `6f361ec1d5bebfdd6d3b4482e4d801cdeee748bf` and
**accepted the bounded local tooling correction only**. Test execution was
worker-attested. No further application work before local recovery. Protected
archive `native-calendar-runtime-20261216.tar.gz` (378550 bytes, SHA-256
`5530809137593fc0c82685cdb05d00909152d59a5802ff78028bddef99218968`) retained in the existing
Drive evidence collection, same five named principals, no broad share.
The first transport hit quota before creating the file; checked absence before
connector upload. Verified file ID, parent, access, checksum, gzip integrity
and downloaded bytes by ID. See the existing Drive binding for the reference.
No live recovery, admin access, new live backup, deployment or provider calls.

## December 16 - native local maintenance primitives; actual activation remains blocked

Active feature: `ops.release.code_only`, enabling existing calendar features
`ops.calendar.navigation`, `ops.calendar.block`, `ops.calendar.price_override`.
Owner authorized local implementation, recovery tests, backup and activation;
production is excluded. No additional generic owner GO is requested.

The exact calendar application `ffb00efde7221329350a3297f1c090eb53bc9113`
and previous profile `76984325dfe1a47b4b25be2f444ae07c41282a0f` are unchanged.
Work reuses the existing tooling worktree on
`codex/local-native-maintenance-20261216`. No new checkout, application model,
SQL migration, account, service framework or deployment tag.

### Implemented and tested scope (partial, not a live native binding)

`native_local_maintenance.py` adds stdlib-only retained-evidence and native
controller primitives. It authenticates the original plan, boot, lease,
credentials and existing transaction-journal bytes. Retained proofs and storage
move identities are immutable. Storage transitions use Darwin's kernel
no-overwrite rename, retain device/inode, sync both parents before completion,
and recover a persisted intent without restoring a historical data copy.
Completed outbound moves cannot replay after return. Return collisions preserve
both objects and fail closed. The transient credential executor requires root,
three distinct unoccupied identifiers, an independent complete identity
inventory, reviewed protected child files/CWD and a single-threaded controller.
It clears supplementary groups, drops GID/UID, and rejects regained root. No
editable project module is imported as root. There is no live CLI/installer.

These are **primitives**, not a complete or independently qualified operational
authority. No PF/admission or serving-host process-control fallback is supplied.
They are not wired into actual `LocalBookingBinding`, and may not be relabeled as
the missing native proof. Existing transaction/backup/forward-recovery behavior
and all serving entrypoints remain unchanged.

**Executed verification:** 26 primitive cases plus 17 frozen-runtime fixture
cases, 43/43 PASS, serial native macOS network/write-denial sandbox, Apple Python
3.9.6. Final run 0.582s; repeated initial 38-case run is not counted as additional
distinct coverage. Both new modules and tests parse as Python 3.9. Actual kernel
rename tests executed, including destination rejection and same-inode return;
credential assignment tests are mocked/unprivileged, not OS privilege proof.
Fresh-process HMAC readback, interrupted intent/rename recovery, preservation of
newer synthetic rows, altered proof/lease/plan/boot/mode/alias rejection pass.

Independent source reviewer found four defects in the first primitive draft:
retained-proof erasure, replay after return, incomplete parent fsync on recovery,
and lexical-only CWD containment. Main corrected all four and added five focused
regressions. Reviewer read back the corrections and independently ran 26/26
primitive cases; no remaining material issue found in that changed scope. This
is source/test review, not Viber acceptance or actual native qualification.
Unchanged accepted application and release suites were not needlessly repeated.

### Installed-runtime verification (negative result retained)

`native_local_runtime.py` prepares and fingerprints a candidate copy only; it
does not supply native authority. Fixture corrections handle confined0777
symlinks, distinguish Mach-O install identities from dependency edges, and copy
external libraries using their requested install-name basename. Escape aliases,
unsafe modes, hard links, source drift, extra files and ambiguous library names
remain rejected. No binaries, installed dependencies or source images changed.

The actual installed Python3.13 preparation **did not qualify**. Of 15 framework
symlinks, the exact global `site-packages` alias escapes the framework. Inspection
of108 Mach-O files also found different bundled psycopg and Homebrew SSL/crypto
libraries with the same basename. Bundled libraries retain `@loader_path`
context; the global `DYLD_LIBRARY_PATH` approach must not silently conflate them.
No alias exclusion, collision suppression or binary rewriting was applied.

One bounded startup-only mirror experiment tested `DYLD_ROOT_PATH` without
global library/framework overrides. Although the copied launcher exited0, its
dyld trace loaded the original Homebrew framework and re-executed the original
Python.app executable. This is **FAIL / not a protected runtime**, not success
from exit status. It ran `-B -s -S -P -V`, with a fresh environment; no app,
settings, environment file, database, provider or serving imports. Copies were
byte-verified then removed. The startup-only probe always returns non-GO and
retains its negative trace; no full frozen import/DYLD PASS is claimed.

Final cumulative focused verification: **26 primitive +20 runtime fixture
tests =46/46 PASS**, no skips, serial native network/write sandbox, Apple
Python3.9.6,0.417s. Three additional trace-evidence tests reject missing traces,
an unconfined original dependency and executable-only evidence. The earlier
43-case result above remains historical; it is not additional unique coverage.
Actual native authority/private Django readiness remain **NOT EXECUTED**.

### Viber independent partial disposition and narrow correction

Viber actually read exact `13a16c38cdb7a2b6402f2fd672cbd326c22627cb` in the
existing successor. Evidence/relocation received bounded **source ACCEPT**;
credential inventory validation was returned for one concrete correction:
numeric strings could evade integer collision checks. Main now requires every
UID/GID namespace to be a JSON list of real integers in the native identifier
range; bools, strings, floats, negative/out-of-range values and malformed
containers reject. Two focused regressions cover all six namespace types and
malformed inventories. No identifier normalization or silent loss of coverage.
Final-source sandbox run: **28 primitive +20 runtime fixture cases =48/48
PASS**, no skips,0.372s. Earlier43/46 runs are not extra distinct tests.
This disposition did not grant native execution, qualification or activation.
Viber's review was source-only; its test counts were worker-attested, not rerun
by Viber. No Viber-owned Git/continuity write occurred.

### Actual execution boundary and preservation

CUA refused access to macOS Terminal with a safety restriction before opening a
window. Existing `sudo -n -l` still requires a password. No alternate privileged
access or app-restriction bypass was attempted. Viber explicitly acknowledged
**native execution HOLD** in the actual successor conversation: tool capability,
not missing owner authorization. Unprivileged DEV/TEST remains authorized;
administrator authentication, privileged qualification and activation are not
claimed. Viber-owned continuity files were not changed.

Canonical HEAD remains `e19ed844a9a997e73755dc3f5c3a8acc731ed1f3`; unchanged
master7733/worker61586 own the existing loopback8000 socket. Owner edit/index
fingerprint remains
`e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580`.
No source staging, SQLite connection/migration, configuration/permission change,
worker reload or serving identity advancement was performed by this job.
The existing 270742-byte private archival backup was rehashed to
`1006b879bf3053a59502473982e8c8f06f1006fe4f8ff01e7fa490dbea84bb4f`,
directory0700/archive0600. It is retained, not substituted for a fresh fenced
maintenance backup. No raw database, environment, owner patch or credential is
admitted to shared QA or Git.

Actual full calendar activation and post-activation 1440/834/390 checks remain
**BLOCKED**, not PASS. Canonical CSS repair stays active; accepted functional
backend/JS is not activated. Production, providers and Stripe untouched.

### Remaining execution requirements

Provide a supported human-controlled native administrator authentication route;
do not ask for another generic owner GO or route around the blocked app. Complete
the bounded protected runtime binding, then native admission/storage/credential
qualification, the existing LocalBookingBinding connection and actual serving
finalization under the accepted design. Only after revision-matched independent
acceptance: fresh fenced backup, exact0034 migration/fix-forward recovery,
canonical-local activation, actual browser verification and guarded reopening.
No test fixture or private readiness token substitutes for these host results.

The kernel rename contract is documented by
[Apple's exclusive-renaming capability](https://developer.apple.com/documentation/foundation/urlresourcekey/volumesupportsexclusiverenamingkey)
and the installed Darwin SDK `sys/stdio.h`; unsupported filesystems or flags
remain errors rather than falling back to an overwriting rename.

## December 16 - recovered supervisor and implementation gate

Tooling base: `76984325dfe1a47b4b25be2f444ae07c41282a0f`. Application
`ffb00ef` remains frozen. Main readback verified canonical
`e19ed844a9a997e73755dc3f5c3a8acc731ed1f3` / schema
`0033` and the existing owner fingerprint unchanged.

Main created a same-project Viber successor after predecessor
`6b1a8ed8-fc84-83e9-bae4-d22ca8ad5cc1` filled:
https://chatgpt.com/g/g-p-681680c305b48191bcad8d160a6cf13c-mladis/c/6b22172c-8cdc-83ea-9d7c-51e42e73b00d
Actual Viber recovery receipt: private Git main
`4da3a0b9536941be1f8422d0dea679d2f00b3112`, master
`5be8155fd2e3119fdd250bf62d65ae983defdd30`, handoff
`7759341270`. Main acknowledged receipt in the actual chat.

**Status: PARTIAL / native execution HOLD.** Viber accepted the bounded native
design and later the process-only transient credential choice (no directory
accounts). The complete disposition was read and acknowledged in the actual
successor. It requires protected administrator authority, exact existing release
seams, independent ingress closure, complete writer/descriptor drain, same-inode
data relocation, fixed unprivileged Django0034, private write-denied readiness,
retained recovery and actual-source/worker verification before reopening.
Root is trusted; the credential lease is not a kernel-global UID reservation.
The earliest gate is actual binding implementation/qualification, not another
calendar application DEV cycle. Partial primitives/results are recorded above.

Viber attempted an empty continuity-index replacement; main denied it before
mutation and corrected attribution. The index was not updated: recovery
conversation verified, private index remains stale. Main did not edit
Viber-owned files. Low-cost passive relay `gpt6luna/low` could not access
IAB browser 2/tab 12 (only browser 1 was available); relay was not delivered
or claimed and agent closed. Main owns the actual CUA route.

Allocation: main bounded R3 native design; R1/Luna source updater (this entry);
R0 deterministic tests planned; independent review reserved. Actual main model
and effort are not selectable or claimed. GUI Viber review GPT-6 High was
confirmed. No model-dollar-cost estimates. No serving mutation, production,
provider or Stripe activity. Main owns task temporary/retention cleanup.

## December 15 - exact calendar profile compatibility; native authority absent

Owner authorized resolving the local migration/recovery blocker, backing up and
activating the calendar locally, preserving owner work, and updating existing
Git/Drive/Viber records. This records permission already granted, not a request
for another generic release GO. Production and Stripe remain prohibited.

Existing tooling base: `a90c0a36608dcf923daf648f9f2e7bef837386b0`.
Existing branch/worktree reused for `codex/calendar-local-activation-20261215`;
no new checkout, framework, schema or application feature.
Calendar application is unchanged at `ffb00efde7221329350a3297f1c090eb53bc9113`.

The existing `LocalBookingArtifacts` now permits exactly two staged source
revisions: original `32673b0` and exact calendar `ffb00ef`. Its default remains
the original source. Plan/source/target hashes must agree, retained recovery
loads the same pinned artifact, and private readiness reports the plan's exact
target rather than the old constant. No generic commit input, native-control
fallback, source write, normal-worker admission, identity publication or journal
finalization was added. Both profiles still require an externally qualified
native authority. The calendar must already be staged under that authority
before using the binding; this extension is not an unsafe staging shortcut.

### Changed-profile verification

The existing native macOS network/write-sandbox wrapper ran 23 cases in
178.598s, all PASS, no skips. Final-source focused execution then ran the exact
calendar forward case, actual-controller-exit calendar recovery, and unpinned
source rejection under the same OS restrictions:3/3 PASS in33.492s. These are
24 distinct cases, not26 distinct cases (two were repeated). The added recovery
case authenticates the retained calendar plan in a new process, exits after
migration, adds newer synthetic records, then recovers without restoring data.
The old21 cases remain intact. No accepted calendar/application suite repeated.

An independent read-only source reviewer found no material issue in the
two-file implementation diff; its calendar-specific crash-coverage caveat was
then addressed by the explicit executed recovery test. It did not execute tests
or inspect the host, and this is not Viber acceptance. Whitespace checks passed.
These tests qualify the changed profile and fixture recovery, not real native
host exclusion or actual website activation.

### Actual preflight and backup

Read-only checks confirmed canonical HEAD `e19ed844a9a997e73755dc3f5c3a8acc731ed1f3`,
serving marker `release/2026.12.12-3` / `cb1b89e`, Gunicorn master7733/worker61586,
and no pending transaction journal. The existing lock was left alone. The known
owner fingerprint remains
`e42a7c2865f51dc1201a030671638882d252d45b9e18555190098cbd57b18580`.
Actual owner edits, staged deletions, untracked sources and permissions remain.

The authorized existing Backup API helper created private archival backup
`mladis-runtime-20261216T042308Z.tar.gz`, 270742 bytes, SHA-256
`1006b879bf3053a59502473982e8c8f06f1006fe4f8ff01e7fa490dbea84bb4f`.
An extracted disposable copy passed `integrity_check=ok`, latest bookings
migration0033 and absent reviewed_quote column. Canonical media is absent,
represented by an empty archived media directory. Private configuration and
identity copies compared byte-equal; complete owner/staged patches and known
untracked sources were retained with the archive, directory0700/files0600.
No raw DB/configuration/patches were uploaded to shared QA. This is an online
archival backup, not a qualifying continuously fenced maintenance backup.

### Concrete host capability gap - do not substitute a test fence

Source recovery of existing native tooling `5ae9c83e4185fcb2a62ac7bdf90c2c25587c9675`
and `9c0acad4c28c7fe1870c6396e2cf9d3892c3105e` confirms that
`NativeMaintenanceAuthority` is abstract and explicitly supplies no live
implementation. Its only concrete authority is the same-UID disposable HFS+
qualification fixture, which documents that the owner can modify raw backing
storage and cannot establish authority separation. It cannot be installed or
relabeled as a real host fence. The current operator owns the SQLite file and
replacement ancestry. Stopping web workers or a cooperative lock does not
change those rights or establish exclusion of late manual writers.

`sudo -n -l` returned `sudo: a password is required`; no elevation, credential
collection, ACL/storage/service/account change or installation was attempted.
The missing executable capability is a genuine administrator-controlled native
authority bound to protected storage/runtime ancestry, writer admission and the
same retained plan/journal, with a read-only readiness identity. Supplying that
binding requires native administrator participation and a reviewed exact
storage/permission/service plan; neither exists in the current tooling. A new
generic owner confirmation would not supply it.

**Activation NOT PERFORMED.** No migrate, source staging, worker reload, normal
writer restart, serving-identity update or release tag. Actual calendar backend
and JS remain unchanged; previously verified CSS-only correction remains active.
Desktop/tablet/mobile functional activation checks are consequently BLOCKED,
not repackaged from the existing isolated PASS. Reuse accepted application QA;
do not repeat application development or start another generalized prototype.

Earliest next technical decision for Viber: supply/qualify the actual native
authority and its exact administrator-executed host binding, or explicitly revise
that documented maintenance requirement with its risk analysis. The worker must
not silently weaken it. Once the binding is available, reuse this exact profile,
fresh fenced backup, migration/recovery, actual worker/bundle finalization and
the existing runtime-only launcher, local first. Production is not in scope.

## December 15 - exact 32673b0 local staged-source migration binding

Owner scope: implement and rehearse the local migration/recovery binding, preserve
canonical owner edits, update existing Git/Drive records and Viber. No canonical
activation, production deployment, provider or Stripe activity in this task.
Tooling starts at `42be1b140b2dff8ea6fbc08b2d45877712fd22f4` on the existing clean
`review/migration-capable-release` worktree. No new worktree or framework.
Application remains `32673b077a4477a1fc88e60935cdd3237831a718` unchanged.

The new `local_booking_migration.py` composes the existing `MigrationTransaction`,
`OperationalAdapter`, immutable Git artifact reader, private backup verifier and
SQLite migration-state checker. Ordinary release behavior/entrypoints are
unchanged. The existing sandbox wrapper gains only the `local-booking` rehearsal
selection, which accepts no runtime destination arguments.

### Binding and recovery contract

- Model the retained serving identity (`release/2026.12.12-3` / `cb1b89e`) and the
  already-staged exact `32673b0` source separately. Never relabel the former as
  proof that the target was activated. Pin application path, original database
  inode, interpreter invocation/resolved identity, source hashes and modes,
  protected configuration/media and HEAD/index/owner work fingerprints.
- No application-source writes, Git index/ref/HEAD updates, permissions widening,
  account provisioning, dependency installs or data restoration. Preserve known
  owner test-helper differences; reject other overlapping application edits.
  Accepted target configuration and JS/CSS hashes are exact artifact inputs,
  not a broadened settings/static allowlist.
- Require an explicitly qualified native writer-control dependency tied to the
  same journal and exact manifest. Absence is rejected before source/schema or
  activation changes. Keep admission closed across failures and process exits.
  The disposable cooperative fence is test-only and cannot establish real
  macOS writer exclusion. This module does not install or invent that control.
- Under the retained fence, verify that only `0034_reviewed_quote` is pending;
  create a fresh private backup through the existing helper and strict archive
  verifier. Backup provenance records actual checkout/source HEAD independently
  of the older serving marker. Suppress macOS archive sideband metadata using
  `COPYFILE_DISABLE=1`, and keep helper scratch inside private transaction state.
- Apply only the exact forward migration, run Django checks/drift and collectstatic,
  verify paired committed assets, then execute private Django health/home/login
  with a read-only SQLite URI and denied external networking. An attempted
  readiness write must fail. This is real Django execution, not a mock UI or
  evidence that the normal web writer restarted.
- On failure, retain the original journal, plan, backup receipt and writer lease.
  Explicit fresh-process recovery checks all of them and converges to the same
  accepted target: apply the single forward migration if still on 0033, or keep
  0034 and its newer records if already committed. Never restore an old database
  or silently overwrite unexpected media/configuration changes.
  Recovery revalidates the original journal-pinned receipt/archive for integrity
  even after its initial one-hour freshness window; it does not substitute a
  newer receipt or relax initial backup freshness. Future capture times remain
  invalid. Backup destination ownership, privacy and non-alias checks occur
  before the helper writes, with the verified directory descriptor retained.
  Each capture uses an exclusively created `capture-<32hex>` private child
  directory, preventing second-resolution archive names from overwriting an
  earlier capture. The shared verifier admits only that exact one-level pattern
  and validates both protected directories. The backup helper starts with its
  retained directory descriptor as cwd; this requires the single-threaded CLI
  coordinator and avoids unsupported macOS `/dev/fd/N/child` traversal.
- **No compatible rollback artifact is approved.** Explicit rollback is rejected
  without mutation. Do not substitute historical `fd7c`: it loses later auth/UI
  fixes. Code predating the JSON field can also fail inserts against 0034's
  non-null column. Fix-forward recovery is tested separately from rollback, and
  this scope must not be reported as successful old-code rollback.
- Private checks write only `local-ready.json` with
  `PRIVATE_READY_SERVING_NOT_VERIFIED`. The original serving marker is unchanged,
  and the original journal and writer fence remain pending. Identity drift is
  checked at every protected boundary and immediately before readiness recording.
  Normal activation must verify its real serving process/bundle before a later
  qualified controller may publish serving identity and finalize the journal.
  No automatic reopening, release tag or serving-host change occurs here.

### Reproduce the exact-target qualification

```bash
MLADIS_REHEARSAL_PYTHON=/path/to/existing/venv/bin/python \
  bash airbnb_agent/scripts/rehearse_code_only_release.sh local-booking
```

The existing macOS sandbox denies all network and all writes outside disposable
scratch for the whole test process and descendants. Fixtures use actual Git
indexes, staged/unstaged/untracked synthetic owner files, 0600 source modes,
SQLite/Django migrations, strict backups, collected assets, read-only readiness,
actual controller exits and fresh-process recovery. They are not the actual
canonical-local environment or OS isolation of its existing writers.

Initial unsandboxed smoke reached 14/14 PASS. The first native sandbox run failed
before migration because the sanitized backup subprocess defaulted to scratch
outside its writable boundary; `TMPDIR` was pinned to private transaction state,
with no sandbox weakening. The subsequent 14-test native run passed. Initial
macOS tar sideband rejection was also retained and corrected at invocation,
not by relaxing the strict verifier. Final reviewed results and exact revision
are recorded in the revision-matched handoff; no application tests or UI work
were repeated unnecessarily.

Independent worker review additionally caught premature serving-identity
publication, backup-directory validation after writing, retained-backup age
handling and mid-completion identity drift. All were corrected before acceptance
and receive targeted regression coverage. An initial 16-test native run passed
before those review corrections; it is retained as intermediate evidence, not
the final acceptance result. Private Django read-only readiness is distinct from
global native writer exclusion and from a running normal website.

Independent source review found no further concrete defect after these
corrections; it is not Viber acceptance or native writer qualification. Existing
exact-target binding qualification passed **21/21 in 95.861 seconds**, with no
skips, under the native macOS network/write sandbox. The added backup capture
path cases cover valid, malformed, nested, permissive and symlinked children.
Existing
release regressions passed 24/24 enabled cases; the default opt-in Django case
was then run explicitly and passed (25 unique cases total). Existing migration
rehearsal passed 21/21 under the native network/write sandbox. Initial macOS
descriptor traversal failures are retained alongside the successful corrected
19- and 20-test runs. Full application tests were not repeated on unchanged
`32673b0`.

**Remaining actual-local prerequisite:** qualify and bind the existing native
writer control to this exact manifest/journal, then obtain independently
reviewed real serving activation/finalization. The current binding cannot
reopen writers or claim that the normal Gunicorn process serves the target.
The historical fallback is deliberately rejected, not reported as a successful
rollback. Canonical owner-work fingerprint and master/worker identity remained
unchanged; both existing local health URLs returned `ok` after rehearsal.

Release tooling only. Parent release: `release/2026.12.09-11` at
`d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`. Separately reviewed application
payload: `085961d4d7241b1ee7fb3eb083a8c7bba9a54484`. Neither ref is advanced
by the rehearsal. Production and canonical local promotion are on hold.

## Reproduce

Use an isolated MLADIS checkout that can read both Git objects and an existing
Python environment with the app requirements and packaging installed. No setup
or dependency installation is performed. The rehearsal requires the macOS
network and write sandbox. Set `MLADIS_REHEARSAL_PYTHON` to the existing
interpreter path if it is not already on PATH.

```bash
MLADIS_RELEASE_MODE=code-only-rehearsal bash deploy_mladis_vm.command
MLADIS_RELEASE_MODE=code-only-rehearsal bash run_mladis_live.command
```

Each entrypoint exits through the same rehearsal before entering its normal
path. Unknown modes are rejected. The explicit
rehearsal selects a mock VM or mock local runtime, not a destination supplied
by the caller. The launcher clears inherited runtime variables and uses a
temporary home. The OS sandbox denies network access and writes outside
scratch; both restrictions are probed before reading release artifacts.

## Rehearsal evidence

For each entrypoint, the harness archives the pinned Git objects, verifies
their exact 13-path app delta, and checks installed dependency compatibility
without installation. It rehearses code replacement against disposable
SQLite, media, configuration, static assets, and owner files. Django checks
and migration drift run on staged code with a read-only SQLite connection.
The synthetic schema exercises the table relevant to the agent change; it
is not a production schema audit.

| Scenario | Expected and checked |
| --- | --- |
| Forward change | All tracked app files and modes match the target; Django health returns 200; identity advances only after health. |
| Explicit rollback | Release 11 files and identity restored; newly added paths removed. |
| Failed health after activation | Source bytes and modes restored; target additions removed; release 11 restarted in the mock and health passes. |
| 11 preflight rejections | Changed requirements, migrations, config, static bundle, or timer; wrong identity; dirty source; owner path collision; pending migration; physical schema drift; wrong database target. No mock restart on rejection. |
| Protected fixtures | SQLite bytes and sentinel row, media, dotenv, existing venv marker, backup marker, owner file, and frontend JS/CSS bytes unchanged on successful promotion and rollback. |

Both entrypoints print a sanitized JSON result. Feature evidence key:
`ops.release.code_only-2026-12-10-isolated-rehearsal`. No runtime data or
private evidence is needed to reproduce the result.

## Code-only integration

Both entrypoints dispatch `MLADIS_RELEASE_MODE=code-only` with exactly one
action: `forward`, `rollback`, or `recover`. Standard mode is unchanged.
This is an interface for later approved use, not a release authorization.

- Require a clean tooling checkout, its exact independently reviewed HEAD
  (`MLADIS_CODE_ONLY_TOOLING_SHA`), an exact approved release commit
  (`MLADIS_CODE_ONLY_RELEASE_SHA`), and explicit authorization
  (`MLADIS_CODE_ONLY_AUTHORIZED=1`). Review and execution must be separate.
- Supply `MLADIS_RELEASE_TAG` and `MLADIS_ROLLBACK_TAG`. The committed release
  manifest must state the release tag, deployment commit, exact rollback tag,
  ``Release mode: `code-only```, and
  ``Reviewed app commit: `<full SHA>```. Local and origin tag objects and peeled
  SHAs must match. The review and release app bytes must match. The tooling
  revision is not part of the application payload.
- This pilot only adds or replaces reviewed Python modules in the Booking
  object. It rejects changed dependencies, migrations, static assets,
  settings, service units, launchers, and scheduler configuration. It checks
  installed dependency compatibility, SQLite migration history and the
  affected table, Django model drift, starting runtime source bytes, and the
  served public asset hashes. The legacy collected CSS image hash rewrite is
  normalized as in the public critical smoke.
- VM uses the existing project and instance lookup, pinned SSH host
  verification and an existing key, then the existing direct Gunicorn
  systemd unit. Required operator inputs are `MLADIS_CODE_ONLY_SSH_USER`,
  `MLADIS_CODE_ONLY_SSH_KEY`, `MLADIS_CODE_ONLY_KNOWN_HOSTS`, and
  `MLADIS_CODE_ONLY_VM_HEALTH` (the verified loopback health URL). It does
  not use gcloud SSH/SCP key provisioning. Unexpected systemd hooks or
  environment configuration are rejected.
- Local requires `MLADIS_CODE_ONLY_LOCAL_APP`,
  `MLADIS_CODE_ONLY_LOCAL_MASTER_PID` and `MLADIS_CODE_ONLY_LOCAL_HEALTH`.
  Reloads only a verified existing non-preloaded launcher-owned Gunicorn
  master and checks worker replacement. It does not restart the tunnel, use
  an alternate port, or move the owner's branch refs. Initial
  identity comes from the verified baseline Git HEAD if no runtime identity
  exists. Forward pins a detached HEAD to the exact target and updates only
  the reviewed source paths in the index. Rollback reattaches the original
  branch only if it still points to the exact baseline, otherwise fails
  closed. Existing unrelated staged, unstaged and untracked files survive.
  Other release-document changes are not merged into the owner's copies.
- Both runtimes require `MLADIS_CODE_ONLY_BACKUP_RECEIPT` at an existing,
  operator-owned private path under `airbnb_agent/runtime_backups/` for
  forward and explicit rollback. Provide `archive` (the existing
  `mladis-runtime-*.tar.gz` filename), `sha256`, `bytes`, `starting_sha`
  and `starting_tag`. Verify archive provenance when recording the receipt;
  an unversioned VM archive's manifest can report `git_commit=unknown`.
  The gate checks receipt identity, archive hash and length, capture within
  the preceding hour, runtime paths, media entry and read-only SQLite
  integrity on a temporary copy. It neither creates a new runtime backup
  nor restores runtime data. Recovery uses the backup evidence recorded
  at the transaction start rather than requiring a fresh receipt.

## Recovery

Only one code-only transaction may own a runtime at a time. A private
journal records the original release identity, Git state, backup evidence
and exact plan hash before
the first code replacement. Individual files and identity use atomic
replacement and directory sync. A failed activation restores the previous
source and Git state, and verifies the restarted service and exact served
JS/CSS before restoring the original identity and removing the journal.
If the process is interrupted, do not re-run forward: use `recover` through
the same entrypoint with the same plan, target, and rollback refs. Recovery
refuses files not matching either reviewed state, does not restore the
database, and can be retried if service recovery fails. Do not run standard
deploy or edit tracked runtime code concurrently. Runtime journaling does
not make the in-place multi-file switch atomic to concurrent readers.

The integration tests use disposable SQLite, media, config, backups and
owner files. A real child process is killed after replacing one file and
again after writing the target identity. A fresh process restores release 11
fixtures in both cases. Command-level adapters and systemd/Gunicorn are
mocked. The Git test uses a disposable repository and local remote. No real
release tags, manifests, deployment, or provisioning are performed.
The exact-payload test runs the new transaction with the 13 reviewed changes
in `085961d4`, real Django and read-only schema checks, and synthetic service
activation. Set `MLADIS_TEST_EXACT_PAYLOAD=1` and use the existing app
virtualenv's Python to enable this test; it is skipped by plain Python.

Protected Drive binding uses the matching `ops.release.code_only` feature ID
under the established restricted MLadIS QA parent. The private receipt retains
the provider identifiers and archive digest. Git records the sanitized
release contract and evidence state, not the protected folder link.

| Verified integration evidence | Value |
| --- | --- |
| Implementation revision | `a3f1cb2ec30d170139f9c9559a04123ab395d9ad` |
| Evidence key | `ops.release.code_only-2026-12-10-integration` |
| Archive SHA-256 / bytes | `ecf6de600d90404bcb63bf37c287911a4726fd2fdd34acf65e1ec68392436b49` / 1138 |
| Receipt key | `ops.release.code_only-2026-12-10-integration-receipt.json` |
| Readback | Archive and receipt hashes, sizes and parent matched; named-user-only access verified |
| State | Historical local integration result; superseded for runtime readiness by the tests below |

## Release safety follow-up

Viber requested three bounded corrections after reviewing the initial
integration: local Git parity, restored-bundle verification, and a runtime
backup gate. Tests use a disposable Git checkout with unrelated staged,
unstaged and untracked changes; verify exact forward/rollback HEAD and
index state; refuse a mismatched restored bundle and retain the journal;
and reject absent, stale, broken or wrong-release backup evidence. Real
service adapters are not invoked. Release and live-provider checks remain
on HOLD pending independent review.

| Safety follow-up evidence | Value |
| --- | --- |
| Implementation revision | `cea5061894ef1be9480e86bf2f9acea743c8a577` |
| Isolated release suite | 21 passed, no skips; exact application payload and mocked service adapters |
| Protected evidence key | `ops.release.code_only-2026-12-10-safety-followup.json` |
| SHA-256 / bytes | `53801ba1ab517dcb7c80713e6f018fc84be08abba784a42c7508385e400fad48` / 731 |
| Readback | Matching hash, size, feature folder and named-user-only access |

## Actual Runtime Readback

Viber authorized read-only inspection of the exact safety follow-up. On
2026-12-10 both environments identified release 11
(`d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`). Local Git HEAD, the
launcher-owned Gunicorn master and worker, app directory, and loopback
health matched. The pinned existing VM SSH session confirmed the active
direct Gunicorn unit, app directory, expected dotenv path, no lifecycle
hooks, and healthy loopback response. A sudo permission list check passed;
no restart was requested.

The public read-only smoke matched the release 11 JS/CSS hashes, rule
coverage and anonymous authorization behavior on production, local loopback,
and the named tunnel. Four on-disk source/dependency file hashes matched
across local and the VM; SQLite migration history (71 entries) and the
agent table schema (13 columns) also matched. This does not attest imported
Python modules inside serving workers. The authenticated booking agent was
not tested. Read-only evidence does not authorize deployment.

The actual VM unit sets only `PYTHONUNBUFFERED=1` inline, which the current
candidate rejects. Its GCloud instance lookup also requires reauthentication;
pinned SSH with the existing host key succeeded without credential changes.
A VM backup archive exists, but no qualifying receipt was found in the
configured runtime backup directories. No backups or receipts were created
on either host. These remain release preflight blockers.
VM backup directory mode is not owner-only; four existing backup archives
are individually private by file mode. The local backup directory was
absent. Readback saw approximately 4.5 GB free on the VM app filesystem and
1.1 GB on the local app filesystem; no backup capacity guarantee is inferred.

Protected evidence key: `ops.release.code_only-2026-12-10-runtime-readback.json`.
Verified SHA-256 `9df951db7faa317af7fc0aad67e8c2c34d1eaeba0a4d269bfe469e46efe13dd3`,
1313 bytes and named-user-only access in the matching feature folder.

## Runtime Compatibility Follow-up

This fixture-only correction allows precisely `PYTHONUNBUFFERED=1` (or no
inline assignments). Unexpected inline variables, lifecycle hooks, and
environment-file overrides still fail closed. No unit edits were made.

The default VM lookup remains `gcloud` and does not fall back. For an
independently verified existing endpoint, explicitly choose
`MLADIS_CODE_ONLY_VM_DESTINATION=pinned-ssh`, provide
`MLADIS_CODE_ONLY_VM_IPV4` and `MLADIS_CODE_ONLY_VM_HOST_FINGERPRINT` from
the reviewed connection evidence, and use the existing SSH key and trusted
host file. The controller requires one matching direct key and pins it in
a private temporary trust file for the connection. Strict host checking
and the existing exact runtime identity checks still apply. This mode
does not recover gcloud API credentials.

The backup gate remains in place. The rehearsal runs the existing
`backup_runtime_state.sh` with umask 077 against disposable SQLite and
media after recording the verified starting identity. It inspects the
archive, emits a private receipt with the starting tag/SHA, and reads it
back through the same promotion gate. The recipe suppresses macOS metadata
sidecars when archiving. Actual backups and receipts in either running
environment remain separately gated; no deployment was performed.

Compatibility revision: `ebf976cb197be0e01b402f7023a82198afbbe43d`. All 23 isolated tests
passed with no skips, including the exact app payload, pinned transport
command fixture, and disposable backup/receipt verification.
Protected evidence key: `ops.release.code_only-2026-12-10-runtime-compatibility.json`.
Provider readback matched `5fcea3bd15b1cb642ca538091fff1108b4bbeec35ddd11a5552482dff76a32dc` (993 bytes),
the feature folder and named-user-only access.

## Operational Baseline

Read-only capacity and isolated full-site regression evidence:
`ops.release.code_only-2026-12-10-operational-baseline.json`. The protected
artifact was read back at 959 bytes, SHA-256
`dc33598feeab6d9ecf8aafa833b2b9231c5a6f76fdcad5ea2e0b9ba456512cc3`, with
named-user-only access. See the [verification plan](full-site-functional-verification-plan.md)
for test counts and outstanding gates. Capacity is a point-in-time reading,
not authorization or proof that a backup succeeded.

```bash
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' \
  python3 -B airbnb_agent/scripts/test_code_only_release.py
```

## Limits and release gate

No VM, tunnel, running process, scheduler, credential, provider, or production
data is accessed or changed by the rehearsal. No service process starts:
restarts are mocked, and health uses Django's test client rather than a live
HTTP endpoint. The entrypoint adapters have not been executed on the canonical
Mac or VM. Their actual unit, SSH access, worker reload behavior, static
support, and ability to produce matching runtime identities must be verified
before release. This does not prove recovery from arbitrary filesystem or
hardware failure. No release tags or manifests were created. Deployment and
live provider testing remain on HOLD.
