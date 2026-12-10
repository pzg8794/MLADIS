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
