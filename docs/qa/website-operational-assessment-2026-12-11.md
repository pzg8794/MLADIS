# MLADIS Operational Assessment: Release 11

Evidence ID: `website.operational_assessment-release11-2026-12-11`.
Scope: customer, operator, administrator, and agent verification. This is an
execution record for the existing [feature ledger](feature-verification-ledger.md),
not release approval or a second feature catalogue.

## Current Delivery Direction — December 12, 2026

The approved MLADIS-owned validation pilot is **complete and in use**:
it reproduced the logout defect, verified its correction and supported
release 2026.12.11-1; the same fixture/evidence approach supported the
separate CTA release 2026.12.11-2. Do not restart that pilot or describe it
as awaiting Stripe Support.

Current verified production and canonical local baseline: **`release/2026.12.12-2`**,
`4438f31ad361ef70b193bbb2ced890687f4ffba8`. Rollback is
`release/2026.12.11-4`, `8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`.
The sign-in layout increment is **ACCEPTED AND CLOSED**; see the independent
closeout below. Earlier assessment results and stage-specific decisions are
historical and do not reopen a completed individual release.

The original release GO applied to `account.authentication.recovery`,
accepted application `df5fb661782c7b7b2fbe61b470eccdc72dde4901` with exact
tooling `6ec70a88e976bf692a92344e210d4763fc2f6838`. Independent source and
protected-evidence review accepted 6 focused template tests plus 30 release
regressions. [Release decision and supported sequence](https://github.com/pzg8794/MLADIS/blob/be7e205a4056e894d890995ee86861ff7cfd4bf6/docs/qa/ops.release.code_only.md#account-recovery-help-release-go).
The deployment owner may perform preflight, fresh private backup verification,
single-change activation, live checks at 1440/834/390, canonical local parity and
Git/Drive closeout as one continuous authorized sequence. Release 12.11-4
remains the last verified serving baseline until execution is reported and
accepted. The feature's production verification is not promoted by this GO.

**Historical execution outcome: ROLLED BACK; local parity gate blocked.** Candidate
`release/2026.12.12-1` (`063497342cd0f04eaef65ad6477ad65ba0395d76`)
briefly served the reviewed recovery help. The canonical local runner refused
60 mode-only mismatches (all 210 file contents matched), before changing
application files. No permissions were widened. A new private backup for the
active target qualified and the documented rollback restored Release 12.11-4,
verified on the VM, public site, local loopback and local tunnel. Live
1440/834/390 acceptance was not executed. No synthetic account was created.
The accepted isolated candidate remained unchanged. This historical attempt is
closed and its tag was not reused.

Protected evidence key:
`account.authentication.recovery-release-2026.12.12-1-rollback.md`,
1,771 bytes, SHA-256
`a6420b2323dd436244f61248bfb5958a8e3f9dcd3fd2d12243399b57c9efe1b5`;
existing QA parent and five named-user grants verified.

### Recovery Help Successor: Live and Local PASS

Under [GO `d4147d0`](https://github.com/pzg8794/MLADIS/commit/d4147d0239dc830922809c1e354a069057eab42d),
exact app `df5fb66` shipped with permission-preserving tooling `64d2222`.
After both private baseline backups verified, canonical local activated first;
all 210 source modes and six owner edits were preserved. The VM then activated
the same metadata-only release, and health, identity, source and unchanged
bundles passed on both environments. Nothing in the prior tag was changed.

Chromium at 1440, 834 and 390 px passed recovery help with mouse and keyboard,
visible matching support mailto, no clipping, generic rejection and password
clearing, synthetic valid retry, CSRF logout and server session invalidation
on production and canonical local. No uncaught JS or first-party HTTP errors.
Scoped canaries and their sessions were removed. No OAuth, mail delivery,
automated password reset, booking, payment or Stripe action was performed.

Protected QA key: `account.authentication.recovery-release-2026.12.12-2-live-qa.zip`,
4,220,856 bytes, SHA-256 `e61d14bf269e534615b70ee762e5e512408e7b152cbbd83a46fd0a372961b87c`;
existing parent and five named-user grants verified. Support help is closed;
full operational acceptance and the separate Stripe HOLD remain unchanged.

### Fully operational website: current workstream checkpoint

The parent outcome is a usable vacation-rental operation, including a reviewed
quote, payment/deposit, guest receipt, cancellation and matching staff/financial
records. Work remains incremental: complete and verify one accepted release
before starting another deployment.

This checkpoint reconciles the current release records and Piter's latest
worker handoff. It preserves the distinction between live verification,
isolated/simulated evidence and unverified provider or production actions; it
does not report a fresh whole-site execution.

| Workstream | Completed scope | Current stage / next concrete check |
|---|---|---|
| Public site | Home, stays, house rules, terms and privacy verified live; booking CTA contrast and focus shipped. | Partial. Verify inventory search and remaining accessibility behaviors. |
| Availability, pricing and inquiries | Date/capacity checks for all three products; isolated inquiry validation, retry, duplicate protection and reference checks. Pricing remains reviewed-quote based. | Partial. Verify an approved production inquiry, its staff record and notification delivery. |
| Sign-in and recovery | Sign-out, generic rejection, responsive sign-in and support help shipped; recovery help live and local PASS at 1440/834/390. | Automated reset and delivery remain unverified; no new recovery increment started. |
| Guest reservations | Reservation reference/status/history/stay identity/contact/edit/cancel/recovery fixes shipped; synthetic edit/cancel checks passed. | Partial. Verify the current-release signed-in journey, ownership denial, retries and displayed/persisted state. |
| Staff quotes, receipts and cancellation | Reviewed quote, acceptance, checkout and guest/staff reconciliation passed in isolation; receipt/cancellation/hold/tablet corrections are held candidates. | Next delivery work: review the existing migration-capable path for the smallest accepted checkout increment, then verify guest and staff views on the same release. |
| Stripe and PayPal | Simulated authorization/retry/duplicate/hold-release checks; isolated signature and terminal-state corrections. | Real provider sandbox checkout/reconciliation unverified. Stripe delivery remains on HOLD. A real-money charge is not required for sandbox validation. |
| Booking agent | Setup/fallback payment guidance shipped in `release/2026.12.12-3`. Local and live signed-out access passed 1440/834/390; actual reply behavior was verified only in isolation. | Broader prompts, FAQ/context, reply provenance and authentic provider verification remain separate. No live agent POST executed. |
| Owner, staff and admin | Synthetic staff reservation search/selection/status checks; operations pages rendered. | Partial. Verify role permissions and actual property/calendar/payment/deposit/report actions; page rendering alone is not acceptance. |

**Now:** recovery help and the setup/fallback guidance increment are deployed
and scoped closeouts are complete. Broader end-to-end acceptance stays open.
**Business milestone:** prove the complete booking
and financial reconciliation journey in the approved provider sandbox once
the relevant checkout delivery and provider test gates are satisfied.
Stripe CLI Support is a deferred-path question and does not block ordinary
MLADIS releases or the already completed infrastructure pilot.

### Agent Payment Guidance: Deterministic Replies (Local Only)

Feature `public.agent.payment_guidance`; app candidate
`e84663cd057e38e6cfe0cbb9831913ea13e58cac` on `review/agent-payment-guidance`,
from `4438f31ad361ef70b193bbb2ced890687f4ffba8`. Narrow scope per
[LOCAL GO 7648921293](https://github.com/pzg8794/Viber/issues/3#issuecomment-7648921293).
Only two reply strings/steps and focused tests changed; signed-in access,
quota, API shape, FAQ/guardrail, prompts and metadata were preserved.

Six real Django HTTP checks reproduced the old $200 instruction and passed
with corrected terms for no key, provider test-double exception, and empty
provider text, each with and without a stay. Empty text still uses fallback
copy with the existing `openai` metadata; provenance is not accepted here.
20 AgentAPITests passed; Django check and migration drift clean. The existing
UI displayed complete setup and exception replies at 1440/834/390 (six PASS,
no clipping, overflow, or JS errors). Frontend source and generated assets
match the base. The network-restricted fixtures recorded zero inquiries,
payment holds, deposits, invoices, donations or captured mail.

Protected evidence key:
`public.agent.payment_guidance-e84663c-local-qa-2026-12-12.zip`,
207912 bytes, SHA-256
`5bc113fe98fed0187e0e9d62d4b703833889bb0223a4b7abf9fee8f60430571e`.
Existing parent and five named-user grants verified. Includes sanitized
baseline/candidate response evidence, browser screenshots and assertions,
test summary, and fixture source. No production status changed, no
genuine provider call occurred, and Stripe remains on HOLD.

### Agent Payment Guidance: Release 2026.12.12-3

Feature `public.agent.payment_guidance`; exact approved app `e84663c` and
tooling `3dc2ceb` were activated local first, then on the VM under
[GO 7661719763](https://github.com/pzg8794/Viber/issues/3#issuecomment-7661719763).
Both serve `cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`. Rollback remains
`release/2026.12.12-2`. Both backups, health, modes, unchanged static assets,
and preservation of owner work were verified.

Read-only agent access smoke: 24/24 for home and the three stay pages on both
hosts at 1440/834/390. Signed-out agent entry and inquiry fallback were visible;
sign-in rendered with its return target. No horizontal clipping of the checked
controls, first-party HTTP errors or JavaScript page errors. The initial
harness expected an anonymous textarea; it was corrected to the actual
signed-out contract. No live agent POST or provider call occurred.
Setup/fallback replies are fixture-proven only; the broader P1 stays PARTIAL.

Protected evidence: `public.agent.payment_guidance-release-2026.12.12-3-live-qa.zip` (2,431,028 bytes; SHA-256 `d5aaf2c8de30149ff5e04188fe4b2ea55c3b3a7d489e31129691ae221f6f2abc`). Drive confirmed the existing QA parent and five matching named-user grants.

### Agent Payment Guidance: Provider Prompt Candidate

Under [LOCAL GO 7661979214](https://github.com/pzg8794/Viber/issues/3#issuecomment-7661979214),
`public.agent.payment_guidance` candidate `38533041309454dc71e744d3682032f4727e8140` is a direct child of
`cb1b89edb48a25a9213c45cd818cd1e5ad619a4d`. Only the three approved prompt
methods and agent tests changed. The payment-free inquiry is separate from
any later payment or deposit under reviewed terms.

The baseline failed three method checks and four fake-provider HTTP cases.
The candidate passed 22/22 AgentAPITests, Django system check, and migration
drift. SQLite and learning output were disposable; networking was denied.
Provider-call assertions cover deposit and availability with and without a
selected stay; metadata and existing setup/fallback, auth, quota, and
guardrails passed. No financial records or outbound mail in the fixture.
Static files, source order and data sources are unchanged.

An initial fixture hit the seeded deposit FAQ before the provider. It was
disabled only within the focused fixture, remains unchanged in the candidate,
and requires a separate decision. Production FAQ state was not inspected.
No production or running-local access, deployment, provider connections or
live agent POSTs. Release `2026.12.12-3` and Stripe HOLD are unchanged.

Protected QA: `public.agent.payment_guidance-3853304-provider-prompt-local-qa.zip` (3271 bytes; SHA-256 `9d6bccb4f1317d8be3712cd1416e305e19677009e73af97c1dc4dd2b06bea667`). The existing QA parent and five named-user grants were verified.

### Agent Payment Guidance: Exact Provider-Prompt Tooling

Under [LOCAL TOOLING GO 7662072042](https://github.com/pzg8794/Viber/issues/3#issuecomment-7662072042),
tooling `0052f73dadf872855fac8794df1850747a89a8e0` pins exact candidate `3853304` and
baseline/rollback `release/2026.12.12-3` in `agent-prompt-3853304`.
The app and runtime adapter were not modified. Only its two reviewed Python
files may be replaced, and full archived source/mode hashes are required.

All 66 tests passed (13 new exact-profile, 29 existing template/frontend,
24 existing backend), no skips. Both disposable Django/Gunicorn fixture lanes
passed warm activation, explicit rollback, failed-health restoration,
SIGKILL after each source write and identity advancement, and fresh-process
recovery of forward and interrupted rollback. Local 0600/0700, owner edits,
SQLite, media and assets were preserved. Strict source checks remained in use.
Bad app pairs, snapshot or asset drift, altered journals and wrong identities
were rejected. The initial fresh venv lacked pip; the same tests passed after
installing pip in that disposable venv, with the guard unchanged.

Protected QA: `ops.release.code_only-3853304-0052f73-local-qa-2026-12-12.zip` (5288 bytes; SHA-256 `c06a98ce76a8c397cc161196bfb0ddbf29ec5bab21573ccc360402ce3c6ea25d`), verified in the existing tooling folder with the same five named users.

No real manifest/tag was prepared and neither running environment was accessed.
The existing seeded deposit FAQ is outside this scope. Release and Stripe
remain on HOLD; independent review is pending.

### Provider Prompt: Release 2026.12.12-4 Attempt

Under [Viber GO 7663557831](https://github.com/pzg8794/Viber/issues/3#issuecomment-7663557831)
the exact app `3853304` and tooling `0052f73` were packaged as the
manifest-only commit `2c1efdbe647c0f1978f47fa6e1b0cda183ae8ecf`. The
published annotated tag object is `a616ca4655c28f2ab4c85d322e13b004d67a1099`.
Both hosts passed initial 210-path checks, modes, process/health and private
backup verification before local forward activation.

The local forward reloaded successfully, but the post-check could not
establish SQLite byte preservation. Hashes had already changed before local
activation and changed on the untouched VM. No writer attribution or row
impact was established. No VM activation and no responsive smoke for this
attempt. A fresh local backup was verified before explicit code-only
rollback; no database restore. Both healthy at `release/2026.12.12-3`,
source modes, assets, local owner edits, and clear journals verified.

**HOLD** pending a decision on the preservation gate. Keep the attempt tag
immutable. No live agent POST, provider, learning, Stripe or FAQ work.
Protected QA: `public.agent.payment_guidance-release-2026.12.12-4-rollback-qa.zip` (3103 bytes; SHA-256 `ec9c830a8b7d1892e8267400927d39da40d09e86ff97e88e8428d6a911278514`).

### Historical sign-in feedback review: Release 12.11-3

The completed sign-in feedback delivery was based on
`a72237eb45ef6147204e76344b10c9276e7050f7`, over stable/rollback
`cadfb8daf2911e5791312dabb53e5cc27a0a94c7`.
Viber implemented exact template support in tooling
[`a7f16ff`](https://github.com/pzg8794/MLADIS/commit/a7f16ff0e62d44500551c2d6e8d7e3cf5b6e2a88)
and independently ran 3 new template tests plus 27 existing release tests,
all passing with no skips. Forward/rollback, warmed Django template
responses, health failure and four interruption recovery cases passed
against synthetic data in a private loopback-only network namespace.
The application candidate was not modified. See the
[current release direction](https://github.com/pzg8794/MLADIS/blob/775a1eaa0a1f30d8f677fbe672aacd17b09e295a/docs/qa/ops.release.code_only.md).

Viber also downloaded the checksum-matched sign-in ZIP and inspected its
three screenshots. The generic alert is readable at all widths. The 834 px
capture clips page edges; both exact revisions have the same CSS width
mismatch (1152 px minimum tracks/gap inside 802 px available width).
Track `account.authentication.login_layout` separately. Browser geometry
was not replayed here because Chromium was absent and its download
unavailable. The existing `horizontalOverflow:false` flag is not full
responsive-layout acceptance, and the new message does not alter that CSS.

`release/2026.12.11-3` was the baseline for the subsequent layout increment.
The layout defect identified here is now closed in `release/2026.12.11-4`.
Stripe remains on hold.

Protected tooling evidence key:
`ops.release.code_only-a72237e-template-rehearsal-2026-12-11.zip`;
11,645 bytes, SHA-256
`641c2cd06993677a44702ef08cd03b0b7f3692077eb77177b06705a43b54479a`.
The existing protected tooling folder and five named-user grants were
verified. Fixtures were reaped and temporary fixture directories removed.
Stripe's pending response concerns only the deferred CLI subscription
question; genuine provider delivery remains unverified and separate.

## Local GO: Account Recovery Help — December 11, 2026

Decision: **LOCAL GO** for `account.authentication.recovery` only.
Active object: `auth`. Baseline: `release/2026.12.11-4`,
`8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`.
Use focused candidate branch `review/account-recovery-help` from that exact
baseline in the established isolated fixture workflow. Preserve the canonical
local runtime and all six existing owner edits; do not reset, stash or include
them in the candidate. This authorizes the local implementation and verification
below, followed by a single exact-revision review handoff.

### Chosen behavior

The verified ledger records a dead recovery action. In the released login
template, `Forgot password?` points to `#password-help` without a target.
The same template already provides the configured support email in its header.
Repair this one customer action by adding an always-rendered, clearly headed
account-access help section with `id="password-help"`, a visible support address
and a matching `mailto:` link. Make the target keyboard-focusable, for example
with `tabindex="-1"`, and reuse the existing page styles.

Use the existing `site_settings.contact_email` value and its existing
`support@mladis.com` fallback for both the visible address and link; introduce
no second contact source. Explain that the user can contact support for help
accessing the account. Do not promise an automatic reset, sent message, response
time or guaranteed account restoration, and do not request passwords or codes.
Do not copy entered form values into an email URL or help content.

This is the support-assisted help path identified by the ledger's existing
recommendation. It does not establish self-service reset, inbox delivery,
support handling or completed recovery. Existing allauth URL inclusion alone
does not establish that complete product workflow.

### Allowed changes

- `airbnb_agent/bookings/templates/registration/login.html`: the missing help
  target and its concise content; keep login/error/form/provider behavior intact.
- `airbnb_agent/bookings/test_signin_contracts.py`: focused additions within
  `SignInContractTests` for the rendered help behavior and its contact source.
- `docs/sign-in-contract.md`: document this help behavior and its verification
  boundary without changing existing sign-in/provider requirements.
- Existing feature records: `docs/qa/feature-verification-ledger.csv` and this
  assessment document, plus evidence in the existing protected Drive workflow
  under the same feature ID.

Keep controllers, URL routes, forms, authentication policy, settings, middleware,
adapters, OAuth configuration, mail configuration, CSS/JS sources and compiled
assets, dependencies, migrations, deployment tooling and all other features
outside this change.

### Acceptance checks

1. Test anonymous initial GET and rejected sign-in responses. Each has exactly
   one reachable help target, a useful heading, readable instructions and a
   visible address matching its email action. Verify configured and empty
   contact-email cases, with the existing fallback in the latter.
2. In the isolated browser at 1440, 834 and 390 px, activate `Forgot password?`
   by pointer and keyboard in initial and rejected states. Help is reached,
   readable and keyboard-focusable, with usable focus order. Body/document widths
   fit the viewport within 1 px; no clipped controls, overlap or horizontal
   scroll. Retain before/after screenshots and measured geometry under this ID.
3. Inspect/intercept the mailto destination without opening a mail client or
   sending a message. It matches the visible configured/fallback address and
   contains no entered username, password, token or other form state. Opening
   help does not submit the login form, issue a reset, create an account or mail,
   or authenticate the visitor.
4. Preserve the one generic accessible rejection message, password clearing,
   CSRF protection, existing `next` handling, signup link and OAuth controls.
   Verify synthetic valid retry and CSRF-backed logout in isolation; no external
   OAuth authentication or provider request.
5. Run `bash airbnb_agent/scripts/test_signin_contracts.sh` with the new focused
   tests in its existing class, using the established test-only environment.
   This includes Django check, migration-drift check and existing sign-in
   contracts. Confirm generated CSS/JS remain byte-identical. No frontend
   rebuild or release-tooling rehearsal is needed for this template-only change.

### Handoff and stop condition

Return the exact candidate commit, actual checks/results, sanitized evidence key,
private Drive readback size/hash and existing access verification. Preserve
the current production FAIL for this feature until a separately reviewed release
has been deployed and checked; local PASS may describe this support-help behavior
only after its checks pass. Keep automated password recovery explicitly unverified.

Complete this one candidate and stop for review. Report any need for an excluded
file or a failed invariant rather than extending scope. Remove synthetic fixtures
and task scratch, leave the candidate clean, and confirm the owner's local site
and six edits are preserved. No production writes or deployment are authorized.
Stripe remains on HOLD. This decision records no new execution or test PASS.

### Account Recovery Help: Local Candidate Evidence

- Feature: `account.authentication.recovery`; GO: `7a68075c0627229c9f1d22cebbf6f838657b56ed`.
- Exact candidate: `df5fb661782c7b7b2fbe61b470eccdc72dde4901` on
  `review/account-recovery-help`; one commit directly above `8ed0bd5`.
  Three files changed: login template, focused sign-in tests and sign-in
  contract. CSS and JavaScript source and generated bytes are unchanged.
- Sign-in contract: **11/11 passed**. Django system check passed and migration
  dry run found no changes.
- Baseline: **6/6** isolated viewport/state checks reproduced the missing
  fragment target. Candidate: **24/24** checks passed at 1440, 834 and 390 px
  (initial/rejected, pointer/keyboard, configured/fallback contact).
  The target receives focus and Tab reaches the email link. Body/document
  equal the viewport; horizontal scroll, help-content overlap and browser
  errors were absent. The archive retains 24 screenshots and geometry.
- Synthetic retry, signup-link request and CSRF-backed logout passed at all
  three widths; tokenless logout returned 403. Tests preserved the generic
  rejection alert, password clearing, safe return path and OAuth controls.
  Opening help posted nothing. Account count was unchanged; zero mail files
  or external provider requests. No external mail client was opened.
- Protected Drive evidence key:
  `account.authentication.recovery-df5fb66-local-2026-12-11.zip`.
  Readback matches 14,904,176 bytes and SHA-256
  `12e5582768e800267af91b469c17f9eb82b939c8a5e13daf0772c6d2967ad950`;
  existing QA parent and five named-user grants match the previous protected
  sign-in archive. No sharing changed.

Local PASS covers the support-assisted help path only. Automated reset,
mail delivery and completed recovery remain NOT TESTED. Production FAIL
is the prior observation, not a new live test. No deploy, provider call or
production access; Stripe remains on HOLD. Independent candidate acceptance follows.

### Account Recovery Help: Independent Local Acceptance

Decision: **ACCEPT exact candidate
`df5fb661782c7b7b2fbe61b470eccdc72dde4901`** under GO
`7a68075c0627229c9f1d22cebbf6f838657b56ed`. Reviewer: Viber.
Source: candidate and QA `3fb4f6faf9e7dd2ee6d407221a5a13d2574e3e24`,
plus the existing protected archive. Disposition: accepted for local support
help only; no application correction or additional test replay required.

The Git comparison independently confirms one direct child of Release 12.11-4
`8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`, changing only the login template,
focused sign-in tests and sign-in contract. The runtime change adds the labelled,
focusable help target and reuses the existing configured/fallback contact source.
Controllers, forms, routes, settings, CSS and JavaScript are unchanged. Copy and
documentation do not claim automated reset, mail delivery or completed recovery.

Retained evidence reviewed:

- The log reports 11 tests OK, clean Django checks and no migration changes.
  The added source test covers configured/fallback contact and initial/rejected
  responses, unauthenticated state and no captured mail.
- Six baseline-template cases reproduce the missing target. The runner substitutes
  the released login template into the same isolated fixture runtime; this is
  not a separately booted full baseline checkout.
- All 24 unique candidate combinations cover two contacts, two sign-in states,
  pointer/Enter activation and three widths. Assertions and retained geometry
  support contact agreement, preserved form state and return path, help focus,
  onward Tab to the email link, no additional recovery-triggered browser writes,
  and fitting body/document/content bounds.
- Viber visually inspected all 12 candidate screenshots and baseline examples.
  The archive has 24 PNGs total: 12 baseline and 12 candidate, for configured
  contact and pointer activation. Fallback and keyboard cases retain assertions
  and geometry. Before captures are full-page; after captures are viewport images.
- Three synthetic authenticated flows support valid retry, tokenless logout
  rejection (403), CSRF-backed logout (302), subsequent protected-page redirect,
  and preserved signup/provider controls. Account count was unchanged and no
  fixture mail files were emitted.

Evidence integrity: Viber independently downloaded and hashed the same protected
`account.authentication.recovery-df5fb66-local-2026-12-11.zip`: 14,904,176 bytes,
SHA-256 `12e5582768e800267af91b469c17f9eb82b939c8a5e13daf0772c6d2967ad950`.
The established QA parent and all five named-user grants exactly match the
prior protected sign-in archive. The Drive evidence was left unchanged.

Verification limits: Enter activation starts with programmatic link focus;
onward Tab to the support link is asserted, while full-page Tab traversal is
not recorded. Browser routing intercepted and aborted 52 non-local requests;
the literal zero-sent summary is not independent host-wide egress measurement.
The narrow no-side-effect checks do not imply an unchanged fixture database:
the fixture intentionally updates its contact setting and signs users in/out.
No external provider authentication was exercised. Canonical runtime health,
preservation of the six owner edits and worker fixture cleanup remain accepted
operator attestations; Viber did not recheck the host or rerun tests.
Viber's downloaded review archive and extraction were removed.

Local implementation and review are complete for this candidate. Keep production
verification unchanged until its separately reviewed release is deployed and
checked. Automated reset and delivery remain unverified. Stripe remains on HOLD.

## Independent Release Closeout: Sign-In Layout — December 11, 2026

Decision: **ACCEPTED AND CLOSED** for `account.authentication.login_layout`.
Viber reviewed QA `4d76ae98c4298605a96c4398006e528b4c355a07`, operations
`5354e5f401c741e8fc911589c11cb9fae169e229`, and the protected release evidence.

- The annotated `release/2026.12.11-4` tag resolves to
  `8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`. This commit has the accepted
  application `723a6b1653b979c76678acb1552ea21280ada8b8` as its sole parent
  and adds only `docs/releases/2026-12-11-4.md`. From rollback Release 12.11-3,
  the complete delta is login CSS source, generated CSS and that manifest.
- The manifest and execution records match GO
  `7db6e3fa1e236130d18143b32d23e9f85c1fcd51`, tooling
  `00906561a11bb0818392049c8b34b835c863e87c`, profile `login-css-723a6b1`,
  and rollback `442c19fbe63a154e794ebf99807ef29a380a284e`.
- Viber inspected all 12 retained initial/rejected screenshots: live and
  canonical local at 1440, 834 and 390 px. The visible page, form, alert
  and controls fit. Captured geometry agrees: document/body equal each
  viewport, zero horizontal scroll, no recorded clipping or overlap.
  Captured interaction results pass focus/Enter, generic feedback and
  password clearing in both environments. Successful retry and CSRF logout
  were executed live at all three widths; no local authenticated replay
  or external OAuth authentication is claimed.
- Preflight/postflight records agree on the release transition, healthy
  services, clear journal, target `app.170bb6d94fc2.css`, unchanged JS/image
  hashes and retained rollback CSS. The live cleanup record reports the
  synthetic account absent and zero active test sessions.
- The existing protected ZIP
  `account.authentication.login_layout-release-2026.12.11-4-live-qa.zip`
  was independently downloaded: 8,239,927 bytes, SHA-256
  `16ed1dc9e4d3a4e3ed8e2e6959b9a9457052384752bbb89a781b6a44698ffffa`.
  Its established feature parent and five named-user grants matched.
  The protected evidence was left unchanged.

Verification limits: this was independent source, record and screenshot
review, not a new deployment or test run. Private backup integrity, the
210-path runtime check, preservation of the six owner edits and worker
cleanup are accepted from the retained operator records; Viber did not
repeat them on the host. Local parity here means release/CSS/JS and the
specified layout checks, not identical local OAuth configuration.
Viber's downloaded review archive and extraction were removed.

The P2 clipping defect is closed. No additional release gate, test replay
or next feature was introduced. Stripe remains on HOLD.

## Local GO: Sign-In Layout — December 11, 2026

Decision: **LOCAL GO** for `account.authentication.login_layout` only.
Baseline: `release/2026.12.11-3`,
`442c19fbe63a154e794ebf99807ef29a380a284e`. The annotated release tag
was independently dereferenced to that exact commit. Reviewed clipping record:
[`d0a1f5e`](https://github.com/pzg8794/MLADIS/commit/d0a1f5ee5dce84bfd1f3b451e578144b62ce4890).
Its measured signed-out body widths remain the failed baseline: 1168 px
at an 834 px viewport and 398 px at a 390 px viewport. This decision is
source/evidence review, not a new browser execution or a local PASS.

The pinned CSS requires 640 + 500 + 12 = 1152 px for the main login grid
inside an 802 px tablet container. The header also has minimum tracks and
gaps requiring at least 382 px inside the 358 px mobile container. Address
both responsive constraints.

### Authorized implementation and local verification

- Active object: `auth`; feature: `account.authentication.login_layout`.
  A focused candidate branch `review/account-login-layout` from the exact
  baseline is authorized. Preserve all six pre-existing local edits;
  do not reset or include them in this candidate.
- Application changes are limited to login-scoped selectors in
  `frontend/src/styles.css` and the corresponding normally rebuilt
  `airbnb_agent/bookings/static/frontend/modern-dashboard/assets/app.css`.
  Use the existing frontend build. Generated JavaScript must remain
  byte-identical. Preserve login template markup, generic feedback text
  and alert semantics, form actions/methods, CSRF, OAuth controls and
  callbacks, authentication/logout behavior, settings and launchers.
- Fix responsive track sizing, wrapping and spacing. Do not use global
  overflow hiding, clipping, hidden controls or whole-page scaling to
  conceal the defect. Avoid changes to shared signup or unrelated pages.
- Reuse the established local/isolated synthetic verification approach,
  existing scripts and protected evidence folder. No new service,
  infrastructure or paid resource is needed. Keep the canonical local
  runtime healthy; preserve its existing configuration.
- Verify initial and rejected-credential states at 1440, 834 and 390 px
  after styles and fonts settle, with horizontal scroll reset. Capture
  viewport, body/document widths and bounding rectangles plus before/after
  screenshots. Document and body scroll widths must fit the viewport
  within at most 1 px rounding; header, text, card, alert, fields, submit
  and provider controls must have no horizontal clipping or overlap.
  Vertical scrolling is allowed. Check immediately around any new
  breakpoint as a focused layout sanity check.
- Confirm one generic rejection alert, cleared password, visible keyboard
  focus and Enter submission, successful synthetic retry, and CSRF-backed
  sign-out. Run the existing sign-in contract script before committing;
  the recorded current suite contains 10 tests. Verify OAuth controls and
  native form destinations without external provider authentication.
- Complete implementation and these local checks without another interim
  approval. Return the exact candidate revision and diff, test results,
  per-viewport evidence, protected Drive file reference/integrity and
  cleanup result for review. Update this record and the same feature-ledger
  row with actual results. Local evidence must not change production
  status to PASS.

### Assignment boundary

This assignment ends at candidate review. It authorizes no deployment,
production writes, Stripe/provider interaction, secrets/configuration
changes or unrelated fixes. Stripe remains on HOLD. These boundaries
apply to this local assignment; they do not create a blanket hold on
ordinary MLADIS development.

### Sign-In Layout: Local Candidate and Verification

Exact candidate `723a6b1653b979c76678acb1552ea21280ada8b8`,
`review/account-login-layout`, based on `442c19f`.
The login grid stacks before its desktop minimum width is exhausted.
At narrow widths the header uses a separate row for safeguards; the
form and hero retain readable spacing and no controls are hidden.
The only files changed are `frontend/src/styles.css` and regenerated
`airbnb_agent/bookings/static/frontend/modern-dashboard/assets/app.css`.
Compiled JavaScript and all other generated assets are byte-identical.

| Viewport (px) | Baseline body (px) | Candidate document/body (px), initial and rejected |
| ---: | ---: | ---: |
| 1440 | 1440 | 1440 / 1440 |
| 834 | 1168 | 834 / 834 |
| 390 | 398 | 390 / 390 |

An isolated Django/Chromium fixture loaded CSS and fonts before measuring.
All 18 layout checks passed: initial and rejected states at nine widths,
including 759/760/761 and 1183/1184/1185. Visible focus, Enter submission,
one generic alert, password clearing, valid synthetic retry and CSRF
logout passed at the three requested widths. The Google, Facebook and
GitHub controls kept their form destinations; no provider was contacted.
All 10 sign-in contract tests, Django check and migration drift passed;
`npm run build:django` passed. The unchanged stay image resolves at runtime.

Protected Drive QA: `account.authentication.login_layout-723a6b1-local-2026-12-11.zip` (8901181 bytes);
SHA-256 `d1b580385b7ef039789b8bcaaf413c02ff6c76e07544f36de4ce12d1a863457e`. Parent, checksum and five named-user grants matched
on readback. Temporary fixtures were removed. The canonical local server
was left on healthy release 2026.12.11-3 with the six pre-existing local
edits untouched. No deployment or production writes; the production
layout finding stays FAIL and Stripe stays on HOLD.

### Sign-In Layout: Independent Local Acceptance

Decision: **LOCAL ACCEPT** for exact candidate
`723a6b1653b979c76678acb1552ea21280ada8b8`, reviewed under GO
`be023fb72697352b8b6e0effec12a882ec211c8b` on December 11, 2026
(America/New_York). No material defect or corrective change found.

Viber independently verified the candidate is one commit directly above
`442c19fbe63a154e794ebf99807ef29a380a284e`, with only the two authorized
CSS files changed. The 48 source lines compile to one 619-character
insertion; the remainder of the generated stylesheet is unchanged.
JavaScript, templates, auth logic, CSRF and provider controls retain their
baseline bytes. The added selectors do not affect the signup template.
The correction changes grid sizing and wrapping without overflow hiding,
cropping or removing controls.

Viber downloaded the protected archive, recomputed its exact byte count
and SHA-256, and visually inspected all six candidate screenshots plus
the prior tablet/mobile rejected states. Tablet clipping and the mobile
header overlap are resolved; the complete generic alert and all sign-in
controls remain readable. Both 1440 px before/after screenshots are
byte-identical, separately for initial and rejected states.

Independent inspection of the archived harness, JSON and logs confirms
18 passing geometry states across the nine documented widths. Document
and body widths equal each viewport; all recorded clipping and overlap
lists are empty, and no uncaught browser errors are recorded. The full
synthetic retry/logout path passes at 1440, 834 and 390 px; the six
breakpoint cases correctly do not claim to repeat that path. The ten
sign-in tests, Django check, migration-drift check and frontend build
pass in the retained logs. Provider form destinations match before/after;
the browser fixture blocks off-origin requests and does not follow
provider authentication.

Verification limits: this review inspected source, screenshots, archived
harness/results and logs; it did not rerun the application or tests.
The harness computes rectangles but retains width totals and
clipping/overlap summaries, not raw rectangles; it does not explicitly
reset or record horizontal scroll position. Fresh contexts, fitting
document/body widths and the visual comparison provide sufficient
evidence for this local acceptance. No repeat rehearsal is required.
Worker-machine fixture cleanup, preserved owner edits and canonical
runtime health remain worker-reported, not independently inspected here.

Protected archive: [existing evidence](https://drive.google.com/file/d/1mhtRD7U0MKyMivT39p9IQ7ahST1lEsVX/view),
8,901,181 bytes; SHA-256
`d1b580385b7ef039789b8bcaaf413c02ff6c76e07544f36de4ce12d1a863457e`.
The exact existing QA parent and five named-user grants were independently
verified. The protected archive was not modified; this review's downloaded
copy and extracted scratch were removed.

Local implementation and candidate review are complete. The next normal
SDLC step is the individual release preflight for this correction.
This review performs and authorizes no deployment or production writes;
the recorded production layout remains FAIL until delivery and live
verification. Keep this correction separate from other pending changes.
Stripe remains on HOLD.

### Sign-In Layout: Production Verification

`release/2026.12.11-4` (`8ed0bd55919fcc8f7e1f3a217a3885f3daf692d9`) shipped only
`account.authentication.login_layout` from `723a6b1`; rollback is
`release/2026.12.11-3`. The code-only runner used Viber-approved tooling
`0090656`, with verified private backup before activation.

Live and canonical local Chromium confirmed document/body widths of
1440/1440, 834/834 and 390/390 in both initial and rejected sign-in states.
No clipping, overlap, horizontal scroll or uncaught JavaScript error.
Keyboard focus, Enter submission, one generic error and password clearing
passed in both environments. Valid synthetic retry and CSRF-backed
logout passed live at all three sizes. The Google, Facebook and GitHub
controls remained available live without external provider authentication.
Production test account and sessions were removed.

Local HEAD and its served committed CSS/JS matched the release; loopback
and named tunnel health passed and all six owner edits were preserved.
Protected evidence: `account.authentication.login_layout-release-2026.12.11-4-live-qa.zip` (8239927 bytes);
SHA-256 `16ed1dc9e4d3a4e3ed8e2e6959b9a9457052384752bbb89a781b6a44698ffffa`, verified in the established feature evidence folder.
Stripe remains on HOLD.

## Environments and Evidence

- **Production read-only:** fresh Chromium contexts against `mladis.com`;
  desktop 1440x1000, tablet 834x1112, mobile 390x844; DNT enabled. The browser
  allowed only same-origin GET/HEAD, blocked third-party requests, and used no
  live account. HTTP health passed. The downloaded JavaScript and served
  manifest CSS matched Release 11. The manifest CSS comparison used isolated
  `collectstatic` with `DEBUG=False`; its output rewrites references and does
  not equal the raw tracked source hash. The public assets prove bundle identity
  only. An independent current VM marker read was blocked by expired existing
  Google Cloud authentication; the last recorded marker was Release 11.
- **Isolated remote browser:** exact origin release tag
  `release/2026.12.09-11`, application commit
  `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`, GitHub hosted Linux, Chromium,
  Django-served committed bundle, migrated disposable SQLite, synthetic
  accounts and inventory, file-based mail, loopback-only network namespace.
  Browser requests used real application responses. One deliberate transport
  abort (before Django received the request) tests inquiry interruption and
  retry; no application response was simulated.
- **Isolated local application suite:** 360 bookings/operations tests passed at
  the same exact tag. Django check passed; no migration drift. Some tests
  substitute provider behavior. They are not browser/provider execution.

Reproduction: [browser definitions](site-assessment-browser.cjs), [fixture runner](run-site-assessment-fixture.sh),
[synthetic seeding](site-assessment-seed.py), and [after-state capture](site-assessment-state.py).
The exact [remote run](https://github.com/pzg8794/MLADIS/actions/runs/48719298723)
retains CI execution logs. Runner success means the assessment executed and
packaged its evidence, not that every product check passed. For the read-only
pass, run `node docs/qa/site-assessment-browser.cjs public /absolute/evidence-dir`
with Playwright resolvable and `MLADIS_AXE_PATH` pointing to the installed
axe-core 4.11.1 script. No credentials are used by that pass.

Counts: live browser 19 PASS / 1 FAIL; six separate axe scans all
flagged the same CTA; remote browser 26 PASS / 6 FAIL. Those six failures
represent four distinct defects, including the same agent error on three
screen sizes. No uncaught JavaScript errors were reported in either run.

The private archive for this evidence ID is in the established protected
Release 11 evidence folder. Readback verified the exact parent, five named
users, 7,724,387 bytes, and SHA-256
`31cb83a870a58a86ea602d28f3f3e1c97960a4cc87944839a7a1a4d1ffc9e6bd`.
It contains live public screenshots and read-only browser results, synthetic
remote screenshots, browser and Django logs, and database/mail assertions.
It contains no production account, transactional records, or database copy.
The one-off workflow definition is pinned at the run revision.

## Local Pipeline Pilot: Sign Out

Feature: `account.authentication.logout` (P1). Viber approved fixture and
evidence tooling only. Exact Release 11 application:
`d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`. QA starting revision:
`50377d53cd51de4979eb6404a9ca8baf368ceb19`. The separate authentication
trust branch at `694dfd67e10f0183163cf66d5db0fe6b91be0922` and the
Stripe candidate were not modified.

| Assertion | Desktop (1440 px) | Mobile (390 px) |
| --- | --- | --- |
| Fresh guest signs in and sees their account | PASS | PASS |
| Clicking Sign out sends a logout POST | FAIL: none | FAIL: none |
| Protected request redirects to sign-in | FAIL: HTTP 200 | FAIL: HTTP 200 |
| Original unexpired Django session is invalidated | FAIL: still active | FAIL: still active |
| Sign-in after clearing the fixture browser's cookies restores the account | PASS | PASS |

Django access logs confirmed four successful sign-in POST redirects and
zero logout POSTs. The database assertion uses the original fixture session
key in memory and reports only a boolean. No uncaught browser errors.
This confirms the previous fixture defect; it is not a production session test.

**Reuse.** Extract only `airbnb_agent` via `git archive` from the exact
application revision into disposable scratch. Supply Playwright 1.58.2,
its matching Chromium, and an existing Python with project dependencies.
In the established offline fixture boundary, start from an empty
environment and set `MLADIS_SITE_ASSESSMENT_MODE=logout`,
`MLADIS_QA_APP_SHA` and `MLADIS_QA_BASE_SHA` (the full starting QA SHA).
Run `bash docs/qa/run-site-assessment-fixture.sh /absolute/docs/qa
/absolute/scratch-checkout /absolute/python /absolute/new-evidence`
with Playwright resolvable on `NODE_PATH`. The pilot used macOS
`sandbox-exec` to deny network access except loopback TCP port 8173 and
limit writes to scratch; an adjacent port was denied by the kernel. No
remote workflow was activated. The runner emits `logout.json`,
screenshots and `manifest.json` with case statuses and file sizes/hashes.
A successful runner exit means it emitted evidence; read the per-case
outcome before claiming application success.

Protected Drive evidence key: `account.authentication.logout-release11-local-pilot-2026-12-11.zip`. Readback verified
the protected feature-evidence parent, the same five named principals and
access roles as the checkout evidence, 2,763,369 bytes, and SHA-256
`f7f6fa4186b368cfb186c1cc86bd691d26f4c8f7002e61ccfd8d48d1b8046e52`. The archive contains eight synthetic screenshots, result JSON
and the manifest. No credentials, raw tokens, real guest data or database
copy. No application repair, mail delivery, provider execution, deployment
or change to any serving runtime.

## Sign-Out Correction: Isolated Replay

Feature: `account.authentication.logout`. Candidate
`ef124fabcfcd295da544b68eefe52ef06926d68b` on `review/account-authentication-logout`,
based directly on Release 11 `d5ed7fee4eaa253a272cab2b0ff38d7ecfc00942`.
The submit handler used to switch React to the anonymous view immediately,
unmounting the form before the browser could send the POST. Removing the
optimistic update keeps the native form and CSRF field intact. Django's
existing logout view still owns session invalidation and navigation.
`npm run build:django` changed only the compiled `assets/app.js`.
Bundle SHA-256: `0de8ff65ee5ac75828fbfa9a9fd9d5fbd2115baf37ef63f89f124a64a8287fca`.

Replayed the same Chromium runner and fresh SQLite setup on the exact
baseline and candidate, in a loopback-only sandbox. Desktop (1440 px),
tablet (834 px) and mobile (390 px) reproduced the defect on Release 11
(3 FAIL, exit 1) and passed on the candidate (3 PASS, exit 0).
The runner now distinguishes outgoing request and received response,
and retains screenshots and manifests before failing the gate.

- On both revisions, GET returns 405 and tokenless POST returns 403,
  leaving the original session active.
- The candidate sends the logout POST, receives a 302 to `/`, removes the
  original server session, and redirects protected account access to sign-in.
  Reauthentication restores the correct fixture guest on all widths.
- All 9 Django sign-in contract tests passed. Django system check passed;
  no migration drift or uncaught browser errors.

Protected Drive evidence key: `account.authentication.logout-ef124fa-before-after-2026-12-11.zip`.
Exact parent, same five named-user grants, 8,558,032 bytes and SHA-256
`a7010f37b3f2d689c4076b161b82d4b1034ad0bf301a32cf8ed4e87c1783c628` verified on readback. The archive contains 24 synthetic
screenshots, per-run results and manifests; no database or session tokens.
Viber independently reviewed the exact candidate, QA revision `6ff91e80`,
archive, manifests, and visual evidence and gave **REVIEW GO**. Chromium,
Django and local execution were not independently rerun. **RELEASE HOLD**
remains in effect per the owner. Release 11 remains unchanged; no
production access or deployment. `e071147` remains on hold.

### Production follow-up: sign-out only

The historical release hold above was superseded by Viber technical GO
and owner authorization for this feature. `release/2026.12.11-1`, commit
`1e8cfadb1fd614d58d9de9c211ba25b788962d79`, went live via the reviewed
code-only VM path on 2026-12-11. The live bundle `app.54e70f04e2f3.js`
matched the reviewed bytes over loopback and public HTTPS. Release 11 is
the verified rollback target.

The live guest canary passed at 1440, 834 and 390 px: the actual
CSRF-backed POST returned 302 to home, the original server-side session
was removed, and revisiting the account redirected to sign-in with its
return path. No uncaught JS errors or horizontal overflow. Temporary
synthetic accounts and their sessions were removed. This closes only
`account.authentication.logout`; other assessment findings remain open.

Protected evidence key: `account.authentication.logout-release-2026.12.11-1-live-qa.zip`.
Verified 1065616 bytes, SHA-256
`ba93987125d75c9d6eb2686f5c47789fe5b951622d3f2aefab81e82fe00730f2`, and five named users in
the existing QA folder. Stripe `e071147` remains on HOLD.

## Booking CTA Contrast: Isolated Correction

Feature: `public.booking.accessibility` (P2). Viber LOCAL GO only.
Application candidate `5f858fd40e6ad176574f69e7097d427302067b50` on
`review/public-booking-accessibility` over release `2026.12.11-1`
(`1e8cfadb1fd614d58d9de9c211ba25b788962d79`). The only application
changes are `frontend/src/styles.css` and the generated `app.css`.
The existing teal default was darkened and the keyboard focus ring uses
a white inner band and dark outer outline. No markup or business behavior
changed. The compiled JavaScript is byte-identical to the release.

| Isolated check | Result |
| --- | --- |
| Baseline, home and G-101 at 1440, 834 and 390 px | 6/6 reproduced the CTA axe violation, 3.68:1 |
| Candidate, same six cases | 5.36:1 text contrast, 6/6 focus and Enter activation, zero automated axe violations or new violations |
| Focus ring | 5.36:1 white against fill and 17.85:1 dark outline against white; no horizontal overflow or uncaught JS errors |
| Booking interaction | Enter retained the `#booking` destination and the payment-free inquiry copy, including G-101 selection |
| Existing sign-out regression | 3/3; GET 405, missing CSRF 403, real POST 302, original session gone, protected redirect and reauthentication |
| Build and backend checks | `npm run build:django` and Django check passed; no migration drift |

Reuse the existing fixture runner with `MLADIS_SITE_ASSESSMENT_MODE=booking-contrast`,
`MLADIS_QA_CONTRAST_EXPECTATION=baseline` or `corrected`, and axe-core
4.11.1 via `MLADIS_AXE_PATH`. Harness revision: `f41c01f254226b6677a7819c2901b2fd1ba31fbc`.
Both runs use archived application sources, synthetic SQLite, loopback only,
and capture default and keyboard-focused screenshots. The scan settles the
existing entrance animation before comparing colors. The booking-contrast
mode blocks non-read browser requests. The existing logout mode runs
against a separate disposable copy. External media blocked by fixture
isolation is not part of this verification. This is not a full WCAG audit.

Protected evidence key: `public.booking.accessibility-5f858fd-local-2026-12-11.zip` (`14965755` bytes,
SHA-256 `fdacb223c21889234cabdf63350dfb9f38414a5924abe0f119d9ce71db7c506a`). The existing named-user
QA folder and archive readback matched. No production test, deployment,
payment, or provider call. Stripe `e071147` stays on HOLD. This candidate
is submitted for Viber review; production status was not promoted.

### Production Follow-Up: Booking CTA

`release/2026.12.11-2` (`cadfb8daf2911e5791312dabb53e5cc27a0a94c7`) is the verified stable
baseline. This release contains only the reviewed booking CTA styling.
The origin and public HTTPS served exact new CSS and unchanged sign-out JS.
Home and G-101 passed all 6 Chromium/axe checks at 1440, 834 and 390 px:
5.36:1 text contrast, visible focus, Enter reached the payment-free
booking form, and no horizontal overflow or uncaught browser errors.
Rollback remains `release/2026.12.11-1`.

Protected QA evidence: `public.booking.accessibility-release-2026.12.11-2-live-qa.zip` (4912684 bytes;
SHA-256 `3400a88ab54cc19b687939f713cfec4b7f95ef2c7a5f88be728f3bbf40961885`).
No payments, booking submissions or Stripe work. Other findings stay open.

### Local Follow-Up: Sign-In Error Feedback

`account.authentication.login_feedback` candidate `a72237eb45ef6147204e76344b10c9276e7050f7`
on `review/account-login-feedback` builds on the verified
`release/2026.12.11-2` baseline. The template now reports rejected
credentials with a generic alert; it discloses neither account existence
nor activation status. Validation, CSRF, OAuth and recovery are unchanged.
The original Release 11 assessment below remains historical.

The new regression failed against the baseline and passed with the fix.
All 10 sign-in contract tests passed; Django check reported no issues and
the migration drift check found no changes. Isolated Chromium at 1440,
834 and 390 px showed the alert, cleared the password input, and reached
the account page on valid retry, with no overflow or uncaught JS errors.

Protected QA evidence: `account.authentication.login_feedback-a72237e-local-2026-12-11.zip` (1784372 bytes;
SHA-256 `0dabdbcf8781ac428f691e30b29b33b87a36c87e9b17eba821006d84f3607961`). Parent, checksum and five named-user grants
were verified on readback. Local verification only; no production
deployment, account writes, or provider calls.

### Production Follow-Up: Sign-In Error Feedback

`release/2026.12.11-3` (`442c19fbe63a154e794ebf99807ef29a380a284e`) ships only
`account.authentication.login_feedback`, with rollback
`release/2026.12.11-2`. Live Chromium at 1440, 834 and 390 px passed
rejected sign-in with one generic alert, password clearance, valid retry
to the account and CSRF-backed sign-out. Google, Facebook and GitHub
launch controls were present; no provider authentication was attempted.
All synthetic accounts and their sessions were cleaned up.

The canonical local runtime is on the exact release. Its existing
Gunicorn master reloaded the cached template without restarting the tunnel.
Local health and the three anonymous rejection checks passed, and all six
pre-existing edits were preserved byte-for-byte.

Styled geometry was measured after the stylesheet loaded. At 834 and
390 px, both sites clip page edges (body widths 1168 and 398 px); the
alert and form actions were still usable. This confirms the separate
`account.authentication.login_layout` defect. The release did not change CSS.

Protected evidence: `account.authentication.login_feedback-release-2026.12.11-3-live-qa.zip` (3575915 bytes;
SHA-256 `9b9e937b4656f9854208be179a363497c2ae5de121243837ae532eeccc655da3`). Private folder, checksum and five named-user grants
verified after upload.

## Verified Workflow Coverage

| Existing feature or specific check | Production read-only | Isolated remote browser and state |
| --- | --- | --- |
| `public.home.load`, stay comparison, G-101/G-102/combined details | PASS: keyboard navigation, routing, visible titles and form selection, no overflow, no broken same-origin images or page errors on three widths | PASS: individual stay selection for each synthetic booking journey |
| Rules, terms, privacy | PASS: public documents loaded; not an exhaustive policy content audit | NOT TESTED |
| Availability and pricing | PASS: real date checks, 7/7/14 caps, above-cap rejection, honest provisional result and quote requirement; actual all-in price is not shown | PASS: a manual G-101 confirmation changed overlapping G-101 and combined availability, left G-102 and adjacent combined dates unaffected; broad collision states covered by local tests |
| `public.booking.create` | NOT TESTED: no submission authorized | PASS: invalid dates rejected, interrupted submission retried, same-tick attempts yielded one POST, one owned request per product, matching reference, zero payment/deposit/invoice records |
| Signup, email login and session | PASS for form visibility and protected-page redirects only; account operations NOT TESTED | PASS for signup, valid credential login, and separate guest ownership. FAIL for silent invalid-credential rejection and for sign-out. |
| `account.authentication.recovery` | FAIL: clicking Forgot password? only changes the URL fragment. No form or actionable recovery instruction appears. | Reset issuance and delivery NOT TESTED |
| Account details, reference, edit, cancel | NOT TESTED: no production test account was used | PASS: exact saved reference, invalid edit retained with visible errors, valid guest count persisted, cancellation confirmed in UI and SQLite on three widths |
| `checkout.quote.handoff` | NOT TESTED with production guest/staff data | FAIL: saving Quoted in admin persisted the status and exposed it to the guest, but issued no reviewed quote, acceptance action or notification |
| Payment, deposit, payment confirmation and receipt | NOT TESTED: no real charge, hold, refund, or reservation permitted | BLOCKED for customer-driven completion by quote handoff and absent approved Stripe/PayPal sandbox bindings in the remote runner. Manual booking confirmation is not payment confirmation. |
| Inquiry notifications | NOT TESTED live | PASS: three customer receipts and three operations notices captured as files, not sent |
| Agent availability and guidance | PASS for signed-out sign-in entry; provider reply NOT TESTED | FAIL for payment guidance: real app response said deposit authorization follows an inquiry, despite no such step. Three owned conversations persisted as `setup`; no provider called. |
| `ops.reservations.workspace` and Django booking admin | NOT TESTED authenticated | PASS for synthetic reservation search/selection, separate non-superuser operator access, and administrator status update. Full operations transition and permission matrix NOT TESTED. |
| Ops dashboard, calendar, properties, guests, payments, deposits, agent, maintenance, reports, workboard, settings, admin | NOT TESTED authenticated | PASS scoped to rendered route and expected heading. Actions, data completeness, export, reconciliation, and general responsive behavior NOT TESTED. |
| Accessibility | FAIL: axe WCAG A/AA contrast violation on the main booking CTA on home and G-101 at all three widths; `Explore stays` keyboard activation worked | NOT TESTED beyond basic layout and surfaced form feedback |

Coverage not promoted to PASS: public inventory keyword search (no test case
executed), property-owner-scoped access distinct from staff, existing feature
setting writes, payment error/retry/duplicate callbacks with a payment provider,
paid cancellation/hold release, receipt download, delivery, OAuth, agent
provider quality and conversation limits, account load recovery/history breadth,
operational edits and reports reconciliation, Safari/Firefox, complete keyboard
and assistive-technology coverage, and unexplored catalogue entries.

## Findings and Recommended Corrections

| Severity | Feature | Evidence and recommended correction |
| --- | --- | --- |
| P1 | `checkout.quote.handoff` | Admin can label an inquiry Quoted, but the guest receives no reviewed terms or next action, and mail capture shows no quote notice. Review the existing held candidate; the customer path needs explicit issue and acceptance of locked terms before sandbox checkout is meaningful. |
| P1 | `account.authentication.logout` | Remote authenticated guest sign-out did not end the server session. Keep the real logout submission intact and assert navigation plus server-side session invalidation across viewports before closing. See protected browser and HTTP evidence. |
| P1 | `public.agent.payment_guidance` | The credential-free agent answer told the guest to authorize a $200 deposit after submitting, contradicting both public copy and verified state. Reuse the held agent correction and retest normal, setup and provider-error replies separately. No production agent response was generated. |
| P2 | `account.authentication.recovery` | The visible sign-in recovery link has no rendered target. Connect it to the existing approved recovery workflow, or provide clear support instructions until one is enabled. Validate request, token consumption and email capture only in isolation. |
| P2 | `account.authentication.login_feedback` | Invalid credentials were rejected without signing the guest in, but the form gave no visible error. Render a generic accessible error without revealing whether the account exists. |
| P2 | `public.booking.accessibility` | Primary booking CTA has insufficient contrast in the automated WCAG check. Correct the foreground/background and focus contrast against the actual rendering, then re-run axe and keyboard verification. |

For payment and agent partner testing, use only the established isolated
provider bindings. Do not bypass the product workflow by injecting a success
response just to mark a journey as passed. Public GET checks do not establish
authenticated production role access or ability to take payments.

## Historical Assessment Disposition

**Full operational acceptance: HOLD.** No production state changes, live
reservations, real payments, external communications, scheduler changes, or
deployment were performed. No feature implementation was changed by the
assessment.

Viber independently accepted the bounded assessment at QA revision
`5a6afc5fc761b94642e5cbda30fe661520a40a41` after reading the CI logs and
checking the protected evidence metadata. The assessment assignment is
closed; all P1/P2 findings and unverified workflows remain open. At that assessment's closeout, full
operational acceptance and production release were held. Later individual
release decisions are governed by the current delivery direction above. The next
functional milestone is a completed paid synthetic reservation, from
reviewed quote through receipt and management, reconciled to administrative
and financial state. This review did not authorize implementation, provider
execution, production changes, or deployment.
