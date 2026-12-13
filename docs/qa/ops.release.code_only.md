# ops.release.code_only

## Current Delivery State — December 12, 2026

Piter directed Viber to lead the existing incremental cycle: work, review,
test, deploy, verify, then repeat. Historical stage-specific holds below do
not create a new approval requirement for a later accepted individual change.

- Verified stable baseline: `release/2026.12.11-4`,
  `8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`. Rollback: `release/2026.12.11-3`,
  `442c19fbe63a154e794ebf99807ef29a380a284e`.
- Completed single-change release: sign-in layout
  `723a6b1653b979c76678acb1552ea21280ada8b8`. See the verification below.
- The accepted recovery-help template profile is implemented in tooling
  `6ec70a88e976bf692a92344e210d4763fc2f6838`; 6 focused template tests
  and 30 release regressions passed. Independent review accepted it below.
- The established deployment owner completed preflight, private backup,
  individual release, live verification and local parity. Preserve the runtime
  lock, exact baseline check and recovery behavior; an actual failed gate
  stops only the affected delivery.
- The approved MLADIS infrastructure pilot is complete and has already
  supported the sign-out and CTA releases. Stripe Support's pending answer
  concerns the deferred CLI subscription path; it does not block this cycle.

The recovery-help attempt under `be7e205` was executed and closed as
**ROLLED BACK** at `119bb6d`. The last recorded serving baseline remains
Release 12.11-4 after that attempt. The subsequent **RELEASE GO** accepted
exact permission-preserving tooling `64d2222` with unchanged app `df5fb66`.
The metadata-only successor `release/2026.12.12-2` is now the verified live
and canonical local baseline. Stripe remains on HOLD.

