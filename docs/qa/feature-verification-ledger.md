# MLADIS Feature Verification Ledger

Status: active quality record

Machine-readable ledger: [`feature-verification-ledger.csv`](feature-verification-ledger.csv)

GitHub tracker: [Full Functionality Verification](https://github.com/pzg8794/MLADIS/milestone/1)

See the [full-site functional verification plan](full-site-functional-verification-plan.md)
for the current release and isolated regression baseline. Isolated fixture
results do not replace live user or provider evidence in this ledger.

The [2026-12-11 operational assessment](website-operational-assessment-2026-12-11.md)
records current read-only public and exact-Release-11 remote synthetic browser
execution, findings, and provider and role coverage gaps. Do not use its
isolated passes to promote checkout, authenticated production, or staff workflow
status.

The [exact held-candidate paid sandbox](checkout.quote.handoff-paid-sandbox-2026-12-11.md)
extends that assessment without touching production. Follow the separate
dispositions for simulated-provider application verification, guest receipt
accuracy, reservation confirmation, and unavailable external provider proof.

## Purpose

This ledger prevents an implementation, build, route smoke, or prior production
canary from being summarized as "everything works." Each user-visible function
has independent implementation and verification states. A feature is fully
verified only when all applicable states are `PASS` for the same release.

## Verification States

| State | Meaning |
| --- | --- |
| `IMPLEMENTED` | Source code exists and the control is wired to a real service, route, or honestly unavailable state. |
| `PARTIAL` | Some required behavior exists, but one or more paths remain incomplete. |
| `UNKNOWN` | The implementation has not been audited. |
| `PASS` | The expected result and applicable persisted/external effect were observed. |
| `FAIL` | The function was executed and did not meet its contract. |
| `BLOCKED` | Verification cannot run because a named dependency, credential, or environment is unavailable. |
| `NOT_TESTED` | No valid execution evidence exists. |
| `NOT_APPLICABLE` | This verification axis does not apply to the function. |

The verification axes are:

1. `implementation_status`: code and wiring audit.
2. `local_dev_status`: automated checks against the canonical local environment.
3. `local_user_status`: browser execution as the named user role with visible expected-result checks.
4. `production_dev_status`: production-safe health, API, provider, or database evidence.
5. `production_user_status`: production browser/canary execution as the named user role.

## Evidence Rules

- Every `PASS` must include a durable evidence reference and verification date.
- State-changing tests must verify both the visible result and the database or
  provider effect.
- A prior release canary is valid only for that release and function scope.
- `BLOCKED` must name the missing dependency. It is not a pass.
- Fake buttons, dead links, visual-only filters, and fake pagination are
  `FAIL`, not `IMPLEMENTED`.
- Hidden or disabled controls with an honest reason may be recorded as
  `UNAVAILABLE` in `notes`, but must not be counted as working.
- When code changes a feature, reset affected verification cells to
  `NOT_TESTED` until they are rerun.

## Required Workflow

1. Add or update the function row before implementation.
2. Implement the feature using real records and real service boundaries.
3. Run automated local checks and update `local_dev_status`.
4. Drive the function through the browser as each applicable role and update
   `local_user_status`.
5. Deploy only after approval, then run production-safe checks and update the
   production columns.
6. Link defects in `defect` and do not overwrite failures with narrative text.
7. Update the ledger in the same pull request or commit series as the verified
   feature.

## Current Agent Verification

The 2026-08-13 booking-agent readability pass verified the real local homepage
as an authenticated guest. A live `gpt-5.4-nano` response was returned through
the configured OpenAI provider and rendered as a compact paragraph without raw
Markdown emphasis markers. The response was 40 words. The browser contained no
MLADIS application errors; one unrelated Google Maps widget request failed.

Evidence:

- [`agent-readability-local.png`](evidence/2026-08-13-agent-readability/agent-readability-local.png)
- [`agent-live-openai-local.png`](evidence/2026-08-13-agent-readability/agent-live-openai-local.png)
- [`agent-live-openai-production.png`](evidence/2026-08-13-agent-readability/agent-live-openai-production.png)
- [`browser-observation.md`](evidence/2026-08-13-agent-readability/browser-observation.md)
- `bookings.tests.AgentAPITests`: 13 passing tests.

## Homepage Stay Comparison

2026-12-08. Owner accepted the preview. Production verification passed for
[`release/2026.12.08-1`](../releases/2026-12-08-1-verification.md).

- **Understand.** The approved [Neighborhood Bento](../architecture/booking-neuron/design/homepage-layout.md)
  puts property choices and neighborhood context together. On the live baseline,
  the map sat in a separate section after all three stay cards. Verified the
  Django homepage and its public stay summary before changing the view.
- **Implement.** The homepage renders the existing stay records in stable
  order with the existing Santo Domingo Norte map. At wide desktop sizes the
  first stay spans two rows, the next two stack beside it, and the map sits
  alongside. Narrower screens put the map below the cards. The inquiry and stay
  routes, pricing, inventory, and data contracts are unchanged. CRISP-DM
  business and data understanding informed the comparison. This view change
  required no data preparation, model training, or new collection.
- **Verify.** The Django bundle built, Django system check passed, and migration
  drift reported no changes. All 29 focused inquiry, availability, and
  attribution tests passed. Chromium at 1440px, 1024px, and 390px verified map
  content, three stay images and links, working Explore stays and Start booking
  CTAs, and no horizontal overflow or console errors. All three detail URLs
  returned HTTP 200. Browser QA stopped at the inquiry form.
- **Evidence and release.** Drive QA evidence
  `MLADIS-homepage-stay-comparison-2026-12-08.zip` contains desktop and mobile
  screenshots. The existing launcher served loopback using a temporary copy of
  the local database. The existing named HTTPS tunnel was restored and the
  preview reverified. Production desktop and mobile evidence is recorded with
  the release.

## Featured Stay

See the [feature record](public.home.featured_stay.json) for the implementation
revision, exact checks, state, and restricted Drive evidence receipt.
In Django admin, open **Site settings**, edit the current record, and choose
**Homepage featured stay**. The list only offers active, public stays. Saving
changes the hero, leading comparison card, and initial homepage booking
selection. Clearing the setting or removing the stay from the public list
restores the previous default. Guests can still change stays and each stay
detail page still defaults to its own stay.

Owner review and live desktop/mobile verification passed for
[`release/2026.12.08-2`](../releases/2026-12-08-2-verification.md).
The selector was exercised locally. Production smoke confirmed the unset
fallback without changing the live selection or submitting an inquiry.

This is the Booking/Homepage pilot for [issue 47](https://github.com/pzg8794/MLADIS/issues/47).
The existing ledger indexes the Git record. The matching Drive receipt maps
the evidence ID to provider file and folder IDs, while Django retains the
actual setting. The legacy Object Lake and old QA folder have broad link
access and were not used for this evidence. Their permissions were not changed.

## Inquiry Completion

The [feature record](public.booking.create.json) pins the implementation,
local browser regression, and matching protected Drive receipt. Successful
inquiries show the server reference and close the form. **Start another
request** resets the draft to the current page's default. Validation errors
keep the draft. This change does not introduce server-side idempotency.
[`release/2026.12.08-3`](../releases/2026-12-08-3-verification.md) passed
desktop and mobile deployed-bundle checks with browser-intercepted fixture
responses. No inquiry reached production. Production persistence and
notification delivery remain untested for this release.

## Account Reservation Reference

The [feature record](account.reservation.reference.json) pins the canonical
inquiry reference projection and matching protected Drive evidence. The
account detail and host-contact subject use the inquiry receipt's server
reference. Local desktop/mobile verification covers multiple creation years
and two accounts. [Release 2026.12.08-4](../releases/2026-12-08-4-verification.md)
passed deployed-bundle desktop/mobile validation with browser-local synthetic
data. Actual authenticated production account behavior remains untested.
This does not change the parent reservation-view status.

## Account Reservation Progress

The [feature record](account.reservation.progress.json) pins the account's
read-only booking and damage deposit status projection and the matching
protected Drive receipt. Local QA verified nine persisted status combinations
on desktop and mobile. Quoted/request amounts do not indicate a payment or
hold; canceled and declined requests do not show scheduled steps.
[Release 2026.12.09-1](../releases/2026-12-09-1-verification.md) passed
18 desktop/mobile checks against the deployed JS and CSS using browser-local
synthetic account data. Real authenticated account and provider behavior
remain untested. The parent reservation-view status is unchanged.

## Account Reservation Edit

The [feature record](account.reservation.edit.json) pins local desktop/mobile
rejection and recovery checks and the matching protected Drive receipt.
The existing Django form validates edits. A rejected submit retains the
draft and marks field errors; correction saves through existing pricing
and preserves the request reference, status and progress.
[Release 2026.12.09-2](../releases/2026-12-09-2-verification.md) passed
desktop/mobile validation and recovery using the deployed bundle and
synthetic responses. Real authenticated edits remain untested in production.

## Account Reservation Cancellation

The [feature record](account.reservation.cancel.json) pins local success,
policy-rejection and mocked lifecycle warning checks at desktop/mobile
widths. The reason remains optional and the outcome follows the affected
reservation. [Release 2026.12.09-3](../releases/2026-12-09-3-verification.md)
passed all six deployed-bundle fixture cases; live authenticated cancellation
remains untested. The [August 12 canary](../releases/2026-08-12-4.md) documents
the earlier implementation only.

## Account Reservation History

The [feature record](account.reservation.history.json) pins the complete
history list, focused local desktop/mobile checks and protected Drive
evidence. It preserves the original account ordering, canonical links and
parent feature status. [Release 2026.12.09-4](../releases/2026-12-09-4-verification.md)
passed 12 live-bundle fixture cases; authenticated production ownership and
persisted-history completeness remain untested.

## Account Reservation Stay Identity

The [feature record](account.reservation.stay_identity.json) pins the booking
relationship used for account imagery and new-request preselection. Accounts
without a resolvable public listing retain the recorded name without
substituting another property. Local desktop/mobile evidence is stored under
the same feature ID in restricted Drive. [Release 2026.12.09-5](../releases/2026-12-09-5-verification.md)
passed all 16 deployed-bundle fixture cases. Authenticated production
ownership and persisted identity remain untested. Parent verification is
unchanged.

## Account Reservation Host Contact

The [feature record](account.reservation.contact_host.json) pins the configured
public mailbox, selected reservation reference and missing-email behavior
verified with synthetic local accounts. The matching restricted Drive receipt
identifies evidence for both screen sizes. [Release 2026.12.09-6](../releases/2026-12-09-6-verification.md)
passed 14 desktop/mobile deployed-bundle checks and validated the configured
contact. Real authenticated context and email delivery remain untested.
Parent verification is unchanged.

## Reservation Edit Amount Preview

The [feature record](account.reservation.edit.amount_preview.json) pins
the edit form's estimate and recorded deposit wording, and exercises the
unchanged pricing, rejection, and save behavior in isolated local Django.
The matching restricted Drive receipt identifies desktop and mobile
evidence. [Release 2026.12.09-7](../releases/2026-12-09-7-verification.md)
passed 16 deployed-bundle fixture checks. Real authenticated production edits
and financial behavior remain untested. Parent verification is unchanged.

## Account Reservation Load Recovery

The [feature record](account.reservation.load_recovery.json) pins the
safe account loading/retry UI and eight local desktop/mobile cases per size.
It covers recovery on the selected older detail/edit route, including an
existing rejected draft. Protected Drive uses the same feature ID.
[Release 2026.12.09-8](../releases/2026-12-09-8-verification.md) passed 16
deployed-bundle fixtures; actual authenticated production retrieval and
real session recovery remain untested. Parent and prior verification are
unchanged.

## Account Reservation Route Identity

The [feature record](account.reservation.route_identity.json) pins exact
reservation selection, an unavailable state and desktop/mobile evidence.
Individual routes never substitute a sibling reservation. The general account
landing selection and existing Django access guards are unchanged.
[Release 2026.12.09-9](../releases/2026-12-09-9-verification.md) passed 16
deployed-bundle fixtures. Actual authenticated production route identity
remains untested. The owner local runtime was independently rechecked.

## Public Guest Ratings

`public.stays.guest_ratings`: [exact candidate `860585d`](https://github.com/pzg8794/MLADIS/commit/860585d5b3adcc5281f309d4fe42d6b0082a6f8b)
from `cb1b89e`. Isolated Django and served-bundle PASS: homepage,
cards, and three stay pages at 1440, 834 and 390 px. Each listing
uses its own stored Airbnb rating, review count and valid category
scores; no ratings are invented or pooled. The nine unapproved
seeded highlights and private feedback remain excluded. Focused
46/46, bookings 341/341, no schema drift. Before/after screenshots
are indexed in the protected Drive master (archive SHA-256
`7abb271c0343ebe7b6317a6b18941d23555d3eb7384c30a2e70ded4cf4468c1e`).
Canonical local candidate activation and production verification
remain NOT_TESTED. No release GO.

[Exact code-only tooling `12e7e97`](https://github.com/pzg8794/MLADIS/commit/12e7e97d2a36254ced1210d8a0f87a6b655aaff7) passed isolated
source-served and collected paired JS/CSS activation, rollback and
interruption recovery. Actual canonical local remains on the rollback
release, with baseline JS/CSS and 210/210 tracked app paths verified.
Writer-exclusion and both-host backup gates remain; see the existing
[release QA ledger](https://github.com/pzg8794/MLADIS/blob/12e7e97d2a36254ced1210d8a0f87a6b655aaff7/docs/qa/ops.release.code_only.md#exact-guest-ratings-release-preparation).


**Status checkpoint `S-20261213-RATINGS-GATE`: APP ACCEPTED; RELEASE HOLD; Stripe HOLD.** Viber disposition [7682671503](https://github.com/pzg8794/Viber/issues/3#issuecomment-7682671503) accepts exact `12e7e97` bounded packaging at source level and `4faaec12` bounded isolated admission design/source evidence. Reported isolated tests were not independently rerun; archive evidence was not independently verified; neither decision establishes native readiness. Actual host metadata inspection is HOLD pending separate explicit Piter authorization. No app/tooling change, worker ACK, owner approval, release, or Stripe GO is inferred. Read the disposition for the bounded metadata-only scope after authorization and the subsequent maintenance/backup/reopen gates.**Status checkpoint `S-20261213-RATINGS-GATE`: APP ACCEPTED; RELEASE HOLD; Stripe HOLD.** Exact tooling `12e7e97` has isolated PASS only; matched independent Viber disposition and maintenance review, plus owner authority for bounded metadata verification/maintenance, are pending. First demonstrate existing admission/drain, privileged/external writer control, private write-denied readiness, and rollback/reopen controls. If not demonstrated, remain HOLD and isolate the missing control; do not generalize into a prototype. After gates and authority, obtain fresh protected backups for both hosts before either activation, then verify canonical local at 1440/834/390 before any separately approved production step. No app/dev change, release or approval is implied. See [exact candidate QA](ops.release.code_only.md#guest-ratings-readiness-decision).

## Full-Site Claim

MLADIS may be described as fully functional only when every enabled function in
the CSV has `PASS` for all applicable verification axes on one immutable release
and no open P0/P1 defect. Until then, reports must state the verified scope and
the remaining `FAIL`, `BLOCKED`, and `NOT_TESTED` rows.
