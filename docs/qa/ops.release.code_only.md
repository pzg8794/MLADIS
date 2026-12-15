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

## Exact Guest Ratings Release Preparation

**LOCAL PREPARATION ONLY. RELEASE HOLD / STRIPE HOLD.**
[Viber 7669929202](https://github.com/pzg8794/Viber/issues/3#issuecomment-7669929202)
accepted application `860585d5b3adcc5281f309d4fe42d6b0082a6f8b` unchanged.
This tooling is a separate child of `0052f73dadf872855fac8794df1850747a89a8e0`.
Profile `guest-ratings-860585d` requires rollback
`release/2026.12.12-3` / `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d` and
only a direct, manifest-only child of the accepted application.

- Pins both complete 210-path application snapshots and exactly eight
  changed Git inputs. Replaces only `bookings/views.py`, `bookings/tests.py`
  and tracked JS/CSS in the runtime app. The canonical-local Git checkout
  also synchronizes the four reviewed frontend authoring files; their
  staged and unstaged contents must match the expected starting bytes.
- Reuses local worker provenance and reload checks. Preserves all
  approved narrower source modes, local identity and unrelated edits.
  When no collected static exists, verifies both source-served assets and
  rejects any collected shadow. The collected lane retains strict VM
  mode checks, verifies dependencies and both Django fingerprints,
  then switches the JS/CSS manifest mappings in one atomic write.
  JS: `app.54e70f04e2f3.js` to `app.9163abda9f2c.js`;
  CSS: `app.170bb6d94fc2.css` to `app.3d77fbd2d23c.css`. Independently
  generated Django fixture outputs matched both names and bytes.
- Keeps the normal private backup/receipt, lock, source/migration
  preflight, health, rollback and unfinished journal gates. Recovery
  restores the exact source, manifest, assets and starting identity.
  No migration, dependency installation or serving collectstatic.

### Isolated Verification

Exact plan and rejected drift, source-served and collected forward/reverse
activation, health failure, actual SIGKILL after individual static writes,
manifest/identity and during rollback, retained-journal tamper rejection,
fresh-process recovery and coherent bundle restoration. Chromium checked
the activated Django app in both fixture layouts at 1440/834/390 (home and
three stays, 24 checks). Fixture offline settings used signed-cookie
sessions and SQLite read-only mode; the normal runtime does not inherit
these fixture settings. Six unrelated edits, restrictive local modes,
strict collected modes, exact DB bytes/sentinel, media and config survived
the round trips. Existing guards did not change for other release profiles.

### Current Canonical-Local Readback

December 13: Read-only Git and process metadata, archived hash/mode
comparison and two static HTTP GETs confirmed the actual local checkout
and launcher-owned Gunicorn on release `2026.12.12-3`; 210/210 archived
application paths match the approved bytes and allowed modes. The live
JS and CSS are the unfingerprinted baseline bytes. The eight reviewed
paths are 0600 and clean; six unrelated tracked owner edits are present.
No collected static directory, pending release journal or SQLite
sidecar was observed. This does not establish exclusion of active or
future writers. No actual-site API, homepage or database access, worker
signal, protected backup, production host access or activation was made
under this preflight. Ratings still await deployment.

### Owner Decision Before Activation

**Keep HOLD.** The earlier
[host inventory](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664397806)
found shared writer/operator storage rights and unknown privileged,
external and alternate write paths. The Linux recovery/admission work
qualified a disposable guest, not canonical macOS or the VM. Public
ingress closure alone also leaves loopback and manual writers able to
enter. The regular summary endpoint can create an anonymous database
session even with tracking disabled; do not use it during a sealed
interval. Existing health/homepage checks are not proof of write denial.

Request one named, owner-approved maintenance and rollback decision for
this exact application/tooling pair. First authorize metadata-only
verification of the current local tunnel, direct loopback, writer and
DB/media identity and aliases; prove which launchd, operator and
privileged/external entrypoints can be denied. Separately confirm the
VM's Caddy/direct-origin, Gunicorn, payment timer/queued oneshot, manual
and privileged/external writer bindings, and the protected collected
manifest and assets (including any encoded variants). An unavailable
inspection or an uncontrolled writer is a stop condition. Do not base
approval on quiet endpoint hashes or an idle timer.

Before either activation, prove continuing ingress and writer closure,
drain admitted work and descriptors, show supported write-denied
readiness/recovery that does not restart normal writers in the sealed
interval, and verify fresh private, integrity-checked SQLite+media
backups and receipts for both starting hosts. Agree on callback
retry/reconciliation, quiescing and resuming the timer, acceptable
downtime, and exactly who can perform rollback or reopen. If current
controls cannot do this, approve or decline a separately scoped native
macOS/VM control installation decision; do not use this profile to
bypass the preservation gate. No installation is part of this task.

Only after separate release GO: create an unoccupied annotated release
ref for the manifest-only child; reverify the exact rollback; activate
canonical local first, verify identity/modes/data and paired assets,
and reopen only with clear journal and authorization. Check the actual
local ratings at 1440/834/390 and show the owner that site before any
production activation. Production requires its own cleared conditions.

## Cumulative Guest Ratings Restoration Preparation

**Packaging only. RELEASE HOLD / STRIPE HOLD.** Scope
`public.stays.guest_ratings`. [Viber's exact application acceptance and
bounded tooling GO](https://github.com/pzg8794/Viber/issues/3#issuecomment-7683783306)
pins `d851cfb308b2ddcd492fcdd74147c21e11276236` atop accepted aggregate app
`860585d`. The `guest-ratings-d851cfb` profile is a sibling of the existing
`guest-ratings-860585d` profile; both pin rollback
`release/2026.12.12-3` / `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`.
One eventual activation would take aggregate ratings and their restoration
together. No intermediate aggregate-only release is needed.

- Both exact 210-path runtime snapshots are pinned. The cumulative change
  has nine allowlisted Git paths: two Python files and paired JS/CSS at
  runtime; four existing frontend source files plus one new test locally.
  VM does not receive the new test. Local requires the test path absent on
  the base, preserves the prior paths' modes, installs the test as 0600,
  and removes it on rollback only when its candidate bytes and mode match.
  An unexpected owner file, staged path or journal edit is rejected.
- A deployment revision must still be a direct manifest-only child of
  the exact accepted app. No release manifest or tag was created outside
  the disposable fixtures. The former profile and source branch are
  unchanged as release baselines.
- The collected-static lane changes the two entries atomically; the
  uncollected local lane verifies compiled source bytes and refuses shadows.
  New collected names: `app.61b5b199affe.js` and `app.5602c0d7aa8f.css`.
  Expected collected SHA-256 values respectively:
  `502a7a47dee55c7b8011955b99f6d36dc0fd19562aa35d78ea2d5c675385a251`
  and `7b26b568819a4f5db54d00bb8fb0562f0020d6718285639beb39408866923b22`.

Focused isolated verification: 4/4 tests (three new-profile tests and the
prior profile's exact-plan check). The new profile exercised source-served
local and VM-style collected layouts, Django's independent fingerprint
oracle, exact-plan rejection, owner-file collision, stale-service failure,
forward, rollback, injected controller termination and fresh-process
recovery, mode and evidence tamper rejection, and unchanged SQLite/media
and owner edits. The disposable VM-style HTTP rehearsal substituted a
fixture Gunicorn lifecycle for the live systemd start/restart. The broader
accepted app/browser suites were not rerun. No host health was probed.

### Both-host metadata preflight and decision

Owner-authorized file/process/unit metadata only; no application requests,
database connections or data read, backups, service/file changes or
privileged actions. Both release identities, all 210 tracked runtime
paths and the checked starting bundle bytes matched `cb1b89e`; this does not
attest the running workers' HTTP responses. No pending release journal was
observed. Canonical local also matched the eight existing changed-path
modes/bytes, the new test path was absent, and the six pre-existing tracked
edits remained untouched. The local static layout is source-served; VM
manifest mappings and the two collected baseline hashes match the profile.

**HOLD: this is a packaging adapter, not a maintenance fence.** Both actual
write domains are shared by the application writer and operator, who can
directly write the SQLite file and replace it in its parent directory.
Local loopback/tunnel and alternate process paths exist; VM ingress and
the enabled scheduled writer were observed, with no private readiness
unit identified. Closed ingress alone does not fence direct/operator
writes. Native private write-denied Django readiness and recovery were not
demonstrated on either host. Privileged/external paths are not completely
observable from the authorized scope. Ordinary reload/restart and a read-only
compatibility probe are not proof of continuous exclusion.

The next owner decision is authority for a bounded staging/qualification
of the missing runtime binding, not an approval to run this release
profile as-is. Separate the coordinator/operator from DB/media replacement
rights, deny writer admission across interruptions, and bind journaled
activation/recovery to private write-denied readiness. Reuse the previously
qualified Linux mechanism where applicable, and prove the equivalent
native Mac control. Document unobservable privileged/external writers as
closed by a verified maintenance arrangement or stop. Preserve owner
edits, modes, database and media; do not generalize the release engine.

After independent acceptance and explicit maintenance/release approvals:

1. Reverify exact base, source, paired layouts, no dirty release paths
   and no unfinished journal; use a new annotated manifest-only child of
   `d851cfb` and the exact rollback ref. Agree who can close/reopen ingress
   and stop and resume background/scheduled writers, rollback authority,
   downtime, and VM callback retry/reconciliation without triggering
   transactions. Do not open a window with an unmanaged write/replace path.
2. Seal admission and privileged/manual/external write paths, drain normal
   web and payment writers plus writable descriptors, and prove the seal
   persists through activation and recovery. Verify DB/media paths,
   aliases and storage authority. The local default media directory was
   absent; confirm this represents an empty dataset before accepting an
   empty media archive. Verify both fresh private SQLite+media backup
   receipts before either activation, use the existing validated backup
   tooling, require per-host path/identity, byte length, SHA-256, SQLite
   integrity and freshness within one hour. Refresh before an expired
   receipt's next authorized use.
3. With the approved fenced activation binding and private read-only
   readiness, activate canonical local first. Verify exact identity,
   unchanged data and owner modes/edits, served paired payload and durable
   journal completion before authorized reopen. If interrupted recover
   from the retained original journal/plan while closed; after a committed
   release use the verified rollback under the same controls. Restore
   application/static/identity only, not a stale database/media backup.
   Keep admission closed on ambiguity or readiness failure.
4. On guarded local reopen verify actual stored rating eligibility and
   both widgets, controls and timing at 1440/834/390. No synthetic data on
   actual local. Production requires separate clearance; prove the VM
   controls, verify freshness again, repeat evidence and reconcile
   missed callbacks through the approved process. No provider action here.

## Native macOS Ratings Maintenance Qualification

Feature `ops.release.code_only` gates `public.stays.guest_ratings`. Scope:
[independent disposition](https://github.com/pzg8794/Viber/issues/3#issuecomment-7684153522)
and owner-authorized disposable native tests. Application
`d851cfb308b2ddcd492fcdd74147c21e11276236` and packaging
`6ea725ecca298908a4b287265de2a640872ca7d9` were frozen. The previous
metadata-only identification of `release/2026.12.12-3` / `cb1b89e`
was reused, not rechecked. The file beside this record on the same
qualification revision is an opt-in test harness, not a release adapter.

### What Ran

The native end-to-end test used macOS arm64, a disposable locally mounted
HFS+ disk image, Django 5.2.15, Gunicorn 26.0.0, a synthetic SQLite database
and media, and the exact 210-file snapshots and four-file runtime delta.
The approved release transaction, static-pair verification and backup
receipt verifier ran unchanged. No release tag or real backup was created.

| Control | Observation |
| --- | --- |
| Existing writable handle | A separate child held the database open for write; unforced eject failed. Eject and read-only attachment succeeded after normal child exit. |
| Incoming direct writer | Same-user, independent attempts to truncate, unlink, rename and replace the DB and mutate media or create DB sidecars were denied. Same-volume replacement and mounted-root rename failed with `EROFS`; cross-volume replacement failed with `EXDEV`; a SQLite insert failed with `SQLITE_READONLY`. Repeated after controller death. |
| Private readiness | Actual loopback Gunicorn/Django returned `/healthz`, the homepage, both exact compiled assets and a SQLite-backed site summary. The probe used read-only SQLite, signed-cookie sessions and DNT/GPC with consent denied. It ran before and after activation and recovery. |
| Backup and bytes | SQLite Backup API from the sealed source, logical equality and exact media bytes verified in the synthetic mirror; existing receipt verifier checked archive length, SHA-256, integrity, freshness and starting identity. The mirror demonstrates verifier behavior, not a native serving split-path backup binding. |
| Crash and recovery | Child controller killed with `SIGKILL` after the first changed file. Original read-only attachment and data remained. Another forward and a tampered journal were rejected. An independent process recovered exact baseline bytes, owner-only modes and identity before removing the journal. |
| Failed readiness and rollback | Injected health failure restored baseline under the seal. Actual forward and explicit rollback each served the expected pair. The backup was never restored over data. |
| Controlled reopening and limit | Tampered fixture permit rejected. After verified recovery, clear journal and explicit permit consumption, the fixture reopened; new synthetic DB/media changes persisted. The fixture owner still had raw write access to the detached backing image, and the seal verifier rejected an absent or writable mount. |

Final result: **7/7 passed in 51.748 seconds**, one opt-in native scenario
and six narrow existing release regressions. Eight real private readiness
probes completed in 1.37 to 7.14 seconds each. The first rehearsal stopped
at a test expectation: Darwin
reported `EXDEV` for the cross-volume atomic rename. The corrected test
accepts `EXDEV` only for that case and tests same-volume replacement
separately. Passing HTTP evidence is fixture-only, not browser or serving
evidence. There was no reboot, active WAL transition or serving ingress,
timer, external-writer or launchd test. The single-user fixture MAC links
the exact plan, mount and journal across processes; it is not authority
separation from the fixture owner and does not attest an unobservable
between-check unmount or raw-image write.

### Canonical-Local Maintenance Decision

**HOLD.** A native kernel write barrier and private readiness work in the
tested fixture. Canonical local was previously observed to share direct
write and replacement rights between the writer and operator. Merely
launching with `mode=ro`, stopping Gunicorn, or mounting data read-only
under that same authority cannot close that path. Neither a live native
adapter nor a protected split-path backup receipt is qualified by this run.

Proposed owner-visible window: reserve 60 minutes, with up to another
60 minutes for rollback; this is a planning estimate, not measured outage.
Obtain separate owner authorization for the exact account/ACL and storage
binding, launchd/service and ingress controls, trusted administrator
responsibility, outage and rollback. The minimum target is a protected
DB/media volume or equivalent backing storage and mount ancestry managed by
a distinct trusted maintenance identity. Normal writer, release coordinator,
and private readiness identities must not control raw backing storage,
parent replacement or mounts during the closed window. Private readiness
must only read it. Protect the interpreter, settings and gate with no
ordinary writable ancestors. List actual launchd/ingress/manual/external
writers and freeze privileged overrides; any unmanaged path aborts.

1. **Install or bind only after separate authorization and review.** Prove
   the exact filesystem, identities, executable and protected path binding,
   including existing owner edits/modes. Rehearse the specific live command
   and its permission reversal before starting an outage. Keep the current
   deployment entrypoint unused until it can call private readiness without
   restarting the normal writer. Agree the VM callback/reconciliation plan
   separately; do not run payment reconciliation as part of local QA.
2. **Close and drain.** Close tunnel/public and ordinary loopback admission,
   disable starts from the approved timers and manual/external entrypoints,
   drain in-flight writers, stop normal Gunicorn, and verify descendants and
   writable handles are gone. A busy mount aborts; never force eject or
   delete sidecars. Verify the independent gate remains durably closed and
   the authoritative mount and backup paths cannot be substituted.
3. **Back up and stage.** Under the reviewed fences, obtain and verify fresh
   protected backups for both environments before either activation, using
   the existing consistent SQLite/media archive and receipt checks. Check
   authoritative path identity, manifest, SHA-256, length, integrity, and
   the one-hour freshness bound. No backup is a substitute for writer
   exclusion. Confirm any empty media dataset explicitly. Abort on a bad
   backup, expired receipt, unresolved sidecar or changed identity.
4. **Canonical local first.** Use the exact accepted cumulative profile and
   separately authorized manifest-only child. Keep normal writers closed
   during file, static, identity and journal updates. Validate data and
   source/mode preservation plus private write-denied readiness. If killed,
   recover from the original pinned plan/journal and independent retained
   maintenance authority. If already committed, use explicit code-only
   rollback under the fence. Restore only source/static/identity, never
   overwrite SQLite or media with their backups. Stay closed on ambiguity.
5. **Guard reopening.** Require verified mount/DB/media, closed journal,
   correct private health and identity, and separately authorized one-time
   reopening. Restore only verified writer permissions; bring back the
   expected normal process before reopening ingress and scheduled work.
   Confirm actual ratings and rotation at 1440/834/390 using no synthetic
   live ratings. No production activation before local acceptance and a
   separate production decision. Stripe remains HOLD.

### Native Private Ratings Adapter Integration

Bounded non-serving implementation under [Viber 7688608836](https://github.com/pzg8794/Viber/issues/3#issuecomment-7688608836),
on `review/native-private-ratings-adapter` from `dadbd40`. This is source and
disposable integration evidence, not independent acceptance or release GO.
Application `d851cfb` and packaging `6ea725e` remain frozen. No launcher,
serving entrypoint, deployment profile, provider, installation or live authority
is enabled by this increment.

- Ported retained-lease transaction checkpoints, authenticated journal/recovery
  and split backup/compatibility contracts from `c8521d4`. Added checkpoints at
  individual static and ratings checkout mutations. `FenceLost` retains the
  journal and does not attempt automatic restoration without exclusion.
- Extracted only common retained-lease/journal mechanics into internal
  `FencedRuntime(Runtime)`. `FencedSystemd` retains its Linux/root, exact
  agent-prompt profile, fixed guest topology, unit and private-process guards.
  Native runtime is a separate concrete specialization, not a Systemd subtype.
- `NativePrivateRuntime` requires an explicitly supplied
  `NativeMaintenanceAuthority` and `NativeBinding`, and the exact cumulative
  ratings plan. It authenticates checkout, local modes, static and identity
  state in the original lease/journal. It stages exact source snapshots with
  missing paths, extra files/directories, unsafe entries and changed bytes/modes
  rejected as `FenceLost`. Private readiness is loopback-only, no redirects,
  exact paired assets and a DB-backed summary; no normal writer restart.
- Split backup verification uses actual authoritative DB/media paths, original
  release, freshness, archive/member checks, sealed DB/media and stable private
  receipt/archive identities. It no longer checks a verifier mirror. The
  accepted strict sealed SQLite byte-digest comparison is unchanged: a backup
  that differs from the sealed DB is rejected, even if logically equivalent.
  Actual SQLite Backup API output must satisfy this check; this increment does
  not authorize weakening it or normalizing a serving database.

Verification command (serial, no accepted app suite):

```sh
MLADIS_TEST_NATIVE_MAINTENANCE=1 python3 -B -m unittest -v \
  test_code_only_native_macos_qualification.NativeAdapterContractTests \
  test_code_only_native_macos_qualification.NativeRatingsMaintenanceTest \
  test_code_only_release.ReleaseTests
```

Historical `c4998a1` serial integration run: 20 tests, 19 passed, 0 failed and 1 skipped,
39.201 seconds. `git diff --check` passed. No accepted application suite rerun.
Native macOS disposable HFS+ mount proved writable-descriptor drain, OS denial
for DB/media writes/rename/unlink and SQLite/WAL/SHM, exact ratings forward and
rollback, SIGKILL plus fresh-process recovery, tampered journal rejection,
health-failure recovery, fence-loss journal retention and guarded fixture
reopening with data preserved. Three focused contract tests cover exact
snapshot rejection, missing authority and platform types. Fifteen existing
transaction regressions passed, including owner modes/refs and recovery.

That historical run used synthetic HTTP/compatibility and a generic interpreter.
Its real-Django skip is superseded by the bounded installed-venv checks below;
it is not evidence that real native end-to-end integration passes.

#### Actual Installed-Dependency and Backup Verification

Reused the existing canonical venv's executable/dependency library read-only,
with disposable configuration, SQLite and media only. No packages installed;
no serving `.env`, DB, settings or services accessed. The native binding records
the canonical resolved executable and installed `purelib` directory. Pip runs
under `-IB` using a vetted bootstrap that inserts only that explicit dependency
path, verifies pip's import location and executes `--isolated check` via runpy.
The Django probe retains `-Bs` and its explicitly bound PYTHONPATH. Homebrew
reports a different executable alias in the child; the native guard requires
the expected path to remain canonical, the observed path to resolve exactly
to it and same-file device/inode identity. The Linux probe guard is unchanged.

Preserved actual-readiness stage history (all real cases executed, not skipped):

| Stage | Result | Seconds | Observed boundary |
| --- | --- | --- | --- |
| Initial independent attempt 1 | 1 failed | 8.126 | Generic native compatibility failure; original main-owned log retained unchanged. |
| Compatibility attempt 2 | 1 failed | 8.163 | Protected pip passed; Django stderr: `split probe effective paths or settings differ`. |
| Compatibility attempt 3 | 1 failed | 9.804 | Protected pip, Django compatibility and real baseline private readiness passed; archive rejected as `runtime backup contains multiple payloads`. |
| New backup-format causal stage, narrow unit | 1 passed | 2.709 | Invocation-level `COPYFILE_DISABLE=1`; one root/five expected members, full strict split verification, wrong-release rejection and unchanged source data. |
| Single authorized final changed-invocation end-to-end case | 1 failed | 9.461 | Pip, Django compatibility and real baseline private readiness passed; genuine SQLite Backup API output rejected by strict sealed-byte preservation. |

The frozen application's backup script is used unchanged, with explicit split
paths and `COPYFILE_DISABLE=1` supplied only in the invocation environment.
No handwritten archive or verifier mirror remains. The qualifying tooling's
newer script already set this variable, but the frozen app script did not;
the verifier's root/member restrictions were not relaxed.

**Concrete backup-preservation HOLD:** the final run stopped at
`split backup differs from the sealed database or media`, before promotion,
SIGKILL injection or target activation. Synthetic source SQLite SHA-256 was
`72b9b85b61c8b8abb6a32e71a9a7e18835ae8556fef9b641aa3480306fa9bd17`;
the established Backup API archive's SQLite was
`6a428c89aeb6a68d22a964f183b732e3caf93a84cd88a6ff4e012073bf0a6326`.
Header differences were observed at offsets 27, 42, 43 and 95. Byte equality
remains required and unchanged. No DB normalization, acceptance of logical-only
equivalence, filter of archive entries or additional retry was introduced.
The remaining exact technical prerequisite is a separately reviewed solution
to Backup API output versus sealed-source byte identity under the existing
preservation contract. This candidate does not establish that solution.

Protected evidence retains main's initial `actual-django.log` under included
filename `initial-independent-actual-django.log`, compatibility attempts 2/3,
the narrow member-list/verification diagnostic, final changed-invocation run
and dependency diagnostics. Main's original directory is not deleted. All
actual native end-to-end claims remain HOLD, not PASS; no further tests or
serving action authorized by this handoff.

**Unavoidable remaining prerequisite / HOLD:** no actual-host trusted native
authority is supplied or demonstrated. The abstract authority must be supplied
by a reviewed administrator-controlled process that independently verifies
effective ancestry/ACLs, interpreter/dependencies/config, raw storage and mount
authority, all restart/ingress/descriptor paths, write-denied probe identity
and egress constraints. The only concrete authority here is same-UID and
disposable: the test explicitly proves that account can modify the detached
backing image. Fixture HMAC and read-only mounting are not proof against that
account. No live setup, permission change, relocation, backup, service change,
reopen or activation is authorized. Main independently reviews and publishes.

### Ratings Local Release Decision for Independent Review

#### Canonical Backup Fidelity Correction - December 15

This bounded correction follows forensic checkpoint `5ae9c83` and the actual
failure retained there. It changes only the split backup verifier, focused
tests and this QA record. Frozen ratings app `d851cfb` and packaging `6ea725e`
remain unchanged. No host or application development, installation or release.

**Cause.** A genuine SQLite Backup API copy of the migrated disposable database
changed header counters/schema cookie (observed offsets 27, 42, 43 and 95).
Raw source-file equality therefore rejected a faithful backup even with the
source mounted read-only. The earlier tiny archive test did not expose this.
Normalizing the source, masking header bytes or accepting arbitrary archive
entries would not be an acceptable repair.

**Correction.** Preserve the complete raw authoritative database/media/binding
seal. Require it to match immediately before and after making a fresh SQLite
Backup API snapshot from the authoritative read-only URI into private scratch.
Compare the entire archived SQLite file with that canonical snapshot. Keep
archive/member rejection, private ownership/modes, identity, freshness,
integrity, media completeness and receipt/archive substitution checks. Source
seal drift raises `FenceLost`; journal retention and no automatic restoration
after lost exclusion remain unchanged. The ordinary non-split verifier keeps
its existing behavior. This is artifact-fidelity verification under the
existing writer fence, not an alternative to writer exclusion.

The Backup API progress callback has a five-second cooperative budget. A real
exclusive-lock test failed closed in 5.034 seconds, retaining the source seal.
This is not a hard timeout for a single blocked operating-system I/O call.

**Executed checks on the existing installed MLADIS venv, synthetic data only:**

| Check | Actual result |
| --- | --- |
| Backup fidelity negatives/positive, native snapshot contracts and existing transaction regressions | 26/26 PASS, 3.809 seconds |
| Additional real SQLite exclusive-lock case | 1/1 PASS, 5.034 seconds |
| Native OS denial + actual private Django forward/rollback/health failure/SIGKILL/fresh recovery + established backup-format case | 3/3 PASS, 102.971 seconds |
| Exact cumulative ratings source-served/collected activation, rollback, recovery and tampered input checks | 3/3 PASS, 87.329 seconds with `MLADIS_TEST_EXACT_PAYLOAD=1` |

**33 final checks passed, zero final skips.** An earlier invocation omitted the
exact-payload opt-in and skipped its three profile cases; the explicit rerun
above supersedes those skips. Nine backup-specific cases prove faithful API
copies pass while changed rows, schema, corrupt payloads, changed media, raw
source drift before/during verification and unavailable snapshots fail closed.
Ten real private Django readiness probes passed with the exact paired assets
and DB-backed summary under native write denial. The existing backup script
was invoked with explicit `COPYFILE_DISABLE=1`; frozen application bytes were
not changed. No source normalization or verifier mirror was used.

**Independent code review:** Curie found no concrete preservation bypass,
race or rollback regression in the correction against `5ae9c83`. The reviewer
did not execute tests. Its noted real-contention coverage gap is addressed by
the later measured exclusive-lock test; the cooperative I/O limitation remains
explicit. This is not Viber acceptance or release GO.

**Actual-host prerequisite remains HOLD.** No concrete trusted native
maintenance authority is installed or qualified on either serving environment.
The disposable same-UID backing-image limitation remains demonstrated; this
patch does not erase it. Return the exact revision and evidence to Viber for
one minimum executable maintenance decision. Do not initiate another general
infrastructure prototype or change serving permissions/services under this
qualification. Actual canonical-local ratings activation remains NOT DONE;
production and Stripe remain HOLD.

[Viber accepted the native fixture evidence, not activation](https://github.com/pzg8794/Viber/issues/3#issuecomment-7684628105).
This decision consumes the existing [runtime contract](../local-runtime-contract.md),
[writer inventory](https://github.com/pzg8794/Viber/issues/3#issuecomment-7664397806),
and [exact prior preflight](https://github.com/pzg8794/Viber/issues/3#issuecomment-7683963811).
It does not repeat inspection or authorize commands on either serving host.

**Exact gap in the current entrypoint.** The canonical checkout is
`/Users/pitergarcia/Desktop/MLADIS-deploy-rebrand`; the normal launcher is
`run_mladis_live.command` and the documented origin is `127.0.0.1:8000`
behind the `mladis-local` tunnel. The launcher runs `migrate` and
`sync_socialapps` even on ordinary startup. The approved tooling's
`local_request` constructs `LocalGunicorn`, which requires a launcher-owned
normal master and sends it `SIGHUP`. Neither command may run while fenced.
`Runtime.preflight` and the receipt checks assume the in-tree SQLite,
media, settings and backup paths. The earlier fixture substitute for those
bindings is not a serving adapter. Do not use a symlink, copy a new DB over
the live DB, run an ad hoc HUP, or restart the normal writer for readiness.

**Proposed binding, staged only after review.** Keep the serving source
and owner edits in the canonical checkout. Do not change access rights in
the owner Desktop tree to try to make it a trusted ancestor. Reserve
`/Library/Application Support/MLADIS/Maintenance` as the proposed
administrator-controlled root (not an observed existing directory).
Have the named trusted maintenance administrator verify it and every
ancestor and configure separate `state`, `private-runtime`, `storage` and
`backups` directories. No ordinary ACL may permit mount/rename/replace,
grant itself access or replace an executable or dependency there. The
administrator alone owns the gate, key and archived journal evidence; the
unprivileged coordinator may request a fixed operation and patch reviewed
source via the transaction, but cannot change admission or the mount.
Normal writer and private probe must have independently verified effective
identities; the probe has read/traverse access only to data. They must have
no delegated privilege over the fence or control plane. Prefer an ordinary
local filesystem with protected ancestry and a deny-write admission window;
the HFS+ rehearsal does not require a new volume. In-tree ACLs alone are
not the preferred binding because the recorded operator can replace the
path from its user-controlled ancestry. If no existing protected storage
path qualifies, the smallest proposed move is SQLite and media only, to
`storage/db.sqlite3` and `storage/media`, using a separately authorized
one-time, quiesced copy/verify/cutover that retains the original, never a
live move or a continuously synced database. Stop if an alias, service
restart right, delegated elevation or external writer cannot be closed.

**One bounded tooling increment for review, not implemented here.** Use
the pinned `6ea725e` plan, snapshot, local checkout, transaction lock,
exact paired-asset and backup-validation paths. Wire a native private
adapter in a new reviewed tooling revision, reusing the existing fenced
lease and split-path contracts. Only the classified active native gate can
supply an authenticated exact plan/journal, epoch, allowed actions and
authoritative path identities. Require validation before mutation,
activation, recovery and identity/journal completion. Preserve `0600/0700`;
reject missing, stale, writable or substituted bindings. Start only an
administrator-staged Django/Gunicorn probe through an inherited private
socket (or independently bound loopback with the tunnel down), direct
SQLite `mode=ro` and OS denial, verified split media path, protected runtime
and exact serving asset bytes. Use DNT/GPC, denied analytics and non-writing
sessions; no provider callbacks or egress. Use an exact verified source
snapshot for the private runtime, not untrusted imports from the editable
checkout. Verify DB-backed readiness, not just `/healthz`. The receipt must
bind the actual source DB/media, not a verifier mirror: the backup script
already accepts `MLADIS_DB_PATH`, `MLADIS_MEDIA_DIR`, and
`MLADIS_BACKUP_DIR`, but the approved native-local verifier must learn to
verify the authenticated split binding without relaxing its archive or
starting-release checks. Do not start live rollout without that revision.

**Owner decision after technical review.** Approve one scoped local window
with 60 minutes reserved and up to 60 more for rollback (planning only),
appoint the trusted administrator and approve the exact identities, managed
paths, ACL/service changes and selected storage binding. Obtain explicit
approval for the one-time cutover only if the minimal in-place binding
does not qualify. The prior inventory does not establish a managed local
service label, protected interpreter/config identity, mount admin delegation,
or every restart path. Resolve only those via one separately authorized
metadata read of launcher PID/parent and tunnel ownership, launchd job
domains/bindings, effective ACL/owners and protected-path identity without
reading env values or querying SQLite. No escalation is implied.

After review and authorization, the operational order is:

1. Record exact base `cb1b89e`, paired assets, known owner edits, native fence
   epoch, account/ACL and service configuration, and rollback release. Seal
   ingress and service/manual/external start paths first, drain by stopping
   approved writers gracefully, then verify no writable descriptors and no
   unresolved sidecar. Do not force-eject or delete live WAL/SHM. Reject any
   automatic restart or unexpected writer; keep the window closed on abort.
2. Obtain fresh private receipts from **both** hosts before either
   activation. Use SQLite Backup API under the approved controls; verify
   SHA-256, length, DB integrity, media completeness, authoritative binding,
   starting revision and freshness. Only if the selected storage binding
   requires the separately approved cutover, compare logical DB and media
   at the new paths before admitting anything. Preserve source runtime data;
   rollback must not restore a stale snapshot over newer writes. Keep VM
   rollout separately held. Schedule its callback/retry reconciliation in
   the existing provider workflow without calling providers during local QA.
3. Activate only `d851cfb` via the reviewed exact code-only profile,
   manifest-only release and private probe. Compare source/modes, paired
   assets, authoritative data and exact identity, then finish the journal
   while still closed. Recover interrupted work with the original exact
   plan and retained journal under the independent gate; if activation
   committed, use explicit code-only rollback against the still-current data.
   Do not reopen on ambiguous journal, identity, mount or health evidence.
4. Guard reopen with the independent administrator's exact authorization,
   verified data/ACLs, clean journal and correct private readiness. Use the
   reviewed restart route without implicit migrations or provider sync;
   confirm the normal origin before reopening the named tunnel and jobs.
   Verify both rotating ratings placements and actual listing scores at
   1440/834/390 on `local.mladis.com`. Only after Piter's local acceptance
   consider a separately authorized VM activation. Stripe remains held.
