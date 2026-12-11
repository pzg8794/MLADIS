# Bounded Migration Rehearsal

Feature: `ops.release.migration_capable`. Parent evidence:
[`ops.release.data_preserving_recovery`](https://github.com/pzg8794/MLADIS/blob/804ea6d07d2feca87254e3e722964fe0c3b89211/docs/qa/ops.release.data_preserving_recovery.md).

Owner approved the full cumulative application tree `0546fb05a024019cbedfdd32255d747548bac6c5`.
The fixture starts from Release 11 `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942` and uses
`fd7c33552baf0c42c44aec2e5e0270cf1c66afbd` as the compatible fallback.
The fallback only removes the final receipt availability explanation. It
does not recover arbitrary quote defects; use a separately reviewed fix-forward.
Tooling and these application trees are separate revisions.

## Local entrypoint

```bash
MLADIS_RELEASE_MODE=migration-rehearsal MLADIS_REHEARSAL_PYTHON=/path/to/existing/venv/bin/python \
  bash deploy_mladis_vm.command
```

No runtime arguments are accepted. The existing sandbox launcher clears
inherited configuration, denies network access and restricts writes to a
temporary directory. The runner verifies that sandbox. The command reads
pinned Git objects; it neither creates release tags nor executes a live
adapter. Existing standard and code-only dispatch is unchanged.

The transaction reuses the private release lock, atomic file replacement,
artifact reader, and backup receipt verifier. It verifies runtime source
and migration history, checks installed requirements without installing,
and pins the original SQLite inode and recovery plan in its journal.
The only accepted forward change is booking migration 0034; explicit
rollback keeps 0034 and uses the compatible fallback. Recovery reads the
actual migration entry and quote column: pre-commit returns to the base;
post-commit keeps the database and selects the fallback. It never restores
the backup or reverses the migration. Identity advances after local
Django checks, static collection, and fixture health checks succeed.

The writer gate covers the full operation and is inherited by the Django
child. A SQLite writer probe rejects active out-of-band writers. This
proves quiescence only for the disposable fixture; a production adapter
must separately verify all writers are drained, including scheduled jobs.
Networks, service activation, scheduler, social app sync, and credential
provisioning are excluded. No package installs or serving changes.

The prior exact-tree regression counts (434 candidate, 431 fallback) are
recorded in the parent QA. This rehearsal exercises release tooling rather
than changing or retesting unrelated application functionality.

## Verified Evidence

- Exact tooling: `66caa76b1e5135423e4855d73005d95db4b84e8e`.
- 14 migration-entrypoint tests passed in the network/write sandbox and
  23 existing code-only tests passed in a network-denied sandbox. The
  latter used a dedicated scratch directory plus the existing
  `COPYFILE_DISABLE=1` backup fixture setting; macOS Bash's heredoc
  temporary file creation blocked its first full write-sandbox run.
- The new tests exercised 0033 forward migration, actual quote and
  financial-record preservation, interrupt/retry, backup and source
  drift, stale plan and SQLite identity, writer quiescence, static and
  health failure, and Django /healthz, home, quote and containment
  checks. The rehearsal CLI rejects runtime arguments.
- [Protected evidence](https://drive.google.com/file/d/1bCZPaqIWu8JG8buQLpDdtCPc7zOGH4Hd/view)
  in the existing recovery folder: `1727` bytes,
  SHA-256 `2edf1cb3bdcb647875b2da546398071a2c2d3ef1d4dee02228cfc8f9ce2e4774`. Named-user ACL,
  parent, checksum and size verified on 2026-12-10.

**Hold:** Technical review by Viber and verification of a real runtime
adapter are separate. The rehearsal does not drain live writers,
access the VM, verify real target privileges or backups, or authorize a
deployment. No live migration mode was wired.

## Operational Adapter Contract (Isolated)

The release engine can also consume reviewed manifest input. The
contract loads the manifest from an exact Git revision and checks the
three release tags using the existing local/remote tag resolver. It
binds the application plan and journal to the manifest checksum. Only
the pinned forward migration is allowed. The named fallback is selected
after the migration only via explicit recovery or rollback for an
approved incident scope. Unknown, quote, and checkout failures keep
the journal and the upgraded database; they require fix-forward rather
than an automatic receipt-only rollback.

The manifest requires source-backed writer categories and can cover
additional writers found in actual runtime inventory. At minimum:

| Writer class | Existing evidence | Required drain and admission evidence |
| --- | --- | --- |
| Web | Existing MLADIS Gunicorn service; staff, guest and provider callback writes enter the app | Verified worker drain and no writer admission throughout migration and activation verification |
| Scheduled payments | `mladis-payment-lifecycle.timer` can run `mladis-payment-lifecycle.service` / `process_payment_lifecycle` | Prove existing runs ended and new runs cannot start; no timer modification, installation or enablement by this tooling |
| Manual and external | Management, maintenance, sync, or direct SQLite writers; actual processes and launchers not inventoried here | Explicit runtime inventory and proof none can begin writes during the operation; missing or unknown evidence blocks |

The adapter rejects a missing, active, unrecognized, or unfenced writer.
It requires the original retained fence on recovery, not just an
instantaneous SQLite probe. It rechecks the fence at migration,
activation, and before committing identity. A recorded successful health
check does not itself reopen admission. The reviewed changes only
implement the adapter contract and exercise it with mock writer control
and disposable Django state. No code can contact or change a live unit,
scheduler, credential configuration, or production runtime through the
new path.

Tooling `a2f3d1cdd38b8edc63e483c356e9a077c065ee33` passed all 19 isolated migration-entrypoint
tests, including five added contract tests. The initial missing-writer
mock exhausted its observation list during recovery; the corrected
fixture continues reporting missing evidence and rejects cleanly.
[Protected contract QA](https://drive.google.com/file/d/1kGYVj46kndJajZ5rDFjAyy_F25BZh4z6/view):
`1367` bytes, SHA-256 `4f2500a6a5c9598e692a739f5c01245378ef293a8c20dff735b695701648a079`;
checksum, size, parent and named-user permissions read back. The
original rehearsal evidence remains unchanged.

## Read-Only Runtime Readback (2026-12-10)

Viber independently accepted tooling `a2f3d1c` at the isolated scope
(G7a/G7b); the actual runtime adapter and writer drain (G7c) remained open.
The owner then authorized a read-only operational check. Probe revision
`bf70dc680ddc680128aa75f270f2a7a3564fd53f` passed four tests and ran locally and on the VM
via the existing host-pinned SSH session with source sent on stdin, not
installed. The probe never establishes a fence or invokes an activation.
Google Cloud CLI reauthentication is still needed for the management
API, but no credential, host key or cloud configuration changes were
required for this readback.

| Check | Local | VM |
| --- | --- | --- |
| Release and schema | Release 11 Git HEAD, healthy canonical listener, SQLite 0033 | Release 11 recorded identity, healthy Gunicorn, SQLite 0033 |
| Web writer | Listening; not drained | Active; not drained |
| Scheduled payments | Not independently inventoried | Existing timer enabled and waiting; its oneshot job was idle during the sample and had run that morning |
| Manual/external writers | Not verified | No matching entries in the login user's crontab; root, external writers and all open processes not fully observable |
| Backup | Runtime backup directory absent | 78 archives, zero receipt JSONs; newest about 19 hours old and mode 0644; directory not owner-only |
| Readiness | HOLD | HOLD |

The VM SQLite descriptor snapshot was partial, so zero visible writable
handles does not prove zero writers or prevent future admission. No
archive was unpacked, and no fresh backup was created. Prior backup
evidence remains intact. This is not approval to use the standard driver.
With the observed active timer and current no-scheduler-change boundary,
the mutation portion of G7c stays blocked. A separately authorized,
durable drain for web writers, the existing scheduled payment job, and
all other writers must be verified before migration. Obtain and verify a
fresh private target backup bound to the starting release; no fallback
may use a stale archive as an ordinary rollback.

Restricted evidence: [readback record](https://drive.google.com/file/d/1ypPMw8Q-wnfC5SM-NvTOzvi-vlnya0lj/view),
`3295` bytes, SHA-256 `761cca283bc9eeb23d2edc3fdd219eb31718dca4a87926eea290d7b9ced4f359`.
Parent, checksum, size, and named-user ACL were verified. No runtime
state, deposits, permissions, credentials, scheduler, or deployment
changed. Application candidate remains `0546fb05`.

## Verified Private Release 11 Preparation Backup

Viber authorized VM backup and verification only after Piter's bounded
request. On 2026-12-10 at 12:07 p.m. ET the exact deployed Release 11
helper produced a new on-host archive for schema 0033. Release
`release/2026.12.09-11`, commit `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`, was verified
before and after via the serving release identity.

- Archive: `10660868` bytes, SHA-256
  `c7230042c5dad78d28a2cd2bacc7f7346c7772a959ec5df77e4949c737d1bf7b`. Complete gzip readability,
  safe tar member layout, expected media, SQLite quick check and integrity
  check passed. The deployed helper's SHA-256 matched Release 11 exactly.
- Owner-only VM storage: directory mode 0700; archive and release-bound
  receipt mode 0600. The receiving directory is outside the historical
  runtime backup directory. The helper's archive manifest reported its
  Git identity as unknown; the receipt binds it to the verified serving
  identity and verified archive hash instead. Readback matched.
- Gunicorn, health, schema, and the active/enabled payment timer were
  unchanged. All 78 historical archives remained. Local runtime was
  untouched. No archive, media or database left the VM.
- [Protected verification metadata and drain plan](https://drive.google.com/file/d/1Uzz0lK4UuQJovGxqC_K6wRaZnatMCcdr/view):
  `2615` bytes, SHA-256 `add1126e48ccb48489b505669b6623383a5e3587616434f47b62842f3e5906c8`.
  Parent, size, checksum and named-user ACL verified. No live data in the
  evidence package.

This is a verified preparation backup, not a G10 release-time pass.
The SQLite online snapshot and subsequent media copy are not atomic
together, the current verifier does not accept the private location, and
its one-hour freshness applies at the eventual release checkpoint. Do
not weaken that check, move the archive into broad-access storage, or
restore this snapshot as normal rollback once new writes exist.

### Writer-Drain Plan (Not Executed)

1. Inventory web/Gunicorn writers (including queued callbacks), the
   timer-triggered payment oneshot, and privileged manual/external
   writers. Pin identities, exact releases and allowable recovery scope
   in the manifest. Require a verified retained admission fence for
   each writer; unknown writers block.
2. In a separately approved window, stop new web writes with a
   retryable response and drain existing requests. Verify a reversible
   gate on payment-service activation without editing or disabling the
   existing timer configuration; a runtime-only service mask is a
   proposal, not an approved command. Verify callback retry and payment
   catch-up before release. Keep manual/external writers out throughout.
3. After drain, verify the real writer and SQLite checks and a fresh
   private release-bound backup using an approved destination contract.
   Keep the fence through migration, health checks and any interruption.
   Retain schema 0034 once applied and fix forward unless the failure
   is within the receipt-only fallback's approved scope.
4. Reopen admission only after explicit post-verification approval;
   verify scheduler configuration is unchanged. If any writer can
   start or the fence cannot survive interruption, do not migrate.

No drain, scheduler change, restore, migration, provisioning, or
deployment was performed. Candidate `0546fb05` remains unchanged.

## Private Backup Path and Isolated Writer Drain

Viber accepted the preparation backup at `59d518b` and cleared only
isolated rehearsal and verifier integration. The recovery-index entry
is a separate Git history, not the parent of that QA commit.

The existing release verifier now recognizes the established
`.mladis-release-backups` sibling of the runtime `airbnb_agent`
directory, in addition to the legacy path. The receipt selects one of
these exact approved locations, not an arbitrary destination. The new
directory must be nonsymlink, owned by the invoking operator, and mode
0700. Its archive and receipt must be independent owner files, mode
0600. Directory-relative reads reject symlinks and hold the directory
identity for both files. Freshness, SHA-256, byte length, release
identity, safe archive structure and SQLite checks still apply. The
private path also checks complete gzip readability and capture time
agreement across the filename, manifest and receipt. No historical
archive or real private VM backup was read, moved, or altered.

The migration rehearsal uses a synthetic SQLite database and real
disposable writer subprocesses. The admission marker persists across
release interruption. An in-flight web writer must finish; web
callbacks receive a simulated retry, and payment/manual attempts are
deferred without altering the scheduler fixture. The recovery check
retains schema 0034 and the same admission marker. Reopening requires
successful verification, no pending journal and explicit approval.
The simulated callback retry and payment catch-up are replayed with
duplicate acceptance checks against fixture SQLite. This does not
verify real provider retry policy, systemd masking or actual writer
control. No live adapter was run.

Actual writer fencing and a fresh, approved release-time backup
remain separate, outstanding gates. No production access, service or
scheduler change, migration, rollback or deployment was performed.

Verified at tooling `070b6de2daaed4d326d1fe7c195540ec8da6cabc`: 20 isolated
migration rehearsal, 25 code-only, and 4 readback tests passed.
[Restricted synthetic QA](https://drive.google.com/file/d/1EGvw9ye8z7RPkUj2cPJl2E3xfPq0P4V0/view):
`1259` bytes, SHA-256 `46bd64b51879dd6ea64dfa48f5188b3eda728f7925bd1d68823a02281f505b0b`.
Named-user-only permissions, size, checksum and existing parent were
read back. G10b local verification passed; live drain/G10c remain open.

## Live Drain Controls and Release-Time Backup (Read Only)

Viber accepted `0883bf97fee2ef317f3424da81d34212869a0b25` for G10b
and the isolated G7c rehearsal, and separately cleared this VM readback.
At 12:27 p.m. ET on 2026-12-10, the existing pinned SSH route confirmed
Release 11 and healthy loopback service. No raw configuration, archive
contents or customer data was captured.

| Control | Readback and disposition |
| --- | --- |
| Web admission | Caddy is active and the inspected configuration proxies to loopback Gunicorn. No retryable maintenance rule was found in that file. Reload was listed by sudo policy, but the login account could not write the file; no loaded-route or callback retry test was performed. |
| Gunicorn drain | The existing direct service is active on loopback. SIGTERM, control-group stop and a 90-second stop timeout are configured. Start/stop were listed, not invoked. Finish of in-flight requests and prevention of new requests are unverified. |
| Scheduled payment admission | Timer remains enabled and waiting; it last triggered the expected oneshot at 12:23 p.m. ET. The job was idle. Its actual unit fragment is in `/etc/systemd/system` with no observed drop-ins. The proposed runtime-only mask in `/run/systemd/system` does not supersede that fragment. Listing sudo permission for mask/unmask does not establish an effective fence. |
| Other writers | Three readable system cron files had no matching entries; the login crontab was not listed. The descriptor sweep could not inspect 84 processes. Privileged, manual and external writers remain unverified, regardless of zero visible SQLite handles. |
| Backup destination | Existing VM sibling directory is writable by the operator and owner-only 0700. The existing archive/receipt are separate owner 0600 files. Pinned Release 11 helper hash matched. Metadata only; the old archive was not reopened and no fresh backup was made. |

Systemd references: [unit lookup order](https://www.freedesktop.org/software/systemd/man/259/systemd.unit.html)
and [runtime mask behavior](https://www.freedesktop.org/software/systemd/man/260/systemctl.html).
Supersede the earlier runtime-mask proposal for this VM. Do not treat a
listed permission as approval or proof the operation works. No alternate
live admission control was exercised or selected.

### Release-Time Backup Checklist

1. At an authorized window, re-verify exact runtime and helper identities,
   private on-host path, space and approved scope. Do not start until
   reversible admission control is verified for web/callback, payments,
   and every manual/external writer. Verify retry and scheduled catch-up.
2. Keep the verified fence through the online SQLite snapshot and media
   copy. Use the existing helper with umask 077, private scratch and the
   approved private sibling. Keep files on-host and leave older archives
   and permissions unchanged. SQLite and media copying are not atomic.
3. Bind the fresh archive to the exact starting SHA/tag and timestamp.
   Verify owner 0700/0600, no links, filename/manifest/receipt agreement,
   SHA-256 and byte count, complete gzip/safe tar and SQLite integrity
   with the accepted verifier. Verify the schema on an extracted private
   scratch copy, then remove that copy. Archive age must stay under one
   hour at verification and release preflight.
4. Recheck the fence and identity before any separately approved
   migration. Stop on missing evidence or freshness failure. Retain
   0034 after migration; the pre-change backup is not ordinary rollback.
   Reopen admission only after explicit verification.

[Protected readback and checklist](https://drive.google.com/file/d/1TTzpqZuTma7fWSumKqD7-HJI8rOxiW7v/view),
`3197` bytes, SHA-256 `6b39459699e699bb1e3e6ca70bd68fe30bac3d693fc03a61dccfd9485ebfb3de`.
Parent, checksum, length and named-user-only ACL read back.
G7c actual drain and G10c fresh release backup remain HOLD. No privileged
operation, scheduler change, writer interruption, new backup, application
change or deployment was performed. Approved app `0546fb05` is unchanged.

## Reversible Web and Payment Drain (Local Rehearsal)

Feature: `ops.release.migration_capable`. Source readback: `5fc526c`.
Viber cleared the design and isolated rehearsal only. This design is not
an installed adapter or permission to touch the VM.

### Proposed Admission and Drain

- Use one durable, root-controlled marker as the admission switch for both
  services. Store it on persistent local storage (not `/run` or a release
  directory). Make only its existence readable to Caddy; keep lease,
  journal and evidence private. Create the marker atomically and durably
  under the operational lock. A missing or unreadable expected gate, a
  mismatched lease, or incomplete writer inventory invalidates the proof.
  An interruption never removes the marker.
- At a separately approved preflight, put the marker check before every
  public upstream path, including aliases, admin, API and the Stripe
  webhook. The proposed Caddy `route` places a `file` matcher with a fixed
  root and marker filename ahead of the existing proxy: if present,
  return `503` with `Retry-After: 120` and `Cache-Control: no-store`, no
  redirect or successful webhook acknowledgment. Validate the effective
  loaded routes and read the status from each origin/alias; do not add
  a public health bypass. Holding a closed response before the listener
  is stopped gives clients a retryable signal rather than a proxy error.
- After closure, drain Gunicorn through a verified master-first graceful
  stop, then prove no remaining master, workers, or queued connections,
  and no uncontrolled direct listener or restart. Gunicorn master TERM
  and the observed systemd `KillMode=control-group` are not equivalent:
  the latter signals the entire cgroup. A separately approved,
  effectively validated master-first service policy (for example
  `KillMode=mixed` with systemd stop timeout beyond the effective Gunicorn
  grace period) is needed before trusting the drain. A timeout, forced
  kill, unidentified writer or failed ingress check keeps both gates
  closed and stops the release rather than counting as a clean drain.
- Replace the ineffective runtime mask proposal with a drop-in on the
  existing payment **service**: `[Unit]` with
  `ConditionPathExists=!<absolute-marker-path>`. This is a template,
  not an installed file. The timer stays enabled and untouched. Check
  effective drop-in and marker visibility before trusting it. Conditions
  affect admission, not existing jobs: wait for both an activation that
  already passed the condition and an active job to finish normally.
  Read back service state, pending jobs and cgroup/process absence.
  Explicitly close all direct/manual/external paths that bypass the
  service, or refuse to issue a writer proof.

### Recovery and Reopening

1. Revalidate the retained lease, marker, closed ingress and all writer
   classes under the existing operational contract. An incomplete drain
   is not backup-ready. A separately authorized fresh backup comes only
   after drain and remains subject to the existing release-time checklist.
2. On failure or interruption, keep the marker and the transaction
   journal. Use the existing schema-aware recovery path and verify the
   selected artifact, runtime identity, database and private health
   from loopback without invoking write paths; never clear the fence as
   a shortcut. A restart or successful recovery is not authorization
   to reopen.
3. Reopen under the same lock only after explicit authorization,
   verified release identity and journal completion. Read back the site
   and payment admission. Keep the normal timer unchanged; reconcile due
   lifecycle work and missed callbacks using existing supported paths,
   verify outcomes and never blindly replay provider actions. A fixture
   proves deduplication for synthetic IDs only. Stripe documents retry
   after failed deliveries; this procedure does not assume the provider
   honors the precise `Retry-After` delay or proves live catch-up.

References: [Caddy route ordering](https://caddyserver.com/docs/caddyfile/directives/route),
[file matcher](https://caddyserver.com/docs/caddyfile/matchers#file),
[Gunicorn master signals](https://gunicorn.org/signals/),
[systemd kill modes](https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html),
[unit conditions](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html#ConditionPathExists=)
and [Stripe retry and delivery behavior](https://docs.stripe.com/webhooks#event-delivery-behaviors).

### Isolated Scope

The existing network-denied migration rehearsal exercises HTTP request
and response bytes in memory, child processes and disposable SQLite.
It deliberately does not install or execute Caddy, Gunicorn, systemd,
or Stripe controls. The simulated atomic admission lock is not a
claim that those programs share a lock: a later authorized check must
account for already-admitted work, reload/boot order, marker visibility,
uncontrolled writers, and exact effective service behavior. Production
actual drain G7c and release-time backup G10c remain HOLD.

### Evidence Readback

Rehearsal and design revision: `1556a250527d1ec6ba28e91291a9ff5952bcb8f5`.
Scoped run: 21 migration rehearsal, 25 code-only, and 4 runtime-readback
tests passed. The rehearsal check covered retryable HTTP 503, active and
already-admitted writer drain, retained admission through interruption
and recovery, and explicit reopen plus synthetic replay. No live
controls were tested. Temporary fixtures were removed.

[Protected rehearsal evidence](https://drive.google.com/file/d/1XcNAr_ZF1LRe74kIPlcJdFBoFZrF5lA_/view):
`1738` bytes, SHA-256 `ee8a2c2a744e7590606605ea70640cad0cf1f00f1903d985b56c549e159f817e`.
Read back exact parent, byte count, checksum and matching named-user-only
permissions. No sharing changes.

## Actual Service Controls on Isolated Linux

Viber cleared this bounded verification following `3d04fd8`.
[Ubuntu rehearsal run 48609073907](https://github.com/pzg8794/MLADIS/actions/runs/48609073907)
passed in 26 seconds at `abca366945e457bea7bd622ecb5f06f7e19cc2dd`: Caddy 2.6.2,
Gunicorn 20.1.0, systemd 255.4, Ubuntu 24.04. The real services used a
loopback-only network namespace, synthetic traffic and manual starts.
No timer was installed, enabled or changed. Packages were extracted
into disposable scratch rather than installed.

| Control | Observed result |
| --- | --- |
| Caddy | Validated the loaded route; 16 GET/POST requests across primary/alias, home/admin/API/callback returned 503, Retry-After and no-store with no upstream work. |
| Gunicorn | With `KillMode=mixed`, master TERM left the in-flight worker alive to return HTTP 200; then master, workers and the service cgroup drained. |
| Payment service | Already-admitted oneshot finished and a later manual activation was skipped by the loaded `ConditionPathExists` drop-in. |
| Retention | Marker and closed behavior survived controller SIGKILL and web/proxy service restart. Guard refused verification after deliberate removal or unreadability; the marker design alone is not fail-closed. |
| Reopening | After loopback health and closure checks, explicit marker removal restored public fixture responses, and exactly one further manual oneshot ran. |

The runner verified removal of the fixture units, drop-in, namespace,
processes and scratch; the temporary package tree and one-off CI trigger
were removed. For reproducibility, the test harness is retained at
`airbnb_agent/scripts/rehearse_writer_drain_linux.sh`. The exact runner
setup is available in the passed commit's workflow; never run the harness
on a serving or shared host.

[Protected Linux evidence](https://drive.google.com/file/d/10xj_Xd9oL-h8Ec06W3lFN07NNR3YiYQb/view):
`2346` bytes, SHA-256 `c6a904ec16a15be6d943b45f97d45965933857d7f491f4e2dc93bacbc94f5c14`.
Read back the checksum, exact parent and matching named-user-only ACL.
This proves fixture behavior for the tested versions, not effective
production controls, full VM reboot/boot ordering, manual/external
production writers, or Stripe retry/catch-up. The live adapter, G7c
actual writer fencing and G10c release-time backup remain HOLD. No
production access, deployment or scheduler changes.

## Concrete Writer-Drain Adapter (Isolated)

Viber approved implementation and isolated verification after `172e05e`.
The concrete `LinuxWriterDrain` implements the existing writer contract.
The serving release entrypoint is deliberately unchanged. The root-owned
positive admission grant replaces the earlier negative marker: the
loopback checker denies unless the exact grant is present and valid.
Caddy checks it before proxying; the payment service uses the same check
as `ExecCondition`. A checker outage prevents upstream traffic but does
not count as affirmative closure evidence. No payment timer is touched.

The adapter binds a durable lease to the reviewed manifest, exact writer
inventory, and stopping Gunicorn invocation. It waits for previously
admitted work and checks effective service configuration, cgroup v2
population and graceful-stop records. Other writer classes must be
verified by a separately supplied inventory check; the fixture's
attestation is not a production inventory. Verification matches the
original pending journal and database. Reopen requires the release lock,
explicit approval, journal completion and private destination readback.
An authorized reopen publishes the open grant only after those checks;
publication is the commit point. Failed private health retains closure.

[Linux run 48612522669](https://github.com/pzg8794/MLADIS/actions/runs/48612522669)
passed in 19 seconds at `a60bbf8446e24caf0bd61f1a7c1e915aa63de2ac` on disposable
Ubuntu 24.04 (Caddy 2.6.2, Gunicorn 20.1.0, systemd 255.4). Verified
controller SIGKILL, retained lease, graceful web/payment drain, service
restart, real denial on missing/unreadable/corrupt grant, probe-outage
behavior, unknown inventory, exact journal proof, and guarded reopening.
The existing isolated migration regression suite passed 21/21. The Linux
run used scratch SQLite readback and a synthetic journal, not a live
migration. Fixture services, staged packages, network namespace, local
scratch and the one-off workflow trigger were removed. Reproduce using
the pinned workflow in the tested revision and the retained harness.

[Protected adapter evidence](https://drive.google.com/file/d/127tQP8cwbzz96fURlvYS_8iVMvwfGE_8/view):
`2120` bytes, SHA-256 `cc279c325d0bd4e5ccbee190432a8fc434bb3966b97d0bdffe78a3ca69ac10da`.
Verified exact parent, checksum, size and matching named-user-only ACL.
Production topology, loaded configuration, manual/external writers,
full boot, provider catch-up and serving-runtime wiring remain unverified.
Production fencing G7c, fresh backup G10c and release remain HOLD.

## Complete Isolated Release Runner

Viber accepted `0e28edf` and cleared disposable transaction integration.
The existing deploy entrypoint's explicit `migration-linux-rehearsal`
mode exits into the Linux fixture before the deployment code is reached.
It composes `MigrationReleaseRunner`, `OperationalAdapter`,
`MigrationTransaction`, and `LinuxWriterDrain`. The normal and code-only
paths are unchanged; no mode binds this adapter to a serving runtime.

[Linux run 48625296610](https://github.com/pzg8794/MLADIS/actions/runs/48625296610)
passed both matrix jobs at `f04b2c39d404f6c15617a832323d44610a464920`:

- The whole pinned 0033-to-0034 Django transaction used the existing
  backup verifier on scratch data only. A pre-migration interruption
  recovered the base at 0033; a post-migration interruption refused an
  unrelated incident scope and selected the bounded fallback at 0034.
  Both retained the original lease, journal proof and data.
- Normal forward migration and explicit, schema-preserving rollback
  passed with the new reviewed quote, original database identity,
  synthetic dotenv and media preserved. Pinned application bytes and
  collected static assets were checked by the existing runner.
- The loaded systemd commands, condition and network namespace were
  checked. Slice/namespace drift and unknown inventory were rejected;
  the actual cgroup v2 population check detected a nested writer
  even when the parent had no direct members.
- Before grant publication, a resumed reopen required explicit
  approval. After publication but before the final record, an
  authorized reconciliation verified the retained destination and
  health without a second publication. Failed authorized reconciliation
  restored the closed grant. Pending journals block reopening.

[Protected integration evidence](https://drive.google.com/file/d/1JaqSgJum1CrDKXSYepyYGRybT-cOTd1Z/view):
`2159` bytes, SHA-256 `de2c327121572ca1fd6713faa768d49c7d09cd24d1c96fa9e41ea1659cd18e79`. Expected parent and exact
named-user ACL verified. The runner verified removal of fixture units,
processes, namespace, scratch and dependency trees. The temporary CI
trigger was removed; the exact runnable workflow is pinned at the
tested revision. The local regressions passed 21 migration, 25 code-only,
and 4 runtime-readback tests; scratch removal was verified. Existing
backups and serving environments were not
accessed. G7c production topology and writer fencing, G10c fresh
release-time backup, and release remain HOLD.

## Production Writer Inventory and Bindings (Read Only)

Viber accepted the isolated runner at `ffa9f2b` and separately cleared
unprivileged production readback. Samples on December 10, 2026 at
2:58:27 and 2:59:11 p.m. ET used the established host-pinned SSH route.
Release 11 identity and web/proxy process IDs stayed stable within
each sample. Loopback health returned HTTP 200; a read-only SQLite
snapshot showed schema 0033 without the reviewed-quote column.

| Control | Observed state and gap |
| --- | --- |
| Caddy ingress | The loopback management API returned the loaded HTTP routes. The loopback proxy was present, with no adapter-shaped admission precheck or static maintenance 503 handler. The readable source file corroborated the proxy and lack of a forward-auth directive; the operator could not write it. |
| Gunicorn | Canonical loopback service active in the expected cgroup. Effective stop is TERM to the control group, with a 90-second stop timeout and no explicit Gunicorn graceful timeout in the unit command. This is not the rehearsed master-first policy. |
| Payment writer | The existing timer is enabled/waiting and linked to the expected lifecycle oneshot. The job was idle at the sample. No service drop-in or positive-grant execution condition was present. Timer settings were not changed. |
| Topology | Debian 12, systemd 252, Caddy binary 2.6.2; cgroup v2 and the system slice visible. Web/proxy main processes were in their populated service groups. Idle payment cgroup and effective Gunicorn version not verified. |
| Other writers | 21 loaded trigger targets inspected; the payment lifecycle service was the only direct app match. Two readable system cron files had no direct matches. The operator crontab was not listed. Descriptor access was denied for 86 of 90 sampled processes; zero **visible** writable SQLite handles is not a writer fence or a complete inventory. |
| Authority | Read-only policy queries listed Caddy reload and web service start/stop. These commands were not executed. Listing does not establish authority to install the controls or prove they will work. |

The VM does not satisfy the adapter bindings. Verification would still
require the approved positive grant on web and payment, compatible
master-first web drain, complete manual/external writer coverage
including wrappers and other-user schedules, and separately authorized
effective-control checks. Production boot order and provider catch-up
were not tested. G7c actual fencing, G10c fresh release-time backup and
G11/G12 remain HOLD. No runtime configuration, service, admission,
scheduler, backup, provider or release change.

[Protected readback evidence](https://drive.google.com/file/d/1_k7WMHGkxHfae_53MK8iLPEPw3QLfY2B/view):
`2868` bytes, SHA-256 `bc56e1f51bc2b8b33892ecbb7b88cafcdaa48e1beacee0b0c2ee82df5be61f92`. Exact
parent and matching named-user-only permissions read back. No raw
configuration, credentials, or customer data were retained.

## Prepared Writer Bindings (Offline)

Viber accepted `e79fb84` and separately cleared draft preparation and
targeted unprivileged readback. The [binding review packet](ops.release.migration_capable.bindings.md)
defines Caddy fail-closed ingress and probe ordering, Gunicorn
master-first stop, a positive grant for the payment service (not its
timer), and bounded reversal. These are drafts, not install instructions.

[Offline run 48642537785](https://github.com/pzg8794/MLADIS/actions/runs/48642537785)
passed for the exact fragments at `e980e93773d34ca89cb2dd3f5eef30f2966132e4`.
Debian 12 systemd 252.39 verified the companion unit and drop-ins against
synthetic base units. Caddy 2.6.2 validated the sample and the generated
precheck order, sanitized probe method/path/query and headers, and
503 error route. No units or timers loaded or started. Scratch
cleanup passed. The one-off workflow was removed from the branch;
reproduce using the workflow pinned to the tested revision.

The December 10, 3:34 p.m. ET readback found no SSH-account crontab
and no directly named matching units in its user manager. The
other-user cron spool was inaccessible; the `at` spool was absent
but its CLI unavailable; one system-wide user unit config entry was
not classified. This does not exclude wrapper, manual, privileged,
or out-of-band writers. Release 11 remains the observed runtime.
The service user and Gunicorn binary were read back; installed
Gunicorn 26.0.0 was not the earlier fixture version. At this
checkpoint the adapter's seconds-only check rejected the observed
`1min 30s` readback. See the later local parser correction below.
The real routes, Gunicorn argv, boot behavior and writer inventory
are not verified for activation.

[Protected evidence](https://drive.google.com/file/d/1YqnDXYy_Sl3yvWSRXT3ILB4Y4f5SDrXN/view):
`2794` bytes, SHA-256 `bf3683904a38163b7289c10e1dd9003f3bbc533b9fb890522f648aa8c52f4feb`.
Verified original recovery folder and matching named-user-only ACL.
G7c actual writer fencing, G10c release-time backup and release remain
HOLD. No production writes, installation, scheduler or service
changes, provider calls, backup, migration, or deployment.

## Systemd Stop Timeout Compatibility (Local)

Viber cleared a parser-only correction after `cf24053` / `90112f6`.
Implementation `36ed123e74ccbffe562bcb43c5ce0838a277a3fe` makes
`LinuxWriterControls.validate()` compare supported finite seconds
and minutes/seconds readback in integer microseconds. `90s` and
`1min 30s` compare identically; the stop window must still strictly
exceed the Gunicorn graceful window. Missing, malformed, ambiguous,
infinite and insufficient values fail closed. The 90-second budget
and the draft 45-second graceful timeout were not changed.

Local tests: 5 writer-control, 21 network-isolated migration, 25
code-only (including exact Django preflight), and 4 runtime readback;
all passed. The new tests reproduce the failure and exercise the
real validation method with synthetic systemctl output. No new live
or isolated systemd service setup was performed.

[Protected parser evidence](https://drive.google.com/file/d/1JvjgS_M-IawYXXFfTxCN6cwE7u9KYtEq/view):
`2385` bytes, SHA-256 `3421170642ffe3a84568b088ad72aa13581c80b2823e74165e55e739d9258036`.
Exact parent, checksum, size and matching named-user-only ACL read
back. No configuration, scheduler, serving runtime or release
change. Production Gunicorn compatibility and writer attribution
remain unresolved; G7c actual fencing, G10c and G11/G12 remain HOLD.

Viber closeout: **accepted, local parser correction only**. The
review covered implementation `36ed123`, feature QA `eee3077`,
recovery index `71d85db`, and matching protected Drive metadata.
The 55 passing local tests were accepted as worker-attested, not
independently rerun. The more restrictive ad hoc sandbox blocked
one disposable backup fixture; the standard 25-test code-only run
passed with exact Django preflight enabled. No follow-up operational
change or release authorized.

## Gunicorn 26.0.0 Writer Drain (Isolated)

Viber cleared only a version-matched writer-drain rehearsal after
`06bc91c`. The [passing Linux run](https://github.com/pzg8794/MLADIS/actions/runs/48659682988)
tested `265eb9a2f988d6ecd902d91d34584020a2fb91b4`. Runner: disposable Ubuntu
24.04, systemd 255.4, Caddy 2.6.2, loopback-only network. The
[official Gunicorn 26.0.0 wheel](https://pypi.org/project/gunicorn/26.0.0/#files)
was checksum-verified before unpacking, and the actual service
startup journal confirmed its version.

- The accepted adapter verified the loaded `KillMode=mixed`,
  SIGTERM, `1min 30s` stop budget and 45-second Gunicorn grace.
- Admitted synthetic web and payment work finished normally. The
  two original workers exited without force; a new POST received
  the marked maintenance 503 without reaching the app. Unknown
  writers were refused, and controller interruption retained the
  same lease.
- Missing, invalid and unreadable grants denied new work. Probe
  outage did not qualify as positive fence proof. Reopening was
  refused without authorization, correct journal/destination state
  or healthy private readback, then succeeded with verified state.
- Fixture services, processes, namespace, scratch and packages
  were removed; no fixture timer or migration. Five local parser
  tests and shell syntax passed. The branch-only CI trigger was
  removed; its exact definition remains in the tested commit.

Initial run `48659563909` stopped before fixture service startup
because the version guard expected the console-script label from
a Python-module invocation. Cleanup succeeded; the passing run
independently checked the imported package and the startup journal.
No adapter, deploy entrypoint, unit configuration or budget changed
outside the fixture. This matches the Gunicorn version, not the
production Debian/systemd combination or effective binds/argv.

[Protected rehearsal evidence](https://drive.google.com/file/d/1-Ft6tmO-lRpt4att6Hp00walWm477eM0/view):
`2608` bytes, SHA-256 `bbc781e65592ad036e88a1e34c3d8e6abc8bcdeb8d02fb100e949727a719c468`.
Verified parent, checksum, size and matching named-user-only ACL.
No production access, scheduler change, provisioning, provider
call, live backup, migration or deployment. Effective live
bindings and complete writer attribution remain unverified.
Actual fencing (G7c), fresh backup (G10c), and release remain HOLD.

Viber closeout: **accepted, isolated Gunicorn 26.0.0 rehearsal only**.
Viber reviewed the exact workflow, run and job logs, Git ancestry,
feature QA `8a155cb`, recovery index `65f5648`, and matching
protected Drive metadata. The bounded assignment is closed.
Production fencing, effective bindings, writer attribution,
release-time backup and deployment are not cleared.

## Effective Live Bindings and Writer Attribution (Read Only)

Viber gave scoped GO after `7d3ca48`. The December 10, 5:28 p.m. ET
readback used the established host-pinned unprivileged connection.
Release 11 identity and the web invocation were unchanged between
the beginning and end of the binding sample.

| Control | Observed result |
| --- | --- |
| Caddy | Loaded proxy has no admission precheck or maintenance 503 handler. The draft companion unit, dependency, shared grant and helper were absent. |
| Gunicorn | The active invocation journal confirmed 26.0.0. Effective venv Gunicorn was loopback-bound, with the expected WSGI target and master cgroup. SIGTERM and the 90-second systemd budget matched. Stop mode was control-group, not mixed; the loaded command had no explicit 45-second grace. |
| Payment | The lifecycle oneshot was idle and had no effective admission condition. Its existing timer was enabled and waiting and linked to the service. Neither was exercised. |
| System-wide user entry | Attributed to five package-owned GnuPG sockets and two service targets. Operator-manager readback showed package-owned service executables, no visible drop-ins, and no direct app references. Other user managers were not inspected. |
| Readable system cron | Eight package-owned files; no direct app reference. The local hook reference was from the unchanged Exim package cron file, and its optional hook was absent. No job executed. |
| External scope | MLADIS default branch CI has no schedule declaration or production-writer command; repository Actions reported no schedule-triggered runs. This does not cover other repositories, hosts, or project/external schedulers. |

**HOLD.** Effective bindings are absent or differ from the draft.
Other-user/root schedules, privileged/manual indirect launch paths,
and external automation remain unverified. A readback cannot prove
actual fencing. G9 stays partial; G10c and G11/G12 remain on hold.

[Protected readback evidence](https://drive.google.com/file/d/1ApY4TJYI8jK2VNrFpdGkQiZTojcZl2VU/view):
`3270` bytes, SHA-256 `66fb2a847d0b4c641a0269eae6f89ff0322242d9231e16c89dd62f14921c4167`.
Verified existing parent and matching named-user-only ACL. Only
classified evidence was retained. No sudo, service or scheduler
actions, production writes, provider calls, backup, migration,
or deployment.

Viber closeout: **read-only investigation accepted**. Viber checked
the docs-only QA revision `1a4c1b6`, recovery index `813e299`,
and exact protected Drive metadata. Production observations are
worker-attested. Complete writer attribution remains blocked;
effective production binding, actual fencing, fresh backup and
release are still on hold. No operational action authorized.

## Remaining Writer Attribution (Read Only)

After `2a8348e`, Viber cleared only existing authorized
sources. Release 11 was stable during the December 10, 6:24 p.m.
ET unprivileged readback. This checkpoint did not repeat service
binding tests or scan arbitrary processes.

| Class | Disposition |
| --- | --- |
| Direct operator writes | **Verified capability, not execution.** The existing SSH operator is the web service user and can write SQLite, its parent directory, and media. Caddy and the payment service's admission check do not govern direct operator commands. Actual admission and work completion for this class are unverified. |
| Privileged and other-user schedules | **Blocked.** No usable privileged export or owner attestation was found in the feature records. No other-user linger marker was visible, but that does not cover login-activated managers, root/other-user crontabs or queues. No elevation. |
| Repository automation | **No writer identified in the inspected surfaces.** Four pinned source submodules had no workflow files or registered Actions workflows. The MLADIS root repo returned zero active repository-managed hooks and zero repository-visible self-hosted runners. This is not an external integration inventory. |
| Airbnb responder heartbeat | **Historical writer-capable path; current target unverified.** Its documented direct Django draft path writes a conversation to the configured database, and the authorization path writes a private ledger. No exact local automation manifest match or visible connected task matched. Current schedule, executing host and database/ledger binding are unknown. |
| Cloud and other external automation | **Blocked.** The configured Cloud CLI required reauthentication for the read-only service list. The existing browser session did not reach the inventory; no account switch or onboarding. No zero-job claim. |

Next evidence: an authorized sanitized privileged inventory or
owner attestation, including launch rights and actual scheduling
coverage; project automation inventory; and the responder's
authoritative current state and targets. Each verified writer
still needs a control for new admission and proof of completion.
G7c remains blocked for full attribution, and actual fencing,
G10c and G11/G12 remain on hold.

[Protected attribution evidence](https://drive.google.com/file/d/178dhqQ6jtfgoRIAlHK9shEqeHcdlDQlP/view):
`3906` bytes, SHA-256 `4d891706f5066effd519b5d4239f58123f4269f93090f041803c59a636154f72`.
Verified parent, byte length, checksum and matching named-user
ACL. No production, schedule, permission or deployment changes.

Viber closeout: **bounded investigation accepted**. Viber checked
the documentation-only revision `52e0e90`, recovery index
`7806fbc`, and protected evidence metadata. Direct operator
write access is a capability, not observed execution. Complete
attribution and evidenced operator admission/drain remain open.
No operational action or release was authorized.

## Direct Operator Drain Design and Rehearsal

Viber cleared offline design and disposable Linux verification
after `c71ae8b`. The [operator drain design](ops.release.migration_capable.operator_drain.md)
separates the non-login runtime owner from the operator and uses
filesystem ownership as the enforcement boundary. Supervised
manual admission closes before the existing release fence can
accept the direct-operator observation.

[Isolated run 48679426103](https://github.com/pzg8794/MLADIS/actions/runs/48679426103) passed
at `0f7f7bff52936d770e6a8dd671539475985acdcc`. Synthetic shell, Python,
SQLite INSERT, sidecar, media, parent and grant mutations were denied.
Previously admitted SQLite/media work committed; new work remained
blocked. Manual closure and the enclosing release lease survived
separate controller interruptions. Unknown writers, permission
drift, a pending journal, bad destination, missing authorization,
and failed health prevented readiness or reopening. Guarded
reopening preserved SQLite identity and data and did not restore
direct storage access. Five local timeout tests and syntax checks
passed.

The isolated fixture reused LinuxWriterDrain and OperationalAdapter
without touching implementation or serving entrypoints. No timers
or migrations ran. The disposable resources and one-off CI trigger
were removed; the tested workflow remains in the pinned commit.

[Protected rehearsal evidence](https://drive.google.com/file/d/1gk2QAI9f-kvRKbtq1QqWuNLq1pemvwJ1/view):
`2764` bytes, SHA-256 `604e5ee47d95b8f89a95dbb29df4e8a321df446f47b2424c2114a057b6fcb51a`.
Verified existing parent, size, checksum and named-user-only ACL.
This is not a production broker or identity transition. Full
process-group supervision, durable real job outcomes, effective
identity separation and complete external/privileged attribution
remain open. No production access, scheduler changes or deployment.
