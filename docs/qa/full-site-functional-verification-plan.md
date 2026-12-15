# MLADIS Full-Site Functional Verification Plan

Status: execution plan

Current ledger: [`feature-verification-ledger.csv`](feature-verification-ledger.csv)

Ledger contract: [`feature-verification-ledger.md`](feature-verification-ledger.md)

Latest metadata-verified serving baseline (2026-12-15):
`release/2026.12.12-3`, `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`.
Read-only public rendering was checked on both hosts at 1440/834/390;
this is not current authenticated, transactional or provider acceptance.
See the existing [restoration audit](feature-verification-ledger.md#december-15-restoration-audit).

Production: https://mladis.com/

Local: https://local.mladis.com/

## Purpose

This plan defines the evidence required before anyone may claim that every
MLADIS function works. A successful build, route smoke test, or visual review is
necessary but is not sufficient. The claim requires an inventory of every user
action, automated execution of that inventory, visible expected-result checks,
database or provider evidence for state-changing flows, and a retained evidence
ledger.

## Claim Standard

MLADIS may be described as fully functional only when all of the following are
true for the release under test:

1. Every reachable route, form, button, link, menu item, API action, scheduled
   action, and provider callback is represented by a unique test-case ID.
2. Every enabled function passes its expected-result checks in local and
   production-safe environments.
3. Functions that cannot operate because a provider or workflow is unavailable
   are hidden or disabled with an honest reason; they are not counted as
   working.
4. All state-changing tests prove both the visible result and the persisted
   database/provider result.
5. No `P0` or `P1` defects remain open. Every `P2` or `P3` issue is documented
   with an owner and disposition.
6. The release passes desktop, tablet, and mobile layout checks without
   overlapping controls, clipped text, inaccessible actions, or horizontal page
   overflow.
7. The evidence ledger is complete, reproducible, and tied to one immutable Git
   release tag.

## Test Environments

### Local integration

- Start only with `./run_mladis_live.command`.
- Confirm port `8000` belongs to the canonical checkout.
- Use the local SQLite database and approved local `.env` without printing
  secrets.
- Use real local records. Synthetic records are allowed only in test fixtures
  and must be identified as test data.

### Provider sandboxes

- Stripe test mode for checkout, authorization, success, failure, and webhook
  flows.
- PayPal sandbox only after approved credentials are configured.
- Console or capture backend for email content tests; a controlled deliverability
  inbox for end-to-end delivery tests.
- Approved OpenAI test account for FairAgent and maintenance AI actions.

### Production smoke

- Read-only checks for all operational pages and APIs.
- One reversible canary record per state-changing object when production
  mutation evidence is required.
- Never use a real guest charge, capture, refund, or irreversible communication
  as a smoke test.

## Tooling

- Django test client for authorization, controllers, API contracts, redirects,
  persistence, and service behavior.
- Browser automation for visible UI behavior, field validation, navigation,
  downloads, responsive checks, and console/network errors.
- Computer control only where a provider flow cannot be driven through the
  browser API; capture the visible expected result after each action.
- Stripe and PayPal CLIs/webhook tools for sandbox provider evidence.
- `curl` for health, redirect, cache, and public endpoint contracts.
- Database queries for before/after persistence evidence.
- Screenshots at desktop, tablet, and mobile viewports for all primary workflows.
- CI jobs that archive the machine-readable ledger, screenshots, logs, and
  provider event IDs as release artifacts.

## Phase 1: Generate the Function Inventory

Maintain `docs/qa/feature-verification-ledger.csv` from repository inspection,
then review it manually. Sources include:

- Django URL patterns and HTTP methods.
- React route selection.
- HTML forms, links, buttons, menu items, dialogs, tabs, toggles, and downloads.
- Repository/service methods exposed to UI actions.
- Webhooks, management commands, scheduled actions, and email triggers.
- Provider-dependent flows.

Required columns:

```text
feature_id,object,route,actor,function,implementation_status,
local_dev_status,local_user_status,production_dev_status,
production_user_status,automation,evidence,last_verified_at,release,notes,defect
```

No function is omitted because it is unfinished. Unfinished behavior is recorded
as unavailable and must be hidden or honestly disabled in the product.

## Phase 2: Role and State Matrix

Run every applicable function under these identities:

- Anonymous visitor.
- Authenticated guest.
- Staff operator.
- Administrator.
- Automation agent where supported.

Run object workflows through all meaningful states:

- Reservation: draft, pending, confirmed, canceled, completed.
- Invoice/payment: pending, sent, paid, failed, canceled.
- Deposit hold: requested, approved, on hold, released, failed, expired, review.
- Work order: open, pending, in progress, completed, overdue.
- Guest: new, repeat, VIP, blocked.
- Calendar: available, reserved, blocked, price override.

## Phase 3: Workflow Suites

### Public site and booking request

- Header navigation, language selection, property cards, gallery, map, rules,
  FAQs, account links, privacy/terms, and responsive menu.
- Reservation form validation, property/date/guest/coupon selection, price
  preview, duplicate prevention, successful request, confirmation, and account
  visibility.
- Agent question submission and expected answer/error states.

### Authentication and account

- Email login, logout, invalid credentials, signup, protected-route return URL,
  and styled failure pages.
- Google, GitHub, and Facebook provider launch/callback contracts.
- Account reservation list, selection, details, edit, cancellation, invoice and
  payment launch, and payment confirmation.

### Reservations

- Search, filter, pagination, selection toggle, status changes, details, linked
  guest, property, payment, deposit, and calendar context.
- Reject invalid transitions in the service/API, not only in the UI.

### Calendar

- Calendar/List/Rooms/Analytics navigation.
- Month/week/day periods, date movement, property filters, row visibility,
  selection, block creation/removal, price overrides, reservation rendering,
  Settings/New Booking actions, and right-rail collapse/focus behavior.

### Guests

- Real unique guest rows, search, filters, pagination, export, selection toggle,
  profile, messages, documents, payments, deposits, activity, stays, tags,
  preferences, consent, and merge safeguards.
- Outbound messages require explicit staff confirmation and captured evidence.

### Properties

- Search/filter/pagination, selection toggle, public preview, calendar context,
  listing edit, readiness, linked reservations, images, and honest empty states.

### Maintenance and tasks

- Work-order search/filter/pagination and distinct row-to-detail mapping.
- Selection toggle, create/edit/status/assignee/priority, notes, pictures,
  linked property/reservation, activity timeline, report generation, and AI
  description draft/apply.
- Task board filtering, selection, reassign, move, complete, and persistence.

### Payments and deposits

- Real-record search/filter/pagination, row/detail toggle, linked reservation,
  guest, invoice, hold, timeline, notes, and downloads.
- Stripe sandbox checkout for stay only, deposit only, and combined checkout.
- Required document acceptance, one user payment interaction, backend-separated
  authorizations, success confirmation, webhook idempotency, and failure recovery.
- Send invoice/mark paid only when service rules allow.
- Refund remains disabled until its dedicated workflow passes this plan.
- Deposit approve/release/request-guest-action, stale-selection clearing, and
  receipt/payment-link honesty.

### Reports, Command Center, Admin, and Settings

- All metrics reconcile against real database queries for the same period.
- Date/filter/export controls operate or are disabled honestly.
- Command Center links open the correct workspace.
- Settings tabs persist changes, survive reload, enforce permissions, and do not
  expose secrets.
- Admin operations, user/role access, integration status, and audit history.

### FairAgent

- Conversation creation, FAQ retrieval, knowledge sources, guardrails,
  escalation, safe booking actions, provider errors, usage accounting, and no
  unsupported claim or action.

## Phase 4: Automated Browser Execution

For each UI test case:

1. Arrange a known database state through fixtures or service APIs.
2. Open the exact route at a named viewport and role.
3. Capture the pre-action screenshot and relevant DOM state.
4. Perform the same click/type/select action a user performs.
5. Assert the expected visible result, URL, enabled/disabled state, and absence
   of console or failed-network errors.
6. Query the database or provider event to verify the persisted/external result.
7. Capture the post-action screenshot and evidence identifiers.
8. Restore or clean up the reversible test record.

Desktop baseline: `1440x1000`.

Tablet baseline: `834x1112`.

Mobile baseline: `390x844`.

## Phase 5: Nonfunctional Gates

- Accessibility: keyboard-only operation, focus visibility, form labels,
  landmarks, dialog focus, and automated WCAG checks.
- Security: permission boundaries, CSRF, object ownership, webhook signature,
  secret exposure, and unsafe direct-object references.
- Reliability: duplicate submissions, double clicks, refresh/retry behavior,
  idempotent webhooks, provider timeouts, and stale-session recovery.
- Performance: route load budgets, API response budgets, image sizes, JavaScript
  bundle review, and database query counts.
- Compatibility: current Chrome, Safari, Firefox, and mobile Safari/Chrome.

## Evidence Ledger and Reporting

Every execution produces:

- Immutable release tag and environment metadata.
- Function inventory revision.
- Test-case result with timestamp and role.
- Screenshot or download artifact when the result is visual.
- Database record IDs and before/after fields for mutations.
- Provider event IDs for external actions.
- Console and failed-request logs.
- Defect link and severity for failures.

The release report must distinguish:

- `PASS`: expected UI and underlying effect verified.
- `UNAVAILABLE`: control hidden or disabled with an honest reason.
- `BLOCKED`: required external credential/service unavailable.
- `FAIL`: behavior exists but did not meet its contract.
- `NOT TESTED`: never acceptable in a full-function claim.

## Execution Order

1. Build and approve the complete function inventory.
2. Automate public, auth, account, and booking-request critical paths.
3. Automate reservation, payment, deposit, and webhook critical paths.
4. Automate each ops workspace and object relationship.
5. Run responsive, accessibility, security, reliability, and compatibility gates.
6. Fix failures object by object on dedicated branches.
7. Repeat the complete suite against a release candidate.
8. Publish the evidence ledger and release report.
9. Claim full functionality only when the Claim Standard is satisfied.

## Current Release Baseline

For `release/2026.08.12-5`, the following automated release evidence exists:

- 208 bookings tests passed.
- Django checks and migration drift checks passed.
- The nested Stripe webhook normalization regression passed.
- Release `2026.08.12-4`, preserved by the patch release, contains the latest
  documented production user canary for reservation, calendar, email, USD 0.99
  Stripe capture/refund, and cancellation.

These are scoped release results. They are not evidence that every interactive
function works. The CSV records the exact verified scope and the remaining
`FAIL`, `BLOCKED`, and `NOT_TESTED` functions.

## December 10, 2026: Isolated regression baseline

| Exact source | Isolated outcome | What this does not prove |
| --- | --- | --- |
| Serving release 11, `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942` | 360 booking and operations tests passed | Current authenticated browser, provider delivery or live payment behavior |
| Undeployed agent candidate, `085961d4d7241b1ee7fb3eb083a8c7bba9a54484` | 384 booking and operations tests passed; Django system check and migration drift passed | Deployment, real agent replies, or production state changes |

The fixtures cover inquiry persistence without immediate payment, inventory
collisions, reservation edits/cancellation and ownership, mocked Stripe and
PayPal flows, notifications, agent routing and login/ops authorization.
They do not change the environment-specific statuses in the CSV. Both
revisions were tested with committed frontend and app sources, collected
static assets, disposable SQLite, test-mode payment configuration, in-memory
mail, and OS-level outbound network denial. No owner dotenv was copied.

Reproduce with [run-isolated-site-check.sh](run-isolated-site-check.sh) and the
existing Django virtualenv's Python. The harness uses an exact Git object,
does not start a server, does not install dependencies, emits only test
summaries, and removes its scratch data.

Protected evidence for the release preflight and baseline is indexed under
`ops.release.code_only` (see its [feature record](ops.release.code_only.md)).

Current critical work, in order:

1. Follow [ops.release.code_only](ops.release.code_only.md) for protected
   backup receipts and release gates. The capacity readback found roughly
   2.2 MB of database data locally and 15.6 MB of database and media on the
   VM, with no media symlinks. Recheck capacity on both hosts before any
   authorized backup; no fresh archives or receipts were created here.
2. Verify authenticated guest inquiry and reservation persistence,
   notification receipt, and the agent/provider distinction on the exact
   approved release. Use reversible synthetic fixtures first; live writes
   and provider calls require separate authorization.
3. Verify the current payment and deposit workflow end to end with approved
   sandbox credentials, including cancellation and reconciliation. Keep
   historical production evidence separate and do not count unavailable
   provider paths as working.
4. Continue the role-based operator workspace and responsive browser
   inventory from the existing CSV. Do not mark the site fully functional
   while required user, provider or runtime evidence is missing.

## Next Blocking Guest Workflow

`checkout.quote.handoff`: on exact `085961d4`, an isolated end-to-end fixture
submitted an inquiry as a guest, set its status to Quoted through the staff
API, and reopened the account and payment context as the original guest.
The account showed Quoted but returned no quote or checkout fields; no new
locmem mail was sent; the payment context still said "requested". No payment
or deposit was created. This demonstrates an in-app handoff gap, not the
absence of manual quotes sent outside MLADIS.

Before changing payment entry, verify the intended owner workflow for quote
issuance, how reviewed amounts survive later rate changes, and the guest's
owned route to the reviewed quote. Keep initial inquiry payment-free. Do not
reconnect the old payment modal or expose a pay button based solely on the
Quoted status. The separate receipt projection fix does not close this issue.
