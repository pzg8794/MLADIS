# checkout.quote.handoff: Held Candidate Paid Sandbox

## Current Scope: Provider Validation Is Separate

The December 11 MLADIS-owned infrastructure pilot is complete and already
supports ordinary small-change delivery; see
[the assessment's current delivery direction](website-operational-assessment-2026-12-11.md#current-delivery-direction--december-11-2026).
The pending Stripe Support inquiry applies only to the deferred CLI
provider-enforced zero-event subscription question. It does not block the
existing synthetic application pipeline or independently reviewed releases.

No direct Stripe-to-MLADIS HTTPS delivery pilot has been established by this
record. Existing HTTPS/tunnel resources and a webhook endpoint alone do not
prove provider routing, sandbox isolation or authentic signed delivery.
Historical restrictions on real provider sessions/events/routing remain
scoped to those actions. This clarification starts no new provider work
and preserves `e07114776f8f84d54a32bda3e8046355f8b55084` unchanged.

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

## P1 Receipt Recheck

Viber authorized a receipt-only correction based on the unchanged
`0546fb05a024019cbedfdd32255d747548bac6c5`. Candidate:
`9ddd1994e85c3e6d3becc16296f7a1568f376b14` on
`review/guest-receipt-state`. Booking decisions, inventory rules, payment
processing and guest receipt permissions were not changed.

- `checkout.reservation.confirmation_consistency`: **PASS**. The guest page
  and download show pending while the booking is Quoted and the date range
  remains available. Following explicit staff confirmation, both show
  confirmed and the date range is blocked. Neither open authorization is
  presented as a capture.
- `checkout.receipt.cancellation_state`: **PASS**. The page and download show
  the canceled booking and distinguish the stay and deposit records. Open
  holds released by cancellation no longer count toward active authorized
  totals. A captured stay remains captured when the deposit is released;
  neither output claims a refund. The staff reservations, payments, payment
  confirmation and deposits views agree with the synthetic records.
- Reviewed quote handoff, recovery after interruption and declines, duplicate
  completion callback, and late inventory collision checks passed again.

[Remote Linux run 48726673519](https://github.com/pzg8794/MLADIS/actions/runs/48726673519),
job 149785739471, QA harness `45fa5772e7e72b04de3d50eed5858f8ce3b22a4c`:
45 PASS, 1 FAIL, zero uncaught JavaScript errors. The two P1 checks passed on
desktop (G-101), tablet (G-102) and mobile (combined) with isolated SQLite,
captured mail and the loopback-only Stripe SDK double. The single failure was
the previously documented tablet quote overflow (850px at an 834px viewport).
Local isolated bookings and operations suite: 440 passed; Django check,
migration drift and collectstatic passed.

Protected Drive evidence key:
`checkout.quote.handoff-9ddd199-receipt-state-2026-12-11.zip`. Readback
confirmed the established feature folder, the same five named-user grants,
2,971,028 bytes, and SHA-256
`4ae66ee8b534f539b208f5cf7467dc87ab559916f4c348ef46540ea4a5b3b41d`.
The archive contains screenshots, synthetic state assertions and execution logs.

Production and deployment remain **HOLD**. External processor verification
remains **BLOCKED** and the tablet P2 remains open. No production access,
provider calls, real communications, or scheduler changes were made.

## Provider-Reference Follow-Up

Viber accepted the reproduced P1 results and requested one correction within
the same scope: a record marked authorized without a matching provider
reference must not be shown or totaled as a verified open authorization.
Successor `48edd3b3be64e7906f1e6f7c45ee37e60720ad0e` reuses the staff Deposits & Holds projection's
reference test. The guest page and download show "Authorization unverified"
and exclude such records from the authorized total. A checkout session alone,
a blank or whitespace reference, or an ID from the wrong provider does not
qualify. Amounts remain separated by currency; cancellation still does not
imply a refund. No state writes or processing changes were introduced.

[Remote Linux run 48727545617](https://github.com/pzg8794/MLADIS/actions/runs/48727545617),
job 149788642919, QA harness `a15bfb9ca36b7b774dbc6c749720c17da961a946`:
54 PASS, 1 existing tablet quote layout FAIL, zero uncaught JavaScript errors.
All nine post-cancellation staff Reservations, Payments and Deposits checks
passed, including captured stay and canceled deposit consistency. The full
isolated bookings and operations suite passed 442 tests, including the
incomplete-reference page and download tests; Django check, migration drift
and collectstatic passed.

Protected Drive evidence key: `checkout.quote.handoff-48edd3b-receipt-state-2026-12-11.zip`.
Readback verified the established feature folder, five existing named users,
4,332,660 bytes, and SHA-256
`ccc3b96fbccf42c4a83feadee1fde8e686f0770b7d555922d4fda97d4d1f8637`. The earlier candidate and evidence remain unchanged.
External provider verification is still **BLOCKED**. Production and deployment
remain **HOLD**.

Viber accepted the exact successor and closed both P1 findings in isolated
scope. Independent review covered QA revision
`d243b1d0e0ed1fd784d45c3eb11db587659159ff`, the application diff, test
definitions, CI execution logs, feature ledger and Drive metadata. Local test
execution remains worker-attested. The unrelated tablet P2 remains open;
full operational acceptance and production release remain **HOLD**.

## P2 Tablet Quote Layout Recheck

Feature ID: `checkout.quote.tablet_layout`. Viber authorized a layout-only
successor from `48edd3b3be64e7906f1e6f7c45ee37e60720ad0e`. Candidate
`4dedaa7c5206906746e9a0f4cdcca8eefcc20850` is on `review/tablet-quote-layout`.
The accepted P1 branch is unchanged.

The guest quote form fit the tablet viewport. Its shared footer did not:
the footer's flex navigation did not wrap above the existing 720px breakpoint,
and its final link extended to x=850 in an 834px viewport, with terms closed
or open. The quote page now opts into footer link wrapping. No overflow is
hidden, and no policy, quote, consent, payment or receipt behavior changed.

The existing Chromium sandbox checks document width and descendant bounds,
opens every quote disclosure by keyboard, checks the visibility and bounds
of both consent checkboxes and the checkout button, then completes the
existing synthetic journeys. Exact measurements (viewport -> document):

| Viewport | Before | After |
| --- | --- | --- |
| Desktop | 1440 -> 1440 | 1440 -> 1440 |
| Tablet | 834 -> 850 | 834 -> 834 |
| Mobile | 390 -> 390 | 390 -> 390 |

[Baseline run 48730588236](https://github.com/pzg8794/MLADIS/actions/runs/48730588236),
job 149798670657, QA `f8aaa0417dba10db2e28960d13aff15b7d70e80a`: 56 PASS, one expected tablet failure.
[Candidate run 48730898919](https://github.com/pzg8794/MLADIS/actions/runs/48730898919),
job 149799696146, QA `34d37c3d8d768b032ed70877527fb4dfb43615e2`: 57 PASS, no failures or
uncaught browser errors. Tested quote, consent, simulated authorization,
receipt and cancellation checks remain passing. Local isolated Django:
442 tests passed, Django check and collectstatic passed, no migration drift.

Protected Drive evidence key: `checkout.quote.tablet_layout-4dedaa7-2026-12-11.zip`.
Named-user ACL, established checkout feature folder, 3,503,252 bytes, and
SHA-256 `9409ae48b2e0ec503a15f3318bc6c16a07a4c8b6f64202a020c717fee52064e8` verified. The archive includes before/after
screenshots, browser measurements and execution logs. Actual external
provider verification remains **BLOCKED**. Production access and deployment
remain **HOLD**.

Viber accepted exact successor `4dedaa7c5206906746e9a0f4cdcca8eefcc20850` and
closed this layout defect for the isolated sandbox. Both remote executions
were independently reviewed. The reviewed Git evidence was
`bd6d43662da69f58ff33f6e664677d513ff682a9`. The accepted P1 candidate
and all production and provider holds remain unchanged.

## External Provider Attribution and PayPal Lifecycle

Exact application: `4dedaa7c5206906746e9a0f4cdcca8eefcc20850`, unchanged.
Viber authorized read-only Stripe attribution and isolated PayPal defect
reproduction only. External checkout execution is **HOLD** for both.

- **Stripe test mode: verified. Approved account attribution: BLOCKED.**
  Using only the dedicated test binding, read-only balance and account
  requests returned 200, and Stripe reported `livemode=false`. The provider
  dashboard display label contains MLADIS, but the business profile name is
  unset and no business/support URL or account/support email domain matched.
  No exact approved test-account ID was found in the checked Git or protected
  Drive index. The Dashboard requires sign-in and the connector requires
  reauthentication. A display label is corroboration, not a pinned identity
  match. The earlier preflight also found no enabled test webhook endpoint.
- **PayPal deposit terminal state: FAIL in four isolated cases.** Both
  simulated void and capture reached their expected terminal states through
  the real service. The approval-return HTTP route then rewrote each
  (`canceled` and `captured`) to `requires_capture` and told the guest the
  authorization was recorded. The return performed zero provider calls and
  created no extra deposit. A guest confirmation and staff copy were captured
  in memory for each fixture without the existing sent marker; a fixture
  with the marker still regressed in state and messaging but sent no new mail.
  The affected early-return branch is `PayPalDamageDepositService.authorize_order`.
  This verifies the application defect, not a PayPal sandbox transaction.

Reproduction: [evidence-only script](site-assessment-paypal-lifecycle.py)
via Django shell against an exact archive of the candidate, a freshly
migrated disposable SQLite database, locmem mail and fixture-only PayPal
settings. The macOS sandbox denied network and writes outside scratch;
the test double replaced only token/API transport. The script exercises
the application return route with Django's HTTP test client and emits a
sanitized JSON result. Keep the 57 previous browser passes separate.

Protected Drive evidence key: `checkout.external_provider.sandbox-4dedaa7-attribution-lifecycle-2026-12-11.zip`. Readback matched
the existing checkout evidence folder, five named-user grants,
2,194 bytes and SHA-256
`ecc71e39abb8879d174a4dbd5a3e99f8702a6c1022e755a2c2011d2b4fb07375`. No raw Stripe response, account ID,
credential, provider token, or customer data was retained in the evidence.
No application correction, provider transaction, production access or
deployment was performed.

Viber closed the evidence-only assignment after reviewing QA revision
`549d1aa3fe6e6181f49c93e87055c31304685437`, exact application source, ledger
and Drive metadata. Stripe attribution remains **BLOCKED**, not a confirmed
mismatch. PayPal terminal-state integrity remains a **P1** requiring a
separate correction. The isolated execution and authenticated Stripe GETs
were worker-attested; they were not rerun by Viber.

## PayPal P1 Terminal-State Correction

Viber authorized a bounded successor to unchanged
`4dedaa7c5206906746e9a0f4cdcca8eefcc20850`. Tested successor:
`0bf62e7123abacbeb4d76dd8e6461873ff43aef9` on `review/paypal-terminal-state`.
Existing PayPal references no longer trigger a write or a new email on
replay. The return reports canceled or captured as recorded rather than
announcing a new authorization. First approval persists an authorization
only for an unambiguous PayPal order still in `checkout_created` with no
authorization reference, via a single conditional database update. A
terminal update that intervenes before the write wins. Missing, ambiguous,
blank and mismatched references fail closed. The response-order check uses
the [PayPal Orders v2 authorize contract](https://developer.paypal.com/api/orders/v2/orders-authorize).
No new provider operations, schema, reconciliation or checkout UI changes.

- Same isolated Django HTTP/SQLite reproduction: base 4 FAIL; successor
  4 PASS. Terminal replays changed no deposit fields or record counts,
  made zero provider/OAuth calls, generated zero mail, and used accurate
  guest messaging. Only placeholder data and sandbox transport doubles were used.
- 12 focused Django checks passed, covering normal approval, repeat open
  hold, invalid references, and canceled/captured writes interleaved before
  the conditional update. Interleaving was deterministic, not a timed
  multi-worker load test. Full isolated bookings/operations: 447 passed;
  Django check and collectstatic passed; no migration drift.
- [Remote Linux run 48734900168](https://github.com/pzg8794/MLADIS/actions/runs/48734900168),
  harness `4426b6d1432e551a2d84565f5d0207d939ad4ab1`: attempt 1 (149812823021)
  39 PASS, one tablet inquiry timeout before checkout; attempt 2 (149813718417)
  57 PASS, zero failures or uncaught browser errors, same code and harness.
  This is the existing synthetic booking regression, not provider acceptance.

Protected Drive evidence key: `checkout.paypal.authorization-0bf62e7-terminal-state-2026-12-11.zip`.
Verified established feature folder, five named-user grants, 332,797 bytes,
and SHA-256 `3636804f8c692319cafe2b065996aa66b689d77c6fc6558006f3b61bd5ee2735`.
Both external provider tests and production release remain on **HOLD**.

Viber accepted exact successor `0bf62e7123abacbeb4d76dd8e6461873ff43aef9` and
closed the P1 in isolated scope. Independent review covered the two source
diffs, test definitions, both CI attempts, ledger and protected Drive
metadata for QA `c3698e883b4c802b674147f792495d715f5e34a9`. Local tests were
worker-attested. Provider-side reconciliation during an authorization race
is unverified; neither provider nor production was cleared.

## Stripe Account and Signed Route Verification

Exact unchanged application: `0bf62e7123abacbeb4d76dd8e6461873ff43aef9`.
Viber authorized read-only attribution and disposable sandbox checks.

- **Approved test account attribution: PASS.** Two independently sourced
  Stripe test-mode notifications for the MLADIS domain, dated June 10 and
  June 17, 2026, in the protected MLADIS mailbox name the same account.
  Provider sender authentication matched (DKIM and DMARC passed).
  Using only the dedicated test binding, Stripe returned HTTP 200, reported
  `livemode=false`, and returned the exact same account ID. The identifier
  was compared privately; no ID, raw mail, credentials or API body were
  included in evidence.
- **Django signature handling with a configured secret: PASS (7 cases).**
  [Fixture harness](site-assessment-stripe-signature.py) exercised the real
  Django route and Stripe SDK validation in network-denied SQLite. Valid
  input returned 200 and updated one synthetic deposit, with two messages
  captured only in memory. Duplicate valid input produced no new financial
  records or notices. Invalid, wrong-secret, unsigned, modified and malformed
  input returned 400 without changing financial rows or generating notices.
  Zero external provider calls occurred in the sandbox. Fixture signatures
  are not provider-generated delivery evidence. See
  [Stripe's signature troubleshooting reference](https://docs.stripe.com/events/manage-webhook-endpoints#signature-errors).
- **Actual upstream signed test delivery: BLOCKED.** Read-only provider
  inventory returned one test endpoint, zero enabled. No approved forwarding
  path into an isolated external-egress runtime was verified.
- **Separate security finding (source only):** When the signing secret is
  empty, the exact application's webhook route parses unsigned JSON before
  dispatching to payment handlers. That configuration-dependent fallback
  was not invoked in this assignment; production was not checked and no
  code or setting changed. Fail closed on missing configuration in a
  separately authorized correction.

Protected Drive evidence key: `checkout.stripe.webhook-0bf62e7-account-signatures-2026-12-11.zip`.
Verified established feature folder, five named-user grants, 2,241 bytes,
and SHA-256 `a4172269e5f33398a6e6f93ee4ae12d5a395e1022347c54c6e795103a2a33f06`.
No provider events or transactions, live credential use, webhook activation,
production access, or deployment. External checkout remains on **HOLD**.

Viber accepted the bounded attribution and signature evidence and closed
the assignment after reviewing QA
`f38f49440e85fbb05d03d773fe78913184470a20`, the exact source, harness,
ledger, and Drive metadata. The account comparison and fixture execution
were worker-attested. Genuine upstream delivery remains **BLOCKED**; the
missing-secret security finding remains open.

## Stripe Missing-Secret P1 Correction

Viber authorized a defensive, isolated successor to unchanged
`0bf62e7123abacbeb4d76dd8e6461873ff43aef9`. Tested revision:
`e07114776f8f84d54a32bda3e8046355f8b55084` on `review/stripe-webhook-fail-closed`.
The Django route now returns an empty HTTP 503 when the signing secret is
absent, empty, or whitespace-only. Rejection occurs before the body is read,
the SDK verifier is called, or any payment handler runs. With a usable secret,
the existing Stripe SDK verification, HTTP 400 rejection, and payment handlers
are unchanged. No settings, retry policy, dependencies or schema changed.

- Nine focused Django tests passed. The new tests exercise all three missing
  configuration cases with an empty request, assert the body, verifier, and
  three handler methods are not used, and verify no financial or mail changes.
- Seven existing SDK fixture checks passed again using the real signature
  verifier, disposable SQLite and denied network. Five bad inputs returned
  400 without financial or mail changes; valid and duplicate requests
  returned 200 without duplicate financial records or notices.
- Full isolated bookings/operations: 449 passed. Django check and collectstatic
  passed; migration drift absent.
- [Remote run 48737506470](https://github.com/pzg8794/MLADIS/actions/runs/48737506470),
  job 149821439252, harness `de4945c9b3101dfa4d1c77072690945648a8279c`:
  57 PASS, zero failures or uncaught browser errors. Existing synthetic
  checkout coverage ran in the loopback-only provider-double sandbox.

Protected Drive evidence key: `checkout.stripe.webhook.missing_secret-e071147-2026-12-11.zip`.
Verified established folder, unchanged five named-user grants, 5,225 bytes,
and SHA-256 `77590239b8d60858d2737c9cf3821b6e7f6db358dbcc0eb298c53dc0409a50d8`.
Real upstream signed delivery remains **BLOCKED** and external checkout and
production release remain **HOLD**. No provider calls, real notifications,
production access, credential changes or deployment.

Viber accepted exact successor `e07114776f8f84d54a32bda3e8046355f8b55084` and
closed the missing-secret P1 in isolated scope after reviewing the diff,
test definitions, CI execution logs, ledger and Drive metadata at QA
`c27356c7f15fb08354ac96102b23a6bad8870ea3`. Local test execution was
worker-attested. Upstream signed delivery and production exposure remain
unverified; no release approval was given.

## Stripe Upstream Delivery Readiness

**BLOCKED.** Viber granted read-only discovery only for exact unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084`. Event generation, resend and
destination changes were not authorized. Accepted account attribution and
fixture signature checks were not repeated.

- Read-only test-mode Stripe endpoint inventory completed: one destination,
  disabled, classified as a production hostname. It is not suitable for
  isolated delivery. No request was sent to that destination.
- No existing Stripe CLI or listener was found. The documented named tunnel
  is running toward local port 8000. The listener uses the canonical dev
  checkout, whose head differs from the approved candidate. Its environment
  file is not explicit test-only, includes live-shaped Stripe bindings, and
  does not specify a captured-mail backend. This is not the isolated runner.
  The existing exact-candidate fixture runner has only loopback access.
- The known signing-secret binding is present but is not verified for any
  isolated listener or destination. No secret was exposed or changed.
- Stripe returned no existing test-mode `account.updated` or `ping` in the
  queried 30-day window. No alternative nonfinancial event was cleared.
  No event, provider object or transaction was created or resent.

Requires separate authorization: establish a test-only delivery path into an
isolated exact-candidate runtime, with disposable data, captured mail, explicit
test mode and the matching signing secret. An approved private
[Stripe CLI forwarder](https://docs.stripe.com/webhooks#local-listener) would
avoid reusing the production-host destination or redirecting the ordinary
dev tunnel. Then obtain clearance for one available nonfinancial test event
and verify authenticated receipt with no financial or notification changes.

Protected Drive evidence key: `checkout.stripe.webhook.upstream_delivery-e071147-2026-12-11.json`.
Readback verified the existing folder, five unchanged named-user grants,
1,139 bytes and SHA-256 `46fb38c867f2f2d7586e08f910fc929128128a35aad2033d30dc707f68ae471f`.
No application, configuration, runtime, production or deployment changes.

Viber accepted the blocked readiness result after reviewing QA
`70cfb5e678049847a51bb764975ca46793174657`, the ledger and protected Drive
metadata. Provider inventory and runtime observations are worker-attested.
Isolated forwarding is a prerequisite requiring separate authorization,
not permission to provision, reconfigure or deliver an event.

## Stripe Secret-Only Forwarder Readiness

**Signing-secret binding: PASS. Genuine upstream delivery: BLOCKED.**
Viber cleared temporary official CLI staging and secret-only verification
against exact unchanged `e07114776f8f84d54a32bda3e8046355f8b55084`.
Active listening, subscribing, forwarding and event delivery remained on hold.

- Staged the [official Stripe CLI v1.56.2 release](https://github.com/stripe/stripe-cli/releases/tag/v1.56.2)
  in task scratch only. Verified the macOS arm64 archive against the release
  checksum. Inspected the [pinned secret-only branch](https://github.com/stripe/stripe-cli/blob/v1.56.2/pkg/cmd/listen.go)
  and its session path before use: the CLI makes a transient session request,
  retrieves the signing secret and exits before connecting the event loop.
- Used the already-approved dedicated test credential and an empty isolated
  CLI home, with updates and telemetry disabled, no public forwarding target,
  no inbound networking and no persisted login. The secret-only command
  returned exit 0 and a valid signing-secret format. No active listener ran.
- Archived the exact application into scratch. Migrated disposable SQLite
  in a network-denied Django process, with explicit test mode, captured
  mail and no Stripe API keys in the application environment. Django loaded
  the returned secret and matched it in memory. No webhook request, financial
  rows or notifications were produced. Neither secret nor its digest was
  recorded. No changes to existing configurations, tunnel or destinations.

The binding applied only to this check, not a future listener. Revalidate
the association if active forwarding is separately authorized. Genuine
signed delivery still needs an approved event and isolation at execution.

Protected Drive evidence key: `checkout.stripe.webhook.upstream_delivery-e071147-binding-2026-12-11.json`.
Verified existing feature folder, five unchanged named-user grants, 523 bytes
and evidence-file SHA-256 `923992e3a24626e4511a0f0185b6d74a86ca5bc61ea508558d07888f4f5985d1`.
External checkout and production release remain on **HOLD**.

Viber accepted the secret-only binding on unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084` and closed the bounded assignment
after review of QA `a621d9584d9704bc55bb6a30b1b52a3d5ed08571` and the protected
evidence. Execution and cleanup were worker-attested. Active forwarding
and genuine Stripe-signed delivery remain blocked; no new work was authorized.

## Authorized Single-Event Stripe Delivery Attempt

**BLOCKED before event creation.** Viber cleared one
`test_helpers.test_clock.created` event on unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084`, via official Stripe CLI 1.56.2
and exactly one standalone, unattached test clock. Clock creation was
conditional on active listener readiness and secret binding.

- The previously approved dedicated test credential returned HTTP 200
  with `livemode=false`. Stripe's v1 endpoints and v2 event destinations
  each returned one record and no enabled destination eligible for the
  selected event. No destination was used or reconfigured.
- Verified the CLI archive checksum and migrated disposable SQLite from
  the exact Git archive. Django was network-denied with only test-mode
  configuration and captured mail; its environment contained no Stripe API
  keys. The CLI was scoped to `--events-from @self` and the single approved
  event type, with HTTPS egress and a task-owned loopback-only delivery gate.
- The active CLI did not report ready within the bounded startup check.
  The cause was not established; no signing secret was recorded. Stopped
  the CLI and closed the gate before any test clock creation request.
  Active-session secret binding and genuine signed Django delivery were
  **NOT TESTED**. Zero events were admitted; no transaction, external
  notification, production, or deployment action occurred.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-single-event-2026-12-11.json`.
Readback verified the existing feature folder, five matching named-user
grants, 1,209 bytes and SHA-256
`d024a203dda149f451694c8f93961b790eef96836d97f36f16f7c949d45e629f`.
The prior secret-only binding pass still applies only to that earlier
session. External checkout and production release remain on **HOLD**.

Viber reviewed QA `14541949c7f13145880a5fb9bb87ed5bf00ae338` and the
ledger, accepted the blocked disposition, and closed the assignment
without authorizing a retry. Runtime execution, Drive readback and cleanup
remain worker-attested. The listener startup cause was not established.

## Stripe Listener Startup Diagnosis

**ROOT CAUSE VERIFIED offline.** Viber cleared diagnosis against the
unchanged `e07114776f8f84d54a32bda3e8046355f8b55084` candidate. The previous
runner used `(remote tcp "127.0.0.1:<port>")` in its macOS sandbox profile.
On this host `sandbox-exec` rejected it with exit 65 because its network
address matcher requires `localhost` or `*`. This happened before Stripe CLI
could execute. The runner collapsed early process exit and elapsed deadline
into the same readiness status and discarded the explanatory stderr.

- [Offline regression harness](site-assessment-stripe-readiness.py):
  run with Python 3 and pass a disposable scratch path plus the verified
  macOS arm64 Stripe CLI 1.56.2 executable in that scratch's `bin/`
  directory. The old profile reproduced exit 65. Changing only the SBPL
  host matcher to `localhost:<port>` let the official CLI help exit 0
  under a full network denial. The separate socket-only control verified
  connection to the authorized IPv4 loopback port, rejection at another
  open loopback port, and denial of inbound bind. The gate's numeric
  `127.0.0.1` bind remains correct; the matcher is the failing syntax.
- Six deterministic readiness controls passed on three consecutive runs:
  stdout, split ANSI stderr, delayed readiness, early exit, malformed
  marker and deadline expiry. The detector preserves the exit code or
  deadline classification without exporting raw CLI output or secrets.
- Pinned [CLI](https://github.com/stripe/stripe-cli/blob/v1.56.2/pkg/cmd/listen.go)
  and [proxy](https://github.com/stripe/stripe-cli/blob/v1.56.2/pkg/proxy/proxy.go)
  source distinguish the initial HTTPS session from active readiness after
  a WebSocket connection. As the failure was reproduced before either stage,
  no outbound Stripe check, event subscription or application request was
  performed. Active readiness, its secret binding and signed delivery
  remain **NOT TESTED**. The previous blocked result remains unchanged.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-readiness-diagnosis-2026-12-11.json`.
Readback verified the existing feature folder, five matching named-user
grants, 1,463 bytes and SHA-256
`adb19eee432ee16f10f0700b779f8cce1c89fbeb6b3baf593f919ca73fa75930`.
No test events, transactions, provider business-object changes, production
access or deployment. A future active attempt requires separate approval.

Viber reviewed QA `15f6bff4990f3c1bd5655153a4e7af07ebbaebeb`, accepted
the root cause and closed the diagnosis. Local socket controls do not
establish Stripe-specific external egress or active connectivity. Execution,
protected Drive readback and cleanup remain worker-attested. No retry or
new execution was authorized.

## Active Stripe Listener Readiness Preflight

**BLOCKED before subscription** on unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084`. Viber's conditional GO required
verified Stripe-specific TLS egress and controls for account scope and
unexpected upstream events. The corrected `localhost` rule launched the
checksum-verified Stripe CLI 1.56.2 help path with no forwarding target,
no credentials and all networking denied (exit 0). Help is not a readiness
or binding test.

- The pinned [session construction](https://github.com/stripe/stripe-cli/blob/v1.56.2/pkg/proxy/proxy.go#L263-L285)
  does not pass the listener's type or account-source flags as provider
  session filters. The [event processor](https://github.com/stripe/stripe-cli/blob/v1.56.2/pkg/proxy/webhook_event_processor.go#L113-L179)
  acknowledges valid events before applying local type and source filters.
  A no-forwarding run prevents application delivery, not upstream receipt
  or acknowledgement; a stdout watcher would see only events that pass.
- The corrected socket rule addresses local startup, not external provider
  enforcement. No approved Stripe-specific egress and pre-ack abort path
  were verified in the existing setup. The WebSocket connection was not
  started, and the earlier secret-only check was not repeated.

**NOT TESTED:** active listener readiness, same-session signing-secret
binding, or signed Django delivery. No CLI authentication session or
application request, event, transaction, or provider business-object
mutation. No credentials loaded, persistent settings changed, tunnel used,
production accessed, or deployment performed. Preserve the earlier
secret-only and startup diagnosis results. Release stays on **HOLD**.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-active-readiness-preflight-2026-12-11.json`.
Readback verified the existing feature folder, five matching named-user
grants, 1,247 bytes and SHA-256
`ca1b548189b0f1cf1ac36fb95b921fda34f4b198c7088a605cf45e4d0a66e4b1`.

Viber reviewed QA `68a5656b06d381cfcf4da403bdd3cfe7f46cd124` and the
feature ledger, accepted the blocked preflight, and closed the assignment.
Offline execution, Drive metadata readback and cleanup are worker-attested.
No new execution was authorized; further readiness work requires a material
change in available isolation controls.

## Offline Stripe Transport Isolation Design

**OFFLINE DESIGN VERIFIED** for unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084`. Viber approved only a design
and loopback prototype. The pinned upstream CLI v1.56.2 source is
`762069895e072ffb6bdb6a5fc88de8b1ab7b3d16`. No provider session or
credential was used.

**Egress.** In a separately reviewed implementation, give the CLI
process access to exactly one task-owned Unix socket. Deny direct IP
egress and all other socket paths; start with a clean proxy environment
and no inherited network descriptors. Run the broker separately with a
private directory and a fixed per-role destination map: Stripe's session
API at `api.stripe.com:443` and one independently verified exact
provider-owned WSS authority (not learned automatically into the allowlist
from the session response). Reject wildcard suffixes, IP literals,
nondefault ports, alternate proxies, redirects and insecure schemes.
Restrict the broker to the approved resolved addresses, reject nonpublic
or changed answers and pin the resolution for the bounded run. Verify
certificate trust and the exact DNS identity with normal TLS verification.
A blind CONNECT relay alone is insufficient: the broker must own verified
upstream TLS, or enforce the client's TLS name at the dial boundary with
an equally restrictive broker and exact certificate checks. Never disable
TLS verification. The stock Unix-socket dial path delegates TLS to its
broker; that assumption needs explicit validation for both HTTPS and WSS.
Do not repurpose the existing tunnel, production endpoints or local runtime.

**Pre-ACK guard.** Stock CLI flags are insufficient. In the pinned
[WebSocket read pump](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/websocket/client.go#L376-L439),
set a frame read limit and place the synchronous guard immediately after
frame receipt, before raw debug logging and handler goroutine creation.
The later [event processor](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/proxy/webhook_event_processor.go#L113-L179)
can ACK before filtering, so a listener wrapper or stdout filter is too
late. Readiness-only uses a zero-event budget: first data frame terminally
aborts and cancels the session, with no reconnect, ACK, dispatch, retained
payload or forwarding. Transport control frames are handled by the
WebSocket library. A separate, explicitly armed test could admit one
snapshot event only after binding the verified test account to that
session, rejecting connected-account/context markers, validating exact
test mode and allowlisted type/object, and consuming the one-shot permit
before dispatch. Reject duplicate or case-ambiguous JSON keys, malformed
frames and second frames fail-closed, with sanitized reason codes only.
The prototype models the pre-dispatch permit and side effects, not a
patched provider client. The connector can still receive bytes before
the guard; this is not proof of provider-side subscription isolation.

**Evidence.** The [offline QA harness](site-assessment-stripe-transport.py)
ran five tests in each of three consecutive runs. The broker used two
approved fixture authorities and local TLS; six mismatched authorities,
an untrusted certificate, a wrong hostname, and direct IPv4, IPv6 and
other Unix socket access were denied. Fifteen rejection fixtures,
wrong/missing account attestation and zero-budget cases had no simulated
ACK, log, dispatch or forwarding. Sequential and concurrent duplicate
controls confirmed one permit cannot admit two frames. Run with Python
3.11+, OpenSSL and macOS `sandbox-exec`, setting `TASK_SCRATCH` to a
private real-path scratch directory. No fixture certificates were retained.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-offline-transport-design-2026-12-11.json`.
Readback verified exact parent, five matching named-user grants, 1,260 bytes
and SHA-256
`a69459100c8c13463f8b6f415702f6386a6a17b00a4a1266a266de61be9cd7af`.
CLI integration, exact provider WSS recipient, external egress, active
readiness, same-session binding and upstream delivery remain unverified.
Separate approval is required before integration or authenticated testing.
No Stripe calls, real events, transactions, production access or deployment.

Viber reviewed QA `f5f32c718602d8a3ff1aa77c08afd5b6b6764156`, the prototype
and pinned source, and accepted the bounded offline design. For a separately
approved integration, protect the broker socket and parent against CLI-side
replacement, verify the exact provider WSS authority and Go TLS transport,
and test real envelope handling and terminal cancellation without reconnect.
Test execution, Drive readback and cleanup remain worker-attested. No
integration or authenticated test was authorized.

## Offline Integration into Stripe CLI 1.56.2

**OFFLINE INTEGRATION VERIFIED, FIXTURE ONLY.** Viber cleared a bounded
integration for unchanged MLADIS
`e07114776f8f84d54a32bda3e8046355f8b55084`. Apply the
[fixture patch](stripe-cli-v1.56.2-mladisoffline.patch) only to Stripe CLI
v1.56.2 source `762069895e072ffb6bdb6a5fc88de8b1ab7b3d16`.
Upstream copyright (c) Stripe; modified for MLADIS offline QA.
The [unmodified upstream license](stripe-cli-v1.56.2-LICENSE.txt) is included.

- The `mladisoffline` build tag substitutes a fixture-only entry point for
  the stock CLI entry point. It uses the pinned Go session HTTP requester
  and shared Gorilla WebSocket dial path with brokered TLS. It cannot load
  credentials or use a provider authority, proxy fallback, update path or
  forwarding target. The Go broker accepts only the two exact fixture
  authorities and pre-bound loopback addresses, verifies TLS trust and
  SNI, and rejects unauthorized authority or an unapproved session URL.
  HTTPS redirects are not followed. The macOS child may connect to exactly
  the broker's Unix socket, with all other network and filesystem writes
  denied. This was tested with real sockets and TLS, not mocked clients.
- The zero-budget guard calls Gorilla's actual control-frame-aware reader
  with a size limit. The first application-data header closes the session
  without reading its body. The guarded path never starts stock raw payload
  logging, dispatch, ACK or reconnect pumps. Ping/pong, snapshot, thin,
  malformed, binary, fragmented, oversized, close and cancellation paths
  (including a cancellation/data race) were exercised in loopback.
  Tests assert one request and one WebSocket connection on established
  sessions, no application-data replies, sanitized output, and teardown.
- Fixture tests denied wrong hostname, untrusted certificate, unapproved or
  plaintext WSS, HTTPS redirects, direct IPv4/IPv6, another Unix socket,
  socket unlink/rename, and parent rename. The broker test checks denial
  of a lookalike authority before any TLS dial.

Reproduce with a checksum-verified Go 1.27.3 darwin/arm64 toolchain,
dependency cache verified against upstream `go.sum`, and private scratch
paths for Go caches and `TMPDIR`. For build and execution, set
`GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off GOENV=off` after staging
dependencies from the Go module proxy; no Stripe destinations were used.

```sh
git apply --check /path/to/stripe-cli-v1.56.2-mladisoffline.patch
git apply /path/to/stripe-cli-v1.56.2-mladisoffline.patch
CGO_ENABLED=0 go build -mod=readonly -tags mladisoffline -trimpath -buildvcs=false \
  -o "$TMPDIR/mladis-stripe-fixture" ./cmd/stripe
export MLADIS_FIXTURE_BINARY="$TMPDIR/mladis-stripe-fixture"
CGO_ENABLED=0 go test -mod=readonly -count=3 \
  ./internal/mladisguard ./pkg/websocket ./pkg/stripe ./pkg/stripeauth
CGO_ENABLED=1 go test -mod=readonly -race ./internal/mladisguard
```

All four suites passed three runs: 54 integration, 51 WebSocket, 381
Stripe and 27 Stripe auth Go test/subtest pass records. The focused race
run passed. Applying the retained patch to a clean exact archive rebuilt
the byte-identical tagged binary. Patch SHA-256
`a153d676ae8925f6f88cca1df0a3fe1de6cdcf0d5597533dda6e4bf1c4ac795e`;
darwin/arm64 binary SHA-256
`e69435da75444d35925d6597f484e661c53bcca43fae823e2008007ff14c3707`.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-offline-cli-integration-2026-12-11.json`.
Readback verified exact parent, five matching named-user grants, 1,952 bytes
and SHA-256
`77dc882efd2aea0a176a429a0320585355467779624c6c3abfc3a920e61a2179`.

The official WSS authority is unprovisioned. The patch does not establish
real Stripe-specific egress or provider-side subscription isolation, and
does not implement any one-event permit. Actual provider readiness,
signing-secret binding and delivery remain untested. No Stripe calls,
credentials, provider events, transactions, production access or release.

Viber reviewed QA `d5ad5a9451592d4d25f43fbac76a1433b912ff88`, the
complete patch, regression definitions and ledger, and independently
confirmed the protected Drive metadata. Viber accepted the fixture-only
integration and closed the assignment. Test execution, the binary rebuild,
and cleanup remain worker-attested. No authenticated test, provider-capable
extension or new execution was authorized.

## WSS Authority Discovery and Disabled Readiness Checklist

**BLOCKED: exact session authority not established.** Viber cleared
discovery and preparation only for unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084` and pinned Stripe CLI source
`762069895e072ffb6bdb6a5fc88de8b1ab7b3d16`.

- [Stripe CLI session source](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripeauth/client.go#L67-L105)
  and its [response schema](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripeauth/messages.go)
  show that the CLI obtains its destination from the session response,
  not a fixed WebSocket hostname. The unauthenticated
  [Stripe Dashboard](https://dashboard.stripe.com/login) HTTPS response's
  Content-Security-Policy lists four Stripe CLI WSS hosts. It corroborates
  their public attribution but does not distinguish which host this test
  account would receive. The existing sanitized records contain no exact
  session authority. Do not use historical issue reports to fill that gap.
- Exercised 11 offline URL extraction controls. Sent one conditionally
  approved HTTPS-only session metadata request to the exact API
  `api.stripe.com:443`, with certificate and hostname verification,
  a single pinned public connection, no forwarding target, proxy,
  redirect or retry, and the previously approved test credential.
  Stripe returned HTTP 400; the error body was not read or retained.
  No WSS authority was observed. The HTTP error's cause is unknown.
  No second attempt, WSS dial, subscription or delivery occurred.

**Readiness checklist, prepared but disabled:**

- [ ] Obtain the exact session WSS authority from authoritative evidence,
  independently attribute the exact host, and review any change rather than
  auto-allowlisting a new host. A session response alone does not prove
  the WSS peer's TLS identity or hostname stability.
- [ ] Review a provider-capable successor of the accepted fixture-only
  patch before execution. Keep exact `api.stripe.com:443` and a separately
  vetted WSS authority in distinct broker roles; deny unknown addresses,
  redirects, insecure TLS, arbitrary ports, proxy fallback and DNS drift.
  Preserve direct IPv4/IPv6 denial and protecting the broker socket and
  its parent from CLI-side replacement. Verify certificate chain and
  exact hostname before any WebSocket upgrade.
- [ ] Keep zero event allowance and no forwarding target. Abort after the
  first application data frame header, before payload logging, dispatch,
  acknowledgement or retention. Stop on the first error, deadline or
  unexpected frame; no reconnect. The fixture verified this locally,
  not the provider's subscription scope.
- [ ] For a separately authorized run, bind the returned secret directly
  from that same session in memory to exact archived Django with disposable
  SQLite, captured mail, no Stripe API key and no Django egress. Compare
  it in memory only, require a real WSS readiness signal, and terminate
  and reap the guarded listener and broker. Use only a sanitized readiness
  and binding result, with zero application requests or business changes.
- [ ] Obtain separate GO for any further session discovery, provider-capable
  implementation or active execution. No permission for any of those is
  carried forward from the completed discovery attempt.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-wss-authority-prep-2026-12-11.json`.
Readback verified exact parent, five matching named-user grants, 1,043 bytes
and SHA-256
`44ea53aba48d010d937571ed830fb2aa3d0b978949d2a1f30e431633a22ff7de`.
No credentials, raw session metadata, account or session identifiers, or
session URL were retained. Broker settings, fixture patch, and application
were unchanged. Active readiness, same-session binding, genuine delivery,
external checkout and release stay on **HOLD**.

Viber reviewed QA `7117737f51b9e7ec7dbc284b81b554ec67cdfb38`, the ledger
and disabled checklist, independently verified the protected Drive
metadata, and accepted the blocked result. Offline and HTTPS execution
and cleanup remain worker-attested. Assignment closed without retry or
active execution authorization.

## Offline Diagnosis of the Session HTTP 400

**REQUEST DIFFERENCES VERIFIED; PROVIDER CAUSE UNRESOLVED.** Viber cleared
offline comparison only for unchanged
`e07114776f8f84d54a32bda3e8046355f8b55084` and Stripe CLI 1.56.2 commit
`762069895e072ffb6bdb6a5fc88de8b1ab7b3d16`. The original HTTP 400 body
was not read or retained. The prior request was reconstructed from its
task implementation using synthetic placeholders, not a saved wire log.

| Area | Prior discovery vs. native CLI for a plain test key |
| --- | --- |
| Method and body | Match: POST to `api.stripe.com/v1/stripecli/sessions`, form encoding, and identical single-feature form bytes with the same device name: `device_name` and `websocket_features[]=webhooks`. The native authorizer repeats the array key for multiple features. With no forwarding, no optional forwarding or filter form fields were sent. |
| Credential handling | Match for the plain API-key path: Bearer authentication, no explicit Stripe account context or livemode header. Native OAK credentials additionally set `Stripe-Context` and `Stripe-Livemode`; this is a different credential path, not missing fields for a plain key. No real credentials were inspected or substituted. |
| API version | Different: discovery supplied `Stripe-Version: 2019-03-14`; native session authorizer supplies no lock to that version. The constant exists elsewhere in the CLI but is not attached to this request. |
| Client identification | Different: native Go requester sets `User-Agent` and `X-Stripe-Client-User-Agent`; the hand-built request omitted both. |
| Compression and transport | Native sets `Accept-Encoding: identity`; prior discovery omitted it. Discovery pinned one public address, verified the API hostname over TLS, and disabled proxy, redirects and retries. The stock Go client is proxy-aware, and the listen command does not set its explicit no-follow option. These are source findings, not evidence of an infrastructure failure. |

The [native authorizer](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripeauth/client.go#L67-L123)
and [requester](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripe/client.go#L145-L196)
were exercised unchanged by the
[sanitized capture fixture](site-assessment-stripe-session-capture_test.go).
It ran in a macOS child allowed to connect only to a task-owned Unix
socket, with no Stripe networking, keychain, proxy or real key.
Three runs passed with five local requests each: secret-only success,
secret-only typed 400 with no retry, synthetic OAK 400, non-JSON 400,
and native array form repetition. The race-detector run passed. The
native authorizer normally attaches the error body and parsed code to
its error object; the fixture emits only assertions, not that body.
The fixture response does not model Stripe acceptance or a provider
rejection reason.

Reproduce by copying the fixture to `pkg/stripeauth/` in disposable
pinned CLI source, using Go 1.27.3 and previously staged upstream
dependencies. Give build home, caches and `TMPDIR` task-owned paths,
and disable dependency egress during tests with `GOPROXY=off`,
`GOSUMDB=off`, `GOTOOLCHAIN=local` and `GOENV=off`. Run
`go test -mod=readonly -run '^TestMLADISSessionCapture$' -count=3 ./pkg/stripeauth`
and the same test with `-race -count=1` (`CGO_ENABLED=1` for race).

**Disposition:** Version selection, client identification or endpoint
validation could explain the rejection, but none is proven. The form
encoding and absent OAK context are not demonstrated mismatches on the
plain key path. Do not alter or substitute credentials, assume dropping
the version header is a fix, or relax the previous safety controls.
Exact WSS authority remains unverified; no retry, WSS connection, active
binding, event, production access or deploy.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-http400-offline-diagnosis-2026-12-11.json`.
Readback verified exact parent, five matching named-user grants, 1,851 bytes
and SHA-256
`24a70ae7988e6fd17108c6bea8650e2a6e5f18126065f7f9e0463120715f43c0`.

Viber independently reviewed QA `cf47e359809679549a08256a767011c1c1999d99`,
the native capture fixture, ledger and protected Drive metadata. Viber
accepted the offline comparison, the unresolved provider cause, and the
existing readiness hold. Local test execution and cleanup remain
worker-attested. No retry or new execution was authorized.

## Native HTTPS Retry: WSS Authority Verified for Observed Session

**AUTHORITY VERIFIED for this observed test session only.** Viber cleared
one native HTTPS metadata retry on unchanged application
`e07114776f8f84d54a32bda3e8046355f8b55084`. The pinned Stripe CLI 1.56.2
[native authorizer](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripeauth/client.go#L67-L105)
and [native requester](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripe/client.go#L145-L196)
issued one POST to `api.stripe.com:443/v1/stripecli/sessions`. HTTP 200
returned this sanitized authority:

- Scheme: `wss`
- Host: `stripecli-ws-nw.stripe.com`
- Port: `443`

The public [Stripe Dashboard login](https://dashboard.stripe.com/login)
HTTPS Content-Security-Policy independently listed the exact host.
The API TLS identity and the provider-supplied authority are established.
The WSS peer certificate, destination stability, and subscription scope
are **not tested**: the returned host was never dialed, and the checklist
does not treat this observed host as a permanent mapping.

Before credential loading, ten offline controls passed per run on three
runs, covering native request/parity, test-key-only input, one exchange,
redirect denial, pinned peer and TLS hostname/chain rejection, and
sanitized success/error output. macOS denied new IPv4/IPv6 sockets in
the Go worker and allowed an inherited fixture stream. For the authorized
request a clean supervisor handed it one socket pinned to a public
address resolved for the exact API hostname; the Go worker independently
matched the socket peer and verified TLS before sending the native POST.
One transport round trip and one TLS dial were recorded, without a proxy,
automatic retry, forwarding URL or telemetry path. The earlier HTTP 400
cause remains unresolved; this success does not isolate a causal header.

The disabled readiness checklist above is superseded **only for evidence
of this session's authority**. Do not copy it into a broker config or
authorize a provider-capable build or connection without a separate GO.
No signing secret, session ID, complete WSS URL, path or query was retained.
The tagged offline fixture, runtime and broker were not modified.
Active readiness, same-session binding, signed delivery, checkout and
release stay on **HOLD**. No WSS connection, subscription, events,
transactions, production access or deployment.

Protected Drive evidence key:
`checkout.stripe.webhook.upstream_delivery-e071147-native-https-authority-2026-12-11.json`.
Readback verified the exact parent, five matching named-user grants,
1,779 bytes and SHA-256
`a504a8b2c682039e2629266114cd58c14fdd6569684bde4cdc6aa79d71fa2771`.

Viber reviewed QA `6ab11f97ac06754dea929d0f14f8c14538e26b37`, the feature
ledger and independently verified protected Drive metadata. Viber accepted
the authority for the observed session only. HTTPS execution, public
policy corroboration, offline tests and cleanup remain worker-attested.
No broker activation or further execution was authorized.

## Offline Zero-Event Broker: Exact Observed WSS Authority

**OFFLINE VERIFIED.** Viber cleared the exact authority as a synthetic
TLS identity only for unchanged application
`e07114776f8f84d54a32bda3e8046355f8b55084`. On pinned CLI source
`762069895e072ffb6bdb6a5fc88de8b1ab7b3d16`, apply the
[unchanged fixture patch](stripe-cli-v1.56.2-mladisoffline.patch), then
`git apply --check` and `git apply` the separate
[exact-authority delta](stripe-cli-v1.56.2-mladisoffline-exact-authority.patch).
Use the offline build and test commands in the earlier integration section.

- The requester and Unix broker check the exact role and authority:
  `api` to `api.stripe.com:443` and `wss` to
  `stripecli-ws-nw.stripe.com:443`. The broker connects only to the
  numeric loopback targets supplied by the harness. Each uses a synthetic
  TLS root and verifies its own hostname. The WSS path `/listen` is
  fixture-only, not provider routing information.
- Loopback tests assert both HTTP Host and TLS SNI. They reject alternate
  authorities, lookalikes, wildcards, port changes, role swaps, invalid
  TLS trust or hostname, and redirects, with no proxy fallback. The
  existing socket confinement and zero-budget pre-ACK guard still pass
  their wire cases, including terminal close, no data reply and no reconnect.
- Three offline runs passed: 105 broker, 51 WebSocket, 381 Stripe
  requester, and 27 Stripe auth test/subtest pass records, with no failures
  or skips. The broker race run passed. A clean exact upstream archive with
  both patches rebuilt a byte-identical Go 1.27.3 darwin/arm64 binary.

Delta SHA-256:
`d02a704d9fa13e6cae42e204d65bc84b52a952885ac647b7fd5a5788a3f0313e`.
Fixture binary SHA-256:
`b253f26b5e166d7ef84693bf5bbdb14a4a503c95edfc248fedc83a4d98f08082`.

Protected Drive evidence key: `checkout.stripe.webhook.upstream_delivery-e071147-offline-exact-authority-2026-12-11.json`.
Verified the exact parent, five matching named-user grants, 2,366 bytes,
and SHA-256 `57e8b20657769bc09c30ac2c950bb89ab71a52c59a9c23aa0edb12f08dac8b5a`.

Actual provider listener readiness, same-session binding and signed delivery
remain **HOLD**. The observed authority is not a permanent provider mapping.
No provider DNS, Stripe calls, credentials, provider events, transactions,
production access or deployment occurred. No application code changed.

## Observed Stripe WSS Authority: TLS Peer Verified Only

**PEER TLS: PASS. ACTIVE ZERO-EVENT READINESS: BLOCKED, NOT RUN.**
Viber cleared one unauthenticated handshake to the previously observed
authority on unchanged MLADIS `e07114776f8f84d54a32bda3e8046355f8b55084`.
The accepted offline broker in `dbac4098d31d2bd7c3b2d856d67b5556cd817c3d`
and the normal runtime were not modified.

The isolated supervisor resolved `stripecli-ws-nw.stripe.com` once,
validated the IPv4 answers as public, pinned one numeric address on port
443, and opened exactly one TCP socket. A macOS-sandboxed child with no
new network access or file writes verified that inherited peer and performed
one TLS handshake with the exact SNI, normal CA trust and required
hostname validation. Negotiated `TLSv1.2`; observed leaf SHA-256
`b76d50249bc4a7f7a8b075a7384e02d89577668e67c0bea110bd430596232b37`. This is a point-in-time certificate
observation, not a permanent pin or proof of session assignment.
The probe closed immediately: no HTTP upgrade and zero application
bytes read or written. No credentials or new CLI session were used.

[Stripe's listen reference](https://docs.stripe.com/cli/listen) documents
event-type/source selection and a secret-only exit, not a subscribed
readiness mode that guarantees zero delivery. The pinned
[session authorizer](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/stripeauth/client.go#L55-L75)
serializes an optional filter, but the stock
[webhook session request](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/proxy/proxy.go#L246-L267)
does not set it. The pinned [client processor](https://github.com/stripe/stripe-cli/blob/762069895e072ffb6bdb6a5fc88de8b1ab7b3d16/pkg/proxy/webhook_event_processor.go#L132-L190)
acknowledges both event formats before local type selection. An empty or
made-up filter and the accepted client-side guard do not establish
provider-side isolation.

Keep active listener readiness blocked pending a provider-enforced
zero-event contract and a separate GO. Same-session signing-secret binding,
signed delivery and external checkout remain untested here. No WebSocket
upgrade, provider events, acknowledgements, forwarding, transactions,
MLADIS production access or deployment occurred.

Protected Drive evidence key: `checkout.stripe.webhook.upstream_delivery-e071147-tls-peer-2026-12-11.json`.
Verified exact parent, five matching named-user grants, 2,301 bytes and
SHA-256 `a23ac1080456019ebf19555b61c171da520dbbfa507c441b7762b6c34db8bac5`.

## Stripe Support: Provider-Enforced Zero-Event Contract

**INQUIRY SENT AND VERIFIED; PROVIDER ANSWER PENDING.** Viber approved
one routine technical inquiry for unchanged application
`e07114776f8f84d54a32bda3e8046355f8b55084`. Sent December 11, 2026 at
5:12 a.m. ET via [Stripe's documented direct support email](https://support.stripe.com/questions/why-some-messages-do-not-appear-in-the-support-center?locale=en-GB).
The message was read back in Sent. Direct email does not appear in the
Dashboard support center; no provider case ID or answer was observed.

Asked whether Stripe CLI 1.56.2 test mode has a supported, server-enforced
way to reach WebSocket readiness without any snapshot, thin, queued or
retry delivery, including events generated elsewhere in the test account.
Requested the documented option and fail-closed behavior, or an official
alternative that does not subscribe. No accounts, secrets, customer data,
internal links or attachments were included in the message body.

The TLS peer result remains PASS. **Active listener readiness and signed
delivery remain BLOCKED** pending a written Stripe answer and Viber review.
No new session, listener, events, transactions, MLADIS production access
or deployment. Application code and runtime were not changed.

Protected Drive evidence key: `checkout.stripe.webhook.upstream_delivery-e071147-support-inquiry-2026-12-11.json`.
Verified the exact parent, five matching named-user grants, 1,773 bytes
and SHA-256 `5a6f29820f2e7ac0ed77c12dbb1b8854e09f4101783de04aeecea3986ab3c18f`.
