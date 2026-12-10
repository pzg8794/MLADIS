# Staff Payment Status Semantics

- Feature: `ops.payments.workspace.status_semantics`. Owner: Finance Operations.
- Local application: `b62876930e0457f9898ed50d64927ded945abc1a`.
- [Restricted Drive QA](https://drive.google.com/file/d/1A1X8K3W5oGrxmAHpA8MJmHKhTPL0WW53/view):
  `184556` bytes, SHA-256 `c90a0949f4beeb69db061ff6d1b8124b6e928339007e1bea8a5dac89006699c8`.
  Verified parent, size, checksum and named-user permissions on 2026-12-10.

Rows, details and filters now use the recorded payment or invoice state.
Selected amounts are labeled as invoice totals, requested, authorized,
captured or released rather than generically paid. A canceled invoice is
not a refund. Partial authorization shows the separate stay and deposit
states only when a shared recorded checkout matches unambiguously. Actions,
amounts, and accounting inclusion rules are unchanged.

425 composed tests passed. The final label/template copy passed all three
targeted tests, and the Django-served browser at 1440/834/390 passed selection,
state filtering and narrow layout. Django checks/migration drift passed;
`npm run build:django` and collectstatic succeeded. No writes or live
providers; all financial fixture states unchanged. No release. Receipt
navigation remains separate.
