# Deposit Summary Financial Integrity

- Feature: `ops.deposits.workspace.summary_integrity`. Owner: Finance Operations.
- Local application `4567c111c138e11ad257e50576640c1c915a25aa`. Serving environments unchanged.
- [Restricted Drive QA](https://drive.google.com/file/d/15fk_92zRr4a4DsiwPml3MPsaQK-oTTWH/view):
  `106247` bytes, SHA-256 `af24d2accd011c02a947e4089a22e7b57465b650133c9e33d0a5c8450ef63a64`.
  Parent, checksum, size and named-user permissions verified on 2026-12-10.

Pending requests and locally recorded authorizations display separately.
Authorization totals require the recorded authorized state and the
corresponding provider reference. Missing authorization references are
flagged, not treated as authorized money. Currency totals remain separate
with no conversion; empty, zero and unresolved states remain distinct.
Canceled and failed counts make no claim of a provider-confirmed result.

10 targeted and 437 composed tests passed; Django checks, migration drift
and collectstatic passed. Chromium 1440/834/390 matched the synthetic data
without horizontal page overflow, uncaught errors or write requests.
Containment, payment actions, expiry and receipts are unchanged. No
deployment or live provider queries.
