# Staff Payment Confirmation Navigation

- Feature: `ops.payments.workspace.receipt_navigation`. Owner: Finance Operations.
- Local application: `4b7a9405cf25e27404989338ffc3fc9ef8dc3162`.
- [Restricted Drive QA](https://drive.google.com/file/d/1t4pkb4gdV286p0No-Laq1gRcvr5CkFre/view):
  `81586` bytes, SHA-256 `8ea87ff124d077b2cade2920440c5e1f6551d7f921b075bc0652ec3880cb49bc`.
  Parent, size, checksum and named-user permissions verified on 2026-12-10.

Staff can open the payment confirmation from an eligible Payments detail
and download its text. The staff route rechecks recorded transaction
identity, does not publish a guest share token, and leaves guest access
unchanged. No unlinked, unpaid, mismatched, mixed-currency or historically
ambiguous record receives a link. Invoice and payment actions are unchanged.

10 focused and 431 composed tests passed. Django checks, migration drift,
collectstatic and the frontend build passed. Actual Django and Chromium
at 1440/834/390 opened the selected fixture and downloaded a matching
document. No browser exceptions or financial writes; all tested records
unchanged. No deployment or live provider action.
