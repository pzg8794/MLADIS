# checkout.quote.handoff: Held Candidate Paid Sandbox

Application: `0546fb05a024019cbedfdd32255d747548bac6c5`, the unchanged
`review/deposit-receipt-integrity` candidate. Deployment and production
access were not authorized. This record supplements the existing
[operational assessment](website-operational-assessment-2026-12-11.md);
its Release 11 results remain historical and unchanged.

## Test Boundary

Viber granted explicit GO before execution. The remote test reused Chromium,
the committed Django frontend, a fresh migrated SQLite database, local
file-based mail, synthetic accounts and stays, and a Linux network namespace
with loopback only. The provider double replaces Stripe SDK transport calls,
not Django or browser responses. The application generates checkout and
receipts and processes callbacks using the normal application routes. The
fixture signs events using a fixture-only secret; the real application signature
verification remains in place. No confirmed or paid rows are injected.
External Stripe/PayPal acceptance is **BLOCKED**: approved external bindings
were not verified for this runner and no external provider was contacted.

## Verified Flow and Findings

- Quote handoff: synthetic inquiry persisted without payment or holds. Staff
  used Reservations to issue the reviewed quote and a captured email linked to
  the actual guest review. The guest saw the fee breakdown, rules and deposit,
  and explicitly accepted before proceeding.
- Simulated split authorization: $317.25 USD stay and $200.00 USD refundable
  deposit, under the same reviewed quote. The guest download showed the
  matching inquiry reference and $517.25 USD combined authorization total.
- Interruption resumed the same setup session without a second payment pair.
  A first-authorization decline and a stay decline after deposit authorization
  both recovered using the signed callback. Repeated completion callbacks
  did not create additional authorizations or mail. An inventory conflict
  introduced after checkout opened prevented both browser-return and webhook
  authorizations.
- **P1: Receipt and reservation status disagree.** The receipt claims
  confirmation though the persisted booking is still Quoted and overlapping
  dates remain unblocked. Explicit confirmation through Django admin moved
  the record to Confirmed and made overlapping dates unavailable. Correct the
  customer-visible status and establish an explicit, inventory-safe
  confirmation transition; do not introduce an automatic business policy
  without review.
- **P1: Receipt remains misleading after cancellation.** It retains the
  success text instead of identifying the canceled booking and distinguishing
  released authorizations from any captured funds. Use current transaction
  and booking states to render both the page and downloadable statement.
- Cancellation released open stay and deposit holds in the simulated provider
  and persisted their canceled statuses. A captured stay remained captured
  and its open deposit was released; no refund was asserted or simulated.
- Staff Reservations, Payments & Transactions, the staff payment confirmation,
  and Deposits & Holds reconciled with their matching synthetic records in
  all three primary journeys. This does not validate all operations workflows.
- **P2: Reviewed quote overflowed at tablet width.** The 834px Chromium
  viewport on the remote runner reported an 850px document. The local
  Chromium run did not show the same overflow. Keep this as a remote
  layout finding rather than treating it as a payment defect.

Local supplemental check: 434 bookings and operations tests passed. Django
system check, migration drift and collectstatic passed.

[Remote Linux run 48721336751](https://github.com/pzg8794/MLADIS/actions/runs/48721336751),
job 149768207358, QA harness `b32571b6c4d1c3224fdb1edf70e235e8c77e6258`:
36 PASS, 7 FAIL (two state defects on three viewports and one tablet layout
defect), zero uncaught JavaScript errors. Independent local Chromium
rehearsal: 36 PASS, 6 FAIL; the two state defects matched. Runner success
means the evidence run executed, not that the application passed.

Protected Drive evidence key:
`checkout.quote.handoff-0546fb05-verified-2026-12-11.zip`.
Both passed-through execution logs, screenshots, browser assertions and
synthetic record projections are included. Readback matched the established
feature folder, five named users, 5,166,703 bytes, and SHA-256
`e6fb1940e60c95a6ebe36a0910c39d404ff5899a71c2a8e026a5f120bab60a5f`.

Reproduction: [browser definition](site-assessment-paid-browser.cjs),
[provider double](site-assessment-paid-provider.py), and
[fixture runner](run-site-assessment-fixture.sh). In the recorded remote
workflow, the exact candidate is extracted from Git, dependencies are
installed, then Django and Chromium execute inside a network namespace with
only loopback. The flag `MLADIS_PAID_FIXTURE=1` selects the synthetic provider
mode. The normal checkout does not import this QA provider.

Not tested: a real Stripe/PayPal checkout or refund, external mail delivery,
simultaneous multi-worker checkout, and provider transport behavior beyond
the selected fixture outcomes. Failed/duplicate completion cases here apply
to the isolated application and signed simulated callbacks.

## Release Disposition

**HOLD.** The simulated quote, checkout and authorization flow does not prove
a guest can complete a confirmed paid booking. Resolution requires consistent
customer, inventory and staff state, and separately verified test-mode
provider processing. No application, production data, scheduler, provider
account or deployment changes.

Viber independently reviewed QA revision
`43d7e421a122699141f9ed369d8d374b37569ca0`, the exact tested candidate,
remote execution logs, harness, ledger, and protected Drive metadata.
Disposition: evidence accepted; bounded assignment closed. All three
defects, external provider verification, full operational acceptance, and
production release remain open or held as recorded above. No implementation
or production work was authorized by the closeout.
