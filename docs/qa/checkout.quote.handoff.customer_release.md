# Customer booking release verification

Existing feature: `checkout.quote.handoff`, composed with
`account.authentication.trust`, `checkout.receipt.cancellation_state`,
`checkout.reservation.confirmation_consistency` and
`ops.payments.workspace.receipt_navigation`. Restoration and defect correction,
not a new transaction subsystem or another completion tracker.

Date: December 15, 2026. Owner authorized the complete customer journey and
production replacement only after verification and backup.

## Exact source

- Starting source: `9671e12fe8c7f8440cf8fb18c70268a9da3cf38e`.
- Verified ownership correction: `df10f09cfde26e081f7cce156f10b4b275bd594b`.
- Integrated quote/payment/receipt candidate:
  `32673b077a4477a1fc88e60935cdd3237831a718`.
- Recovered accepted source: `e07114776f8f84d54a32bda3e8046355f8b55084`.
- Existing baseline/rollback: `release/2026.12.12-3`,
  `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`.

Preserved current public restoration, inherited staff reservation entry, sidebar,
verified ownership, SQLite confirmation serialization and physical-unit
inventory. No wholesale checkout rollback, provider configuration or new account
provisioning. Owner staged/unstaged edits retained with unchanged fingerprint.

## Restored contract

1. Inquiry creation is payment-free and retains customer/stay/date/guest context.
2. Staff explicitly issues a reviewed quote; changing a status alone cannot issue
   one. The current reservation workspace exposes the quote action.
3. The correct guest sees frozen stay/deposit amounts, terms, cancellation policy
   and revision through their account or a private revision-bound capability.
4. Guest accepts that current quote before checkout becomes eligible. Canceled,
   stale, unauthorized or unreviewed attempts fail before financial side effects.
5. Receipt statements distinguish pending staff confirmation, confirmed bookings,
   open authorizations, recorded captures, cancellations and missing references.
   Different currencies and abandoned historical attempts are not added together.
6. Staff can navigate to the matching receipt. Guest/business mail remains
   marker-aware; a retry after SMTP failure does not reauthorize money.

Only the previously accepted JSON field/migration 0034 is added. Guarded Stripe
and PayPal updates preserve concurrent terminal states and existing references;
canonical object-lake snapshots/history still update without stale financial
resaves. Unsigned Stripe requests fail closed when the signing secret is absent.

The recovered server-rendered quote form is preserved. Scoped navigation wrapping
fixes its actual staff tablet overflow; the current React workspace is retained.

## Executed verification

| Verification | Actual Result |
| --- | --- |
| Final complete bookings run, all five browser opt-ins | **458 PASS, zero skips**, 100.815s |
| Recovered payment/quote/receipt regression slice | 106 PASS, zero skips |
| Signup, confirmation, logout, password sign-in | Actual isolated Django browser PASS at 1440/834/390 |
| Guest inquiry -> regular manager quote -> guest review/acceptance | Actual isolated Django browser PASS at 1440/834/390 |
| Controlled unavailable-provider response and retry state cleanup | PASS; deliberately no external checkout |
| Sidebar/current reservation form/workspace | PASS in final combined browser run |
| Frontend domain tests | 10 PASS with Node TypeScript transform support |
| Django check | PASS |
| Migration drift | NONE; new accepted 0034 still requires serving activation |
| `npm run build:django` | PASS; committed paired bundle |
| Real SMTP delivery | **FAIL / NOT CONFIRMED** |
| Real external payment checkout and signed provider delivery | **BLOCKED / NOT TESTED**, Stripe HOLD |
| Canonical-local schema/backend activation | NOT PERFORMED |
| Production deployment | NOT PERFORMED |

The first broad run had one immediate sidebar keyboard-focus assertion failure
(446 tests, one error). No sidebar application source changed. Waiting for the
actual asynchronous focus condition retained the assertion; focused 2/2 and the
final 458/458 run passed. Prior harness failures are retained, not omitted.

Browser evidence uses synthetic accounts, disposable file-backed SQLite,
file/capture email, denied external networking and controlled provider failures.
It is not actual deployment, Google/Meta token exchange or real payment evidence.
Synthetic prices and policies are not public offers or production settings.

## Receipt delivery blocker

The existing production SMTP configuration targets the documented agent mailbox.
No credentials were printed, replaced or copied into Git. An allowlisted attempt
used application-generated synthetic inquiry and receipt messages addressed only
to the owned agent inbox and its guest-role alias. It failed. Read-only SMTP
diagnostics reached TLS but disconnected during authentication
(`SMTPServerDisconnected`); no successful delivery is claimed. Chrome search in
the correct agent inbox found no matching QA messages. Do not resend blindly or
label captured/file emails as inbox delivery. Local normal email remains console.

### SMTP credential setup follow-up

The owner completed Google verification in the existing agent mailbox session
and created an app-specific credential named `MLADIS Django SMTP`. No account
reprovisioning, main-password change or financial-provider action was performed.
The private one-use configuration transfer rejected its first request before
writing the canonical `.env`. The worker prematurely closed Google's generated
password dialog, so the one-time value was not saved. This is a worker execution
failure, not a successful SMTP correction or an additional application defect.

The original `.env` was byte-identical after the attempt and remains owner-only
0600. Production settings, workers, schema, data and services were not changed.
The corrected task-only transfer was verified against disposable configuration:
valid one-use CSRF and exact loopback Host succeeded without an Origin header;
wrong CSRF and wrong Host were rejected; non-mail configuration and 0600 mode
were preserved. One fixture test passed. No synthetic credential was written to
the real configuration. This tooling check is not SMTP or inbox evidence.

**Current gate remains BLOCKED:** obtain a replacement one-time generated value,
save it through the existing SMTP configurator, verify the save before closing
Google's dialog, then execute allowlisted application-generated guest and business
delivery and inspect the actual mailbox. Keep credentials out of Git, Drive QA,
logs and chat. The unused Google credential must not be mistaken for a stored
runtime credential. Previously accepted 458/458 booking results are reused,
not rerun or reclassified as real-provider verification. Stripe and deployment
remain HOLD; canonical local health returned `ok` after this no-change attempt.

## Backup and release disposition

The existing production backup helper was hash-matched to the serving baseline
and used with a private directory. Snapshot dated `20261215T193628Z`: 10,667,974
bytes, SHA-256 `68ed5aa3be2b405ef3f67282c3df55231797c1e21b207af911e8e07a419c58b5`.
SQLite integrity passed; media, protected configuration and release identity are
retained on the VM with 0700/0600 modes. No runtime source, service, scheduler,
credentials or transactional data were changed by this backup.

This is an online archival snapshot, not a continuously fenced release backup:
SQLite is consistent, while media was copied separately with normal writers
active. A later activation needs a fresh qualified maintenance backup. Raw
database/media/configuration remain private; only a sanitized receipt is retained
with QA evidence.

**RELEASE HOLD.** Resolve actual SMTP delivery and the existing external-provider
test/Stripe authorization boundary, then qualify the existing full-release
migration/live binding and clean source. The current standard installer includes
unnecessary provisioning/scheduler stages and must not be run as a shortcut.
Do not restore an old database for ordinary code rollback or replace production
data with local data. No new release tag or deployment occurred.

## Visual evidence

See the [actual isolated visual handoff](evidence/customer-booking-release-2026-12-15/README.md).
Existing master, ledger and protected Drive binding carry the same feature IDs.
