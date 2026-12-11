# Data-Preserving Recovery QA

- Feature: `ops.release.data_preserving_recovery`. Owner: Release Operations.
- State: isolated feasibility PASS; release and production verification HOLD.
- Serving baseline used for the fixture: `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`.
- Source reviewed: [quote](https://github.com/pzg8794/MLADIS/commit/86aafda2b4f60772a0b5da01bd8dcbfea6c01cbf), [account trust and inquiry ownership](https://github.com/pzg8794/MLADIS/commit/1e18b370370d24a0a18b88f341dd7116e0d4506f), [payment receipt](https://github.com/pzg8794/MLADIS/commit/934fc1ad5743c614bed0bfd9a9ceba533bd63254). The evidence pins the shared base, temporary source digest and composition resolution. No application merge or release candidate was created here.
- [Restricted Drive evidence](https://drive.google.com/file/d/1LGO3Ws1ui7qGKr2RFcL0-NieLt_NEyvT/view): `4424` bytes, SHA-256 `f42ee4ecb9a3cc25c6040fc08b90da9a76c90ec70e44fdd946087d9124e6e6b6`. Parent, size, checksum and user-only permissions read back on 2026-12-10.

## Result

Forward migration 0034 and a switch from composed code to previous code and back, with no schema reversal, preserved all synthetic inquiries, profiles, reviewed quotes, and simulated payment/deposit/invoice records. The guest quote rendered after returning to candidate code. Django system and migration drift checks passed. This verifies persistence, not safety of serving the old application.

## Release Boundary

Do not use schema reversal or a pre-change database restore as ordinary rollback after new bookings have been written. Keep the upgraded database and plan a separately reviewed, compatible recovery build or fix-forward. The migration-free code-only entrypoint cannot ship 0034. A migration-capable procedure, runtime authorization and verification, and a fresh pre-release backup remain separate release gates. No real runtime, payment, email, account, or release tooling was exercised.

## Exact-Tree Rehearsal

- Candidate: `0546fb05a024019cbedfdd32255d747548bac6c5` (Django tree `1b2e93909802bc4cb40c1b702e76359949aaca20`).
- Bounded compatible fallback: `fd7c33552baf0c42c44aec2e5e0270cf1c66afbd` (Django tree `07d5d0260726694978a827fafa592efca99f6c72`).
- Quote review `f61d2fb87166517482d7b7b8409e95ac46ebf9bc` is already an ancestor. Candidate also contains the three local booking-agent fixes, calendar price context, and Payments currency/status/receipt navigation. No separate inquiry-identity/trust or guest-confirmation patch was applied. Approve the exact cumulative scope or pin and rehearse a narrower composition; do not assume those separate changes are present.
- [Restricted exact-tree evidence](https://drive.google.com/file/d/1P8orJmt3tpS0TN7sViobugPkEECfA4TN/view): `6581` bytes, SHA-256 `d1232000ca8330d25da3bb8589907cb74b4023192163fea50bf0f7f51bfe04d3`. Existing recovery feature folder, checksum, size and named-user permissions verified on 2026-12-10. Prior evidence retained.

Starting from seeded Release 11 SQLite, the documented backup helper
produced a readable, separate pre-0034 snapshot. Applying 0034 preserved
pre-existing fields. The candidate issued two quotes and accepted one
through mocked checkout. Switching to the fallback kept 0034. Owner
access, quote acceptance controls, duplicate checkout prevention and
blocked staff financial actions remained intact. A new inquiry created
under fallback survived return to the candidate. All overlapping fields
matched: four inquiries, two reviewed quotes, three profiles, two stay
holds, two damage holds and two invoices. SQLite integrity and foreign
keys passed. Backward SQL was inspected, not executed: it drops the
quote column. Release 11 is not a verified post-migration fallback.

434 exact-candidate and 431 exact-fallback bookings/operations tests
passed, plus Django checks, migration drift and collectstatic on both.
The first harness omitted frontend source required by two navigation
tests; both exact-tree reruns passed. The candidate bundle rebuilt
without changing committed assets. The fallback only reverses the last
receipt-availability change, not arbitrary quote defects; use a
separately reviewed fix-forward when that fallback cannot help.

Viber's overall release hold remains. Isolated packaging, backup and
Django migration/check steps passed, not the complete deployment driver.
The standard driver also installs dependencies, syncs social apps,
runs an agent-admin credential helper and enables the payment scheduler.
Reconcile that procedure before approval, including its permitted
runtime effects. The migration-free code-only path cannot apply 0034.
Owner approval of exact scope, authorized runtime/backup verification and
post-release smoke are still required. New provider-backed deposit
actions, receipt generation and live agent replies are separate scopes.
No deployment, provider calls, real emails, or runtime changes.

## Supervisor Disposition and Procedure Proposal

Viber accepted the exact-tree local recovery at `db5e2dda99cd5686f3bfe2b8f6556c1c0591a643`.
Forward migration, record preservation and exercised functional contracts
passed locally. The fallback pass is bounded to the receipt explanation;
release scope (G2) and the deployment procedure (G7) remain on hold.

Proposed for design review only: add one explicit migration-capable mode
to the existing release entrypoint. Reuse the existing manifest, exact
reviewed application and fallback identities, verified backup receipt,
artifact verification, runtime adapter, and activation/recovery journal
where their contracts apply. Leave standard and code-only modes unchanged.
No new deploy driver, packages, or runtime service.

1. Before activation, verify the approved application and compatible
   fallback hashes, installed dependencies, backup, and exact database
   plan (`0033` to `0034_reviewed_quote` only). Abort on scope drift
   or if all writers cannot be safely quiesced with existing authorized
   controls. Do not change timer definitions or enablement.
2. Stage and validate code/bundle, apply the pinned forward migration,
   collect static, check, activate the existing service and run health
   plus quote/payment/deposit smoke before advancing the release identity.
   In this mode do not install packages, sync social apps, run the
   credential helper, or install or enable the payment scheduler.
3. The journal must distinguish pre-migration from committed schema change
   and read the actual schema after an interruption. After 0034 commits,
   use only a verified compatible application or fix-forward; never
   auto-restore the backup or reverse the schema. Verify support for the
   exact schema and recovery scope before declaring health.

For approval, rehearse this actual entrypoint in an isolated environment
with denied network access and mocked service/transport operations:
reject missing/mismatched backup and scope, unexpected migrations or
writer state, dependency or artifact drift; inject interruption before
and after 0034, static collection or startup failure; prove recovery
preserves newer records and that skipped operations are never invoked.
No deployment-driver implementation is authorized by this review.

## Scoped Implementation Follow-Up

The owner subsequently approved the full application revision
`0546fb05a024019cbedfdd32255d747548bac6c5` (G2) and isolated implementation
of the migration procedure. See the [bounded rehearsal record](https://github.com/pzg8794/MLADIS/blob/da4da8c84d1af91ca9d81046f22a80df1b828278/docs/qa/ops.release.migration_capable.md)
for the exact tooling revision, 14 migration and 23 code-only passing
tests, and protected evidence in this same recovery folder.

Viber technical review is requested. No deployable live adapter,
actual runtime quiescence, provisioning, scheduler change, or release
authorization is implied by the fixture result.

Viber accepted the bounded rehearsal and requested a manifest and
writer-drain contract. The [isolated contract follow-up](https://github.com/pzg8794/MLADIS/blob/178f8529e70259d7b6b7b325947f41009b132d92/docs/qa/ops.release.migration_capable.md)
passed 19 tests. It adds scoped recovery and proof that the same
admission fence is retained, using mocked writer control. The approved
application revision is unchanged. Actual runtime writer inventory and
drain, a reviewed live adapter, target backup and release approval
remain outside this verification.

The [read-only runtime readback](https://github.com/pzg8794/MLADIS/blob/c391127122121b8281173d9dc0ed08507aa6b615/docs/qa/ops.release.migration_capable.md#read-only-runtime-readback-2026-12-10)
confirmed both serving environments remain on release 11 and SQLite
0033. The VM payment timer is active, and no qualifying target backup
receipt was present. Writer drain, mutating adapter, fresh backup and
release authorization remain open. The linked feature QA indexes the
protected evidence; no backup or deployment was performed.

The subsequent [private VM backup verification and writer-drain plan](https://github.com/pzg8794/MLADIS/blob/59d518b26f2aef80db6ef87832c7037552f22f1b/docs/qa/ops.release.migration_capable.md#verified-private-release-11-preparation-backup)
records a successful Release 11 preparation backup under separate
backup-only authorization. The verified archive and receipt stay on the
VM; protected Drive contains sanitized evidence only. The drain was not
executed, and the final release-time freshness, supported private path
and durable writer-admission requirements remain open.

The matching [private path and writer-drain QA](https://github.com/pzg8794/MLADIS/blob/0883bf97fee2ef317f3424da81d34212869a0b25/docs/qa/ops.release.migration_capable.md#private-backup-path-and-isolated-writer-drain)
extends the existing verifier without using real backup data. Synthetic
private path integration passed; an isolated retained admission fence
also passed interruption, recovery and explicit reopening. Actual
writer fencing and fresh release-time backup remain open.

The [live controls readback and backup checklist](https://github.com/pzg8794/MLADIS/blob/5fc526c77c967cb43464c06545d94f31507ef8ac/docs/qa/ops.release.migration_capable.md#live-drain-controls-and-release-time-backup-read-only)
verified the Release 11 helper and owner-private VM destination. The
installed payment unit takes precedence over the proposed runtime-only
mask, and no retryable ingress gate was observed. A supported writer
fence and the release-time backup remain open. Read-only only.

The [reversible web and payment writer-drain design and rehearsal](https://github.com/pzg8794/MLADIS/blob/1556a250527d1ec6ba28e91291a9ff5952bcb8f5/docs/qa/ops.release.migration_capable.md#reversible-web-and-payment-drain-local-rehearsal)
keeps the payment timer unchanged and replaces the runtime-mask proposal
with a service admission condition. Local results: 21 migration, 25
code-only and 4 runtime-readback tests passed.
[Protected evidence](https://drive.google.com/file/d/1XcNAr_ZF1LRe74kIPlcJdFBoFZrF5lA_/view)
was read back under the existing named-user-only recovery folder.
Actual writer fencing (G7c) and the fresh release-time backup (G10c)
remain on hold. No VM changes, provider calls, or deployment.

Actual [Caddy, Gunicorn and systemd rehearsal](https://github.com/pzg8794/MLADIS/actions/runs/48609073907)
passed in disposable Ubuntu at `abca366945e457bea7bd622ecb5f06f7e19cc2dd`.
The [protected Linux evidence](https://drive.google.com/file/d/10xj_Xd9oL-h8Ec06W3lFN07NNR3YiYQb/view)
records closure, finish of admitted work, retained fencing, verified
reopening, and cleanup. No timers, release changes or production access.
This does not close G7c actual writer fencing or G10c release-time backup.

The [concrete writer adapter Linux run](https://github.com/pzg8794/MLADIS/actions/runs/48612522669)
passed at `a60bbf8446e24caf0bd61f1a7c1e915aa63de2ac` with real Caddy, Gunicorn and
systemd; the migration regression suite passed 21/21.
[Protected evidence](https://drive.google.com/file/d/127tQP8cwbzz96fURlvYS_8iVMvwfGE_8/view)
records actual fail-closed admission, retained lease and guarded reopen.
No serving-entrypoint integration, production access, scheduler changes
or deployment. G7c actual production fencing and G10c remain HOLD.

The [complete isolated runner matrix](https://github.com/pzg8794/MLADIS/actions/runs/48625296610)
passed at `f04b2c39d404f6c15617a832323d44610a464920`. It used the concrete Linux
writer adapter with the full 0033-to-0034 transaction, original lease
and journal, approved fallback, and guarded publication recovery.
[Protected runner evidence](https://drive.google.com/file/d/1JaqSgJum1CrDKXSYepyYGRybT-cOTd1Z/view)
was verified under the existing recovery folder. No production access,
scheduler changes, or deployment; production gates remain HOLD.

The [protected production writer readback](https://drive.google.com/file/d/1_k7WMHGkxHfae_53MK8iLPEPw3QLfY2B/view)
following accepted runner QA `ffa9f2b` confirms Release 11 and schema
0033. Loaded Caddy and payment units lack positive-grant bindings;
Gunicorn stop is not master-first and the manual/external inventory
is incomplete. Read-only inspection only. G7c actual writer fencing,
G10c fresh backup and deployment remain HOLD.

The [prepared writer bindings and targeted readback](https://github.com/pzg8794/MLADIS/blob/cf24053751c44893d97c9e8cde7857af7af021c3/docs/qa/ops.release.migration_capable.md#prepared-writer-bindings-offline)
record passing Bookworm syntax and Caddy route adaptation, not live
activation. The [matching protected evidence](https://drive.google.com/file/d/1YqnDXYy_Sl3yvWSRXT3ILB4Y4f5SDrXN/view)
was verified against the existing folder's exact named-user ACL.
The production stop-time readback needs a compatible adapter parser;
privileged, wrapper/manual and external writers remain unverified.
No service or scheduler changes, backup, or deployment. G7c and
G10c remain HOLD.

The [local stop-timeout parser correction](https://github.com/pzg8794/MLADIS/blob/eee30778043232020fd30a5bd62a72c0ccf30911/docs/qa/ops.release.migration_capable.md#systemd-stop-timeout-compatibility-local)
accepts the observed 90-second readback without changing the budget
or the strict graceful-stop margin. All 55 local tests passed.
[Protected parser evidence](https://drive.google.com/file/d/1JvjgS_M-IawYXXFfTxCN6cwE7u9KYtEq/view)
was read back with the existing named-user ACL. Production writer
attribution, effective bindings and release remain HOLD.

The [isolated Gunicorn 26.0.0 writer-drain rehearsal](https://github.com/pzg8794/MLADIS/blob/8a155cb457d03c9d683bcef64570605532e85ab7/docs/qa/ops.release.migration_capable.md#gunicorn-2600-writer-drain-isolated)
passed at the loaded 90/45-second budgets: admitted work completed,
new work stayed fenced, original workers exited cleanly, and
reopening required explicit verification. [Protected evidence](https://drive.google.com/file/d/1-Ft6tmO-lRpt4att6Hp00walWm477eM0/view)
matches the existing named-user binding. The Ubuntu runner matched
the Gunicorn version only; it did not verify effective production
bindings or complete writer attribution. No timer changes or release.

The [targeted live binding readback](https://github.com/pzg8794/MLADIS/blob/1a4c1b634130414f32d6554ce104405b74c1fda7/docs/qa/ops.release.migration_capable.md#effective-live-bindings-and-writer-attribution-read-only)
confirmed Release 11, the live Gunicorn version, and the missing or
mismatched web/payment controls. It attributed the visible user
socket group and scheduler hook without clearing privileged/manual
or external writers. [Protected evidence](https://drive.google.com/file/d/1ApY4TJYI8jK2VNrFpdGkQiZTojcZl2VU/view)
was verified in the existing recovery folder. No production writes,
scheduler changes, or release. Actual fencing and backup remain HOLD.

The [remaining writer-attribution checkpoint](https://github.com/pzg8794/MLADIS/blob/52e0e90a833e41b5d52eed0be95d70f500c4d408/docs/qa/ops.release.migration_capable.md#remaining-writer-attribution-read-only)
verified direct operator database/media write capability without
performing writes. Privileged schedules, project automation and the
historically documented responder's current targets remain
unverified. [Protected evidence](https://drive.google.com/file/d/178dhqQ6jtfgoRIAlHK9shEqeHcdlDQlP/view)
was verified in the existing recovery folder. No scheduler changes
or release; writer fencing and backup remain HOLD.

The [isolated direct-operator drain rehearsal](https://github.com/pzg8794/MLADIS/blob/42be1b140b2dff8ea6fbc08b2d45877712fd22f4/docs/qa/ops.release.migration_capable.md#direct-operator-drain-design-and-rehearsal)
verified filesystem denial of direct writes across drain and
guarded reopen, completion of prior admitted work, and retained
lease recovery after controller interruption. The matching
[protected evidence](https://drive.google.com/file/d/1gk2QAI9f-kvRKbtq1QqWuNLq1pemvwJ1/view)
was verified in this recovery folder. No live identity changes,
serving integration, scheduler changes, or deployment. Actual
production fencing, inventory and release stay on hold.
