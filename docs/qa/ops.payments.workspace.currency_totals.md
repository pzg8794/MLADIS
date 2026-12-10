# Payment Summary Currency Totals

- Feature: `ops.payments.workspace.currency_totals`. Owner: Finance Operations.
- Application: `19f43dcaf248171848b4c3c65ade7f1e29325539`. Local review only.
- [Prior workspace QA](https://github.com/pzg8794/MLADIS/blob/3131b4b5d67b04c9bd526575214d17defa4c5421/docs/qa/ops.payments.workspace.md).
- [Restricted Drive QA](https://drive.google.com/file/d/1FRvazJsvD6Fr_hCD7HGx19sg5ZiWSM_d/view):
  `98559` bytes, SHA-256 `f8cbdc632ea6eca1ecea2638df87ef6607665ca4704c8d045dba820a1b7aa755`.
  Parent, size, checksum and named-user permissions read back on 2026-12-10.

All four existing summary cards group amounts by recorded currency. The
existing invoice/hold selection rules and payment actions are unchanged.
No conversion or cross-currency sum. Empty, recorded zero, and unresolved
currency are represented distinctly. The API and Django page have identical
values; the alternate React consumer uses the same strings without
recalculating. No bundle change.

4 focused and 422 composed tests passed; Django checks, migration drift, and
collectstatic passed. Chromium 1440/834/390 verified the Django page and API,
including the EUR/USD split, with no overflow or uncaught exceptions.
No payment writes, provider calls or notifications. SQLite records unchanged.
Status labels and receipt navigation remain separate issues.
