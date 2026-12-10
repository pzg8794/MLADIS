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
