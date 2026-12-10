# Deposit Record State Integrity

- Feature: `ops.deposits.workspace.record_state_integrity`. Owner: Finance Operations.
- Local application: `8fbffcb3af1eb2a6ab023f2e665e3427aa967e43`.
- [Restricted Drive QA](https://drive.google.com/file/d/1yTGv2HmueJZwvSbfoUa8drvgvGLufhGN/view):
  `385326` bytes, SHA-256 `da713c90700daef8d245fe6b65d38f392d767e26b3ac35f99dca7a1a50b1dee0`. Parent, checksum,
  byte length and named-user permissions verified on 2026-12-10.

Rows, details, filters, history, payment records and the CSV distinguish
local statuses from provider-confirmed outcomes. Stripe PaymentIntent
and checkout session IDs and PayPal authorization and order IDs keep
their own labels. Wrong-provider references are not used. The workspace
does not infer card brand, provider event time, release, refund, or a
documented financial review. No stored record or lifecycle change.

Eight focused and 442 composed tests passed. Django checks, migration
drift, collectstatic and the frontend build passed. Local Chromium at
1440/834/390 verified filters, typed references, record history,
responsive layout and a matching synthetic CSV export.
No deployment, live provider calls, or receipt changes.