The [website master completion checklist](https://github.com/pzg8794/MLADIS/blob/docs/website-operational-completion/docs/roadmap/MLADIS_MASTER_TODO.md#website-operational-completion)
is the completion record; this file supplies the detailed tooling decision.
The existing [protected Drive index](https://drive.google.com/file/d/1imaKf0B8Sf9IsdXBV4g6P1K5CVVX_XD7/view)
binds that same master to its evidence. Do not create a second backlog.




## Recovery Help Release Closeout

December 12, 2026 (America/New_York). **LIVE AND CANONICAL LOCAL PASS** under
`d4147d0239dc830922809c1e354a069057eab42d`. New `release/2026.12.12-2` annotated
tag object `caf500faad73dce31df52d85db84aef1d6216329` peels to deployment
`4438f31ad361ef70b193bbb2ced890687f4ffba8` on origin. The prior `-1` tag was not moved.
Rollback remains `release/2026.12.11-4` / `8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`.

Both exact baseline inspections passed before any activation. Baseline local
and VM backups were created at 06:20:55 UTC and 06:21:00 UTC, respectively;
private 0600 receipts and archives passed digest, age, media and SQLite checks.
They remain only on their respective runtimes. The exact runner activated
canonical local first, then the VM. All 210 local source modes (including 60
owner-only restrictions), six owner edits and existing VM identity mode were
preserved. The new local identity is 0600. The runtime and deployment tag agree;
both environments passed full source checks, health and unchanged bundle checks
without pending journals. No migration, static collection or scheduler change.

Live and canonical-local Chromium passed all three widths (1440/834/390),
including generic rejection, support link/focus, valid synthetic retry and CSRF
logout. Canary accounts and their sessions were removed. Protected QA evidence
key `account.authentication.recovery-release-2026.12.12-2-live-qa.zip` reads back
as 4,220,856 bytes, SHA-256 `e61d14bf269e534615b70ee762e5e512408e7b152cbbd83a46fd0a372961b87c`,
under the existing QA parent with the five expected named grants. The support
help increment is closed; automated reset and mail delivery were not tested.
Stripe remains on HOLD. No other release was started.

## Recovery Help with Permission Preservation: RELEASE GO

December 12, 2026 (America/New_York). **RELEASE GO** on exactly:

| Item | Authorized identity |
|---|---|
| Application | `df5fb661782c7b7b2fbe61b470eccdc72dde4901` |
| Release tooling | `64d22227c6ecb0ebf1fd5733278e299e6047cdee` |
| Profile | `login-recovery-df5fb66` |
| Required starting baseline and rollback | `release/2026.12.11-4` / `8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9` |
| New release tag | `release/2026.12.12-2`, new metadata-only child of the accepted application |

This answers [issue 3, comment 7646070455](https://github.com/pzg8794/Viber/issues/3#issuecomment-7646070455).
It supersedes the local-only stop after independent acceptance of this exact
successor. The prior `-1` attempt remains closed as rolled back; its tag and
record must remain unchanged.

### Exact review and evidence accepted

Viber reviewed the exact three-file source/test change, and a separate source
reviewer independently accepted it without a material finding. The local
adapter capability and exact recovery profile restrict the permission policy;
a caller plan flag cannot enable it for the VM. All tracked source modes are
captured under lock, constrained to exact archived modes or the approved
0600/0700 restrictions, and reused through replacements and journal recovery.
The plan, content hashes and Git tree/index modes remain exact. Existing
identity mode is retained; first identity is private. Wrong modes, drift,
unsafe source state and invalid journal snapshots fail closed. Controller,
launchers, SSH and VM mode policy are unchanged.

Viber downloaded the protected archive
[`1Kn1W-rtfLxr5yv2DyRSG_Sk0yVNu7tvG`](https://drive.google.com/file/d/1Kn1W-rtfLxr5yv2DyRSG_Sk0yVNu7tvG/view),
recomputed its **3,204 bytes** and SHA-256
`8796cee9e784897af430abc512d7f4d7c110b141aee6a8f732b90260e0386d5d`,
and verified the existing tooling parent and five matching named-user roles.
Retained logs show **5 focused plus 36 regression tests: 41 distinct passes,
no failures or skips**. Original failure reproduction, real Git and warmed
Django/Gunicorn responses, forward/rollback, health restoration, interruption,
fresh-process recovery and protected fixture state are covered.

Review limits: source and retained evidence were independently inspected;
the macOS tests were not rerun. The fixture substitutes its existing
process-validation/activation adapter, so it does not prove current canonical
launcher provenance. That unchanged real process check must pass at preflight.
Worker-host cleanup and restored runtime state remain the recorded worker
results, not a new live inspection by this review. Application acceptance is
unchanged and need not be repeated before this bounded delivery.

### Tag decision: prepare a successor, preserve the rolled-back tag

**Use `release/2026.12.12-2`; do not reuse or move `release/2026.12.12-1`.**
The existing `-1` annotated object
`9cd7f7985e2bd6816b1bd286e3a9c85e1bce093f` peels to
`063497342cd0f04eaef65ad6477ad65ba0395d76`; its manifest records old
tooling `6ec70a8` and GO `be7e205`. A new manifest records the new
tooling/decision accurately while leaving the application untouched.
The December 12 tag inventory contained only `-1` during this review.
Recheck before creation; never overwrite an occupied tag.

Create `docs/releases/2026-12-12-2.md` in a **manifest-only direct child of
`df5fb66`**, with the exact application/tooling/profile/rollback above,
`Release mode: code-only`, this release decision reference and the prior
rolled-back attempt. Publish the new annotated tag through the existing
procedure and verify local/origin tag objects and peeled commits. Record its
actual full deployment SHA; do not substitute the tooling or QA commit.
The unchanged controller supports this documentation-only packaging and
checks complete application equality with the accepted candidate.

### Authorized continuous execution

The established deployment owner may complete the following as one bounded
release. No additional routine Viber approval is required between successful
steps. Keep one executor and stop on an actual failed check or unexpected drift.

1. **Preflight both environments before any activation.** Use a clean tooling
   checkout pinned to the full `64d22227...` SHA and the documented access
   lane. Verify VM and canonical-local baseline `8ed0bd5...`, full application
   contents, unchanged assets, Git/index/ref state, absence of pending
   journals, service health and real process provenance. For canonical local,
   verify owned independent files and exact permitted per-path modes, including
   the existing identity. Preserve all six owner edits. A failed local gate
   stops the attempt before production activation.
2. **Package and back up.** Prepare the successor above. Set
   `MLADIS_CODE_ONLY_TOOLING_SHA` to the full accepted tooling SHA,
   `MLADIS_CODE_ONLY_RELEASE_SHA` to the new deployment SHA, verified release
   and rollback tags, `MLADIS_CODE_ONLY_AUTHORIZED=1`, and the existing private
   runtime inputs. Verify fresh private backups/receipts for **both actual
   starting environments** before either activation: identity, freshness,
   checksum, media/SQLite integrity and protected permissions.
3. **Advance canonical local first.** Use
   `MLADIS_RELEASE_MODE=code-only bash run_mladis_live.command forward`
   from the exact tooling checkout with the verified canonical-runtime inputs.
   Require real launcher/process and worker-replacement checks, correct release
   identity, help response, health, unchanged assets and preserved source and
   identity modes/owner edits. If this step fails, production remains untouched.
4. **Deploy only recovery help.** After local activation passes, use
   `MLADIS_RELEASE_MODE=code-only bash deploy_mladis_vm.command forward`
   with the same exact plan and the VM's fresh backup receipt. VM mode checks
   remain strict. No chmod normalization, application edits, migration,
   dependency install, broad collectstatic or unrelated release payload.
5. **Verify and close.** Verify live at 1440, 834 and 390 px in initial and
   rejected sign-in states: help target/focus, visible contact and matching
   mailto, no clipping, generic error/password clearing, keyboard activation,
   scoped synthetic valid retry and CSRF logout. Inspect mailto without
   sending mail; preserve OAuth controls without provider authentication.
   Confirm canonical-local parity, actual release identity, health and unchanged
   static assets. Remove scoped synthetic accounts/sessions and task scratch.
   Record exact result/evidence/rollback in the existing feature ledger,
   tooling record, website master and protected Drive binding, verify readback
   and existing access, then **stop after this one increment**.

Use the same pinned tooling and exact plan for `rollback` or `recover`.
Recover a pending journal before another action. If an activation or acceptance
step fails, restore each environment that advanced to Release 12.11-4;
verify a fresh receipt for the actual starting target wherever explicit
rollback requires it. Preserve environments that never advanced. Verify
restored health, source, permissions and cleared journal; do not repair
unrelated issues during the attempt.

**Stripe remains on HOLD.** This release covers support help, not automated
reset/mail delivery or provider/payment changes. This review created no
release tag, accessed no runtime and performed no deployment. GO is recorded;
execution and live acceptance are not yet claimed.


## Permission-Preserving Local Recovery Release: LOCAL GO

December 12, 2026 (America/New_York). **LOCAL GO** for implementation and
disposable-fixture verification of the file-mode repair requested in
[Viber issue 3, comment 7645490132](https://github.com/pzg8794/Viber/issues/3#issuecomment-7645490132).
Active object: `shipping`; feature `ops.release.code_only`, linked to
`account.authentication.recovery`. Use the existing
`review/ops-release-logout-frontend` tooling lane from
`119bb6d9e8082eee5d77726635e0c65fb1670558`; its executable source remains
the accepted `6ec70a88e976bf692a92344e210d4763fc2f6838`.

### Finding and approved design

The execution record identifies 59 existing owner-only files and one
owner-only executable whose content matched the approved application but whose
permissions differed from archive modes. Source inspection confirms that
`Transaction.verify` compares both digest and mode, `set_source` writes
archive mode, and recovery uses those same checks. `LocalCheckout` separately
validates Git tree/index modes. The current successful identity write uses
0644 regardless of an existing identity's mode. These are the precise
integration points; no application repair is needed.

Viber and a separate source reviewer found no material blocker to the design
below. This is design acceptance only; no new implementation or test result
is claimed.

1. **Exact local scope:** select the policy only through the existing verified
   canonical-local adapter for `login-recovery-df5fb66`, baseline
   `8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9` and accepted app
   `df5fb661782c7b7b2fbe61b470eccdc72dde4901`. Normal matching modes remain
   valid. The only additional recognized local modes are **0600 for archived
   0644** and **0700 for archived 0755**. Other deviations fail closed.
2. **Keep release facts exact:** preserve immutable Git/VM mode validation,
   content digests, executable classification, exact application/profile
   pins and Git index/tree modes. Do not rewrite the reviewed plan or globally
   loosen `file_state`, the generic allowlist or VM behavior. A caller flag or
   plan field must not enable the exception on another adapter/profile.
3. **Preserve observed permissions:** capture the relevant per-path existing
   local modes under the existing transaction lock, validate them against the
   narrow policy and bind the frozen state to the exact journal/transaction.
   Cover unchanged source files as well as the two changed files. Forward,
   rollback, health restoration and fresh-process recovery must retain those
   permissions. Reject mode drift after capture; recovery must not resample
   altered files to create a new allowance. Preserve an existing local identity
   file's mode under this same narrow policy.
4. **Preserve the existing safety boundaries:** owner/type/link/path checks,
   exact source and checkout checks, backup/receipt, identity, lock/journal,
   verified process and worker-generation checks stay in force. Never widen
   an existing file's permissions, normalize the canonical checkout, change
   ownership or bypass a failed source check. Use the existing transaction and
   local-adapter seams rather than a second release mechanism.

### Allowed changes and protected scope

Implementation is limited to:

- `airbnb_agent/scripts/code_only_transaction.py`;
- `airbnb_agent/scripts/code_only_runtime.py`;
- focused additions in `airbnb_agent/scripts/test_code_only_template_release.py`
  and `airbnb_agent/scripts/test_code_only_release.py`;
- this tooling record and the existing corresponding feature/master/evidence
  records.

Keep the controller, launchers, application/template/test candidate, static
assets, settings, dependencies, profile identity/hash pins and SSH/VM behavior
unchanged. Preserve both running environments and all six owner edits.
No real runtime invocation, chmod sweep, production access, backup capture,
release tag, deployment, credential loading or provider work is authorized.
Use disposable synthetic configurations, data, local Git remotes and the
established network-isolated fixture. Fixture servers must be cleaned up.

### Acceptance checks

1. Reproduce the mode-only failure against the old source in a disposable
   local checkout, with restricted changed template/test files, unchanged
   files and an executable. Show that contents still match and the old runner
   fails before application mutation.
2. With the repair, exercise real disposable Git/Django/Gunicorn forward and
   explicit rollback. Verify exact content, preserved modes for all tracked
   fixture paths and an existing restricted identity file, correct help
   presence/absence, retained generic rejection and correct Git/index/identity.
3. Exercise health-failure restoration, interruption after each changed file,
   interruption after identity advancement, interrupted rollback and
   fresh-process journal recovery. All must preserve the frozen permissions,
   correct release/source/Git state and existing journal-clear behavior.
4. Reject unsupported modes, lost owner execute permission, special bits,
   wrong profile/pair/adapter, content drift, unsafe owner/type/link/path
   state, malformed or mismatched journal mode data and changes after capture.
   Keep legacy strict journal handling; missing mode data cannot enable a
   permissive fallback.
5. Prove that VM and other profiles retain exact-mode rejection and ordinary
   exact-mode paths still work. Preserve fixture database/configuration/media/
   static bytes, owner edits, branch refs and index behavior.
6. Run the affected template/controller/transaction/frontend release
   regressions once after the focused tests. Report actual counts, failures
   and skips. Do not repeat the already accepted application/browser QA merely
   for this tooling change.

### Handoff and stop condition

Return the exact successor tooling SHA, source diff, fixture results and
reproduction command in this lane. Store sanitized evidence under the existing
feature ID and protected Drive folder, verify its checksum/size and existing
named-user grants, update the website master's corresponding release/parity
row and preserve the per-feature production result. Verify cleanup and clean
task checkout while preserving owner work.

**Stop after implementation and fixture verification for exact-revision
independent review. This LOCAL GO does not authorize applying the repair to
the canonical local runtime, another release attempt or deployment.**
Release 12.11-4 remains the reported restored baseline; live recovery-help
acceptance is still incomplete. Stripe remains on HOLD.


### Local permission repair: isolated implementation and result

Exact tooling: `64d22227c6ecb0ebf1fd5733278e299e6047cdee`. Scope
`ops.release.code_only` linked to `account.authentication.recovery`;
GO `1601c60`. App `df5fb66`, reviewed plan, controller, VM release policy,
static assets, and launchers are unchanged. The recovery profile on the local
adapter snapshots owned tracked-file modes under lock and binds them to the
journal and exact plan. The original observed mode is used for replacements
and checked before recovery; existing identity mode is retained. A first
local activation with no identity creates it at 0600. Unsupported modes,
changed content or modes, unsafe file state and invalid journal data fail
closed. Strict Git archived modes and VM/other-profile checks are unchanged.

- **5/5 focused tests passed.** They reproduced the old rejection, verified
  warmed Django/Gunicorn forward and rollback on the strict local fixture,
  health-failure restoration, interruption at each write and identity update,
  interrupted rollback, and fresh-process recovery (including first identity).
  Source, file modes, Git index/refs, synthetic DB/config/media/static and owner
  edits were preserved. The sandbox supplies an observed special bit to test
  policy rejection because the host strips the bit when set in the fixture.
- **36/36 release regressions passed**, no failures or skips. Tests reused
  the existing fixture adapter for service process provenance and ran real
  Git and app HTTP. Test traffic was restricted by macOS to localhost:8179;
  outbound non-loopback socket access was denied by the OS. No canonical
  runtime, production access, release tag, private live backup or deploy.
- Protected Drive artifact:
  `ops.release.code_only-df5fb66-64d2222-local-modes-2026-12-12.zip`,
  3,204 bytes, SHA-256
  `8796cee9e784897af430abc512d7f4d7c110b141aee6a8f732b90260e0386d5d`.
  Readback matched the existing feature folder and all five named roles.

From `airbnb_agent/scripts`, using the existing app venv and the documented
loopback-only fixture with a disposable HOME/TMPDIR:

```bash
python -B -m unittest -v test_code_only_template_release.PrivateModeRehearsal
MLADIS_TEST_EXACT_PAYLOAD=1 python -B -m unittest -v test_code_only_template_release.TemplateRehearsal test_code_only_template_release.RecoveryTemplateRehearsal test_code_only_release test_code_only_frontend_release
```

Await exact-revision independent review. Both serving environments remain on
Release 12.11-4; recovery remains rolled back. Stripe stays on HOLD.

## Account Recovery Help: RELEASE GO

December 12, 2026 (America/New_York). **RELEASE GO** for
`account.authentication.recovery` at exact accepted application
`df5fb661782c7b7b2fbe61b470eccdc72dde4901`, using exact tested tooling
`6ec70a88e976bf692a92344e210d4763fc2f6838` and profile
`login-recovery-df5fb66`. The serving baseline and rollback are
`release/2026.12.11-4` /
`8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`.

**Execution closed as ROLLED BACK.** The forward runner applied
`release/2026.12.12-1` (`063497342cd0f04eaef65ad6477ad65ba0395d76`);
the live login rendered the help target. Canonical local parity then failed
closed on existing file modes: 59 owner-only files and one owner-only
executable differed from archived modes, with no content differences.
The verified production backup and a fresh target backup qualified for
forward and explicit rollback respectively. Rollback restored Release
12.11-4, all 210 verified VM paths, unchanged static and a clear journal.
Local stayed on Release 12.11-4 with original permissions and owner edits.
HTTP health and rollback behavior were verified; target viewport acceptance
was not run. Do not retry without resolving the local gate through an approved
path. See the existing feature assessment and protected rollback evidence.

This supersedes the earlier hold for the missing exact template profile.
Application acceptance at `7d6e2133f5d827258312aecd7729371707343773`
stands. No material finding requires another local rehearsal.

### Independent review and evidence

Viber reviewed the exact controller, transaction-validator and template-test
changes. A separate source reviewer independently accepted the same revision
and recomputed all four base/target template/test hashes against Git.
The planner selects the exact application pair; it still verifies the complete
reviewed application, the two permitted runtime paths and modes, unchanged
current CSS/JavaScript, and documentation-only release packaging. The general
allowlist and runtime adapter are unchanged. Existing backup, single-executor
lock, identity/journal, source verification, Systemd new-master and local
worker-replacement controls remain intact.

Viber downloaded and inspected the protected rehearsal archive:
[existing evidence](https://drive.google.com/file/d/1W5AhEtxm5pfedxvOF9fX-lyKDWyRVibi/view).
Its recomputed size is 3,416 bytes and SHA-256 is
`dec5daf15cad987c302ddde6fc60794b776c638f1951a981203e853a74cb8415`.
Its parent is the existing `ops.release.code_only` folder, and all five
named-user roles match that folder; no broad grant is present.

The retained logs show **6 focused template tests plus 30 release regressions,
36 distinct tests passed**, with no failures or skips. Source and logs support
real warmed Django/Gunicorn template activation and explicit rollback,
preserved generic rejection, health-failure restoration, three interrupted
forward stages, interrupted rollback recovery, payload-drift rejection and
preservation of fixture database/configuration/media/static bytes.

Review limits: the source, archive bytes, retained logs and Drive metadata
were independently inspected; the macOS rehearsal and live runtime were not
rerun here. The isolation record reports an external connection denied and
loopback-only fixture traffic. Worker-host cleanup remains worker-attested.
The accepted application screenshots and tests were not repeated.

### Authorized continuous delivery sequence

The established deployment owner may complete this single increment through
the following phases. **No additional routine Viber GO is needed between
successful phases.** Stop only for an actual failed check, unexpected drift or
an out-of-scope change. Keep one deployment executor.

1. **Preflight and package:** use the documented existing access lane and a
   clean tooling checkout at full SHA `6ec70a88...`, not the later QA HEAD.
   Verify exact serving baseline `8ed0bd5...`, source/static identity,
   active services, health and absence of an unfinished transaction. Prepare
   the next monotonic release tag and a manifest-only child of `df5fb66...`;
   record the exact reviewed app, code-only mode, release identity and rollback
   Release 12.11-4. Verify local/origin tag objects and peeled commits.
2. **Verify a fresh private backup before activation:** use the existing
   backup/receipt gate for the actual starting runtime. Verify identity,
   freshness, archive checksum, media and SQLite integrity and protected modes.
3. **Activate only recovery help:** use the supported VM entrypoint
   `MLADIS_RELEASE_MODE=code-only bash deploy_mladis_vm.command forward`,
   with `MLADIS_CODE_ONLY_TOOLING_SHA` pinned to the full accepted tooling SHA,
   `MLADIS_CODE_ONLY_RELEASE_SHA` set to the exact prepared release commit,
   `MLADIS_CODE_ONLY_AUTHORIZED=1`, the verified release/rollback tags and
   existing private connection/receipt inputs. Runtime payload is only the
   reviewed login template and sign-in contract test. Refresh the verified
   Gunicorn worker generation through the existing adapter.
4. **Verify live at 1440, 834 and 390 px:** check initial and rejected sign-in,
   reachable/focused recovery help, readable configured support address and
   matching mailto destination, no clipping, generic error/password clearing,
   keyboard activation, scoped synthetic retry and CSRF logout. Inspect the
   mailto without sending mail. Preserve OAuth controls without provider
   authentication. Verify release identity, health and unchanged CSS/JS.
   Remove scoped synthetic accounts/sessions after verification.
5. **Canonical local parity and closeout:** use the existing supported local
   code-only entrypoint for the same exact pair; preserve all six owner edits,
   local data and normal local health. Record actual release/rollback IDs,
   live/local results and sanitized screenshots in the existing feature ledger
   and protected Drive evidence, verify readback/access, and clean task-created
   fixtures. Close this increment before advancing the next application change.

If activation or verification fails, use the same pinned `rollback` path;
if a transaction is unfinished, use `recover` before another action, then
verify the restored release. Do not substitute a standard deployment,
migration, dependency installation, broad static collection or unrelated
payload for this exact template release.

This authorization covers support-help delivery only. Automated password
reset, external mail delivery, provider tests and payment behavior are outside
the increment. **Stripe remains on HOLD.** No production preflight, backup,
tag publication, restart or deployment was performed by this review. Actual
execution and worker acknowledgment remain to be reported.

## Historical Account Recovery Help: RELEASE HOLD and LOCAL TOOLING GO

December 11, 2026 (America/New_York). **RELEASE HOLD** for activating
`account.authentication.recovery` with the current runner. Application
`df5fb661782c7b7b2fbe61b470eccdc72dde4901` remains independently accepted at
QA `7d6e2133f5d827258312aecd7729371707343773`. Required serving baseline
and rollback are `release/2026.12.11-4`,
`8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`; its annotated tag was
independently dereferenced to that commit.

### Concrete compatibility finding

The current release-tooling branch was read at
`5354e5f401c741e8fc911589c11cb9fae169e229`; its tested executable source
remains `00906561a11bb0818392049c8b34b835c863e87c`.
`code_only_release.py::build_plan` selects the existing template profile
only for `cadfb8daf2911e5791312dabb53e5cc27a0a94c7` to
`a72237eb45ef6147204e76344b10c9276e7050f7`.
The requested `8ed0bd5` to `df5fb66` pair receives no template profile, and
the generic Python allowlist rejects `bookings/templates/registration/login.html`.
The transaction validator independently rejects an unknown profile or a
mismatched pair, content, mode or unchanged asset. The old template profile
also pins the pre-layout CSS; Release 12.11-4 has the newer CSS.
This is a source-established runner incompatibility, not a failed application
test or a production probe. No runner or production action was executed.

### Authorized next work: exact template tooling successor

**LOCAL TOOLING GO** to resolve this compatibility gap in isolation.
Active object: `shipping`. Use the existing
`review/ops-release-logout-frontend` tooling branch/workflow and preserve
the accepted application, canonical local runtime and six owner edits.
Do not repeat the accepted 11-test or 24-case application verification.

Allowed source changes are limited to:

- `airbnb_agent/scripts/code_only_transaction.py`: add one exact named
  template profile, proposed `login-recovery-df5fb66`, with the full
  baseline/reviewed pair above; pin base/target SHA-256 and mode 0644 for
  `bookings/templates/registration/login.html` and
  `bookings/test_signin_contracts.py`. Pin the unchanged current JS and CSS.
  Preserve the old feedback profile and all existing frontend profiles.
- `airbnb_agent/scripts/code_only_release.py`: extend only the existing
  template-profile selection and validation sites to the known exact profiles.
  Preserve exact input checks, reviewed application parity and the docs-only
  release-manifest allowance. Do not broaden the general Python/template
  allowlist or permit arbitrary caller-supplied hashes/profiles.
- `airbnb_agent/scripts/test_code_only_template_release.py`: reuse the existing
  disposable Git/Django/Gunicorn fixture for the new exact pair while keeping
  the old profile's coverage.
- This operations record and the existing matching protected tooling evidence.

No new runtime adapter or static-manifest path is needed. Preserve the existing
Systemd new-master check, local Gunicorn worker-generation replacement,
single-executor lock, private backup receipt, source/identity journal, rollback
bytes, pending-transaction recovery and protected runtime data checks.

### Required bounded rehearsal

Use only the established network-isolated fixture with synthetic configuration,
records and local Git remotes; no real credentials, provider calls, SSH, cloud
access or canonical runtime mutation.

1. Build the exact plan for Release 12.11-4 to the accepted candidate (with
   a fixture manifest-only child). Confirm the two-file template/test delta
   and unchanged complete application/static scope outside those files.
2. Warm real Django/Gunicorn login responses. The baseline lacks the
   `password-help` target; forward shows it; rollback restores its absence.
   The existing generic rejection message must remain correct on both sides.
3. Reuse health-failure restoration, interruption after each of the two file
   writes, interruption after identity advancement and interrupted-rollback
   recovery. Verify source, identity, served template and cleared journal.
4. Reject wrong pair/profile, missing or modified template/test bytes or modes,
   altered rollback bytes, extra template/auth changes and JS/CSS drift.
   Retain checks that SQLite, fixture configuration, media and every collected
   static file remain unchanged.
5. Run the focused template rehearsal and the existing controller/transaction/
   frontend regression modules once for the successor. Preserve old-profile
   coverage; report actual counts and any failures/skips.

Return the exact tooling revision and sanitized results with the protected
archive's size/hash and existing parent/access verification. Clean fixture
processes and scratch. Application acceptance remains valid throughout.

### Release boundary

After this exact successor is reviewed, the existing code-only entrypoint is
the intended delivery path:

```bash
MLADIS_RELEASE_MODE=code-only bash deploy_mladis_vm.command forward
```

That command is **not authorized for production by this record**. Do not use
the old template profile, weaken a guard, or switch to standard deployment.
The eventual release must pin the newly accepted tooling SHA, a manifest-only
release child of `df5fb66`, exact rollback Release 12.11-4, and a fresh verified
private backup. Live 1440/834/390 verification, canonical local parity and
matching Git/Drive closeout remain the later delivery phases.

This decision authorizes only the tooling implementation and isolated rehearsal
above. No production preflight, backup capture, activation, provider test or
deployment is authorized in this step. Stripe remains on HOLD.

### Account Recovery Help: Isolated Tooling Rehearsal

- Feature `ops.release.code_only`, linked to
  `account.authentication.recovery`. Tooling
  `6ec70a88e976bf692a92344e210d4763fc2f6838` on
  `review/ops-release-logout-frontend` implements profile
  `login-recovery-df5fb66` for only `8ed0bd5` to `df5fb66`. It pins the
  template and sign-in test in both directions, including mode 0644, plus
  unchanged CSS and JavaScript. Of 210 app paths only those two differ.
  No runtime adapter, static manifest, or general allowlist change.
- **6/6 focused template tests passed** (new and prior profiles).
  Real Django/Gunicorn served the help target after activation and removed
  it after explicit rollback; the generic sign-in error remained on both
  recovery-template revisions. Failed health restored source and identity.
  Three forward interruption points and one interrupted rollback recovered
  the correct source, identity and HTTP response and cleared the journal.
  Wrong pair/profile and unexpected file, content, mode or asset changes
  were rejected. SQLite bytes and the sentinel row, configuration, media
  and the collected-static file set and bytes were preserved.
- **30/30 controller, transaction and frontend regression tests passed**,
  with no skips. The accepted application QA was not repeated. Rehearsal
  used Darwin arm64 with Python 3.13.3, Django 5.2.15, Gunicorn 26.0.0 and
  WhiteNoise 6.12.0. OS sandbox: TCP localhost:8179 only, external socket
  probe denied. Local Git remotes and all fixture inputs were disposable.
- Protected Drive evidence key:
  `ops.release.code_only-df5fb66-6ec70a8-template-rehearsal-2026-12-11.zip`.
  Readback matches 3,416 bytes and SHA-256
  `dec5daf15cad987c302ddde6fc60794b776c638f1951a981203e853a74cb8415`,
  the existing feature parent, and its five named-user grants. No sharing
  change. All test fixtures and the loopback listener were removed.

This establishes isolated tooling readiness only. No production preflight,
backup, release tag, live test or deployment performed. Release GO remains
pending; Stripe remains on HOLD.

## Sign-In Layout: Verified Activation

Owner authorization and Viber GO `7db6e3fa1e236130d18143b32d23e9f85c1fcd51`
cleared exact candidate `723a6b1` with tooling `0090656`. Release tag
`release/2026.12.11-4` (annotated object `73074e5b9872fa0aedec14ad886a69e4335214e2`) peels to
`8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`, a manifest-only child of the accepted app. The runner
verified all 210 application paths; compiled CSS was the only VM payload
change. No migration, collectstatic, provisioning or Stripe action.

Read-only preflight matched Release 12.11-3, the collected manifest and
assets, active services, and no pending transaction. Fresh rollback
backup captured at `20261212T033856Z` (10664489 bytes) passed identity,
freshness, hash, media, SQLite quick_check and mode 0600 archive/receipt
verification. The backup and receipt remain private on the VM.

Activation completed at `2026-12-12T03:39:23Z`. Loopback and public HTTP
verified `app.170bb6d94fc2.css` and unchanged JS/image bytes; reverting
the single manifest mapping reproduced the exact prior manifest. The rollback
CSS remains available, services are active, and the journal is clear.

Live sign-in passed initial/rejected geometry, keyboard focus and Enter,
generic error, valid synthetic retry and CSRF-backed logout at 1440, 834,
and 390 px. Canonical local serves the same release and layout with all six
owner edits preserved and no restart. The scoped synthetic user and sessions
were cleaned up.

Protected QA: `account.authentication.login_layout-release-2026.12.11-4-live-qa.zip` (8239927 bytes),
SHA-256 `16ed1dc9e4d3a4e3ed8e2e6959b9a9457052384752bbb89a781b6a44698ffffa`. Existing parent and five named-user grants
matched on readback.

## Sign-In Layout: RELEASE GO

December 11, 2026 (America/New_York). **RELEASE GO for
`account.authentication.login_layout` at exact reviewed application
`723a6b1653b979c76678acb1552ea21280ada8b8`, using exact tested tooling
`00906561a11bb0818392049c8b34b835c863e87c` and profile
`login-css-723a6b1`.** Serving baseline and rollback:
`release/2026.12.11-3` /
`442c19fbe63a154e794ebf99807ef29a380a284e`.

This supersedes the prior activation hold for missing CSS compatibility.
The application acceptance at `b88a611` remains valid. No material source
or evidence finding requires another rehearsal.

### Independent acceptance of the successor

Viber reviewed the exact three-file tooling/test delta. The planner is
unchanged and still selects the exact baseline/reviewed pair, constrains
inputs to the accepted CSS source/bundle and requires reviewed application
parity. The new explicit CSS profile set includes only the existing CTA
profile and this exact login profile. All five applicable CSS branches
now recognize it: transaction dependency checks, manifest-key selection,
Django image URL rewrite, expected served bundles and static validation.
Exact CSS hashes/mode 0644 and unchanged JavaScript/image checks remain.
Existing logout, CTA, template and local-adapter guards are preserved.

Viber downloaded the protected archive, recomputed its exact 3,197-byte
size and SHA-256
`4314d9a94a8ac44726e7b583be10379e9f4ae731966761d083224a6eb4ced97b`,
and verified the existing feature parent and five named-user grants.
The retained logs show focused 3/3 and full 33/33 PASS with no failures
or skips. The three focused tests are included in the 33 distinct tests.

The exact test source and logs support the Django collectstatic oracle,
real login HTML/CSS response checks, forward/rollback, stale-worker
rejection, four forward interruption recoveries and one interrupted
rollback, protected-data preservation and negative identity/mode/input
controls. Collected CSS changes from `app.c0c6550e48d5.css` to
`app.170bb6d94fc2.css`; target collected SHA-256 is
`97a6ea868aaf3fe3e87d7622841c0efa65444d2a34ea0bf432df11b567e580dc`.

Review limits: source and retained evidence were independently inspected;
the macOS tests and live runtime were not rerun here. The isolation log
records non-loopback TCP denial; the full kernel policy and worker-host
cleanup remain worker-attested. This review's downloaded archive and
extracted scratch were removed; the protected archive was unchanged.

### Authorized delivery sequence

The established deployment owner may complete these phases as one
single-change release. No additional routine Viber approval is needed
between successful phases. Stop only on an actual failed gate, unexpected
drift or an out-of-scope change; preserve the existing one-executor lock.

1. **Preflight:** use the documented existing VM access lane. Verify the
   serving baseline is exactly release -3 / `442c19f...`, the expected
   source/static hashes, unchanged JavaScript/image dependencies, manifest
   compatibility, health and transaction state. The tested tooling checkout
   must be clean and pinned to full SHA `00906561...`, not the later
   documentation-only QA HEAD.
2. **Prepare:** create the next monotonic release manifest/tag as a
   manifest-only child of the accepted candidate. Record the full reviewed
   app SHA above, `Release mode: code-only`, exact deployment identity and
   rollback release -3. Read back local/origin tags and peeled SHAs. Create
   or refresh the established private runtime backup/receipt and verify
   identity, freshness, checksum, media and SQLite integrity through the
   existing gate.
3. **Activate only this CSS correction:** use the VM entrypoint
   `MLADIS_RELEASE_MODE=code-only bash deploy_mladis_vm.command forward`.
   Set `MLADIS_CODE_ONLY_TOOLING_SHA` to the exact tested SHA above,
   `MLADIS_CODE_ONLY_RELEASE_SHA` to the prepared exact release commit,
   `MLADIS_CODE_ONLY_AUTHORIZED=1`, and the verified release/rollback tags
   and existing private connection/receipt inputs. The runtime application
   delta is only compiled CSS plus its normal collected fingerprint and
   single manifest mapping. Do not include unrelated application changes.
4. **Verify live:** confirm release identity, loopback/public health, exact
   served CSS and unchanged JS/image, and initial/rejected sign-in layout
   at 1440, 834 and 390 px. Use the established scoped synthetic checks
   for focus, generic error, retry and CSRF logout; preserve OAuth controls
   without provider authentication and remove synthetic canaries/sessions.
   If activation or smoke fails, use the same pinned `rollback` path,
   or `recover` for a pending transaction journal, then verify restoration.
5. **Close the increment:** follow the documented CSS local-parity
   procedure, preserving all six owner edits and canonical local health.
   The frontend local code-only deny rule stays intact. Record actual
   release/rollback identities, results, sanitized screenshots, protected
   evidence and cleanup in the same Git/Drive feature records before
   advancing the next application change.

No standard deploy, broad collectstatic against the serving runtime,
dependency installation, migration, provider configuration or new
infrastructure is authorized by this CSS release. Stripe remains on HOLD.

This entry records release authorization and review only. No production
preflight, backup, tag publication, restart or deployment was performed
in this review; live success must be recorded after execution.

## Historical Sign-In Layout Compatibility Finding

December 11, 2026 (America/New_York). **RELEASE HOLD for activation of
`723a6b1653b979c76678acb1552ea21280ada8b8`: exact CSS delivery profile
is missing.** Local acceptance
[`b88a611`](https://github.com/pzg8794/MLADIS/commit/b88a611000dc96082030feac97a868c546461f73)
stands. No application rework or repeat of the accepted 18 layout checks
and 10 sign-in tests is required for this tooling gap.

Reviewed current tooling:
`0b6638b0b1307c5e94c096b60e4ae2b2e62f38a4`.
The planner selects frontend profiles by exact baseline/reviewed pairs.
It has no profile for
`442c19fbe63a154e794ebf99807ef29a380a284e` ->
`723a6b1653b979c76678acb1552ea21280ada8b8`; its generic Python-only
path therefore rejects `frontend/src/styles.css`.
The existing `booking-css-5f858fd` profile pins the earlier CTA pair;
`login-feedback-a72237e` permits the earlier template/test change with
unchanged CSS. Neither is compatible with this release as currently defined.

### Authorized next work: exact CSS tooling successor

**LOCAL TOOLING GO** to add and verify one exact successor profile for this
accepted candidate, preserving all existing profiles and runtime gates.
Use the current release-tooling review branch and existing CSS fixture
rehearsal. Keep the application candidate unchanged.

- Bind the profile to baseline/rollback `release/2026.12.11-3`,
  `442c19fbe63a154e794ebf99807ef29a380a284e`, and reviewed app
  `723a6b1653b979c76678acb1552ea21280ada8b8`. Pin exact asset hashes
  and file modes. Permit only the accepted CSS source/bundle input pair;
  the VM application delta is the compiled CSS.
- Reuse the documented collected-static CSS transaction: the known Django
  image URL rewrite, expected CSS fingerprint, one manifest mapping,
  unchanged JavaScript/image checks, journal, rollback and recovery.
- Adding only a tuple to `FRONTEND_PROFILES` is insufficient. Existing
  CSS-specific branches compare against `CSS_PROFILE` in transaction
  validation, `frontend_key`, `collected_bundle`,
  `Runtime.expect_bundle` and `Runtime.verify_static`. Explicitly include
  the new exact CSS profile in all applicable existing CSS branches.
  Do not create a generic arbitrary-CSS or JavaScript fallback.
- Verify the exact new payload's Django-collected bytes, forward/rollback,
  interrupted recovery and affected existing profile regressions with
  disposable fixtures. No production, provider or credential access is
  needed. Return the exact tested tooling revision and focused evidence
  for independent release review. Do not widen the application test scope.
- Update the existing `ops.release.code_only` Git/Drive evidence and
  cross-reference `account.authentication.login_layout`. No new evidence
  system or infrastructure is required.

### Documented activation path after compatibility acceptance

Use the existing **VM frontend CSS code-only lane**:

```bash
MLADIS_RELEASE_MODE=code-only bash deploy_mladis_vm.command forward
```

This command is the documented entrypoint, not an executable approval
under current incompatible tooling. Activation requires the independently
accepted successor tooling SHA, explicit code-only authorization, an exact
release SHA, matching local/origin release and rollback tags, and a
manifest naming the reviewed application above. A release manifest-only
child may identify the deployed release while preserving every reviewed
application byte.

Rollback is `release/2026.12.11-3` / `442c19f...`.
Recheck the serving baseline, source/assets, private backup receipt and
transaction journal at activation. Use the same pinned path for
`rollback`, or `recover` when a journal is pending. Do not use a
standard deploy, bulk collectstatic, dependency installation or migrations
to work around profile rejection.

The local code-only adapter explicitly rejects frontend profiles. Preserve
that guard. After the single production release is verified, follow the
documented CSS local-parity procedure, retaining all six owner edits and
the healthy canonical runtime.

This review contacted only Git sources; no release tag, manifest,
production preflight, backup, restart or deployment was performed.
Stripe remains on HOLD. The concrete activation blocker is this exact
profile compatibility gap.

### Sign-In Layout: Exact CSS Profile Rehearsed

Feature: `account.authentication.login_layout`. Tested tooling:
`00906561a11bb0818392049c8b34b835c863e87c` on `review/ops-release-logout-frontend`.
Profile `login-css-723a6b1` pins `442c19f` to the unchanged application
candidate `723a6b1`. The existing planner permits only the reviewed CSS
source/bundle input pair; the runtime replaces only compiled CSS, mode
0644, and updates one static manifest mapping. Both existing frontend
profiles, the template profile, and the frontend local-adapter deny rule
remain in force.

| Isolated verification | Result |
| --- | --- |
| Django collected static | `app.c0c6550e48d5.css` to `app.170bb6d94fc2.css` matched Django collectstatic byte for byte, including the existing image URL rewrite |
| Real Django/WhiteNoise and Gunicorn HTTP | Forward and rollback served the correct login stylesheet and preserved the unchanged JavaScript and image; stale healthy workers were rejected |
| Interruption recovery | Four forward SIGKILL points restored baseline; one interrupted rollback restored the verified target, then rollback completed |
| Preservation and fail-closed controls | Wrong reviewed inputs/modes, changed collected image and pre-existing or compressed target rejected; database bytes and sentinel, fixture config, media and other static files retained |
| Local tests | Focused 3/3; full release regression 33/33, no skips. The accepted application tests were not repeated |

Tests used disposable local Git/SQLite, Django 5.2.15, Gunicorn 26.0.0 and
WhiteNoise 6.12.0, restricted to loopback TCP 8179. Test fixtures and
listeners were removed. No production preflight, live backup, release
tag, deployment or Stripe action was performed. This establishes local
tooling readiness only. Await Viber's separate release GO.

Protected evidence: `ops.release.code_only-723a6b1-0090656-css-rehearsal-2026-12-11.zip` (3197 bytes);
SHA-256 `4314d9a94a8ac44726e7b583be10379e9f4ae731966761d083224a6eb4ced97b`. The existing
`ops.release.code_only` folder and its five named-user grants matched
on Drive readback.

## Historical Initial Rehearsal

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

## Exact Frontend Profile: Sign Out

Implementation `86db494f6985280ecd5a6d600a0549762d6ca59f` extends the existing
controller, VM adapter and journal for exactly `ef124fabcfcd295da544b68eefe52ef06926d68b`
over Release 11 `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`. Its only
functional inputs are the reviewed React source and compiled `app.js`.
The controller automatically selects this exact profile from the two
reviewed Git IDs. The existing Python-only allowlist and authorization,
release manifest/tag, SQLite preflight, and private backup gates still apply.
No broader frontend, static, migration, dependency, settings, scheduler or
local-launcher release mode was enabled.

With the expected Django 1.1 collected manifest and baseline fingerprints
in place, the transaction journals both manifest states, writes only the
committed source asset and its new collected fingerprint, and atomically
switches the single manifest mapping. Other collected files are retained.
Before identity advances, a fresh loopback HTTP request must read the
homepage's expected fingerprinted JavaScript URL and verify the served
bundle hash and the usual CSS check. Explicit rollback and recovery verify
the restored version the same way. The target-only fingerprint is removed
on baseline rollback only after service activation and successful readback.

Run the [exact fixture rehearsal](../../airbnb_agent/scripts/test_code_only_frontend_release.py)
with the existing Django virtualenv, disposable scratch, and network limited
to loopback TCP 8179. It uses an isolated Git repo and local bare origin,
real Django/WhiteNoise and Gunicorn 26.0.0, and disposable SQLite and files.
The 2 new tests and all 23 existing release tests passed, with no skips.
Forward served `app.54e70f04e2f3c.js`; rollback restored
`app.8e90bc8cedae.js`. The run rejected modified inputs, a target path
collision and a stale-but-healthy worker; verified recovery after four real
forward SIGKILL points and one interrupted rollback; and preserved the
SQLite bytes and sentinel, media, dotenv and pre-existing collected files.
The test does not invoke the real VM systemd or SSH adapter.

Protected Drive key: `ops.release.code_only-ef124fa-frontend-rehearsal-2026-12-11.json`.
Verified the same feature folder, five matching named-user grants,
2,302 bytes and SHA-256 `0e27f890b68a835e590f70b84aae967c43c0fa75f4ec3272474ae70d2f2ff9a5`.

**HOLD:** This is isolated evidence, not a live release. Fresh serving
identity, static-serving and rollback readback and the qualifying private
backup remain unverified. No shared release tag, provisioning, scheduler
change, production access, Stripe work or deployment.

## Sign-Out Release: Read-Only Production Preflight

2026-12-11. **Serving identity, static compatibility and rollback ref:
PASS. Forward manifest, forward tag and fresh private backup: PENDING.**
Existing pinned SSH reached the documented VM; no credentials or host
configuration were changed. The `mladis` Gunicorn unit and Caddy were
active, the app directory, direct loopback binding and supported unit
environment matched, no lifecycle hooks were reported, and the Gunicorn
master was unchanged through readback.

- Live identity: `release/2026.12.09-11` at
  `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`. All 210 tracked
  `airbnb_agent` archive paths matched in bytes and modes. Its recorded
  predecessor is `release/2026.12.09-10`, not the intended logout rollback.
- Loopback and public HTTPS health and homepage passed. The HTML on both
  paths referenced `app.8e90bc8cedae.js`, and both returned Release 11's
  exact JS SHA-256 `f533d740d1e8f998ab4db151179d9410922ba542cdf601d65a6bf1f668a7484b`.
  CSS matched on both after the documented collected image URL normalization.
  The public JS and CSS responses were cache hits. The live Django 1.1
  manifest was canonical, with the expected JS mapping and no existing
  candidate asset, compressed variant or manifest alias.
- Reviewed forward branch `review/account-authentication-logout` resolves
  on origin to `ef124fabcfcd295da544b68eefe52ef06926d68b`; the only
  difference from Release 11 is the approved React source and compiled JS.
  That candidate is not live and has no forward release manifest or tag.
- Exact rollback: local and origin annotated tag object
  `48a7b57535260682a509198719eafd653673933f` for
  `release/2026.12.09-11`, peeling to the live Release 11 commit above.

Protected Drive key: `ops.release.code_only-ef124fa-live-readonly-preflight-2026-12-11.json`.
Verified feature folder, five matching named-user grants, 3,736 bytes and
SHA-256 `72ed1e490a60b6742edb9f0be5a08ab70f2406f4e396aba4c18c4d512dbfbe8b`.

The VM was inspected without activating the controller or changing
application state. No backup or receipt created, no tag prepared or pushed,
and no deploy, restart, Stripe work, or authenticated live smoke.
**RELEASE HOLD pending release preparation and explicit GO.**

## Sign-Out Release: Manifest, Tag and Private Backup

2026-12-11. **PREPARED, NOT DEPLOYED.** The metadata-only
[release manifest](https://github.com/pzg8794/MLADIS/blob/1e8cfadb1fd614d58d9de9c211ba25b788962d79/docs/releases/2026-12-11-1.md) is in the annotated
`release/2026.12.11-1` tag, not on the application review branch.
Deployment remains on HOLD pending explicit GO.

| Verification | Result |
| --- | --- |
| Forward tag | Local and origin object `21a674602334d923c3de4861acdd81bbe70b050a` peel to `1e8cfadb1fd614d58d9de9c211ba25b788962d79`. |
| Rollback tag | Local and origin `release/2026.12.09-11`, object `48a7b57535260682a509198719eafd653673933f`, peel to the unchanged live `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`. |
| Reviewed payload | The accepted planner identified `logout-ef124fa` and matched all 210 packaged app paths by bytes and mode to `ef124fabcfcd295da544b68eefe52ef06926d68b`. The only VM delta is the approved compiled `app.js`. |
| Private backup | The documented VM script ran with umask `077` on Release 11. The accepted verifier checked the archive and receipt digest/length, both operator-owned mode `0600`, the media entry, runtime identity, and copied SQLite `PRAGMA quick_check` = `ok`. |
| Backup freshness | Captured at 11:44:35 UTC and verified at 11:44:38 UTC. Qualifies through 12:44:35 UTC (07:44:35 Eastern); recheck at activation and refresh if expired. |
| Live state | Release identity and Gunicorn master's PID remained unchanged; MLADIS and Caddy stayed active. Backup inspection scratch was removed. No database restore, restart, or authenticated live test. |

Protected Drive key: `ops.release.code_only-ef124fa-release-preparation-2026-12-11.json`.
Readback: 2838 bytes; SHA-256
`b6ab8f0de1a3a18bd0a460c3471d3f7b7c966ea4446c9a6a79c5422d822611bd`. The existing
feature folder and its same five named users were verified, with no broader
grants. The archive and operative receipt remain only on the VM; only
sanitized evidence was mirrored to Drive. Stripe remains on HOLD.

## Sign-Out Release: Production Activation

2026-12-11 11:51:06 UTC. Owner GO and Viber technical GO applied to
`release/2026.12.11-1` at `1e8cfadb1fd614d58d9de9c211ba25b788962d79`.
The existing pinned VM code-only entrypoint completed from the exact
reviewed tooling checkout `9accdd204cd8e07ac89dbc4608ea1071f3d62e6f`.
The verified Release 11 backup was 365 seconds old on recheck and
qualified again inside the release runner; no refresh was needed.

VM identity agrees with Git and identifies `release/2026.12.09-11` as
rollback. Caddy and MLADIS are active, and no recovery journal is pending.
Loopback and public HTTPS home, health and HTML-referenced JS all returned
HTTP 200. The actual filename is `app.54e70f04e2f3.js` (the earlier
manifest/evidence spelling had an extra trailing `c`). Both serving paths
returned the verified candidate SHA-256
`0de8ff65ee5ac75828fbfa9a9fd9d5fbd2115baf37ef63f89f124a64a8287fca`.
The Release 11 fingerprint remains on disk.

Real browser sign-out passed at 1440, 834 and 390 px. Each run logged in
with a synthetic non-staff account, clicked the CSRF-backed logout, saw
302 to home, verified the original SQLite session was gone, and observed
sign-in with the return path on revisiting the account. No uncaught JS
errors or horizontal overflow. All temporary QA accounts and their active
sessions were removed. No local runtime change, migration, provider work,
booking or payment; Stripe stays on HOLD.

Protected QA evidence key: `account.authentication.logout-release-2026.12.11-1-live-qa.zip`.
Readback: 1065616 bytes and SHA-256
`ba93987125d75c9d6eb2686f5c47789fe5b951622d3f2aefab81e82fe00730f2`.
Contains sanitized results and one signed-out screenshot per viewport.
The backup and operative receipt remain only on the VM.

## Exact Frontend Profile: Booking CTA CSS

2026-12-11. **Isolated rehearsal accepted by Viber; release HOLD.** This tooling
extension supports `public.booking.accessibility` at
`5f858fd40e6ad176574f69e7097d427302067b50` over
`release/2026.12.11-1` at `1e8cfadb1fd614d58d9de9c211ba25b788962d79`.
Tooling implementation: `cf7da1e102ca0d36d5366004920302d2c2a72ab2`.
The application candidate is unchanged. The existing sign-out profile
and the Python-only lane remain constrained to their existing contracts.

The existing controller selects `booking-css-5f858fd` only for that
exact reviewed/rollback pair. The preflight checks the one compiled CSS
delta, the unchanged JS, the existing collected image and corresponding
manifest mappings. The adapter substitutes only the known Django
rewrite for `stay-6br.581af208b2c5.jpg` before fingerprinting the CSS.
It journals the old and new manifest bytes and adds only the new CSS
fingerprint to collected static. It does not run collectstatic against a
serving runtime. The unchanged sign-out JS and exact CSS URLs and served
bytes must both match after activation and recovery. No arbitrary URLs,
CSS dependencies or profiles are accepted by this extension.

| Isolated verification | Result |
| --- | --- |
| Real Django collectstatic reference | Exact files and bytes matched: `app.9fa9a8f2d1d5.css` to `app.c0c6550e48d5.css` |
| Django/WhiteNoise and Gunicorn HTTP | Forward served candidate CSS with unchanged `app.54e70f04e2f3.js`; explicit rollback restored baseline CSS and manifest, removed only the candidate fingerprint |
| Interruption recovery | 4 forward SIGKILL points recovered to baseline; 1 interrupted rollback recovered to the verified target before retry restored baseline |
| Rejections and preservation | Wrong reviewed input, stale workers, collected collision, changed image and unexpected compressed target rejected; protected SQLite bytes/row, media, dotenv and pre-existing collected files preserved |
| Code-only regression | 4 frontend tests (including 2 existing sign-out tests) and all 23 existing release tests passed; no skips in the successful runs |

The frontend rehearsal used local Git remotes and TCP loopback 8179 only.
The 23-test backend rerun denied network access and enabled
`MLADIS_TEST_EXACT_PAYLOAD=1`. The initial combined invocation's strict
macOS write filter rejected Bash's temporary here-document during the
existing backup test; the backend-only rerun passed without a code change.
No production contact, VM backup, release tag/manifest, deploy or Stripe
activity. Live runtime preflight and release authorization remain separate.

Protected evidence key: `ops.release.code_only-5f858fd-css-rehearsal-2026-12-11.json`.
Verified 4821 bytes and SHA-256
`c23858cc20968b5611798eabd2ace4da42e4e2d7d647ff85caf6a66480df17fe`, in the
existing `ops.release.code_only` folder with the same five named users.

Viber independently reviewed the exact application, tooling implementation,
QA record `4e596110ddd9f5eb07e8478fe345ea231f130845`, and protected Drive
metadata. The local rehearsal is accepted; execution remains worker-attested.
The initial sandbox restriction and successful backend-only rerun described
above are unchanged. The acknowledgment does not verify delivery to the
other review thread or authorize production access, release publication, or
deployment. Live preflight is pending; Stripe remains on HOLD pending the
support response. No rehearsal rerun or evidence replacement was needed.

## Incremental SDLC Continuation — Booking CTA CSS

Piter directed restoration of the established small-change cycle:
**work → review → test → deploy → repeat**. Viber's earlier indefinite
release hold for this accepted CSS correction is superseded by a conditional
technical GO to finish this single release through the existing code-only
procedure. This does not authorize a batch release or bypass any runtime gate.

Active object: `public.booking.accessibility`.
Reviewed app: `5f858fd40e6ad176574f69e7097d427302067b50`.
Expected serving baseline and rollback: `release/2026.12.11-1`,
`1e8cfadb1fd614d58d9de9c211ba25b788962d79`.
Accepted tooling: `cf7da1e102ca0d36d5366004920302d2c2a72ab2`;
retain the accepted 27-test rehearsal and five recovery scenarios.

Continue as one delivery task, not a sequence of requests for Viber approval:

1. Use the documented existing access lane to verify the current serving
   baseline, exact CSS-only payload, unchanged JS/image dependencies and
   collected manifest. If the baseline has changed, stop this release and
   reconcile the exact delta before proceeding.
2. Prepare the single reviewed release manifest/tag and exact rollback ref
   using the existing release contract. Verify a qualifying private runtime
   backup and receipt at activation, refreshing if necessary.
3. With the existing release authorization and preflight gates satisfied,
   activate only the accepted CSS correction using the documented code-only
   entrypoint. Do not include other pending application changes, migrations,
   Stripe work, or new infrastructure. Do not request another routine Viber
   GO between successful steps.
4. Verify live identity, exact served CSS and unchanged JS, public and
   loopback health, booking CTA contrast and keyboard focus at desktop,
   tablet and mobile sizes. Preserve sanitized screenshots and technical
   assertions in the existing Git/Drive records. If activation or functional
   smoke fails, use the existing recovery/rollback procedure and verify
   restoration; report the actual blocker.
5. Record the outcome in the existing feature ledger. Only after this
   release is verified (or safely rolled back with a concrete blocker),
   advance to the next independently scoped improvement from the current
   stable baseline. Do not accumulate unrelated fixes into one deployment.

Stripe support remains a separate dependency and does not block this
release. All historical evidence and prior scope-specific restrictions
remain preserved. This entry is a delivery instruction, not evidence that
a live preflight, backup, tag publication or deployment has occurred.

### Production Result

**Verified stable baseline: `release/2026.12.11-2` at `cadfb8daf2911e5791312dabb53e5cc27a0a94c7`.**
Activated using exact tooling `cf7da1e102ca0d36d5366004920302d2c2a72ab2` at
13:04:24 UTC on 2026-12-11. The annotated release tag object is
`2ca30062862ca2dee638e0cc916ca9ae8dd2b30c`. Its manifest-only child preserves the reviewed
application, and the runner changed only the compiled CSS bundle and its
collected static mapping. Rollback remains `release/2026.12.11-1`.

The private pre-deployment backup was bound to the rollback release,
captured at 13:03:53 UTC, and verified for media and SQLite integrity.
Both archive and receipt were mode `0600` and remain on the VM.
MLADIS and Caddy stayed active after activation with no pending journal.
Origin and public HTTPS passed health and served `app.c0c6550e48d5.css`
with SHA-256 `b5ec5cee7ed1fbb09f7c6aeeb2f11336f108a9f591f94084332c4142b58fc45a`. The existing
`app.54e70f04e2f3.js` matched its prior hash and the rollback CSS remains
on disk.

The public home and G-101 passed all six desktop/tablet/mobile browser
checks. Text contrast was 5.36:1 with a visible focus indicator and
working keyboard activation; no axe violations, uncaught browser errors,
overflow, or inquiry/payment submissions. This is targeted QA.

Protected QA evidence: `public.booking.accessibility-release-2026.12.11-2-live-qa.zip`, 4912684 bytes, SHA-256
`3400a88ab54cc19b687939f713cfec4b7f95ef2c7a5f88be728f3bbf40961885`, verified with the same five named grants.
No accepted rehearsal was repeated. Stripe remains on HOLD.

The canonical local `local/release-parity` branch was fast-forwarded from
`d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942` to the same stable release.
The release files did not overlap the six existing local changes, whose
status and byte hashes were unchanged. The same running Django processes
served the exact committed CSS and JS bytes after the update. The local
runtime contract passed for loopback health, named tunnel health and
loopback-only binding. No local restart, migration or fixture remained.

## Sign-In Feedback: Independent Review and Delivery

Viber accepts completion of the CTA release `release/2026.12.11-2` at
`cadfb8daf2911e5791312dabb53e5cc27a0a94c7`. Git comparison confirms only the
CTA source, compiled stylesheet and release metadata changed relative to
release 2026.12.11-1. Live checks and local parity remain worker-attested;
protected CTA evidence metadata matched the recorded 4,912,684 bytes and
SHA-256.

**Sign-in feedback review PASS — technical GO for the next individual
delivery cycle.** Active object: `auth` / `account.authentication.login_feedback`.
Exact candidate `a72237eb45ef6147204e76344b10c9276e7050f7` is one commit
ahead of the new stable release, zero behind. The only changes are three
template lines in `bookings/templates/registration/login.html` and 27 test
lines in `bookings/test_signin_contracts.py`. The generic translated
role=alert is conditional on form non-field errors; no raw non-field error
text, authentication logic, provider settings or callback changes are
introduced. Existing field errors and form submission are preserved. The
test checks wrong password, unknown username, inactive user, absence of
authenticated session and successful retry to the requested account path.
Ten sign-in tests and three browser sizes passed as reported by the worker.
This is not a timing-side-channel or complete account-enumeration audit.

Protected evidence key:
`account.authentication.login_feedback-a72237e-local-2026-12-11.zip`.
Drive metadata readback: 1,784,372 bytes, SHA-256
`0dabdbcf8781ac428f691e30b29b33b87a36c87e9b17eba821006d84f3607961`;
same protected QA parent and five named grants as the CTA archive.
Viber reviewed source and metadata, not a fresh test run or screenshot bytes.

Finish this one correction through the established release authorization,
preflight, backup, deployment, and live verification process. Rollback is
release 2026.12.11-2. The currently reviewed code-only allowlist does not
accept login HTML; do not bypass it. Use the existing approved
non-destructive template delivery path if compatible, otherwise make only
the exact scoped template compatibility change to the existing release
tooling and verify forward/rollback before activation. Keep the application
candidate unchanged; do not include unrelated changes or broaden the
allowlist to arbitrary auth files. No new release framework or unnecessary
repetition of accepted tests.

Verify on desktop/tablet/mobile that failed sign-in gives one generic alert
without authenticating, successful retry reaches the account, and sign-out
and existing social-login launch controls remain intact. Keep the canonical
local site healthy and preserve unrelated local edits. Use existing
Git/Drive records, then advance the next small fix from the verified stable
baseline. Stripe's separate blocker is unchanged. No intermediate Viber
approval loop; only a concrete failed gate or a new consequential scope
decision warrants stopping. This is review and delivery direction, not a
claim that the next release has already been executed.

## Exact Template Profile: Sign-In Feedback

Tooling implementation: `a7f16ff0e62d44500551c2d6e8d7e3cf5b6e2a88`.
Profile: `login-feedback-a72237e`. The application candidate is unchanged.
The controller selects this profile only for the exact reviewed candidate
`a72237eb45ef6147204e76344b10c9276e7050f7` over
`cadfb8daf2911e5791312dabb53e5cc27a0a94c7`. It accepts exactly
`bookings/templates/registration/login.html` and
`bookings/test_signin_contracts.py`, with pinned baseline/target hashes and
mode 0644. The compiled JS and CSS must remain unchanged. Release metadata
may differ only under the existing docs-only rule; the packaged application
must equal the reviewed candidate.

This profile uses the existing source replacement, private journal, backup,
activation and rollback. It does not use the frontend static-manifest path.
The general Python allowlist, both accepted frontend profiles and
`code_only_runtime.py` were not changed. Independent source review
recomputed the pinned hashes and found no material implementation defect.

### Independently Executed Verification

Viber ran the three tests in
[`test_code_only_template_release.py`](../../airbnb_agent/scripts/test_code_only_template_release.py)
and the 27 existing controller/transaction/frontend tests, with no failures
or skips in the final runs. Environment: Linux x86_64, Python 3.12, Django
5.2.20 and Gunicorn 27.0.1. These are isolated execution results, not live
VM verification or an exact match to the owner's installed dependency set.

- Real Django/Gunicorn HTTP rejected-login responses changed from the warmed
  baseline template to the candidate after activation; explicit rollback
  restored the baseline response.
- A failed activation health check restored source and identity. Three
  forward SIGKILL points (each source write and identity advancement) and
  one interrupted rollback recovered correctly using the original journal.
- Different auth/template files, changed base/candidate/profile, missing
  contract path, altered modes/content/rollback bytes and changed assets
  were rejected.
- SQLite bytes and sentinel row, fixture configuration, media and the entire
  collected-static file inventory and bytes remained unchanged.

Sources and missing dependencies were staged before execution. Tests then
ran in a fresh user/network namespace with only its private loopback
enabled, a clean child environment and no public route. An outbound public
IPv4 probe returned ENETUNREACH. No real credential or provider was used.
The first fixture attempt stopped during local Git setup because the partial
clone lacked a historical object; source hydration resolved that setup
failure before the final isolated runs. The new fixture uses an allowlisted
environment and process-group cleanup. All fixture processes were reaped
and temporary fixture directories were absent after completion.

Reproduction, after staging the referenced Git objects and the existing app
requirements, inside the documented isolated test boundary:

```bash
cd airbnb_agent/scripts
python -B -m unittest -v test_code_only_template_release
MLADIS_TEST_EXACT_PAYLOAD=1 python -B -m unittest -v test_code_only_release test_code_only_frontend_release
```

The tests use only disposable local Git remotes and synthetic app data;
those commands are not production entrypoints.

### Visual Review and Separate Tablet Finding

Viber downloaded and checksum-verified the existing sign-in evidence ZIP and
inspected all three screenshots. The generic error is readable once at 1440,
834 and 390 px. Successful retry is reported in the artifact JSON; it was
not independently replayed by those static images.

The 834 px screenshot clips page edges. Both exact application revisions
have byte-identical source and compiled CSS with a two-column minimum of
640 + 500 + 12 = 1152 px inside an 802 px available container, while the
single-column breakpoint is 760 px. The existing width mismatch is
established; matched browser geometry was not rerun here because Chromium
was absent and its download was unavailable. Do not promote the artifact's
single `horizontalOverflow:false` flag into full responsive acceptance.
Track this layout correction separately; it does not expand the sign-in
feedback payload or create a new infrastructure prerequisite.

Protected evidence key:
`ops.release.code_only-a72237e-template-rehearsal-2026-12-11.zip`.
Readback verified the existing release-tooling parent, five matching
named-user grants, 11,645 bytes and SHA-256
`641c2cd06993677a44702ef08cd03b0b7f3692077eb77177b06705a43b54479a`.
It contains the execution results, dependency versions, source hashes,
review notes and the clearly unexecuted focused tablet diagnostic.

### Continue the Single Release

Use the exact tooling commit above with the unchanged sign-in candidate
and existing release authorization. The existing deployment owner completes
the current-runtime preflight and private backup, publishes only this
candidate's release metadata/tag, activates it, verifies sign-in failure and
valid retry plus logout/provider-launch controls, and confirms local parity
while preserving owner edits. Use release 2026.12.11-2 for rollback.
Record the actual live outcome before advancing the next application fix.
No release tag, production activation, Stripe action or owner-runtime
change was performed by this tooling task.

### Sign-In Feedback: Verified Activation

Viber's recorded technical GO at `775a1eaa0a1f30d8f677fbe672aacd17b09e295a`
cleared exact app `a72237e` and exact adapter `a7f16ff`. The metadata-only
release tag `release/2026.12.11-3` (object `8175807b1f3f8ff27b1378dacd74f0cdf47a4fe0`) peels to
`442c19fbe63a154e794ebf99807ef29a380a284e`. The runner verified all 210 application paths and the
two-file template/test delta. No migrations, provisioning, static build,
scheduler changes or Stripe calls ran.

At `20261211T192607Z` a fresh private rollback backup (10664165 bytes)
was captured with media, private archive/receipt modes, and SQLite quick_check
PASS. After activation, the origin and public health passed, runtime identity
and unchanged static hashes matched, and the recovery journal was clear.

The three live browser widths passed rejection, retry and logout. Local
checked out the same release and served matching sign-in feedback after
reloading the existing launcher-owned Gunicorn workers. Styled page clipping
at 834 and 390 px remains tracked under `account.authentication.login_layout`.
Synthetic canaries were removed; the required private backup remains on the VM.
Protected QA evidence: `account.authentication.login_feedback-release-2026.12.11-3-live-qa.zip`, 3575915 bytes,
SHA-256 `9b9e937b4656f9854208be179a363497c2ae5de121243837ae532eeccc655da3`.

## SQLite Writer-Exclusion Feasibility

[Viber LOCAL GO 7664011512](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664011512).
Existing feature `ops.release.code_only`; diagnostic base `2e37553`,
runner `0052f73`, unchanged app `3853304`. Last recorded serving baseline
`release/2026.12.12-3`. Do not reuse or alter attempt tag `2026.12.12-4`.

### Writer inventory and evidence gaps

| Writer or entry point | Gate and verification needed |
| --- | --- |
| Web: local launcher/Gunicorn or runserver, local tunnel, VM Caddy/Gunicorn | Fence all routes that reach Django, not only POSTs. Scope includes sessions, landing analytics, lazy site settings, admin/account, inquiries, provider callbacks and agent persistence. Include direct loopback and alternate listeners, and prove that admitted requests and their transactions end. The local launcher also runs migrations and syncs provider rows before server startup; it is not a read-only health command. |
| Payment: existing systemd timer/oneshot and on-demand starts | Keep a common admission gate at execution, including manually triggered starts and queued/racing invocations; wait for the existing cgroup invocation to complete, including descendants. A stopped or idle timer alone says nothing about in-flight or manually invoked work. |
| Host users, operator commands and launchers | SSH, Django shell/admin commands, sqlite3/ORM, migrations, provider sync, imports/history promotion, and backup/restore or file synchronization. The normal backup reads the source with SQLite; restore moves/replaces the DB and media and must not run during the window. Gate reviewed direct work and remove ambient write/replace permissions; check unrestricted shell, sudo and service-start paths separately. |
| Other schedulers, sidecars and external automation | Inventory local launchd/cron and user jobs, VM root and user cron/systemd, deployment or cloud jobs, external runners and responders. A browser sidecar that only captures files is not itself a SQLite writer unless importing, calling a writing endpoint or starting a writer command. Trace each job's effective target, account, launch rights and persistent children; deny and prove coverage or HOLD. |
| Filesystem and SQLite sidecars | Protect the real DB, rollback journal, WAL/SHM, parent directories and aliases (links, mounts, container mappings, inherited descriptors). Plain SQLite locks do not protect against path replacement or direct file I/O. Treat privileged capabilities and a writable service identity as independent paths. |

This is a source inventory, not observations of current processes. The prior
[migration writer-binding record](https://github.com/pzg8794/MLADIS/blob/42be1b140b2dff8ea6fbc08b2d45877712fd22f4/docs/qa/ops.release.migration_capable.md#remaining-writer-attribution-read-only)
recorded a shared operator/service identity and unresolved privileged and
external scheduling coverage. The [existing operator separation design](https://github.com/pzg8794/MLADIS/blob/42be1b140b2dff8ea6fbc08b2d45877712fd22f4/docs/qa/ops.release.migration_capable.operator_drain.md)
and web/payment bindings were not installed, tested against serving hosts,
or wired into this runner by this task.

### Candidate pause, verify, resume protocol (not authorized to execute)

1. Separately authorize read-only preflight on both hosts. Verify exact DB
   identity/engine/filesystem and sidecars, effective account and directory
   rights, systemd or launcher ownership/stop budgets, ingress and health
   bypasses, complete schedules and manual/external capabilities, and exact
   rollback and journal bindings. Process listings are corroboration only.
   An unknown or privileged write route that cannot be controlled is HOLD.
2. Reuse the proposed durable, positive admission grants and existing
   drain architecture. Separate the runtime/storage identity from the
   operator/coordinator; allow only supervised, enumerated jobs. Close
   admission before checking for idleness, then prove all previously admitted
   work exited cleanly. Keep the no-write policy effective for new workers
   and for direct storage access from before the pre-release private backup
   and consistent snapshot through final source, identity, integrity and
   private health verification, including every recovery path. Keep the
   existing release lock, journal and private backup checks. Any optional
   SQLite writer reservation is only defense in depth, not the proof.
3. Retain closed admission across process loss. A crash releases an SQLite
   transaction lock. Reacquiring it does not establish continuous exclusion.
   On interruption, gate drift, inode/sidecar change, metadata mismatch,
   stalled transaction, unavailable snapshot or unclear authority, refuse
   source activation or re-opening. Recover only the exact retained
   transaction under a separately verified safe fence; do not declare
   the original interval clean from a later process or equal endpoints.
4. Under the retained fence, verify exact source/identity, consistent
   snapshots and private readiness. Ensure newly started workers have no
   write capability during this phase. Reopen only after the journal is
   clear, the destination is verified, and authorized reopening rechecks
   the original lease under lock. Hold the admission slot through the
   reopening transition, while OS protections still prevent unmanaged
   writes. Never reopen on lost proof; restore only supervised access.
   Broader public smoke comes after covered exclusions are released and
   is not evidence of their continuity.

### Health and downtime

Today the exact runner validates an active service and directly reloads or
restarts normal write-capable Gunicorn workers. Its health check fetches
`/healthz`, and its served-bundle check also fetches the homepage. A healthy
`/healthz` or a DNT cookie does not make the whole request pipeline provably
write-free. Fully stopping the normal workers breaks the current readiness
contract. A private write-denied readiness path that actually passes all
required source, route, health and asset checks, and a reviewed transition
back to ordinary service, are prerequisites; do not silently remove checks.
Expect a maintenance window in which public app requests and payment
processing cannot run. Duration is not verified; it depends on in-flight
drain, backup/snapshot, activation or recovery, and verified reopening.
Queued jobs or callbacks require a separately reviewed resume/reconciliation
plan. There is no zero-downtime claim.

### Fixture result and review disposition

Independent process connections demonstrated durable cooperative gate
closure, a late scheduler denied, both a stalled admitted transaction and
unmanaged in-flight SQLite transaction blocking activation, and bounded
verification/reopen. While held, the single-file `BEGIN IMMEDIATE`
reservation rejected another SQLite writer and a TRUNCATE checkpoint could
not complete; read-only probes worked, would-be writes did not. The
protected logical snapshot remained stable through the fixture checkpoint.
The fixture rejected grant/inode drift before the activation marker and
reopening. After a coordinator SIGKILL and during a normal reopen boundary,
the cooperative gate stayed effective but unmanaged direct writes were
possible. These are negative controls, not permission to proceed. No OS
permission change, runtime wiring or comprehensive writer proof was made.

**RELEASE HOLD.** Recommend a separate GO only for controlled, read-only
host preflight and coverage verification. If a durable control for every
writer or compatible write-denied readiness cannot be demonstrated, retain
HOLD. No deploy, tag, provider, learning or Stripe activity.

SQLite references: [transaction modes](https://sqlite.org/lang_transaction.html),
[checkpoint return values](https://sqlite.org/pragma.html#pragma_wal_checkpoint),
and [file replacement and alias hazards](https://sqlite.org/howtocorrupt.html).

## Isolated Storage-Access Separation

**RELEASE HOLD.** [Viber LOCAL GO 7664503679](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664503679)
authorizes only disposable fixtures based on `dec05f42`. Reuse the
[direct operator drain design](https://github.com/pzg8794/MLADIS/blob/42be1b140b2dff8ea6fbc08b2d45877712fd22f4/docs/qa/ops.release.migration_capable.operator_drain.md)
and the [prior host inventory](https://github.com/pzg8794/MLADIS/blob/f786e2343a786e31899b81c5ad17a7b300802bf0/docs/qa/ops.release.code_only.md#read-only-writer-inventory).
Runner `0052f73`, accepted app `3853304` and last reported serving baseline
`release/2026.12.12-3` remain unchanged; do not reuse or edit the historical
attempt tag. This work made no contact with either serving environment.

| Control | Fixture behavior and limit |
| --- | --- |
| Filesystem | Linux guest kernel enforced four distinct effective identities with empty supplementary groups: operator, writer, coordinator, read-only probe. Storage ancestors are trusted; the root-owned store grants write only to its writer group when open. Operator and coordinator cannot mutate or replace the main DB, existing WAL/SHM, database directory or symlink alias. Operator cannot alter the coordinator grant. Extra hard links fail verification; this is not a scan for real mounts or inherited descriptors. |
| Admission and crash | A fixed writer inherits the locked admission slot through commit/checkpoint/disconnect. Closure publishes an atomically replaced, fsynced grant. An admitted transaction prevented freeze; a new launch was denied. SIGKILL of the distinct coordinator did not reopen admission. After the child finished, a fresh coordinator read the retained closed grant. An independent supervisor authorization stays required even if the coordinator publishes an open grant. Transition restores authorized writer access under the lock before publishing supervisor approval. Simulated interruption before the grant leaves new supervised work denied; recovery first reestablishes the fence. This is not a real service broker or full descendant tracker. |
| Readiness | After closing, draining and checking the main inode and sidecars, the fixture changes the trusted storage group to a separate read-only probe and denies writer access. That probe executes SQLite integrity/row reads with `mode=ro`, verifies exact source and asset digests, and fails direct writes and a SQL insert. Reopening rejects a pending journal, missing approval, unknown writers, or failing readiness. This exercised a self-contained closed fixture database, not a live WAL database or a Django route. Do not change live journal mode based on this example; review [SQLite read-only WAL prerequisites](https://sqlite.org/wal.html#read_only_databases). |
| Negative controls | Guest root could change the DB; persistent drift invalidated reopening, not attribution. A bypassed-runtime process with a writable FD obtained before sealing could change the inode contents after permissions tightened. The test deliberately misdeclares that inventory complete to demonstrate the gap; the normal unknown-inventory case rejects sealing. Neither DAC nor an endpoint checksum proves an uninterrupted interval when privileged or unmanaged writers are unbounded. |

### Host implementation boundary

- **Linux/systemd:** A later approved rehearsal should use a non-login
  writer group under a trusted storage owner, root-controlled admission
  and a fixed launcher (no arbitrary commands or environment). Combine
  Caddy/loopback admission, service and payment-timer drain, and Linux cgroup
  verification that all writer descendants and writable descriptors are
  gone. Prevent arbitrary invocation as the runtime identity and verify
  effective mounts, ACLs, groups, restart policy and privileged controls.
  `systemd` path restrictions do not fence separate operator processes.
- **macOS/launchd:** Requires owner-approved separate service identities and
  a protected storage root outside any operator-writable ancestor. An
  ordinary LaunchAgent under the operator account and a Cloudflared-only
  stop cannot establish it. Review a trusted LaunchDaemon/supervisor and
  explicit process/descriptor accounting; Linux cgroups and systemd controls
  do not transfer. macOS fixtures did not exercise UID/ACL changes.
- **Both:** Establish how privileged users, automation and alternate paths
  are excluded within an explicitly reviewed trust boundary. Keep admission
  closed and log durable review state through drain, authorized backup,
  activation, rollback/recovery and proven private readiness. Preauthorize a
  maintenance window; guest traffic and callbacks may queue or retry while
  writers are stopped. Prove expected callback handling and idempotent
  reconciliation before reopening. Unresolved writer access, ambiguous
  crashes, unexpected state or incomplete drain must hold closed.

**Recommendation:** Authorize only an isolated Linux service-supervisor
rehearsal next: prove complete cgroup/descriptor drain and a private
write-denied Django check under the real launcher contract. Keep the
existing backup, application identity, journal and file verification
controls unchanged. Require a separately reviewed macOS equivalent and
complete coverage of privileged/operator/external paths before any release.

Reproduce the six kernel cases only in a disposable Linux guest with
`MLADIS_ISOLATED_UID_FIXTURE=1 python3 -B -m unittest -v test_code_only_release.OSStorageSeparation`
from `airbnb_agent/scripts` as guest root with UID/GID-drop capability.
No named host accounts, devices, provider credentials, live assets,
host bind mounts or network are needed. On ordinary macOS runs those
six cases skip by design, not as a substitute for kernel execution.

Observed: six passes, zero skips in the disposable ARM64 Linux guest;
44 focused release regressions passed on macOS, including exact reviewed
app preflight, forward/rollback, failed health, sealed backup receipt,
journal checks and interrupted recovery. The six Linux-only cases are
separate from those 44. The protected QA archive
`ops.release.code_only-storage-separation-qa-2026-12-12.zip` records the
exact final runs, limitations and fixture setup.

## Isolated Linux Supervisor Rehearsal

**RELEASE HOLD.** [Viber LOCAL GO 7664831417](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664831417)
allows one disposable-guest rehearsal at base `fc2d3398`. Serving baseline
`cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`, reviewed application
`38533041309454dc71e744d3682032f4727e8140` and runner `0052f73` are immutable
inputs. No serving-host access, release preparation, tag change, or
production runner/application changes.

- **Containment:** the root-only guest supervisor hands a fixed worker its
  admission slot and attaches it to a real, undelegated cgroup v2 before
  releasing it. A child double-forks, changes session, execs, retains a
  duplicated writable DB descriptor and creates a writable shared mapping.
  Neither session detachment nor original runner exit empties the cgroup.
  The fixed writer cannot move itself outside the cgroup or open sockets
  for descriptor handoffs; the fixture uses no delegated authority, no
  inherited IPC sockets and no external network. The restriction is a
  fixture boundary, not a general production sandbox for arbitrary code.
- **Closure, drain and recovery:** the separate coordinator atomically
  publishes and fsyncs the closed grant; SIGKILL does not reopen it. The
  fresh supervisor refuses storage freeze while a cgroup is populated, an
  unmanaged holder exists, inspection is incomplete, or lease/DB identity
  drifts. It verifies `cgroup.events` and against guest `/proc` for matching
  writable FDs and shared mappings after `cgroup.kill`. This is a test of
  forced termination of synthetic holders, not approval to kill a live
  writer; a serving plan must first prove orderly drain or stop with a
  recovery requirement. Reopen stays denied without approval/readback;
  a simulated interruption before the positive grant retains admission
  closure. A stopped-before-execution child is also killed by cgroup teardown.
- **Private Django:** exact baseline and target sources and asset hashes
  are staged in the guest with a disposable migrated/seeded SQLite DB.
  The baseline or target runs unmodified Django/Gunicorn on a socket
  bound exclusively to guest loopback and inherited by that exact
  master. Dedicated unprivileged probe UID can read but not write the
  database or create its sidecars. The existing runner's compatibility
  probe and health/homepage/served CSS and JS checks are used unchanged.
  File bytes and SQLite integrity are checked afterward, with no database
  hash drift or writable holders. The synthetic database has a seeded
  SiteSettings record; the result is not a guarantee that other routes,
  missing settings, arbitrary journals or public sessions are write-free.

Scope limits: only a Linux guest and bounded synthetic paths, not the
actual systemd/launchd units or privileged/external writers. Native macOS
containment, auditable root/break-glass authority and delayed callback
maintenance are not closed. A guest scan identifies the known storage
inodes; it is not proof against kernel-queued or pre-opened descriptors
from unclassified external sources. This does not replace the existing
private backup, journal, release identity or rollback safeguards.

**Next prerequisite:** review one Linux service-manager binding in a
disposable systemd guest that composes this gate and complete FD drain
with the existing release adapter and actual web/payment supervision.
Prove graceful completion, live-equivalent journal handling and a
write-denied private readiness/reopen transition before any proposed host
changes. No new release GO; Stripe remains on HOLD.

Observed: 10 Linux guest tests passed, including four supervisor/readiness
cases and six prior OS-storage cases. Both pinned snapshots passed real
write-denied Django/Gunicorn checks; the database bytes were unchanged.
On macOS, 44 focused existing release regressions passed. The two prior
synthetic HTTP 404 cases passed in separate, sequential reruns with
port 8179 clear at each boundary. Preserve the prior failure archive;
neither the earlier overlap nor the new passes prove its original cause.
Temporary disk exhaustion interrupted intervening prompt-case reruns;
the passing run followed task-only cleanup. See the existing protected
feature index for the run logs and checksums.

## Disposable Systemd Service Binding

**RELEASE HOLD.** [Viber LOCAL GO 7665245951](https://github.com/pzg8794/Viber/issues/3#issuecomment-7665245951),
exact test base `cf12b2111ca16aab496ddf16ff0c96e1f306cf27`. This extends only
the disposable rehearsal for `ops.release.code_only`. No serving access
or application, production runner, service, account or tag changes.

| Binding | Source contract versus guest test |
| --- | --- |
| Web | Pinned `0052f73` expects an active direct Gunicorn `config.wsgi:application` unit, then restarts that writer. The guest web writer instead runs a synthetic transaction-only WSGI app under actual Gunicorn and systemd, with an invocation-scoped cgroup, positive `ExecCondition`, per-request origin gate, `KillMode=mixed`, 45s Gunicorn grace, 90s unit stop and `Restart=on-failure`. This exercises direct loopback denial; it does not install or exercise live Caddy, production Django write routes or public ingress. |
| Payment | Pinned `0052f73` has a `Type=oneshot` unit with `network-online.target` and a timer using `OnBootSec=2min`, `OnUnitActiveSec=5min`, 30s random delay, `Persistent=true`. The guest keeps systemd oneshot/timer semantics but uses an accelerated monotonic `OnActiveSec`, no network, and a synthetic SQLite transaction instead of `process_payment_lifecycle`. It tests a fresh trigger and a subsequent closed trigger/manual start, not provider callbacks or persistence/catch-up across boot. |
| Storage | Root-controlled gate and units; separate non-login writer and private probe UIDs in the guest. The authorized supervisor owns the grant and lease, not the writer. The previous cgroup/descriptor tests cover detached holders; this increment requires normal service exit before declaring the admitted service work drained. |

The guest starts a real Gunicorn origin request and independent timer
job, verifies their invocation IDs, unit cgroups and writable handles,
then closes the positive grant before graceful web stop. A direct late
loopback request gets a 503. The grant survives actual publisher SIGKILL.
Each prior transaction commits exactly one row; the matched Gunicorn
invocation logs TERM, normal worker exit and master shutdown. After both
services retire, a subsequent timer trigger, manual payment start and web
restart are refused while writer storage permissions are still available.
Only then does the fixture require unpopulated service cgroups and zero
matching writable FDs/shared mappings, and seal storage against writes.
An intentionally failing synthetic payment after guarded reopen rolls back
and blocks a fresh seal. A partially reopened permission state with the
grant still closed cannot admit a payment. No forced worker kill is counted
as graceful success.

The exact prompt profile checks both pinned source byte/mode maps.
The real `Transaction`, compatibility and asset checks and private
backup receipt validation run unchanged; a fixture adapter reloads only
a separate systemd Django/Gunicorn probe on guest loopback. OS-level
DB/sidecar denial is verified before forward, explicit rollback and
journal recovery after a test interruption. An invalid backup reference
and an unfinished journal are refused; source/mode and release identity
are checked on each side. DB bytes and frozen file mode remain stable
through those transitions. Guarded reopening separately restores fixture
writer rights, not operator rights. Existing production `Systemd.validate`
rejects the drained/gated writer arrangement; no bypass or change was
added to the actual runner.

**Next prerequisite:** obtain independent approval for one bounded design
that lets the existing transaction validate the retained writer lease
and deliberately use a separate private service while the real writer
unit remains stopped. The present production adapter cannot do this.
Preserve every backup, source, identity and recovery check. Native
macOS, full privileged/external coverage, actual ingress attribution
and owner-approved downtime/callback reconciliation remain open.

Run the systemd lane only in an expendable networkless Linux guest
booted with real systemd PID 1, with
`MLADIS_DISPOSABLE_SYSTEMD_FIXTURE=1` and the same exact snapshots,
previous admission helper, and pinned payment unit artifacts staged
from Git. Existing OS supervisor tests additionally use
`MLADIS_ISOLATED_UID_FIXTURE=1`. Never run these guest units on a serving
host. Guest timings are measurements of this rehearsal, not live
maintenance commitments.

Final Debian 13 guest: systemd 257.13 as PID 1, Linux 6.18.60 ARM64,
Gunicorn 27.0.1, Django 5.2.20; **11 tests passed, zero skipped**.
Observed from the start of closure: web retirement 316 ms, synthetic
payment retirement 353 ms. Seven private checks took 26-1543 ms including
the post-restart polls (three after forward/rollback/recovery reloads).
The intentionally failed synthetic payment was the expected negative
control, not a suite failure. The release-transaction interruption
uses a fixture-injected interruption; the durable gate publisher is
an actual SIGKILL case. Earlier guest setup failures and negative
attempts are preserved with the final execution log.

## Fenced Systemd Adapter (Disposable Only)

**RELEASE HOLD.** [Viber LOCAL TOOLING GO 7665623398](https://github.com/pzg8794/Viber/issues/3#issuecomment-7665623398);
exact tooling base `f6424f3f839751d3d1b0237536d39f5c235773a9`.
Only the exact agent-prompt rehearsal profile is supported. The ordinary
Systemd and LocalGunicorn dispatch, accepted application, release runner
entrypoints, existing release references and serving services do not change.

- `FencedSystemd` is constructed explicitly with a trusted Linux
  `WriterSupervisor`, never selected from the plan, environment or CLI.
  Its lease is published by the supervisor in a root-owned private path.
  The adapter pins device/inode/change-time/content, boot, host, app,
  frozen DB identity and byte hash, exact plan digest and action. The
  protected key authenticates the entire journal payload, including backup
  and prior identity. A new lease containing identical bytes is not the
  original lease. A fenced journal is not recoverable via ordinary dispatch.
- The supervisor owns durable admission and holds the grant-change lock
  for the entire transaction. Each proof check is observational. In the
  guest it checks the retained grant, completion and unit observations,
  mount/network isolation, writer cgroups and OS descriptors/shared
  maps. The adapter also verifies the frozen SQLite path and modes,
  absence of sidecars, original backup window and archive integrity.
  The same journal and current identity are checked before mutation,
  private activation, identity write and journal removal, including
  recover/restore. Lost or ambiguous proof leaves release state staged,
  preserves the journal, and never reopens admission.
- Only the separately pinned loopback private unit can be restarted.
  The guest requires the effective private systemd unit, unprivileged
  UID, command, cgroup, process and exclusive socket. Django compatibility
  and dependency probes run with the private UID and no supplementary
  groups, against a root-owned staged source tree. The real health,
  homepage and static bundle checks run over loopback. The adapter has
  no admission-reopen operation and cannot restart the writer units.
- The disposable suite exercises the actual release controller with
  real SIGKILL after a durable source write and after a durable identity
  advance; a separate process constructs a fresh adapter for recovery.
  It also evaluates graceful synthetic drain, forward, explicit rollback,
  private health rejection, denial of malformed proof, and guarded
  reopening performed separately by the fixture supervisor.

**Trust boundary and next prerequisite:** The guest supervisor proves
the composed protocol only on the networkless, single-kernel fixture.
It does not control arbitrary privileged users or external automation,
enumerate another mount namespace, qualify native macOS, or establish
production ingress/callback handling. Before considering live wiring,
independently qualify a trusted host supervisor and private unit that
hold enforceable storage and admission exclusion across controller death
and every normal, manual, privileged and external write path. A prior
probe result, a lease file alone, or reacquisition cannot replace that
proof. No serving-host access, deployment, provider, payment, learning,
Stripe or release-tag activity was used for this adapter.

## Standalone Linux Supervisor Qualification

**RELEASE HOLD.** [Viber LOCAL TOOLING GO 7666125251](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666125251).
Base `d83cbea803c279c8a061252d4a27e120043447bf`. The accepted adapter and
transaction stay unchanged. The standalone executable is fixed to the
networkless systemd guest's root-owned tool installation, app, plan,
unit names, interpreter, lease and readiness service. It accepts only
enumerated fixture operations and is not a sudo rule, remote endpoint or
ordinary dispatch option. No application, launch script, deployment,
production unit or account configuration is installed by the change.

The trusted supervisor closes the existing positive admission grant
under the admission lock. Original boot, host, protected configuration,
mount view, tool/dependency installation, app/spool/lock identities and
admitted invocations are authenticated and retained. Separate seal and
transaction processes verify that original intent. They reject a stalled
invocation, missing completion evidence, a substituted grant or lease,
unrecognized descriptor coverage and a changed runtime. Freezing sets
the disposable DB and its parent to the probe's read-only modes; absence
of equivalent operating-system enforcement is not a successful seal.
The unchanged adapter performs backup, application, identity, asset and
journal checks. No rollback or reopen on missing proof; the fixture
requires a separate, protected reopen authorization. A crashed or
partially reopened epoch is not automatically reinitialized.

### Owner Review Before Any VM Installation

- Replace the last-recorded shared operator/web/payment write-and-replace
  boundary with a trusted installation and protected DB/sidecar parent.
  Inventory the actual VM checkout, virtualenv/dependencies, dotenv and
  service files, then move privileged control code and credentials out
  of operator-writable ancestry. Give the web and payment writers named,
  non-login service identities and no uncontrolled execution/DB access.
  Install a private, separate read-only probe; do not run arbitrary
  application or operator-controlled commands as root.
- Require a separately approved maintenance window and reversible
  transition plan for ingress, web, payment timers, and manual/external
  writers. Verify callbacks, missed triggers and eventual catch-up.
  Inventory/revoke conflicting sudo, root/SSH, cloud and automation
  rights during the window and audit the named break-glass authority.
  Root can defeat the guest controls; if this authority is unbounded,
  stop. The guest has no real WAN, provider, host mounts or unknown
  external ingress. Keep the last verified backup, exact previous
  service/ownership bindings and rollback identity, and prove recovery
  before granting write access again. The single-boot proof does not
  carry across reboot or mount changes.
- Canonical local/macOS remains separate: its operator-owned service
  and storage ancestry, launcher with write-capable startup stages,
  and lack of systemd/cgroups prevent direct reuse. A separate reviewed
  trust boundary, launchd lifecycle and process/descriptor proof are
  prerequisites. No live access or changes were made for this task.

## VM Installation And Rollback Plan

**PLANNING ONLY. RELEASE HOLD. STRIPE HOLD.** [Viber LOCAL PLANNING GO
7666747602](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666747602).
Exact base `820a0a72e73e85b08d1af66e3efb07fd7f9f60d2`. This is one
proposed topology and an owner decision record, not runnable instructions.
Do not install the guest executable on a serving host. Keep the last
recorded serving baseline `release/2026.12.12-3` /
`cb1b89edb48a25a9213c45cd818cd1e5ad619a4d` on both environments, the
actual runner `0052f73dadf872855fac8794df1850747a89a8e0` and the held
application `38533041309454dc71e744d3682032f4727e8140` unchanged.
Historical attempt tag `release/2026.12.12-4` is immutable. Any future
infrastructure cutover serves the existing application, not the held change.

### Evidence And Current Layout

- **Verified then, not rechecked now:** the accepted [December 12 metadata
  inventory](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664397806)
  found the VM app at `/home/pitergarcia/airbnb_agent`. The same SSH
  operator UID ran `mladis.service` Gunicorn at `127.0.0.1:8000` and
  owned the SQLite file (0644), app directory and parent (0755). UID
  ownership granted content **and directory-entry replacement** rights.
  Caddy, a separate UID, served 80/443. The payment timer was enabled;
  its same-UID oneshot was idle. Sidecars were absent in one sample;
  journal mode and transaction state were not determined. Most process
  descriptors were not observable. Prior [effective binding
  evidence](https://github.com/pzg8794/MLADIS/blob/42be1b140b2dff8ea6fbc08b2d45877712fd22f4/docs/qa/ops.release.migration_capable.md)
  recorded no loaded maintenance route, a 90-second stop budget,
  control-group termination and no explicit Gunicorn graceful timeout.
  The loaded config and any equivalent ingress path may have changed.
- **Pinned source, not a runtime claim:** `docs/live-vm-deployment.md`
  and `deploy_mladis_vm.command` at `0052f73` reference the home
  checkout, its venv/dotenv and systemd. The normal deploy also installs
  dependencies, migrates, syncs login configuration, provisions and
  collects static; it is not this cutover or its inverse. Pinned
  `mladis-payment-lifecycle.timer` uses `OnBootSec=2min`, a five-minute
  completion-relative interval, a 30-second random delay and
  `Persistent=true`; the oneshot runs `process_payment_lifecycle`.
  These declarations are not a callback replay or catch-up guarantee.
  Pinned Django defaults SQLite, media and collected-static paths under
  the app; the backup script has environment overrides and the verifier
  checks archive contents against canonical runtime paths. The restore
  script moves/replaces SQLite and media; it is not the default rollback.
- **Unknown:** effective root/sudo/polkit and all login/impersonation
  rights, other-user and root schedules, mounts/aliases/namespaces, complete
  descriptor coverage, cloud/CI/external automation targets, responder
  imports, effective ingress suffixes and bypasses, media write paths and
  callback survival. No claim of no other writers. The independently
  [accepted guest evidence](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666747602)
  establishes process-restart recovery on one boot under constrained guest
  identities. It did not install a host supervisor, qualify production
  private ingress, exercise real payment processing, or prove reboot recovery.

### Proposed VM Boundary

Names and paths below are proposed, not installed. Root and cloud
break-glass are trusted authorities within an explicit owner-approved
window, not identities that filesystem permissions can constrain.

| Existing path or authority | One proposed replacement and verification |
| --- | --- |
| Operator-owned app, interpreter, dependencies and deploy hooks | Put the unchanged application and exact collected static under `/opt/mladis/airbnb_agent`; protect all ancestors and parents. Put the pinned standalone supervisor in `/usr/local/libexec/mladis`, with an independently pinned trusted interpreter and dependencies under `/opt/mladis/tooling`; put the app interpreter/environment under `/opt/mladis/runtime`. Root owns deployment inputs; no operator or service identity can rename a parent or alter executable, Python import path, libraries, unit/install scripts or artifacts. No root execution of Django, operator-provided modules, hooks or arbitrary environment. Verify permissions, code hash, interpreter resolution and dependency manifest before invoking a tool; the ordinary home checkout stays inactive and must not supply executable inputs. |
| App-local SQLite, sidecars and media | Put the single authoritative `db.sqlite3` and its rollback journal/WAL/SHM under `/var/lib/mladis/data/sqlite`, and media under `/var/lib/mladis/data/media`. Root owns the ancestors; only the supervised writer group can modify the two leaf trees during open service. Proposed SQLite leaf: root:writer 2770, DB 0660 when open; root:probe 0750 and DB 0440 while frozen, no writer group or additive ACL, and no unresolved sidecars. The probe gets only the reviewed read access needed to validate existing media; never its write right. A writer may have directory-entry rights at the SQLite leaf while open, so writer identity is strictly confined to admitted jobs; stop on unexpected inode/path changes and recheck single authority at every transition. No app-directory write grant, symlink compatibility shim, second writable database, writable bind alias, or concurrent mounts of the old and new stores. |
| Existing Gunicorn, payment service, operator SSH and credentials | Keep known service identities/names as a reversible migration plan, but use separate non-login `mladis-web`, `mladis-payment` and `mladis-probe` principals and a reviewed common writer group only for normal web and payment. A named non-root coordinator can observe state and request fixed actions, but has no writer shell, DB/parent, key/env or unit writes. Put root-owned secret configuration in protected `/etc/mladis`; deliver only the required values per service, no world-readable dotenv, no provider credentials for the probe. Prove the probe still exercises the pinned app and settings. Retire old worker and operator write/replace access, including inherited sessions, host aliases and indirect automation before a new positive grant. |
| Caddy, direct origin, and readiness | Keep public TLS and apex/alias behavior. In the proposed topology Caddy gates every route to Django, including GET, admin, API, auth and callbacks. Use a permission-bound Unix socket for normal origin, limited to the reviewed Caddy/unit identities, with application admission checked at the actual writer boundary; prove no alternate TCP listener, proxy, tunnel, host-route or service-start path reaches a writer. The private Django unit is separate, binds only a dedicated loopback port under a protected source/UID, is not routable by Caddy, and permits only the trusted probe path; loopback by itself is not access control. Pin unit identity, executable, environment, process/cgroup/socket and negative reachability tests. No provider egress from readiness. |
| Timer, direct jobs, file copy/import/restore and external automation | Gate the payment **service and direct/manual launch**, not just its timer. Gate approved management/import/LEARN-labelled work, sync/rsync, backup/restore and external jobs by fixed job identity and audited admission; no new learning jobs here. Map callers to host/account, exact target, permissions, cadence, in-flight work and closure evidence. Retire unapproved routes, workloads and service launch/impersonation rights; a disabled timer is not proof. Backup reads only via a pinned approved verifier; restore is separate break-glass recovery with no concurrent writers. |
| Authority, lease and recovery evidence | Persist on the VM disk in `/var/lib/mladis/release-control`, root-owned 0700; 0600 independent intent, lease, authenticated drain, plan, journal and completion records or equivalently protected contract-validated locations. Separate low-information public admission status from private evidence. Use atomic publication, fsync of file and parent, original boot/host/mount/identity binding, and one fixed coordination lock per transition. Protected backups in `/var/backups/mladis` with private archive and receipt and a verified off-VM copy before proceeding. Coordinator uses enumerated operation IDs and reviewed manifests; no caller binaries, paths, units, env, secrets or generic sudo. Bind owner approval and exact evidence for reopening. Audit named break-glass access out of band; remove conflicting rights, invalidate the seal on any break-glass change, and keep the grant closed if exclusive authority cannot be established. |

**Integration is not drop-in.** At the exact base, the standalone supervisor
rejects non-loopback networking, binds fixture paths and UIDs, and assumes
both writers are active at closure. The existing adapter requires canonical
`APP/db.sqlite3` with frozen APP/DB owner, group and modes; the probe checks
canonical Django, dotenv and static bindings; the backup verifier expects
the APP-relative DB/media identity; the transaction stores its journal
under `APP/.mladis-code-only`. Separating mutable storage therefore needs
its own reviewed runtime descriptor, root-trusted host profile and narrow
binding changes **later**: explicit canonical non-symlink DB/media/config/
interpreter and backup paths, staged unprivileged settings and matching
backup manifest/receipt, and a protected same-filesystem journal/scratch
contract. Prefer keeping the transaction journal at the protected app
path unless a reviewed change preserves atomic same-filesystem replaces;
record its identity in the separate durable control store. Preserve exact
app snapshots, ownership, identity and held app pair, journal MAC, lease
continuity, freshness, hashes, static served checks and strict normal
dispatch. Don't weaken or route around a refusal. Rehearse rejecting old
and alternate aliases, untrusted code/imports, mis-bound services, stale
backups, reboot, missing evidence and a crash at each state boundary.

### Drain, Recovery And Payment Safety

1. Close positive grants before inspecting for idleness. Sequence Caddy
   maintenance, origin/application admission, timer/service and manual
   gate closure under fixed coordination; emit the maintenance response
   (503, no-store, reviewed Retry-After) without sending the request to
   Django. A request or job that already acquired admission is **admitted**,
   even if its transaction starts after closure. Record each original
   web/payment invocation epoch, supervisor slot, cgroup and accepted
   work. Cover **idle**, concurrently **starting/queued**, **active**,
   **stopping**, failed and later-gated starts. Idle requires verified
   closed admission and no admitted slot/queued execution, not a successful
   service result. Active/starting work requires positive outcome evidence
   keyed to the same invocation and admitted jobs, including genuine
   completion and descendant exit. A later skipped start or current status
   cannot prove the original invocation succeeded.
2. Use reviewed graceful Gunicorn retirement and let admitted payment work
   finish within the owner-approved window. The last observed service stop
   timeout and guest timings do not set that window. Reconcile database
   process and descriptor/mapping inventory across all writer descendants,
   namespaces and aliases; enforce frozen storage and repeat the scan.
   Any unexplained writer, incomplete scan, unresolved journal state or
   forced retirement is HOLD, not graceful completion. Do not discard
   sidecars or force a checkpoint to manufacture quiescence. The sealed
   DB/media baseline is taken after legitimate admitted work has retired.
3. Recovery by a new process on the same boot requires the original
   authenticated grant, admission/drain proof, lease, exact plan and
   journal, unchanged storage identity, original protected backup, and
   write-denied readiness. Reboot, epoch or mount change, missing journal
   provenance, unexpected source/DB state or a new lease in place of a
   lost one means **stay closed**. Preserve original evidence durably and
   require a separately authorized dataset/identity reconciliation. On
   boot, default closed for writer services, direct commands and ingress
   unless the next open has actually been approved and verified. No
   automatic recovery by minting a lease from current observations.
4. Handle the gap after the release journal is removed but before the
   supervisor's completion record is durable as **committed status
   ambiguous**. Do not rerun forward or assume the orphan is an
   interrupted journal. Prove exact immutable plan, authenticated prior
   state, installed side, lease, identity, backup and private readiness
   under independent review before any corrective completion record.
   Partial restoration of permissions before the positive grant also
   stays closed. Recheck and reconstruct the freeze under the original
   proof only if continuity can be established; if access/identity drift
   makes continuity unknowable, retain evidence and stop. A separately
   authorized reopen publishes a positive grant only after permission,
   source/data, unit, identity, journal and health checks. Then supervise
   web, timer and manual reopening in separate, observed stages.
5. A maintenance response is **not** acknowledgement of a payment
   callback and does not prove delivery or eventual retry. No callback
   sandbox, webhook query, replay, real reconciliation or provider action
   is approved here. Before any window, the owner must approve a
   provider-specific evidence plan for retry horizon, duplicates, delayed
   events and held authorizations; otherwise HOLD. During a future
   cleared window, record outage boundaries, expected timer ticks and
   classified ingress outcomes without storing payloads or secrets. After
   reopening, reconcile redacted delivery/job evidence and authoritative
   MLADIS booking/deposit/payment status separately; queue blind spots,
   duplicates and discrepancies for owner review. Only separately
   authorized idempotent remediation, never auto-replay or charge because
   a timer tick was missed. Keep payment/manual admission closed until the
   applicable return gates are cleared.

### Installation And Rollback Decision Matrix

No stage below is authorized now. Record previous unit files/drop-ins,
enablement, listeners/route bindings, ownership/ACLs/mounts, runtime
identity, source/static and secret-file metadata in protected evidence;
retain old targets and their reversible bindings, not private bytes in Git.

| Stage | Proof before change and verification after | Abort or inverse |
| --- | --- | --- |
| 0. Offline staging and rollback access | Owner approves scope, tested out-of-band access, designated installer/reviewer, no unrelated app delta, exact reviewed version and rollback bindings. On disposable fixtures verify checksums, ownership, privileges, source/probe compatibility, namespaces and all inverse paths. No serving staging until separately cleared. | Unknown invocation rights, ingress or aliases, unreviewed artifact, unavailable rollback access or elapsed stop budget: no live change. Quarantine staged components only. |
| 1. Close traffic and scheduled/manual admission | Record all effective entrypoints, released identity and service/timer enablement; open window with audited break-glass controls. Apply reversible maintenance and positive-grant shutdown. Deny direct origin starts, blocked HTTP routes, new jobs and timer/manual races without touching admitted work. Measure closure. | If any request reaches Django or writer is not attributable, keep maintenance/denial active. Revert only exact fence configuration in a separately authorized return to the unchanged legacy runtime, after admitted work reconciles. Do not resume on uncertainty. |
| 2. Drain, seal and capture private backup | Observe original invocations, drained work, cgroups, descriptors/maps, modes, single inode/aliases, DB/sidecar state and exact identity. Record sealed window, capture a fresh consistent SQLite + media backup and private receipt using reviewed tooling. Independently verify protected copy, hash/size, manifest/runtime match and detached SQLite integrity. Preserve dotenv/config/modes/source/identity separately; don't ship private keys/data in evidence. | No identity/storage move or activation on stale backup, partial archive, unavailable off-VM readback, integrity/sidecar uncertainty or forced stop. Keep closed; return to unchanged legacy bindings only after exact protected recovery readiness. Never use the old generic restore to clear uncertainty. |
| 3. Stage protected layout and cut over at baseline | With legacy writers stopped and trusted rollback point verified, stage the new known identities/paths, move or copy only from the sealed dataset, and give write access to at most one dataset (none during switch). Compare contents/media, ownership, aliases and exact existing app/config/static/identity; preserve old originals inactive. Install pinned unit/admission and credential bindings without invoking migrations, provisioning or normal deploy. | Before any possible new write, and only with proven continuity, revert paths, service definitions and modes to the exact previous bindings under maintenance; verify intact original data and exact baseline. If a write may have occurred, use stage 6 fail-closed handling instead. |
| 4. Private readiness and completion | No normal writer running. Verify observed private unit process and exclusive socket, platform/plan/receipt/journal and no-write authority. Exercise exact Django compatibility, health, homepage, essential static hashes, repeated DB/media checks and negative writer attempts, without provider egress. Retain completion and separate reopen authorization. | Private readiness or proof failure: stop isolated service, preserve journal/evidence. Roll back bindings/source only under original proof and repeat readiness, or stay closed. Boot loss or ambiguous completion: use reviewed recovery described above, not automatic retry. |
| 5. Guarded reopen and controlled service return | Only after stage 4 and explicit OK: verify no pending journal, durable completion, audited exception state, exact baseline and expected permissions. Restore least necessary writer rights; keep grants closed through partial steps. Supervise staged web/ingress return with observe-only checks, hold payment/manual writers until their coverage and approved reconciliation plan are intact. Track route health, endpoints, DB authority and backlog. | Missing check or unknown writer: deny new work, preserve logs and drain newly admitted work. Do not revert rights or config over a live writer. Unclear post-reopen write history takes stage 6, even if stale copy still exists. |
| 6. Installation rollback after possible writes | Establish a **new** authorized closure and drained snapshot of the current authoritative DB/media; prove preserved data and reconcile control/financial outcomes before exact legacy app/service bindings can be reintroduced with the current dataset. Record owner approval for any rollback compatibility gap. Application code rollback is a distinct release transaction under its own authorization and original journal/lease where applicable. | Never overwrite current data with the pre-window backup after legitimate writes may have occurred. If binding reversal cannot retain the newer authoritative state or writer exclusion is uncertain, keep closed and escalate. A destructive data restore is last-resort recovery for separately proven loss/corruption, not installation rollback. |

### Approval Checklist And Next Gate

- [ ] **Owner authority:** designate installer, independent verifier,
  break-glass holder and callback/reconciliation owner. Approve exactly
  which sudo/polkit/cloud/SSH rights, sessions, keys and jobs must be
  bounded, how they are audited/revoked during the window, and how the
  old access is recovered without restoring uncontrolled write rights.
- [ ] **Separate metadata-only authorization:** obtain redacted VM
  path/stat/ACL, mount and symlink/inode provenance; unit effective
  properties/drop-ins/enabled state/sockets/cgroups and runtime version;
  loaded ingress route/alias/firewall and control-plane target inventory;
  root/other-user schedules and execution rights via owner-approved
  reports or attestation, plus current external/responder job owners and
  targets. Do not inspect secret-bearing env, connect to SQLite, hit app
  endpoints or elevate implicitly. Record incomplete scope as UNKNOWN.
- [ ] **Maintenance and payments:** rehearse timings for closure, web and
  job drain, data verification, private readiness, inverse and reopening
  using representative synthetic database/media sizes and multiple
  timings (including stalled/late job and reboot). Record duration
  distribution, owner-approved maximum downtime and mandatory abort
  deadline reserving the measured reversal budget; do not extrapolate
  fixture milliseconds. Approve traffic notice, independent recovery
  access and provider-by-provider callback evidence/coverage before a
  future maintenance window. No invented ETA or promise of retry.
- [ ] **Canonical local first for application deployments:** December 12
  observed the macOS operator, loopback workers and tunnel under the
  same identity with a writable storage parent. At `0052f73`,
  `run_mladis_live.command` can migrate and run `sync_socialapps`
  before starting Gunicorn/runserver. Require a separately reviewed
  launchd trust boundary, non-login service and read-only probe,
  independently protected data/control/credentials, true full writer and
  descriptor accounting, backup and rollback, tunnel **and direct** origin
  closure. Linux proof does not qualify this lane. Do not use the VM plan
  for a VM-first app retry. When both are independently qualified and a
  future exact app release is separately cleared, verify fresh protected
  backups on both; launch canonical local first, verify exact identity,
  modes, health and remaining scope, then and only then consider VM under
  the same reviewed application identity and verify parity.

**Recommendation:** independently review this design and authorize one
**offline installation/rollback rehearsal** of the split executable and
storage layout with the same app baseline. Prove adapter compatibility,
idle/starting/active invocation attribution, reboot/commit-gap recovery
and pre-/post-reopen reversal without stale-data restore. Do not install
or retry either serving release. Separately authorize the metadata-only
checks above before considering an owner-approved maintenance window.
Unknown live privileges/external writers, real ingress/callback coverage
and native macOS remain release blockers.

## Offline Split-Layout Installation And Rollback Rehearsal

**RELEASE HOLD / STRIPE HOLD.** [Viber LOCAL GO 7666859491](https://github.com/pzg8794/Viber/issues/3#issuecomment-7666859491).
Tooling base `01670b77cbc91633011d0478b1fffdadfd4e6fb9`; application
under test only `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d` /
`release/2026.12.12-3`. Test harness and this ledger only. The
standalone supervisor, adapter, release journal and normal dispatch were
not changed. No target application candidate, release, live binding or
provider lifecycle was executed.

### Per-Stage Disposition

| Plan stage | Result and boundary |
| --- | --- |
| 0. Offline staging | **PASS in guest.** Network-isolated systemd, dedicated ext4 virtio disk, separate non-login principals. Existing app bytes and identity, trusted interpreter/dependencies, protected evidence, SQLite and media verified independently of the old operator's shared write access. Synthetic-only initial Django schema and static fixture setup, no cutover migration. Dataset 1,839,104 DB bytes and 917,525 media bytes before writes. |
| 1. Close admission | **PASS in guest; live ingress UNKNOWN.** Actual loopback origin rejected closed requests, drained a request admitted before closure and stopped gracefully. Synthetic systemd timer/oneshot and manual start covered idle, ordered queued, active, failed and later-gated outcomes. Journal history of the original invocation established completion, not a later service result. |
| 2. Drain, seal, backup | **PASS in guest.** Checked units, scoped writable FD/shared-map coverage, no unresolved sidecars, single inode and write denial. Captured and verified a private synthetic archive and receipt using the original legacy check. The receipt survived both inverses unchanged. Same-disk archive only; off-VM production backup and risk remain outside this rehearsal. |
| 3. Split storage cutover | **PASS for the installation fixture; unchanged release adapter BLOCKED.** Same-filesystem moves, not a second writable dataset. Probe and writer paths are explicit; operator/coordinator cannot replace DB/media, grant or protected config. Aborted pre-write cutover and verified exact baseline bytes, identity and legacy service/storage bindings under maintenance. |
| 4. Private readiness and completion | **PASS for the fixture; production binding BLOCKED.** Actual read-only Django/Gunicorn health, homepage and served JS/CSS hashes in legacy/split/legacy, with frozen DB/media and explicit fixture-only settings. Missing completion did not imply permission to reopen. |
| 5. Reopen and synthetic writes | **PASS in guest.** Separate positive grant after synthetic authorization; actual service refused admission between permission restore and grant. Committed insert/update/delete in SQL and media. Synthetic callback/job trace observed two unique events, deduplicated the replay and flagged a missing event without replay. No finding about real provider retry/delivery. |
| 6. Post-write inverse | **PASS in guest.** Reclosed, checked original job dispositions, drained and reversed the bindings using the current authoritative data, **not the old backup**. Exact DB bytes, logical SQL and complete media hash inventory matched pre-inverse state. New/edited items survived, deleted items stayed absent, and the unchanged legacy baseline identity/health and sole authoritative dataset were verified. An unexpected second DB entry caused refusal before moving either dataset, with admission still closed. |

Private readiness uses a root-owned, fixture-only settings module that
imports the exact `config.settings` and supplies the relocated SQLite
read-only URI and `MEDIA_ROOT`, plus in-memory mail. The module does not
alter app files. Its loopback response runs with a distinct probe UID,
without provider credentials; direct SQL, raw file/sidecar and media
writes are denied. The guest uses Git-derived source hashes, real
systemd and role-scoped synthetic service operations, not the production
installer or a guest transport for live authority.

**Exact unchanged refusals:** The standalone executable seeks its
original hardwired `/fixture/work/standalone` instead of the split
layout. `FencedSystemd.runtime_fact()` refused the protected app's
0755 mode and, in a separate restrictive-mode negative check, the
missing `APP/db.sqlite3`. `verify_backup_receipt()` refused a receipt
outside `APP/runtime_backups`. `hold_fence()` refused the baseline-only
installation operation (no exact authorized app pair for a release).
These are observed checks, not repaired by symlink, mocked verifier, or
application patch. `Runtime.preflight`, the backup manifest's
APP-relative media/DB assumptions and exact journal placement still
need reviewed compatibility; the fixture uses neither a new release
journal nor a deployment override.

The guest killed real fixture child controllers at staged and completion
boundaries and during permission restoration. Files and grants were
checked after death; separately authorized continuation happened only
in the test. These checkpoint injections are not claims of recovery
from a half-completed compound rename or the real release-journal
completion gap. A second disposable boot with the same ext4 disk
checks retained evidence and a different boot ID with admission closed,
no new lease and preserved current dataset; no continuity of a live
lease across a reboot is inferred. Guest measurements are not a
maintenance-window commitment. Retain failed setup and kernel transcripts
with the exact final run and ordinary regression results.

Exact final run: Debian 13 ARM64, Linux 6.18.60, systemd 257.13,
Gunicorn 27.0.1, Django 5.2.20. The install/inverse case passed in
37.221 s; the separate boot readback passed in 0.169 s. The observed
pre-write and post-write inverse intervals were 6.231 s and 5.758 s
including matched legacy guest readiness, not thresholds. Earlier
fixture permission, supervisor-path/result assertions and virtual
kernel faults were retained. The accepted final runs use one virtual
CPU, a fresh persistent guest disk and the same pinned application.

**Next prerequisite:** independently review a **minimal explicit
path/binding contract** for canonical app, SQLite/media, trusted
configuration/interpreter and backup receipt paths, while preserving
same-filesystem journal and verified runtime identity guarantees.
Do not implement it here. Native macOS, canonical-local-first
application sequencing, privileged/external authority, actual ingress
and callback reconciliation remain separate gates. No serving-host
access, release tags, live installation, deployment, real payments,
provider activity, learning or Stripe work.

## Protected Split-Path Binding

**RELEASE HOLD / STRIPE HOLD.** [Viber LOCAL TOOLING GO
7667403347](https://github.com/pzg8794/Viber/issues/3#issuecomment-7667403347).
Base `b1bdb9d9dd44321b1e35b1a8e4ddbe987388d768`. Scope is the
four-file binding/test/QA change only: no installation or new entrypoint,
ordinary dispatch, application, release profile or transaction changes.

### Contract And Trust Boundary

- The only split topology is a frozen descriptor selected by the trusted
  split guest supervisor, not CLI, environment, plan, or arbitrary
  paths. App, SQLite, media, dotenv, exact fixture settings composition,
  interpreter/dependencies, backup directory/receipt, private unit/UID
  and staging are separately pinned. No symlink compatibility aliases.
  The app stays on its protected path; its journal and scratch stay on the
  same filesystem. The split mode checks the actual SQLite parent and
  media freeze, not legacy APP-as-DB-parent permissions.
- Original authenticated intent captures descriptor, mount, device/inode,
  configuration, dependencies and effective unit observations. The
  authenticated drain and retained lease carry the frozen SQLite identity
  and byte hash, sidecar absence, media directory/file identities and
  manifest. The existing transaction journal authenticates that exact
  lease with the existing MAC and schema. Fresh execution must validate
  the original prepared record. Observations reject permission, ACL,
  symlink, hard-link and known alternate-dataset changes in the guest
  topology. No claim about arbitrary privileged users or an unobserved
  host mount namespace.
- Split receipts keep the legacy age, integrity, checksum, length, paths,
  ownership and sealed-window checks. They additionally require the exact
  split runtime paths and commit in the archive manifest, and require the
  copied SQLite bytes and full media inventory to match the seal. The
  fixture takes a byte-preserving copy only while all writers are
  excluded and no sidecars remain; this is not a new backup producer.
  Receipt/archive identity is retained and rechecked across transaction
  checkpoints and authenticated on recovery. No restoring of data by
  this adapter. Legacy receipt defaults are unchanged.
- The unprivileged compatibility check loads the protected synthetic
  settings module and dotenv, checks exact interpreter, SQLite/media/
  static settings and module origins, and runs the real Django/schema
  checks using staged application files and the sealed read-only DB.
  The real private systemd service supplies loopback health, homepage,
  and served JS/CSS checks. Normal writer units are unchanged by the
  adapter, and the split rehearsal supervisor cannot reopen them.

### Verification Boundary

Only the previously reviewed `agent-prompt-3853304` pair is used for
forward/rollback: baseline `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`
and reviewed `38533041309454dc71e744d3682032f4727e8140` with the
test-only identity. A baseline-only installation is not a release. Use
the actual transaction, private service and retained lease; compare
frozen SQLite/media and original writer observations before/after.
Fault injections exercise bad served JS, missing/altered evidence and
observations, phase-specific negative cases and a parent-driven real
SIGKILL after durable identity advancement. Preserve any earlier
fixture failures and report total tests and skips separately.

The exact runtime and test bytes passed the split end-to-end guest test
(1/1, 181.396 seconds). Forward, explicit rollback, failed served-asset
readiness and fresh-process recovery after actual controller SIGKILL
all used the bound database and media and the original supervisor proof.
The test also verified that lost proof after private activation stops
commit, that altered journals or a missing lease block recovery, and
that data, writer observations and closed admission survive recovery.
The exact ordinary macOS release and integration retest passed 25/25.
An earlier unit-name collision and a separate pre-test Linux guest
kernel fault are retained in protected QA, not counted as passes.

**Remaining prerequisite:** separately review a persistent, owner-approved
VM supervisor installation and boot/admission binding that can prove
complete writer coverage before enabling this adapter. This change does
not qualify compound installation moves/recovery, live boot behavior,
external/privileged writer control, ingress/callback reconciliation or
native macOS. Canonical local remains first for a future authorized
application deployment. No serving-host activity, installation,
deployment, tags, provider, payment, learning or Stripe.

## Persistent Writer Admission Across Reboot

**Isolated qualification only. RELEASE HOLD / STRIPE HOLD.**
[Viber LOCAL GO 7668010464](https://github.com/pzg8794/Viber/issues/3#issuecomment-7668010464);
exact base `c8521d4f2c60c5b5b086b19252ab9938555a4d32`. Test and QA
changes only. The original application pair, runtime, supervisor,
transaction engine, profiles and ordinary dispatch are unchanged.

### What Was Exercised

- A networkless Debian 13 ARM64 guest booted twice with the same ext4
  disk and different kernel boot IDs. Protected unit definitions and
  actual web/timer enablement persisted on the disk. The guest init
  exposes those definitions to systemd before PID 1 starts; only the
  boot gate creates a volatile boot marker, never authorization.
  Both writer services require that gate and have a per-start
  `ExecCondition`; the scheduled service uses the same check as a
  manual start. The synthetic payment job has no network dependency.
- Missing, tampered and expired startup evidence skipped real service
  starts without starting writer processes. A protected first-boot
  fixture grant let one web request and one synthetic payment job
  finish. The original supervisor captured their invocations and
  sealed their drain. A real controller SIGKILL left the authenticated
  pending journal after the exact target identity write. A fresh
  process verified the journal on that original boot. Late start and
  restart remained denied, including when the fixture supplied an
  old positive legacy grant to model a stale input.
- On reboot, systemd queued the enabled web unit and the timer
  attempted the synthetic payment unit before the test initiated
  manual starts. Both rejected the old startup evidence; manual
  starts and restarts did too. Brief writer-group reassignment of an
  outer directory did not thaw the SQLite/media leaves. No writer
  PID, writable DB/media descriptor, writable sidecar, new file,
  or public writer listener was observed. Actual private Django
  health, homepage and served assets passed under the read-only
  binding with OS write denials verified for operator, writer and
  probe identities.
- The original journal, authenticated intent/drain/prepared record,
  retained lease, configuration and release identity retained their
  exact file evidence. The authoritative SQLite and media retained
  their content hashes, protected inode/owner/mode facts and no
  sidecars. The existing supervisor refused recovery and prepare
  with `original admission context changed`, refused to manufacture a
  replacement admission epoch, and refused split reopen. The private
  readiness pass does not authorize acceptance of the incomplete
  release. The pending journal and old lease remain evidence, not
  valid current authorization.

### Result And Boundary

Two-boot acceptance: first boot 1/1 (39.373s), reboot 1/1 (14.759s);
no skips. Existing split binding regression: 1/1 (169.208s), in a
separate Linux disk with the same shared fixture helpers; no skips.
Ordinary release/integration tests: 25/25 on macOS, no skips (17.285s).
Early guest kernel, journal-socket mode, and offline
wait-online harness failures are preserved in the protected evidence,
not counted as passes. These timings are not a live downtime estimate.

**Next prerequisite:** independently review a distinct post-reboot
maintenance recovery procedure that reconciles the pending journal
against preserved data before any new, explicitly authorized writer
admission. Do not replay or recreate the old lease. This test does not
qualify the actual VM boot installation, native macOS, privileged or
external writer coverage, or ingress and payment callback handling.
Preserve canonical-local-first order for any future authorized release.

## Post-Reboot Maintenance Recovery

**Guest only; RELEASE HOLD / STRIPE HOLD.**
[Viber LOCAL GO 7668745505](https://github.com/pzg8794/Viber/issues/3#issuecomment-7668745505),
base `84eb47c469a186a7e27a2a315a9a4f3dd45dd815`. No ordinary
dispatch, runtime, transaction, supervisor, profile or application changes.
The separately invoked recovery path has no release or admission command.

### Recovery Contract

1. Take the existing release and supervisor admission locks in the
   original order. Authenticate the old intent, drain, prepared lease
   and exact pending journal. Check the plan/profile, journal MAC,
   captured identity, known source/mode states, and original backup
   bytes against the old authenticated record. The historical backup
   is not a fresh backup. Never reuse the old lease for execution.
2. Require a separate authority and time-bounded permit for one action,
   current boot, original boot, plan and full journal digest. The permit
   pins the protected boot marker, deny gate, startup evidence and real
   unit configuration. Recheck stable authenticated context; exclude
   only scoped boot facts (boot ID, volatile mount IDs and fresh
   root filesystem inode facts) while matching persistent inodes,
   hashes, modes, dependency content and unit definitions. Verify
   blocked service starts, empty current writer cgroups, no writable
   descriptors/mappings, exact protected SQLite/media seal and no
   sidecars. Record the old positive grant as historical evidence,
   then force closed under both locks.
3. Take a new protected backup of the sealed authoritative dataset,
   match its manifest, complete media inventory, SQLite bytes and
   integrity, and hold the archive identity throughout recovery. If
   the dataset or current exclusion differs, refuse to restore code;
   never use either backup to overwrite database or media.
4. Save an exact protected copy of the pending journal, restore only
   its authenticated starting source and identity, and run private
   Django checks under the existing read-only runtime binding. The
   archive, journal, production writer state and identity are
   rechecked around writes and readiness. Publish a separately
   authenticated disposition and verify it *before* retiring the
   pending journal. A missing journal alone is not completion.
   Same-boot fresh-process continuation is allowed only under the
   identical current authorization and retained evidence; another
   boot or expired authorization fails closed.

**Limits:** The authorized fixture tests interrupt the original forward
at the source and identity boundaries; interrupted rollback is not part
of this fixture qualification. A further reboot during maintenance is
not treated as a continuation of its permit. Live service mappings,
host privilege/external automation, native macOS and maintenance/
callback reconciliation are not qualified. No writer grant is minted.

Guest result: both two-boot scenarios passed (identity: 41.510s then
49.383s; partial source: 39.513s then 56.231s). A new controller resumed
after real SIGKILLs at the restored source, identity and disposition
boundaries. Negative checks rejected unknown source/identity, missing or
tampered journal, lost current gate, and missing, expired, wrong-action
or previous-boot permits. Ordinary macOS release/integration: 25/25
(15.969s). Earlier fixture or host-backed guest failures remain in
protected evidence.

**Next prerequisite:** Independently review an admission-only procedure
that requires a verified recovery disposition and a separate owner
authorization. Preserve current data and keep admission closed until
then.

## Admission-Only Qualification

**Scope:** Viber LOCAL GO `7669112320`; exact tooling base
`07e936db19ad43878d4205211d8600bbf9dd4cf0`; recovered starting
application `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`. The new
command is specifically for the networkless systemd split guest. It is
not dispatched by any existing release or recovery entrypoint. No changes
to the supervisor, runtime, transaction engine or application.

- **Prerequisites:** Require the original authenticated journal and
  retained lease as historical evidence, authenticated recovery
  disposition and backup, no pending journal, exact restored application
  and release identity, pinned units and dependencies, drained writer
  cgroups and no writable data descriptors. Verify the sealed data and
  private read-only readiness before changing modes.
- **Before publication:** Use a separate simulated owner key and a
  short-lived permit for this action, boot, host, recovered identity,
  disposition, storage and gate only. Durably consume the nonce before
  restoring the permitted SQLite and media groups/modes. Keep normal
  starts closed through all partial changes. If interrupted before a
  positive epoch, a new permit may continue only from verified sealed
  bytes and approved intermediate modes.
- **At publication:** Persist the verified permissions receipt before
  the positive epoch. A real systemd ExecCondition verifies the signed
  epoch, consumed permit, protected binding and current boot before
  starting a normal writer. The command does not start a service. The
  old grant remains closed; no original lease is regenerated.
- **After publication:** Never retry opening. Revoke durably, stop timer
  admission, drain the web and job units, verify stopped cgroups and
  writable descriptor closure, and refreeze the current dataset. Check
  SQLite integrity and retain newer rows and media; do not restore an
  old backup. A subsequent boot cannot admit any writer from the old
  epoch even if explicit revocation had not yet occurred.

**Guest results:** 6/6 phases across two three-boot runs. Both runs
used real SIGKILL at four admission boundaries: consumed permit,
partial storage mode restoration, completed permissions receipt, and
positive epoch. Actual Gunicorn and one timer job committed in the
successful run. In the failure run, the timer job exited unsuccessfully
after web changes had already committed; closing drained admission
without restoring old data. Both third boots rejected automatic,
timer and manual starts using previous-boot evidence; SQLite and media
matched the newer state. Separate Linux split binding regression: 1/1.
Ordinary macOS release/integration: 25/25.
An earlier fixture log-count failure and a Linux kernel fault were
retained, not counted as passes.

**Operational prerequisite:** Make an owner maintenance decision only
after reviewing native macOS parity, enforceable privileged and external
writer exclusion, protected runtime installation and persistent ingress,
and payment-callback downtime and reconciliation. Keep the canonical-local
first sequence and require explicit maintenance approval. This fixture
uses synthetic credentials, a synthetic job and test-only service bindings;
it establishes neither actual host coverage nor production readiness.
Release and Stripe remain on **HOLD**.
