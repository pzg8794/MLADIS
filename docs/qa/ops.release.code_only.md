# ops.release.code_only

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
path. Unknown modes, including `code-only`, are rejected. The explicit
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

## Limits and release gate

No VM, tunnel, running process, scheduler, credential, provider, or production
data is accessed or changed by the rehearsal. No service process starts:
restarts are mocked, and health uses Django's test client rather than a live
HTTP endpoint. This verifies rollback logic against a synthetic failure, not
recovery from process loss or interrupted filesystem writes. There is no
live adapter and no release tag or manifest created. A separate Viber review
is required before extending the tooling; promotion requires an exact release
GO and a supported live procedure with verified runtime identities.
