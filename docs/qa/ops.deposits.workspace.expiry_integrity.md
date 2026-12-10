# Deposit Expiry Provenance

- Feature: `ops.deposits.workspace.expiry_integrity`. Owner: Finance Operations.
- Local application: `759348fe7eaca2f193f4b16f8954a0f4dcef7818`.
- [Restricted Drive QA](https://drive.google.com/file/d/1DTR1mYtBqXYtIdE6cx_FoM1giXOZ6A_g/view):
  `159453` bytes, SHA-256 `83e15bdc83e63207e21a9b85212dac2b839021764186493aa619adfe69a756a4`. Parent, size, checksum
  and named-user permissions verified on 2026-12-10.

Neither hold type stores provider expiry. Both report it as unknown
without a countdown or substituted entries. The existing stay-payment
capture schedule is labelled separately and includes only eligible
records due now or within 48 hours. Operational dates are not used for
provider-expiry counts. No change to payment actions, status terminology,
receipts or financial records.

8 targeted and 439 composed tests passed. Django checks, migration drift,
collectstatic and the rebuilt frontend passed. Local Chromium 1440/834/390
verified unknown expiry, the distinct capture schedule and its empty state.
No deployment or provider calls.
