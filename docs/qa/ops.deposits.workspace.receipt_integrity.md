# Deposit Receipt Integrity

- Feature: `ops.deposits.workspace.receipt_integrity`. Owner: Finance Operations.
- Local application: `88d2f980c9aa69c1bd0b34b90e25385dcf9278c4`.
- [Restricted Drive QA](https://drive.google.com/file/d/1NdyHPVFfdb10ioHnC7YGj46DtMEL1n3i/view):
  `263588` bytes, SHA-256 `009c2edc80a4a7b30db410d986cdf804b9d1ab92f51519e420d278aafd25d0cd`. Parent, size,
  checksum and named-user permissions verified on 2026-12-10.

The workspace shows why a deposit receipt is unavailable. An invoice or
stay-payment confirmation can describe the related reservation but does
not prove the selected hold was captured, released, or refunded. The
existing documents and their permissions are unchanged. A future
receipt requires a verified provider outcome bound to the exact hold,
reference, event time, amount and currency, with scoped document access.

17 focused and 445 composed tests passed. Django checks, migration
drift, the frontend build and static collection passed. Actual local
Django at 1440/390 verified the disabled control and visible evidence
explanation for both hold types. No deployment or provider calls.

Previous record-state QA `fd7c335`: a first run encountered a scratch
static-file collection race while the test suite was reading the same
tree. The clean sequential 442-test run passed. The current pass
collected static files before starting tests.
