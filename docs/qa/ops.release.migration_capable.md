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
